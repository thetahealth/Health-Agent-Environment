"""Conditions over solver-visible observations with an explicit unknown value."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
import operator
import re
from typing import Callable, Mapping, Protocol, Union


_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z", re.ASCII)
_DIRECTIONS = frozenset({"high", "low", "normal", "rising", "falling", "stable"})
_SEXES = frozenset({"female", "male"})


class GraphError(ValueError):
    """Invalid graph or projection data."""


def ascii_id(value: object, where: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise GraphError(f"{where}: expected a stable ASCII identifier, got {value!r}")
    return value


class AtomKind(str, Enum):
    KNOWN_CONDITION = "known_condition"
    DRUG_IN_USE = "drug_in_use"
    DRUG_CLASS_IN_USE = "drug_class_in_use"
    DISEASE_DURATION = "disease_duration"
    AGE = "age"
    SEX = "sex"
    INDICATOR_DIRECTION = "indicator_direction"
    FINDING_VISIBLE = "finding_visible"
    OBSERVED_FIELD = "observed_field"
    RULE_OUTCOME = "rule_outcome"


class FieldType(str, Enum):
    NUMBER = "number"
    BOOLEAN = "boolean"
    STRING = "string"
    OBJECT = "object"
    ARRAY = "array"


class Comparison(str, Enum):
    EQ = "eq"
    NE = "ne"
    LT = "lt"
    LE = "le"
    GT = "gt"
    GE = "ge"


PLATFORM_UNIT = "platform"
_OPERATORS = {
    Comparison.EQ: operator.eq, Comparison.NE: operator.ne,
    Comparison.LT: operator.lt, Comparison.LE: operator.le,
    Comparison.GT: operator.gt, Comparison.GE: operator.ge,
}
_EQUALITY = {Comparison.EQ, Comparison.NE}


def value_type(value: object) -> FieldType | None:
    if type(value) is bool:
        return FieldType.BOOLEAN
    if type(value) is int or (type(value) is float and isfinite(value)):
        return FieldType.NUMBER
    if isinstance(value, str) and value.strip():
        return FieldType.STRING
    if isinstance(value, Mapping):
        return FieldType.OBJECT
    if isinstance(value, (list, tuple)):
        return FieldType.ARRAY
    return None


@dataclass(frozen=True)
class ReportValue:
    value: object
    unit: str | None = None


def comparison_operator(raw: object, kind: FieldType, where: str) -> Comparison:
    try:
        op = Comparison(raw)
    except ValueError as error:
        raise GraphError(f"{where}: unknown comparison operator {raw!r}") from error
    if kind is not FieldType.NUMBER and op not in _EQUALITY:
        raise GraphError(f"{where}: ordered comparison requires numbers")
    return op


def compare_values(left: ReportValue | None, op: Comparison, right: ReportValue) -> bool | None:
    if not isinstance(left, ReportValue) or left.unit != right.unit or left.unit == PLATFORM_UNIT:
        return None
    kind = value_type(left.value)
    if kind != value_type(right.value) or kind not in {FieldType.NUMBER, FieldType.STRING, FieldType.BOOLEAN}:
        return None
    if kind is FieldType.NUMBER and (not isinstance(left.unit, str) or not left.unit.strip()):
        return None
    if kind is not FieldType.NUMBER and (left.unit is not None or op not in _EQUALITY):
        return None
    return _OPERATORS[op](left.value, right.value)


@dataclass(frozen=True)
class Range:
    min: float | None = None
    max: float | None = None

    def contains(self, value: float) -> bool:
        return (self.min is None or self.min <= value) and (self.max is None or value <= self.max)


@dataclass(frozen=True)
class Atom:
    kind: AtomKind
    ref: str | None = None
    bounds: Range | None = None
    value: str | None = None
    operator: Comparison | None = None
    operand: ReportValue | None = None


@dataclass(frozen=True)
class All:
    terms: tuple[Condition, ...]


@dataclass(frozen=True)
class AnyOf:
    terms: tuple[Condition, ...]


@dataclass(frozen=True)
class Not:
    term: Condition


Condition = Union[All, AnyOf, Not, Atom]


def _bounds(raw: object, where: str) -> Range:
    if not isinstance(raw, dict) or not raw or raw.keys() - {"min", "max"}:
        raise GraphError(f"{where}: expected an inclusive range with min and/or max")
    for key, value in raw.items():
        if (type(value) not in (int, float) or value < 0
                or (isinstance(value, float) and not isfinite(value))):
            raise GraphError(f"{where}.{key}: expected a finite nonnegative number")
    bounds = Range(**raw)
    if bounds.min is not None and bounds.max is not None and bounds.min > bounds.max:
        raise GraphError(f"{where}: min exceeds max")
    return bounds


def parse_condition(raw: object, where: str = "when") -> Condition:
    """Parse the closed YAML grammar. Every atom selects a visible observation."""
    if not isinstance(raw, dict) or len(raw) != 1:
        raise GraphError(f"{where}: expected one predicate")
    op, arg = next(iter(raw.items()))
    path = f"{where}.{op}"
    if op in ("all", "any"):
        if not isinstance(arg, list) or not arg:
            raise GraphError(f"{path}: expected a nonempty sequence of predicates")
        terms = tuple(parse_condition(term, f"{path}[{i}]") for i, term in enumerate(arg))
        return All(terms) if op == "all" else AnyOf(terms)
    if op == "not":
        return Not(parse_condition(arg, path))
    try:
        kind = AtomKind(op)
    except ValueError as error:
        raise GraphError(f"{path}: unknown solver-visible predicate") from error

    if kind == AtomKind.AGE:
        return Atom(kind, bounds=_bounds(arg, path))
    if kind == AtomKind.SEX:
        if not isinstance(arg, str) or arg not in _SEXES:
            raise GraphError(f"{path}: expected female or male")
        return Atom(kind, value=arg)
    if kind == AtomKind.DISEASE_DURATION:
        if not isinstance(arg, dict) or arg.keys() != {"condition", "days"}:
            raise GraphError(f"{path}: expected condition and days")
        return Atom(kind, ref=ascii_id(arg["condition"], path), bounds=_bounds(arg["days"], path))
    if kind == AtomKind.INDICATOR_DIRECTION:
        if not isinstance(arg, dict) or arg.keys() != {"indicator", "direction"}:
            raise GraphError(f"{path}: expected indicator and direction")
        if not isinstance(arg["direction"], str) or arg["direction"] not in _DIRECTIONS:
            raise GraphError(f"{path}.direction: expected one of {', '.join(sorted(_DIRECTIONS))}")
        return Atom(kind, ref=ascii_id(arg["indicator"], path), value=arg["direction"])
    if kind == AtomKind.OBSERVED_FIELD:
        if not isinstance(arg, dict) or set(arg) != {"field", "operator", "value", "unit"}:
            raise GraphError(f"{path}: expected field, operator, value and unit")
        kind_of_value = value_type(arg["value"])
        if kind_of_value not in {FieldType.NUMBER, FieldType.STRING, FieldType.BOOLEAN}:
            raise GraphError(f"{path}: expected a finite numeric, string or boolean value")
        unit = arg["unit"]
        if kind_of_value is FieldType.NUMBER:
            if not isinstance(unit, str) or not unit.strip() or unit == PLATFORM_UNIT:
                raise GraphError(f"{path}: numeric comparison needs an explicit concrete unit")
        elif unit is not None:
            raise GraphError(f"{path}: string and boolean comparisons need unit: null")
        return Atom(kind, ref=ascii_id(arg["field"], path),
                    operator=comparison_operator(arg["operator"], kind_of_value, path),
                    operand=ReportValue(arg["value"], unit))
    if kind == AtomKind.RULE_OUTCOME:
        if not isinstance(arg, dict) or set(arg) != {"rule", "outcome"} or arg["outcome"] not in ("passed", "failed"):
            raise GraphError(f"{path}: expected rule and outcome (passed or failed)")
        return Atom(kind, ref=ascii_id(arg["rule"], path), value=arg["outcome"])
    return Atom(kind, ref=ascii_id(arg, path))


def validate_condition(raw: object, *, is_visible: Callable[[Atom], bool] | None = None,
                       where: str = "when") -> Condition:
    """Validate structure and optionally check each atom against a pack's visible fields."""
    condition = parse_condition(raw, where)
    if is_visible is not None:
        for atom in _atoms(condition):
            if not is_visible(atom):
                raise GraphError(f"{where}: {atom.kind.value} {atom.ref or ''} is unavailable to the solver")
    return condition


