"""Schema for quote-backed clinical statements registered as source nodes."""

from datetime import date
import math
import re
from urllib.parse import urlsplit

from .conditions import GraphError
from .model import NodeType, Status, fields

GROUPS = {"criterion", "defeater", "indication", "reference"}
COMPARATORS = {"eq", "lt", "le", "gt", "ge", "between", "present", "absent", "one_of", "relation", "finding"}
SHA256 = re.compile(r"[0-9a-f]{64}")


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def https(value):
    if not is_text(value):
        return False
    url = urlsplit(value)
    return url.scheme == "https" and bool(url.hostname) and url.username is None


def _scalar(value):
    return (value is None or type(value) in (str, bool, int)
            or (type(value) is float and math.isfinite(value)))


def _literal(value):
    if isinstance(value, list):
        return bool(value) and all(_literal(item) for item in value)
    if isinstance(value, dict):
        return bool(value) and all(is_text(key) and _literal(item) for key, item in value.items())
    return _scalar(value)


def numbers(value):
    if type(value) in (int, float):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from numbers(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from numbers(item)


def validate_statement(raw, where):
    row = fields(raw, {"quantity", "comparator", "value", "unit", "scope", "timing"},
                 {"specimen", "method", "operand"}, where)
    comparator, value, unit = row["comparator"], row["value"], row["unit"]
    quantitative = type(value) in (int, float)
    if (not is_text(row["quantity"]) or comparator not in COMPARATORS or not _literal(value)
            or (unit is not None and not is_text(unit))):
        raise GraphError(f"{where}: invalid structured criterion")
    if comparator in {"present", "absent"} and value is not None:
        raise GraphError(f"{where}: presence criterion requires a null value")
    if comparator == "between" and (
            not isinstance(value, list) or len(value) != 2
            or any(type(end) not in (int, float) for end in value) or value[0] > value[1]):
        raise GraphError(f"{where}: interval requires ordered numeric endpoints")
    if comparator in {"lt", "le", "gt", "ge"} and not (quantitative or isinstance(value, dict)):
        raise GraphError(f"{where}: ordered comparison requires a numeric or reference operand")
    if (quantitative or comparator == "between") and not unit:
        raise GraphError(f"{where}: numeric criterion requires a unit")
    if not isinstance(row["scope"], dict) or not _literal(row["scope"] or None):
        raise GraphError(f"{where}: scope must be a mapping")
    if row["timing"] is not None and (not isinstance(row["timing"], dict) or not _literal(row["timing"])):
        raise GraphError(f"{where}: timing must be a mapping or null")
    for key in ("method", "specimen", "operand"):
        if key in row and row[key] is not None and not is_text(row[key]):
            raise GraphError(f"{where}: invalid {key}")


def validate_receipt(raw, where):
    row = fields(raw, {"guideline", "group", "origin", "url", "matched_url", "quote", "locator", "retrieved",
                       "sha256", "statements"}, {"number_aliases", "locator_text"}, where)
    if (not all(is_text(row[key]) for key in ("guideline", "origin", "quote", "locator", "retrieved", "sha256"))
            or row["group"] not in GROUPS or not all(https(row[key]) for key in ("url", "matched_url"))
            or len(row["quote"].split()) > 25 or not SHA256.fullmatch(row["sha256"])):
        raise GraphError(f"{where}: invalid verified source receipt")
    try:
        if date.fromisoformat(row["retrieved"]).isoformat() != row["retrieved"]:
            raise ValueError
    except ValueError:
        raise GraphError(f"{where}: retrieval day must be YYYY-MM-DD") from None
    if "locator_text" in row and not is_text(row["locator_text"]):
        raise GraphError(f"{where}: invalid locator text")
    if not isinstance(row["statements"], list) or not row["statements"]:
        raise GraphError(f"{where}: source receipt needs structured statements")
    for index, statement in enumerate(row["statements"]):
        validate_statement(statement, f"{where}/statements/{index}")
    aliases = row.get("number_aliases", [])
    if not isinstance(aliases, list):
        raise GraphError(f"{where}: invalid numeric literals")
    for entry in aliases:
        fields(entry, {"literal", "value"}, set(), where)
        if not is_text(entry["literal"]) or type(entry["value"]) not in (int, float) or not _scalar(entry["value"]):
            raise GraphError(f"{where}: invalid numeric literal")


def validate_sources(graph):
    for node in graph.nodes.values():
        validate_audit(node, graph)
        if "rule_evidence" not in node.attributes:
            continue
        if node.type != NodeType.SOURCE:
            raise GraphError(f"{node.id}: a rule receipt must be a source node")
        record = node.attributes["rule_evidence"]
        validate_receipt(record, node.id)
        owner = graph.nodes.get(record["guideline"])
        if owner is None or owner.type != NodeType.GUIDELINE or owner.status == Status.RETIRED:
            raise GraphError(f"{node.id}: missing active guideline {record['guideline']!r}")


AUDIT_CLASSES = {"stricter", "differs", "no_diagnostic_source", "structure_change", "awaiting_review"}


def validate_audit(node, graph):
    for attr in ("rule_source_audit", "rule_source_lookups"):
        if attr not in node.attributes:
            continue
        if node.type != NodeType.SOURCE:
            raise GraphError(f"{node.id}: literature audit entries belong to source nodes")
        if attr == "rule_source_lookups":
            lookups = node.attributes[attr]
            if not isinstance(lookups, list):
                raise GraphError(f"{node.id}: expected source lookup entries")
            for row in lookups:
                fields(row, {"origin", "url", "state", "reason"}, set(), node.id)
                if (not all(is_text(row[key]) for key in ("origin", "reason")) or not https(row["url"])
                        or row["state"] not in {"unreachable", "unverified", "not-verified"}):
                    raise GraphError(f"{node.id}: invalid source lookup")
            continue
        audit = fields(node.attributes[attr], {"revision", "family", "control", "findings"}, set(), node.id)
        if (not isinstance(audit["revision"], str) or not re.fullmatch(r"[0-9a-f]{40}", audit["revision"])
                or not is_text(audit["family"]) or type(audit["control"]) is not bool
                or not isinstance(audit["findings"], list) or not audit["findings"]):
            raise GraphError(f"{node.id}: invalid historical source audit")
        for row in audit["findings"]:
            fields(row, {"pointer", "class", "reason", "sources"}, {"searched"}, node.id)
            if (not is_text(row["pointer"]) or "#/" not in row["pointer"] or not is_text(row["reason"])
                    or row["class"] not in AUDIT_CLASSES or not isinstance(row["sources"], list)
                    or ("searched" in row and not is_text(row["searched"]))):
                raise GraphError(f"{node.id}: invalid audit finding")
            for ident in row["sources"]:
                source = graph.nodes.get(ident)
                if source is None or "rule_evidence" not in source.attributes:
                    raise GraphError(f"{node.id}: unknown audit source {ident!r}")
