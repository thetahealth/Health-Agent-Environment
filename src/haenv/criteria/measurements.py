"""Quantity and observation-field declarations shared by Graph M2 views."""

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from hashlib import sha256
from math import isfinite

from .conditions import GraphError, ascii_id
from .model import Edge, EdgeType, Labels, Node, NodeType, Source, SourceLevel, Status, fields, read_yaml


def unit_key(unit):
    if unit is None:
        return None
    key = unit.translate(str.maketrans({"µ": "u", "μ": "u", "²": "2"})).replace(" ", "")
    return {"index": "1", "次/小时": "/h"}.get(key, key)


@dataclass(frozen=True)
class FieldBinding:
    quantity: str | None
    day_offset: int = 0
    children: dict | None = None


def leaf_bindings(binding, path=()):
    if binding.children is None:
        yield "/".join(path), binding
    else:
        for child, declared in binding.children.items():
            yield from leaf_bindings(declared, (*path, child))


@dataclass(frozen=True)
class CollectionMember:
    path: str
    binding: FieldBinding
    owner: dict | list
    field: str | int
    day: int
    context: dict
    component: tuple
    unit: str | None

    @property
    def value(self):
        return self.owner[self.field]


def collection_members(binding, value, day, context):
    """Walk registered result leaves, retaining each member's own collection."""
    if binding.children is None:
        return
    original_day, original_context = day, context

    def walk(owner, field, path, day, context, component, unit):
        value = owner[field]
        declared = binding.children.get(path)
        if declared is not None:
            yield CollectionMember(path, declared, owner, field, day, context, component, unit)
            return
        if isinstance(value, dict):
            own_context = value.get("observation_context")
            if type(value.get("day")) is int:
                day, context = value["day"], own_context or {}
            elif own_context and own_context.get("collected_at") and original_context.get("collected_at"):
                later = date.fromisoformat(original_context["collected_at"][:10])
                earlier = date.fromisoformat(own_context["collected_at"][:10])
                day, context = original_day - (later - earlier).days, own_context
            for key in value:
                child = f"{path}/{key}" if path else key
                yield from walk(value, key, child, day, context, component, value.get("unit"))
        elif isinstance(value, list):
            for idx, row in enumerate(value):
                own_collection = isinstance(row, dict) and ("day" in row or "observation_context" in row)
                identity = row.get("hour", row.get("id", idx)) if isinstance(row, dict) else idx
                member = component if own_collection else (*component, identity)
                child = f"{path}/*" if path else "*"
                yield from walk(value, idx, child, day, context, member, unit)
        elif value is not None:
            yield CollectionMember(path, FieldBinding(None), owner, field, day, context, component, unit)

    yield from walk({"": value}, "", "", day, context, (), None)


@dataclass(frozen=True)
class Derivation:
    operation: str
    inputs: tuple[str, ...]
    profile: tuple[str, ...]
    scale: float = 1.0


@dataclass(frozen=True)
class Quantity:
    id: str
    context: str
    unit: str | None
    conversions: dict
    derived: Derivation | None

    def factor(self, unit):
        key = unit_key(unit)
        if key == self.unit:
            return Decimal(1)
        return self.conversions.get(key)


OPERATIONS = {
    "albumin_adjusted": (2, ()),
    "bazett": (2, ()),
    "cccr": (4, ()),
    "ckd_epi_2021": (1, ("age", "sex")),
    "difference": (2, ()),
    "fib4": (3, ("age",)),
    "homa_ir": (2, ()),
    "maximum": (1, ()),
    "minimum": (1, ()),
    "ratio": (2, ()),
}


def _derivation(raw, where):
    entry = fields(raw, {"operation", "inputs"}, {"profile", "scale"}, where)
    op = entry["operation"]
    if op not in OPERATIONS:
        raise GraphError(f"{where}: unknown quantity derivation {op!r}")
    arity, profile = OPERATIONS[op]
    if (not isinstance(entry["inputs"], list) or len(entry["inputs"]) != arity
            or entry.get("profile", list(profile) if not profile else None) != list(profile)):
        raise GraphError(f"{where}: {op} requires {arity} quantities and profile inputs {profile}")
    scale = entry.get("scale", 1.0)
    if type(scale) not in (int, float) or not isfinite(scale) or scale <= 0:
        raise GraphError(f"{where}: expected a finite positive derivation scale")
    return Derivation(op, tuple(ascii_id(item, where) for item in entry["inputs"]), profile, scale)


