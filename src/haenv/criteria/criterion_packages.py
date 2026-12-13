"""Read criterion packages and validate their executable comparison."""

from decimal import Decimal
from functools import cache
import json
from math import isfinite
import operator
from pathlib import Path
import re

from jsonschema import Draft202012Validator, FormatChecker

from .conditions import GraphError
from .measurements import unit_key
from .criterion_reviews import read_review
from .rule_sources import https


FINGERPRINT_RESOURCES = (
    "registry/criteria/schema.json", "registry/criteria/*.yaml", "registry/criteria/reviews/*.json",
)
DOMAIN_BOUNDS = {"lower": operator.ge, "lower_exclusive": operator.gt,
                 "upper": operator.le, "upper_exclusive": operator.lt}
CLINICAL_PURPOSES = {"diagnosis", "classification or staging", "severity grading"}
from haenv import data_root as _data_root
SCHEMA = _data_root() / FINGERPRINT_RESOURCES[0]
OPERATORS = {">=": ("ge", operator.ge), ">": ("gt", operator.gt),
             "<=": ("le", operator.le), "<": ("lt", operator.lt), "==": ("eq", operator.eq)}


@cache
def validator():
    schema = json.loads(SCHEMA.read_bytes())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def decimal(number):
    return Decimal(str(number))


def quantity_map(package):
    return {quantity["id"]: quantity for quantity in package["quantities"]}


def factors(quantity):
    return {quantity["unit"]: 1, **{row["unit"]: row["factor"] for row in quantity["conversions"]}}


def threshold(operand, quantities):
    value = operand["value"]
    if type(value) in (str, bool):
        return value
    return decimal(value) * decimal(factors(quantities[operand["quantity"]])[operand["unit"]])


def evaluate(statement, values, quantities):
    checks = [OPERATORS[operand["comparator"]][1](as_value(values[operand["quantity"]]), threshold(operand, quantities))
              for operand in statement["operands"]]
    if "routes" in statement:
        return any(all(checks[index] for index in route) for route in statement["routes"])
    return sum(checks) >= required_count(statement)


def as_value(value):
    return decimal(value) if type(value) in (int, float) else value


def required_count(statement):
    return {"single": 1, "any": 1, "all": len(statement["operands"]),
            "k_of_n": statement.get("k")}[statement["combine"]]


def boundaries(package):
    quantities = quantity_map(package)
    return {name: sorted({threshold(op, quantities) for cert in package["criteria"]
                          for op in cert["statement"]["operands"] if op["quantity"] == name})
            for name in quantities}


def reporting_step(quantity, cuts):
    """Use the declared increment or the finest decimal precision in the operands."""
    match = re.search(r"\breporting grid\s+(\d+(?:\.\d+)?)", quantity["specimen_or_protocol"], re.I)
    step = quantity.get("reporting_step", match[1] if match else None)
    if step is not None:
        return decimal(step)
    return min(Decimal(1), *(Decimal(1).scaleb(cut.normalize().as_tuple().exponent) for cut in cuts))


def validity_sources(package, condition):
    """Resolve an applicability quote to the edition whose bytes contain it."""
    if "receipt" in condition:
        return condition["receipt"]
    for index, criterion in enumerate(package["criteria"]):
        guide = criterion["guideline"]
        if condition["source_url"] in (guide["url"], guide["retrieved_url"]):
            return {**{key: criterion[key] for key in ("sha256", "retrieved")},
                    "guideline": index, "retrieved_url": guide["retrieved_url"],
                    "locator": "Applicability excerpt identified by its exact text"}
    raise GraphError(f"validity condition needs a receipt for {condition['source_url']}")


def _check_comparison(package, quantities, cuts, steps):
    difference = package["difference"]
    band, interior = difference["band"], difference["interior_points"]
    if bool(band) != (difference["kind"] == "numeric_band") or (not band and interior):
        raise GraphError("only numeric_band takes band endpoints and interior points")
    if band:
        key = band["quantity"]
        if key not in quantities or band["unit"] != quantities[key]["unit"]:
            raise GraphError("band quantity or unit is undeclared")
        lower, upper = decimal(band["lower"]), decimal(band["upper"])
        points = [decimal(point) for point in interior]
        if lower not in cuts[key] or upper not in cuts[key] or points != sorted(set(points)) or len(points) != 3:
            raise GraphError("band requires two source endpoints and three ordered interior points")
        # A band point must lie inside the band as the bodies define it: an endpoint counts only when the band
        # includes it (a source endpoint on the reporting grid, e.g. HbA1c 5.7% when one body starts at "5.7%").
        def inside(point):
            return (lower < point < upper or point == lower and band["lower_inclusive"]
                    or point == upper and band["upper_inclusive"])

        if any(not inside(point) or point % steps[key] for point in points):
            raise GraphError("band points must lie inside the band and on the reporting grid")


def validate_schema(package):
    for error in validator().iter_errors(package):
        path = "/".join(map(str, error.absolute_path))
        raise GraphError(f"{path or '/'}: {error.message}")


