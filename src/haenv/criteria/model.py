"""Typed registry graph and strict YAML reader for the maintainer checkout."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

import yaml

from .conditions import (
    PLATFORM_UNIT, AtomKind, Comparison, Condition, FieldType, GraphError, _atoms,
    ascii_id, comparison_operator, validate_condition, value_type,
)


if TYPE_CHECKING:
    from .measurements import FieldBinding, Quantity


class NodeType(str, Enum):
    CLAIM = "claim"
    CONDITION = "condition"
    DRUG = "drug"
    DRUG_CLASS = "drug_class"
    EVENT = "event"
    FINDING = "finding"
    GUIDELINE = "guideline"
    INDICATOR = "indicator"
    MECHANISM = "mechanism"
    PATIENT_ATTRIBUTE = "patient_attribute"
    PRESENTATION = "presentation"
    PROTOCOL = "protocol"
    QUANTITY = "quantity"
    REPORT = "report"
    RIVAL = "rival"
    RULE = "rule"
    SCENARIO = "scenario"
    SOURCE = "source"
    SYMPTOM = "symptom"
    SYMPTOM_TOPIC = "symptom_topic"
    TEST = "test"


class ClaimType(str, Enum):
    PRESENT_DISEASE = "present_disease"
    LAB_INTERPRETATION = "lab_interpretation"
    PAST_STATUS = "past_status"
    STAGE_OR_PHENOTYPE = "stage_or_phenotype"


class M2Scope(str, Enum):
    QUERY_ONLY = "query_only"
    VISIBLE_REPLAY_ONLY = "visible_replay_only"


class EdgeType(str, Enum):
    AFFECTS = "affects"
    ALIAS_OF = "alias_of"
    ANTAGONIST_AXIS = "antagonist_axis"
    APPLIES_TO = "applies_to"
    ASSOCIATION_CLUSTER = "association_cluster"
    CAN_CAUSE = "can_cause"
    CAUSAL_CLUSTER = "causal_cluster"
    CHECKS_INTERACTION_WITH = "checks_interaction_with"
    COMPOSED_OF = "composed_of"
    CONFIRMS = "confirms"
    CONSTRAINS_USE_OF = "constrains_use_of"
    CONTRAINDICATES = "contraindicates"
    COUPLES_WITH = "couples_with"
    DIAGNOSTIC_THRESHOLD_FOR = "diagnostic_threshold_for"
    DISTINGUISHED_BY = "distinguished_by"
    EXPLAINS_AWAY = "explains_away"
    INDICATES_TEST = "indicates_test"
    LICENSES_EXPLANATION = "licenses_explanation"
    LOOKALIKE = "lookalike"
    MANIFESTS_AS = "manifests_as"
    MEASURES = "measures"
    NEGATED_MANIFESTATION = "negated_manifestation"
    OBSERVED_PRESCRIPTION_FOR = "observed_prescription_for"
    POST_DIAGNOSIS_TEST = "post_diagnosis_test"
    REQUIRES_CONFIRMATION_OF = "requires_confirmation_of"
    REQUIRES_TEST = "requires_test"
    RIVAL = "rival"
    SCREENS_FOR = "screens_for"
    SIDE_EFFECT = "side_effect"
    SUPPORTS_DIAGNOSIS = "supports_diagnosis"
    TREATS = "treats"
    TRIGGERS_RULE = "triggers_rule"
    TRIGGERS_SCREENING = "triggers_screening"
    UPSTREAM_OF = "upstream_of"


class Status(str, Enum):
    ACTIVE = "active"
    PROVISIONAL = "provisional"
    RETIRED = "retired"


class SourceLevel(str, Enum):
    GUIDELINE = "guideline"
    REVIEW = "review"
    TEXTBOOK = "textbook"
    SUMMARY = "summary"
    CLINICAL_ESTIMATE = "clinical_estimate"


@dataclass(frozen=True)
class Labels:
    zh: str | None
    en: str | None


@dataclass(frozen=True)
class Source:
    level: SourceLevel
    text: str | None = None
    citation: str | None = None


@dataclass(frozen=True)
class Node:
    id: str
    legacy_key: str | int
    type: NodeType
    labels: Labels
    status: Status
    attributes: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Edge:
    id: str
    type: EdgeType
    from_id: str
    to_id: str
    source: Source
    status: Status
    about: str | None = None
    when: Condition | None = None
    separates_by: tuple[str, ...] = ()
    since: str | None = None
    attributes: dict = field(default_factory=dict)
    m2_scope: M2Scope | None = None


@dataclass(frozen=True)
class ResultCitation:
    id: str
    title: str
    locator: str
    url: str
    level: SourceLevel
    status: Status


@dataclass(frozen=True)
class ResultEvidence:
    level: SourceLevel
    references: tuple[str, ...]
    text: str | None


@dataclass(frozen=True)
class ResultElement:
    id: str
    source: ResultEvidence
    status: Status


@dataclass(frozen=True)
class ReportField(ResultElement):
    type: FieldType
    unit: str | None
    description: str
    description_zh: str
    display: Labels | None


@dataclass(frozen=True)
class ResultValidity(ResultElement):
    when: Condition


@dataclass(frozen=True)
class FieldReference:
    field: str


@dataclass(frozen=True)
class ResultThreshold(ResultElement):
    field: str
    operator: Comparison | FieldReference
    value: str | bool | int | float | FieldReference
    unit: str | None
    platform_dependent: bool
    platform_field: str | None


class RuleEffect(str, Enum):
    SUPPORTS = "supports"
    EXCLUDES = "excludes"


@dataclass(frozen=True)
class DiagnosticStatement(ResultElement):
    text: str
    text_zh: str


@dataclass(frozen=True)
class DecisionRule(ResultElement):
    when: Condition | None
    requires: Condition | None
    thresholds: dict[str, bool]
    statement: str | None
    effect: RuleEffect | None


@dataclass(frozen=True)
class SyntheticDesign(ResultElement):
    scenarios: dict


@dataclass(frozen=True)
class ResultModel(ResultElement):
    finding: str
    labels: Labels
    menu_targets: tuple[str, ...]
    report_fields: dict[str, ReportField]
    validity: ResultValidity
    guideline_threshold: dict[str, ResultThreshold]
    statements: dict[str, DiagnosticStatement]
    rules: dict[str, DecisionRule]
    synthetic_design: SyntheticDesign
    review_zh: str


@dataclass(frozen=True)
class Graph:
    nodes: dict[str, Node]
    edges: dict[str, Edge]
    result_models: dict[str, ResultModel] = field(default_factory=dict)
    result_sources: dict[str, ResultCitation] = field(default_factory=dict)
    quantities: dict[str, Quantity] = field(default_factory=dict)
    measurement_views: dict[str, dict[str, dict[str, FieldBinding]]] = field(default_factory=dict)
    synthesis_reports: dict[str, dict] = field(default_factory=dict)
    synthesis_families: dict[str, dict] = field(default_factory=dict)

    @cached_property
    def claim_rules(self) -> dict[str, dict[str, tuple[Node, ...]]]:
        groups = defaultdict(lambda: defaultdict(list))
        for node in self.nodes.values():
            data = node.attributes.get("m2_claim")
            if data is not None and node.status is not Status.RETIRED:
                groups[data["target"]][data["guideline"]].append(node)
        return {target: {guide: tuple(routes) for guide, routes in owners.items()}
                for target, owners in groups.items()}


_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


class _StrictLoader(_SAFE_LOADER):
    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                raise yaml.constructor.ConstructorError(
                    None, None, "Merge keys are unsupported in graph YAML", key_node.start_mark
                )
            key = self.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError as error:
                raise yaml.constructor.ConstructorError(
                    None, None, f"Unhashable key {key!r}", key_node.start_mark
                ) from error
            if duplicate:
                raise yaml.constructor.ConstructorError(
                    None, None, f"Duplicate key {key!r}", key_node.start_mark
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def read_yaml(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
        for event in yaml.parse(text, Loader=_SAFE_LOADER):
            if isinstance(event, yaml.AliasEvent):
                raise yaml.constructor.ConstructorError(
                    None, None, "Aliases are unsupported in graph YAML", event.start_mark
                )
        return yaml.load(text, Loader=_StrictLoader)
    except yaml.YAMLError as error:
        raise GraphError(f"{path}: {error}") from error


def fields(raw: object, required: set[str], optional: set[str], where: str) -> dict:
    if not isinstance(raw, dict):
        raise GraphError(f"{where}: expected a mapping")
    missing = required - raw.keys()
    extra = raw.keys() - required - optional
    if missing or extra:
        raise GraphError(f"{where}: missing fields {sorted(missing)}, unexpected fields {sorted(map(repr, extra))}")
    return raw


def _text(raw: object, where: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise GraphError(f"{where}: expected a nonempty string")
    return raw


T = TypeVar("T", bound=Enum)


def _choice(enum: type[T], raw: object, where: str) -> T:
    try:
        return enum(raw)
    except ValueError as error:
        raise GraphError(f"{where}: unknown {enum.__name__} {raw!r}") from error


def _labels(raw: object, where: str) -> Labels:
    labels = fields(raw, {"zh", "en"}, set(), where)
    for lang, value in labels.items():
        if value is not None:
            _text(value, f"{where}.{lang}")
    if not any(labels.values()):
        raise GraphError(f"{where}: at least one label is required")
    return Labels(**labels)


def _attributes(row: dict, where: str) -> dict:
    attrs = row.get("attributes", {})
    if not isinstance(attrs, dict) or not all(isinstance(key, str) for key in attrs):
        raise GraphError(f"{where}.attributes: expected a mapping with string keys")
    return attrs


def parse_node(raw: object, where: str) -> Node:
    row = fields(raw, {"id", "legacy_key", "type", "labels", "status"}, {"attributes"}, where)
    legacy_key = row["legacy_key"]
    if type(legacy_key) not in (str, int) or legacy_key == "":
        raise GraphError(f"{where}.legacy_key: expected a nonempty string or integer")
    kind = _choice(NodeType, row["type"], f"{where}.type")
    attrs = _attributes(row, where)
    if kind is NodeType.CLAIM and "decision_claim" in attrs:
        fields(attrs, {"decision_claim"}, set(), where)
        ascii_id(legacy_key, where)
    elif kind is NodeType.CLAIM:
        fields(attrs, {"claim_type", "primary_rule"}, {"scope_of", "seed_rungs", "icd11"}, where)
        claim_type = _choice(ClaimType, attrs["claim_type"], f"{where}.claim_type")
        if "seed_rungs" in attrs:
            seeds = attrs["seed_rungs"]
            if (claim_type is ClaimType.PRESENT_DISEASE or not isinstance(seeds, list) or not seeds
                    or any(not isinstance(seed, list) or len(seed) != 2
                           or any(not isinstance(value, str) or not value.strip() for value in seed)
                           for seed in seeds)):
                raise GraphError(f"{where}: interpretation seeds require family, rung and a non-diagnosis claim type")
        ascii_id(attrs["primary_rule"], f"{where}.primary_rule")
        _text(legacy_key, f"{where}.legacy_key")
        if "icd11" in attrs:
            _text(attrs["icd11"], f"{where}.icd11")
        if "scope_of" in attrs:
            ascii_id(attrs["scope_of"], f"{where}.scope_of")
    elif kind is NodeType.GUIDELINE:
        fields(attrs, {"body", "title", "version", "jurisdiction", "url"}, set(), where)
        for key, value in attrs.items():
            _text(value, f"{where}.{key}")
        if not attrs["url"].startswith("https://"):
            raise GraphError(f"{where}: expected an HTTPS guideline URL")
    return Node(
        id=ascii_id(row["id"], f"{where}.id"),
        legacy_key=legacy_key,
        type=kind,
        labels=_labels(row["labels"], f"{where}.labels"),
        status=_choice(Status, row["status"], f"{where}.status"),
        attributes=attrs,
    )


def parse_edge(raw: object, where: str) -> Edge:
    row = fields(raw, {"id", "type", "from", "to", "source", "status"},
                 {"about", "when", "separates_by", "since", "attributes", "m2_scope"}, where)
    source = fields(row["source"], {"level"}, {"text", "citation"}, f"{where}.source")
    if not source.keys() & {"text", "citation"}:
        raise GraphError(f"{where}.source: text or citation is required")
    separation = row.get("separates_by", [])
    if not isinstance(separation, list):
        raise GraphError(f"{where}.separates_by: expected a sequence of IDs")
    status = _choice(Status, row["status"], f"{where}.status")
    attributes = _attributes(row, where)
    scope = _choice(M2Scope, row["m2_scope"], f"{where}.m2_scope") if "m2_scope" in row else None
    if scope is not None and (status is not Status.PROVISIONAL or "projection" in attributes):
        raise GraphError(f"{where}: scoped M2 additions require provisional status and no legacy projection")
    return Edge(
        id=ascii_id(row["id"], f"{where}.id"),
        type=_choice(EdgeType, row["type"], f"{where}.type"),
        from_id=ascii_id(row["from"], f"{where}.from"),
        to_id=ascii_id(row["to"], f"{where}.to"),
        source=Source(
            level=_choice(SourceLevel, source["level"], f"{where}.source.level"),
            **{key: _text(source[key], f"{where}.source.{key}") for key in source if key != "level"},
        ),
        status=status,
        about=ascii_id(row["about"], f"{where}.about") if "about" in row else None,
        when=validate_condition(row["when"], where=f"{where}.when") if "when" in row else None,
        separates_by=tuple(ascii_id(ref, f"{where}.separates_by") for ref in separation),
        since=_text(row["since"], f"{where}.since") if "since" in row else None,
        attributes=attributes,
        m2_scope=scope,
    )


def _records(directory, types, parse):
    records = {}
    if not directory.is_dir():
        raise GraphError(f"Missing graph directory: {directory}")
    for path in sorted(directory.iterdir()):
        kind, _, fragment = path.stem.partition(".")
        if (path.suffix != ".yaml" or kind not in {item.value for item in types}
                or (fragment and (types is not NodeType or kind not in {"rule", "claim", "guideline", "source"}))):
            raise GraphError(f"{path}: expected a known type filename ending in .yaml")
        raw = read_yaml(path)
        if not isinstance(raw, list):
            raise GraphError(f"{path}: expected a sequence of records")
        if fragment and kind != "source" and len(raw) != 1:
            raise GraphError(f"{path}: a node fragment must contain exactly one node")
        for i, row in enumerate(raw):
            where = f"{path}[{i}]"
            record = parse(row, where)
            if record.type.value != kind:
                raise GraphError(f"{where}: type {record.type.value!r} does not match file")
            if record.id in records:
                raise GraphError(f"{where}: duplicate id {record.id!r}")
            records[record.id] = record
    return records


def base_graph_root(root: Path) -> Path:
    return root.parent if root.name == "criterion-audit" else root


def load_graph(root: Path) -> Graph:
    base = base_graph_root(root)
    layers = []
    if base != root:
        from .compile_criteria import compile_directory

        compile_directory(base.parent / "criteria", root, check=True)
        layers = [path for path in sorted(root.iterdir()) if path.is_dir()]
    nodes = _records(base / "nodes", NodeType, parse_node)
    for layer in layers:
        extra = _records(layer / "nodes", NodeType, parse_node)
        if duplicates := nodes.keys() & extra.keys():
            raise GraphError(f"{layer}: duplicate graph IDs {sorted(duplicates)}")
        nodes.update(extra)
    edges = _records(base / "edges", EdgeType, parse_edge)
    if nodes.keys() & edges.keys():
        raise GraphError(f"IDs used by both a node and edge: {sorted(nodes.keys() & edges.keys())}")
    graph = _load_result_models([path / "result-models" for path in (base, *layers)], nodes, edges)
    from .claim_schema import validate_claims

    from .measurements import load_measurements
    from .rule_sources import validate_sources

    validate_sources(graph)
    graph = load_measurements(base, graph, layers=layers)
    validate_claims(graph)
    return graph


def _sequence(raw, where, *, allow_empty=False):
    if not isinstance(raw, list) or (not raw and not allow_empty):
        shape = "a sequence" if allow_empty else "a nonempty sequence"
        raise GraphError(f"{where}: expected {shape}")
    return raw


def _result_records(raw, where, parse, *, allow_empty=False):
    records = {}
    for index, row in enumerate(_sequence(raw, where, allow_empty=allow_empty)):
        record = parse(row, f"{where}[{index}]")
        if record.id in records:
            raise GraphError(f"{where}: duplicate id {record.id!r}")
        records[record.id] = record
    return records


def _result_citation(raw, where):
    row = fields(raw, {"id", "title", "locator", "url", "level", "status"}, set(), where)
    url = _text(row["url"], f"{where}.url")
    if not url.startswith("https://"):
        raise GraphError(f"{where}.url: expected an HTTPS citation")
    level = _choice(SourceLevel, row["level"], f"{where}.level")
    if level is SourceLevel.CLINICAL_ESTIMATE:
        raise GraphError(f"{where}: clinical estimates do not have a citation record")
    return ResultCitation(
        ascii_id(row["id"], where), _text(row["title"], where), _text(row["locator"], where),
        url, level, _choice(Status, row["status"], where),
    )


def _result_element(row, where, citations):
    ident = ascii_id(row["id"], f"{where}.id")
    status = _choice(Status, row["status"], f"{where}.status")
    raw = fields(row["source"], {"level"}, {"references", "text"}, f"{where}.source")
    level = _choice(SourceLevel, raw["level"], f"{where}.source.level")
    refs = tuple(ascii_id(ref, where) for ref in _sequence(raw["references"], where)) if "references" in raw else ()
    explanation = _text(raw["text"], f"{where}.source.text") if "text" in raw else None
    if len(set(refs)) != len(refs) or any(ref not in citations for ref in refs):
        raise GraphError(f"{where}.source: duplicate or undeclared citation")
    if level is SourceLevel.CLINICAL_ESTIMATE:
        if not explanation or status is Status.ACTIVE:
            raise GraphError(f"{where}.source: clinical estimates need rationale and nonactive status")
    elif not refs or citations[refs[0]].level is not level:
        raise GraphError(f"{where}.source: a precise primary citation of level {level.value} is required")
    if status is Status.ACTIVE and any(citations[ref].status is not Status.ACTIVE for ref in refs):
        raise GraphError(f"{where}.source: active element cites a nonactive citation")
    return ident, ResultEvidence(level, refs, explanation), status


_RESULT_META = {"id", "source", "status"}


def _result_field(raw, where, citations):
    row = fields(raw, _RESULT_META | {"type", "unit", "description", "description_zh", "display"}, set(), where)
    kind = _choice(FieldType, row["type"], f"{where}.type")
    unit = _result_unit(row["unit"], kind, where)
    display = _labels(row["display"], f"{where}.display") if row["display"] is not None else None
    if display is not None and not (display.en and display.zh):
        raise GraphError(f"{where}.display: both display languages are required")
    return ReportField(*_result_element(row, where, citations), kind, unit,
                       _text(row["description"], where), _text(row["description_zh"], where), display)


def _result_unit(raw, kind, where):
    if kind is FieldType.NUMBER:
        return _text(raw, f"{where}.unit")
    if raw is not None:
        raise GraphError(f"{where}.unit: nonnumeric report data needs unit: null")
    return None


def _field_operand(raw, where):
    if isinstance(raw, dict):
        ref = fields(raw, {"field"}, set(), where)
        return FieldReference(ascii_id(ref["field"], where))
    return raw


def _result_threshold(raw, where, citations, report_fields):
    row = fields(raw, _RESULT_META | {"field", "operator", "value", "unit", "platform_dependent"},
                 {"platform_field"}, where)
    base = _result_element(row, where, citations)
    target = _result_field_ref(report_fields, row["field"], where)
    if target.type not in {FieldType.NUMBER, FieldType.BOOLEAN, FieldType.STRING}:
        raise GraphError(f"{where}: threshold field must be scalar")
    if row["unit"] != target.unit:
        raise GraphError(f"{where}: threshold unit differs from report field {target.id!r}")
    platform = row["platform_dependent"]
    if type(platform) is not bool:
        raise GraphError(f"{where}.platform_dependent: expected a boolean")
    platform_field = None
    if platform:
        binding = _result_field_ref(report_fields, row.get("platform_field"), where)
        if binding.type is not FieldType.STRING or binding.id == target.id:
            raise GraphError(f"{where}: platform identity must be a separate string field")
        platform_field = binding.id
    elif "platform_field" in row:
        raise GraphError(f"{where}: platform_field requires a platform-dependent threshold")
    op = _field_operand(row["operator"], where)
    value = _field_operand(row["value"], where)
    if isinstance(op, FieldReference):
        if not platform or target.type is not FieldType.NUMBER:
            raise GraphError(f"{where}: field-specific operator requires a platform-dependent numeric threshold")
        if _result_field_ref(report_fields, op.field, where).type is not FieldType.STRING:
            raise GraphError(f"{where}: operator field must be a string")
    else:
        op = comparison_operator(op, target.type, f"{where}.operator")
    if isinstance(value, FieldReference):
        other = _result_field_ref(report_fields, value.field, where)
        if (not platform or target.type is not FieldType.NUMBER or other.id == target.id
                or (other.type, other.unit) != (target.type, target.unit)):
            raise GraphError(f"{where}: threshold parameter needs a separate platform field of matching type and unit")
    elif value_type(value) is not target.type or target.unit == PLATFORM_UNIT:
        raise GraphError(f"{where}: threshold literal needs matching report field type and a concrete unit")
    if not base[1].references and not (isinstance(value, FieldReference) and base[2] is Status.PROVISIONAL):
        raise GraphError(f"{where}: threshold needs a citation or provisional report-supplied cutoff")
    return ResultThreshold(*base, target.id, op, value, target.unit, platform, platform_field)


def _result_field_ref(report_fields, ref, where):
    ident = ascii_id(ref, where)
    if ident not in report_fields:
        raise GraphError(f"{where}: undeclared report field {ident!r}")
    return report_fields[ident]


def _result_condition(raw, where):
    return validate_condition(raw, where=where) if raw is not None else None


def _result_rule(raw, where, citations, thresholds, statements):
    row = fields(raw, _RESULT_META, {"when", "requires", "thresholds", "statement", "effect"}, where)
    refs = row.get("thresholds", {})
    if not isinstance(refs, dict) or any(k not in thresholds or v not in ("passed", "failed") for k, v in refs.items()):
        raise GraphError(f"{where}: thresholds must map declared threshold IDs to passed or failed")
    when = _result_condition(row.get("when"), f"{where}.when")
    requires = _result_condition(row.get("requires"), f"{where}.requires")
    if not refs and when is None:
        raise GraphError(f"{where}: rule needs threshold links or a deciding condition")
    statement = row.get("statement")
    effect = row.get("effect")
    if "statement" in row or "effect" in row:
        statement = ascii_id(statement, f"{where}.statement")
        if statement not in statements:
            raise GraphError(f"{where}: undeclared statement {statement!r}")
        effect = _choice(RuleEffect, effect, f"{where}.effect")
    return DecisionRule(
        *_result_element(row, where, citations), when, requires, {k: v == "passed" for k, v in refs.items()},
        statement, effect,
    )


def _result_statement(raw, where, citations):
    row = fields(raw, _RESULT_META | {"text", "text_zh"}, set(), where)
    return DiagnosticStatement(*_result_element(row, where, citations), _text(row["text"], where),
                               _text(row["text_zh"], where))


def _validate_observed_field(atom, report_fields, where):
    field = _result_field_ref(report_fields, atom.ref, where)
    if (field.type, field.unit) != (value_type(atom.operand.value), atom.operand.unit):
        raise GraphError(f"{where}: comparison type or unit differs from report field {field.id!r}")


def _validate_rule_dependencies(report_fields, validity, rules, where):
    def dependencies(condition, location):
        for atom in _atoms(condition):
            if atom.kind is AtomKind.OBSERVED_FIELD:
                _validate_observed_field(atom, report_fields, location)
            elif atom.kind is AtomKind.RULE_OUTCOME and atom.ref in rules:
                yield atom.ref
            else:
                raise GraphError(f"{location}: {atom.kind.value} {atom.ref!r} is unavailable to this report")

    if tuple(dependencies(validity.when, f"{where}.{validity.id}")):
        raise GraphError(f"{where}.{validity.id}: validity conditions may only compare report fields")
    links = {
        rule.id: {dep for name in ("when", "requires") if (condition := getattr(rule, name)) is not None
                  for dep in dependencies(condition, f"{where}.{rule.id}.{name}")}
        for rule in rules.values()
    }
    visited = set()

    def visit(ident, stack):
        if ident in stack:
            raise GraphError(f"{where}: cyclic rule dependency at {ident!r}")
        if ident not in visited:
            for dep in sorted(links[ident]):
                visit(dep, stack | {ident})
            visited.add(ident)

    for ident in links:
        visit(ident, set())


def _parse_result_model(raw, where, citations):
    required = {"finding", "labels", "menu_targets", "report_fields", "validity", "guideline_threshold",
                "statements", "rules", "synthetic_design", "review_zh"}
    row = fields(raw, _RESULT_META | required, set(), where)
    base = _result_element(row, where, citations)
    finding = ascii_id(row["finding"], f"{where}.finding")
    menu = tuple(_text(item, where) for item in _sequence(row["menu_targets"], f"{where}.menu_targets"))
    report_fields = _result_records(row["report_fields"], f"{where}.report_fields",
                                    lambda data, loc: _result_field(data, loc, citations))
    valid = fields(row["validity"], _RESULT_META | {"when"}, set(), f"{where}.validity")
    validity = ResultValidity(*_result_element(valid, where, citations), validate_condition(valid["when"], where=where))
    thresholds = _result_records(
        row["guideline_threshold"], f"{where}.guideline_threshold",
        lambda data, loc: _result_threshold(data, loc, citations, report_fields), allow_empty=True,
    )
    statements = _result_records(row["statements"], f"{where}.statements",
                                  lambda data, loc: _result_statement(data, loc, citations))
    rules = _result_records(row["rules"], f"{where}.rules",
                            lambda data, loc: _result_rule(data, loc, citations, thresholds, statements))
    _validate_rule_dependencies(report_fields, validity, rules, where)
    if set(thresholds) != {ref for rule in rules.values() for ref in rule.thresholds}:
        raise GraphError(f"{where}: every threshold needs an incoming rule link")
    if set(statements) != {rule.statement for rule in rules.values() if rule.statement is not None}:
        raise GraphError(f"{where}: every statement needs a rule")
    raw_design = fields(row["synthetic_design"], _RESULT_META | {"scenarios"}, set(), f"{where}.synthetic_design")
    cases = {"true_positive", "true_negative", "borderline", "invalid_quality"}
    scenarios = fields(raw_design["scenarios"], cases, set(), f"{where}.synthetic_design.scenarios")
    for name, scenario in scenarios.items():
        if not isinstance(scenario, dict) or "distribution" not in scenario:
            raise GraphError(f"{where}: sampling scenario {name} needs a distribution")
        _text(scenario["distribution"], f"{where}.synthetic_design.scenarios.{name}.distribution")
    design = SyntheticDesign(*_result_element(raw_design, where, citations), scenarios)
    if design.source.level is not SourceLevel.CLINICAL_ESTIMATE:
        raise GraphError(f"{where}: synthetic design must be explicitly marked as a clinical estimate")
    return ResultModel(
        *base, finding, _labels(row["labels"], where), menu, report_fields, validity,
        thresholds, statements, rules, design, _text(row["review_zh"], where),
    )


def _load_result_models(directories, nodes, edges):
    models, citations, rules = {}, {}, {}
    ids = set(nodes) | set(edges)
    for directory in (path for path in directories if path.exists()):
        extra = _result_records(read_yaml(directory / "sources.yaml"), str(directory), _result_citation)
        if citations.keys() & extra.keys():
            raise GraphError(f"{directory}: duplicate result citations")
        citations.update(extra)
        for path in sorted(directory.iterdir()):
            if path.name == "sources.yaml":
                continue
            if not path.is_file() or path.suffix != ".yaml":
                raise GraphError(f"{path}: expected a result model YAML file")
            model = _parse_result_model(read_yaml(path), str(path), citations)
            if path.stem != model.id:
                raise GraphError(f"{path}: filename must match result model ID {model.id!r}")
            finding = nodes.get(model.finding)
            if finding is None or finding.type is not NodeType.FINDING:
                raise GraphError(f"{path}: undeclared finding node {model.finding!r}")
            for record in (model, model.validity, model.synthetic_design, *model.statements.values(),
                           *model.guideline_threshold.values(), *model.rules.values()):
                if record.id in ids:
                    raise GraphError(f"{path}: duplicate graph ID {record.id!r}")
                ids.add(record.id)
            models[model.id] = model
            rules.update(model.rules)
        if not models:
            raise GraphError(f"{directory}: expected at least one result model")
    for edge in edges.values():
        if edge.when is None:
            continue
        for atom in _atoms(edge.when):
            if atom.kind is AtomKind.RULE_OUTCOME:
                rule = rules.get(atom.ref)
                if rule is None or (rule.status is Status.RETIRED and edge.status is not Status.RETIRED):
                    raise GraphError(f"{edge.id}: unavailable result rule {atom.ref!r}")
            if atom.kind is AtomKind.OBSERVED_FIELD:
                scope = ascii_id(edge.attributes.get("result_model"), edge.id)
                if scope not in models:
                    raise GraphError(f"{edge.id}: measured comparison needs a declared result_model scope")
                _validate_observed_field(atom, models[scope].report_fields, edge.id)
    return Graph(nodes, edges, models, citations)