def parse_quantity(node):
    where = node.id
    entry = fields(node.attributes, {"context", "unit"}, {"conversions", "derived"}, where)
    context, unit = entry["context"], entry["unit"]
    if not isinstance(context, str) or not context.strip():
        raise GraphError(f"{where}: missing specimen or measurement context")
    if unit is not None and (not isinstance(unit, str) or not unit or unit_key(unit) != unit):
        raise GraphError(f"{where}: expected a normalized canonical unit")
    aliases = entry.get("conversions", {})
    if not isinstance(aliases, dict) or (unit is None and aliases):
        raise GraphError(f"{where}: expected conversions for a numeric quantity")
    conversions = {}
    for source, factor in aliases.items():
        if (not isinstance(source, str) or not source or unit_key(source) != source or source == unit
                or type(factor) not in (float, int) or not isfinite(factor) or factor <= 0):
            raise GraphError(f"{where}: invalid conversion from {source!r}")
        conversions[source] = Decimal(str(factor))
    derived = _derivation(entry["derived"], where) if "derived" in entry else None
    return Quantity(node.id, context, unit, conversions, derived)


def _check_derivations(quantities):
    done, visiting = set(), set()

    def visit(key):
        if key in done:
            return
        if key in visiting or key not in quantities:
            raise GraphError(f"{key}: circular or missing derived quantity input")
        visiting.add(key)
        if derived := quantities[key].derived:
            for operand in derived.inputs:
                visit(operand)
        visiting.remove(key)
        done.add(key)

    for key in quantities:
        visit(key)


def _binding(raw, quantities, where):
    if raw == "metadata":
        return FieldBinding(None)
    if isinstance(raw, dict):
        if "children" in raw:
            children = fields(raw, {"children"}, set(), where)["children"]
            if not isinstance(children, dict):
                raise GraphError(f"{where}: expected a mapping of structured field paths")
            for key in children:
                if not isinstance(key, str) or not key or any(not part for part in key.split("/")):
                    raise GraphError(f"{where}: invalid structured field path {key!r}")
            return FieldBinding(None, children={
                key: _binding(value, quantities, f"{where}/{key}") for key, value in children.items()
            })
        entry = fields(raw, {"quantity", "day_offset"}, set(), where)
        quantity, offset = entry["quantity"], entry["day_offset"]
        if type(offset) is not int or offset > 0:
            raise GraphError(f"{where}: invalid day offset")
    else:
        quantity, offset = raw, 0
    ident = ascii_id(quantity, where)
    if ident not in quantities:
        raise GraphError(f"{where}: unknown quantity {ident}")
    return FieldBinding(ident, offset)


def _check_inventory(actual, expected, where):
    if actual != expected:
        raise GraphError(f"{where}: missing declarations {sorted(expected - actual)}; unknown declarations {sorted(actual - expected)}")


def _view_id(kind, name):
    return f"report.{kind}.{name}"


def _measure_edge(edges, source, field, quantity):
    if quantity is None:
        return
    identity = sha256(f"{source}/{field}/{quantity}".encode()).hexdigest()[:20]
    edge = Edge(f"measures.quantity.{identity}", EdgeType.MEASURES, source, quantity,
                Source(SourceLevel.CLINICAL_ESTIMATE, "Registry measurement field declaration"),
                Status.PROVISIONAL, attributes={"field": field})
    edges[edge.id] = edge


def _test_edges(graph, families, tables, nodes, edges):
    """Project a test's field edges from the observation schemas it returns."""
    sources = defaultdict(set)
    tests = {node.legacy_key: key for key, node in graph.nodes.items() if node.type is NodeType.TEST}
    for edge in graph.edges.values():
        if edge.type is EdgeType.MEASURES and edge.from_id in graph.nodes and edge.to_id in tables["native"]:
            sources[edge.from_id].add(("native", edge.to_id))
    for key, test in tests.items():
        for kind in ("native", "stream"):
            if key in tables[kind]:
                sources[test].add((kind, key))
    for model in graph.result_models.values():
        for target in model.menu_targets:
            test = tests.get(target)
            if test:
                sources[test].add(("model", model.id))
    for family in families:
        for target, offer in family.get("offers", {}).items():
            test = tests.get(target)
            if test is None:
                target_hash = sha256(target.encode()).hexdigest()[:20]
                test = tests[target] = f"test.graph-view.{target_hash}"
                nodes[test] = Node(test, target, NodeType.TEST, Labels(None, target), Status.ACTIVE)
            for report in offer["findings"]:
                report = family.get("observations", {}).get(report, {}).get("concept", report)
                if report not in tables["synthesis"]:
                    raise GraphError(f"{target}: missing measurement declarations for {report}")
                sources[test].add(("synthesis", report))
    for test, reports in sources.items():
        for kind, name in sorted(reports):
            for field, binding in tables[kind][name].items():
                for path, leaf in leaf_bindings(binding, (field,)):
                    _measure_edge(edges, test, f"{_view_id(kind, name)}/{path}", leaf.quantity)