def _atoms(condition: Condition):
    if isinstance(condition, Atom):
        yield condition
    elif isinstance(condition, Not):
        yield from _atoms(condition.term)
    else:
        for term in condition.terms:
            yield from _atoms(term)


@dataclass(frozen=True)
class VisibleFacts:
    """Only populate facts the solver can establish; missing facts evaluate to unknown."""

    known_conditions: Mapping[str, bool] = field(default_factory=dict)
    drugs_in_use: Mapping[str, bool] = field(default_factory=dict)
    drug_classes_in_use: Mapping[str, bool] = field(default_factory=dict)
    disease_duration_days: Mapping[str, float] = field(default_factory=dict)
    age_years: float | None = None
    sex: str | None = None
    indicator_directions: Mapping[str, str] = field(default_factory=dict)
    findings_visible: Mapping[str, bool] = field(default_factory=dict)
    report_fields: Mapping[str, ReportValue] = field(default_factory=dict)
    rule_outcomes: Mapping[str, bool | None] = field(default_factory=dict)

    def observe(self, atom: Atom) -> bool | str | float | ReportValue | None:
        if atom.kind == AtomKind.AGE:
            return self.age_years
        if atom.kind == AtomKind.SEX:
            return self.sex
        ref = atom.ref
        if ref is None:
            raise GraphError(f"{atom.kind.value}: missing observation identifier")
        observations = {
            AtomKind.KNOWN_CONDITION: self.known_conditions,
            AtomKind.DRUG_IN_USE: self.drugs_in_use,
            AtomKind.DRUG_CLASS_IN_USE: self.drug_classes_in_use,
            AtomKind.DISEASE_DURATION: self.disease_duration_days,
            AtomKind.INDICATOR_DIRECTION: self.indicator_directions,
            AtomKind.FINDING_VISIBLE: self.findings_visible,
            AtomKind.OBSERVED_FIELD: self.report_fields,
            AtomKind.RULE_OUTCOME: self.rule_outcomes,
        }
        return observations[atom.kind].get(ref)