def validate(package):
    validate_schema(package)
    quantities = quantity_map(package)
    purposes = {criterion["statement"]["purpose"] for criterion in package["criteria"]}
    if len(purposes) != 1 or not purposes <= CLINICAL_PURPOSES:
        raise GraphError("criteria must share a clinical comparison purpose")
    fixed = package["fixed_context"]
    if fixed["missing"]:
        raise GraphError("; ".join(fixed["missing"]))
    if len(fixed["conditions"]) != len(package["validity_conditions"]) or not all(fixed["conditions"]):
        raise GraphError("each declared validity condition needs an applicable observed value")
    if (not (fixed["values"].keys() | fixed["ranges"].keys()) <= quantities.keys()
            or fixed["ranges"].keys() & package["categories"].keys()
            or not package["reporting_steps"].keys() <= quantities.keys()
            or not package["categories"].keys() <= quantities.keys()):
        raise GraphError("context, reporting step or category names an undeclared quantity")
    for name, bounds in fixed["ranges"].items():
        if not all(isfinite(value) for value in bounds.values()):
            raise GraphError(f"{name}: nonfinite reviewed scope bound")
        if name in fixed["values"] and not in_scope(fixed["values"][name], bounds):
            raise GraphError(f"{name}: fixed observation is outside the reviewed scope")
    if (band := package["difference"]["band"]) and band["quantity"] in fixed["values"]:
        raise GraphError("the swept operand cannot be fixed")
    age = package.get("patient_profile", {}).get("age")
    if age and age[0] > age[1]:
        raise GraphError("patient profile has reversed age bounds")
    bodies = [row["guideline"]["body"].strip().casefold() for row in package["criteria"]]
    if len(quantities) != len(package["quantities"]) or len(set(bodies)) != len(bodies):
        raise GraphError("quantity IDs and guideline issuing bodies must be unique")
    for quantity in quantities.values():
        units = [quantity["unit"], *(row["unit"] for row in quantity["conversions"])]
        if len(set(map(unit_key, units))) != len(units) or any(not isfinite(x) for x in factors(quantity).values()):
            raise GraphError(f"{quantity['id']}: invalid or duplicate unit conversion")
    seen = set()
    for row in package["criteria"]:
        statement, guide = row["statement"], row["guideline"]
        count = len(statement["operands"])
        if (statement["combine"] == "single") != (count == 1):
            raise GraphError("single requires one operand; other combine modes require multiple operands")
        if (statement["combine"] == "k_of_n") != ("k" in statement) or statement.get("k", 0) > count:
            raise GraphError("k must be provided only for k_of_n and cannot exceed the operand count")
        if "routes" in statement and (statement["combine"] != "any"
                                      or set().union(*map(set, statement["routes"])) != set(range(count))):
            raise GraphError("explicit routes require combine any and must cover the indexed operands")
        if (guide["year"] > int(row["retrieved"][:4])
                or not all(https(guide[key]) for key in ("url", "retrieved_url"))):
            raise GraphError("criterion requires HTTPS sources and an edition no later than retrieval")
        edition = row["edition"]
        published, revised, checked = (edition[key] for key in ("first_published", "latest_amendment", "date_checked"))
        if (checked > package["review"]["date"]
                or published is not None and str(published) > checked
                or revised is not None and (revised > checked or published is not None and revised < str(published))):
            raise GraphError("edition chronology is inconsistent with the independent review")
        for operand in statement["operands"]:
            name = operand["quantity"]
            value = operand["value"]
            if name not in quantities or operand["unit"] not in factors(quantities[name]):
                raise GraphError(f"undeclared operand {operand}")
            if name in package["categories"]:
                if operand["comparator"] != "==" or value not in package["categories"][name]:
                    raise GraphError(f"invalid categorical operand {operand}")
            elif type(value) not in (int, float) or not isfinite(value):
                raise GraphError(f"invalid numeric operand {operand}")
            seen.add(name)
    if seen != quantities.keys():
        raise GraphError("every quantity must be used by an operand")
    for entry in [*package["criteria"], *package["validity_conditions"]]:
        if len(entry["quote"].split()) > 25:
            raise GraphError("source excerpts may contain at most 25 words")
    for entry in package["validity_conditions"]:
        receipt = validity_sources(package, entry)
        if (not https(entry["source_url"]) or not https(receipt["retrieved_url"])
                or receipt["guideline"] >= len(bodies)):
            raise GraphError("invalid validity source receipt")
    cuts = boundaries(package)
    steps = {name: step_for(package, quantity, cuts[name]) for name, quantity in quantities.items()
             if name not in package["categories"]}
    for name, value in fixed["values"].items():
        if name in package["categories"]:
            if value not in package["categories"][name]:
                raise GraphError(f"{name}: fixed category is outside the declared domain")
        elif type(value) not in (int, float) or not isfinite(value) or decimal(value) % steps[name]:
            raise GraphError(f"{name}: fixed measurement is off the reporting grid")
    if any(not step.is_finite() or step <= 0 for step in steps.values()):
        raise GraphError("reporting steps must be finite and positive")
    _check_comparison(package, quantities, cuts, steps)
    return package


def in_scope(value, bounds):
    return all(DOMAIN_BOUNDS[key](as_value(value), decimal(bound)) for key, bound in bounds.items())


def step_for(package, quantity, cuts):
    override = package["reporting_steps"].get(quantity["id"])
    return decimal(override) if override is not None else reporting_step(quantity, cuts)


def inspect_package(path):
    try:
        package, unverified = read_review(path)
        validate_schema(package)
        if path.stem != package["id"]:
            raise GraphError("filename must match package ID")
        reasons = [*(f"unverified source excerpt {receipt}" for receipt in unverified),
                   *package["fixed_context"]["missing"]]
        return package, "; ".join(reasons)
    except GraphError as error:
        raise GraphError(f"{path}: {error}") from error


def load_package(path):
    package, blocked = inspect_package(path)
    if blocked:
        raise GraphError(f"{path}: {blocked}")
    return validate(package)


def load_packages(directory):
    packages = []
    for path in sorted(directory.glob("*.yaml")):
        package, blocked = inspect_package(path)
        if not blocked:
            packages.append(validate(package))
    return packages