def load_measurements(root, graph, *, layers=()):
    """Validate field coverage and extend the graph with typed view edges."""
    path = root / "measurement-views.yaml"
    synth_root = root / "synthesis"
    if not path.exists() and not synth_root.exists():
        return graph
    raw = fields(read_yaml(path), {"native", "stream", "synthesis", "model"}, {"record"}, str(path))
    quantities = {node.id: parse_quantity(node) for node in graph.nodes.values() if node.type is NodeType.QUANTITY}
    _check_derivations(quantities)
    synth = read_yaml(synth_root / "reports.yaml")
    probe = read_yaml(synth_root / "guideline-probe.yaml")
    additional_reports, additional_families = {}, {}
    for layer in layers:
        extra = read_yaml(layer / "synthesis.yaml")
        views = read_yaml(layer / "measurement-views.yaml")
        for table, added in ((additional_reports, extra["reports"]), (additional_families, extra["families"]),
                             (raw["synthesis"], views["synthesis"]), (raw["model"], views["model"])):
            if duplicate := table.keys() & added.keys():
                raise GraphError(f"{layer}: duplicate declaration {sorted(duplicate)}")
            table.update(added)
    expected_synthesis = {}
    for name, spec in (synth["reports"] | probe["reports"] | additional_reports).items():
        model = graph.result_models.get(spec.get("model"))
        expected_synthesis[name] = set(spec.get("fields", ())) | (model.report_fields.keys() if model else set())
        if spec.get("assembly", {}).get("operation") == "specimen_pair":
            expected_synthesis[name].add("sources")
    for name in synth["scalars"]:
        expected_synthesis.setdefault(name, set()).add("value")
    expected_model = {key: set(model.report_fields) for key, model in graph.result_models.items()}
    for kind, expected in (("synthesis", expected_synthesis), ("model", expected_model)):
        _check_inventory(set(raw[kind]), set(expected), f"{path}/{kind}")
        for name, required in expected.items():
            _check_inventory(set(raw[kind][name]), required, f"{path}/{kind}/{name}")
    for model in graph.result_models.values():
        for key, column in model.report_fields.items():
            if column.type.value not in {"array", "object"}:
                continue
            views = [raw["model"][model.id]]
            if model.finding in raw["synthesis"] and key in raw["synthesis"][model.finding]:
                views.append(raw["synthesis"][model.finding])
            for view in views:
                if not isinstance(view[key], dict) or "children" not in view[key]:
                    raise GraphError(f"{path}/{model.id}/{key}: structured fields require leaf declarations")
    for node in graph.nodes.values():
        projection = node.attributes.get("projection", {})
        if ("findings.yaml" in projection and
                raw["native"].get(node.id, {}).get("value") in (None, "metadata")):
            raise GraphError(f"{path}: native finding {node.id} needs a quantity")

    nodes, edges = dict(graph.nodes), dict(graph.edges)
    tables = {}
    for kind, observations in raw.items():
        tables[kind] = parsed = {}
        for name, columns in observations.items():
            source = ascii_id(_view_id(kind, name), str(path))
            if source in nodes:
                raise GraphError(f"{path}: duplicate report node {source}")
            nodes[source] = Node(source, name, NodeType.REPORT, Labels(None, name), Status.ACTIVE)
            parsed[name] = declared = {}
            for field, entry in columns.items():
                binding = _binding(entry, quantities, f"{source}/{field}")
                declared[field] = binding
                for path, leaf in leaf_bindings(binding, (field,)):
                    _measure_edge(edges, source, path, leaf.quantity)

    families = read_yaml(synth_root / "families.yaml")
    _test_edges(graph, [*families.values(), *probe["families"].values(), *additional_families.values()],
                tables, nodes, edges)

    return replace(graph, nodes=nodes, edges=edges, quantities=quantities, measurement_views=tables,
                   synthesis_reports=additional_reports, synthesis_families=additional_families)