class ObservationSource(Protocol):
    def observe(self, atom: Atom) -> bool | str | float | ReportValue | None: ...


def evaluate(condition: Condition, facts: ObservationSource, *, rule_ids: set[str] | None = None) -> bool | None:
    """Return true, false or unknown and optionally record determining rule references."""
    if isinstance(condition, Atom):
        observed = facts.observe(condition)
        if condition.kind is AtomKind.OBSERVED_FIELD:
            return compare_values(observed, condition.operator, condition.operand)
        if condition.kind is AtomKind.RULE_OUTCOME:
            if type(observed) is not bool:
                return None
            if rule_ids is not None:
                rule_ids.add(condition.ref)
            return observed is (condition.value == "passed")
        if observed is None:
            return None
        if condition.bounds is not None:
            return condition.bounds.contains(observed)
        if condition.value is not None:
            return observed == condition.value
        return observed
    if isinstance(condition, Not):
        value = evaluate(condition.term, facts, rule_ids=rule_ids)
        return None if value is None else not value
    deciding_value = isinstance(condition, AnyOf)
    unknown = False
    cumulative = set() if rule_ids is not None else None
    for term in condition.terms:
        selected = set() if rule_ids is not None else None
        value = evaluate(term, facts, rule_ids=selected)
        if value is deciding_value:
            if rule_ids is not None:
                rule_ids.update(selected)
            return deciding_value
        if cumulative is not None:
            cumulative.update(selected)
        unknown |= value is None
    if rule_ids is not None and not unknown:
        rule_ids.update(cumulative)
    return None if unknown else not deciding_value
