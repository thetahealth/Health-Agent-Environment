"""Deterministic reporting-grid points and stepped threshold partitions."""

from decimal import ROUND_CEILING, ROUND_FLOOR
from itertools import product
from math import prod

from .conditions import GraphError
from .criterion_packages import OPERATORS, as_value, boundaries, decimal, evaluate, in_scope, quantity_map, step_for, threshold


def wire(value):
    if isinstance(value, str):
        return value
    return int(value) if value == value.to_integral_value() else float(value)


def axis_grid(quantity, cuts, interior, step, scope):

    def floor(value):
        return (value / step).to_integral_value(rounding=ROUND_FLOOR) * step

    def ceil(value):
        return (value / step).to_integral_value(rounding=ROUND_CEILING) * step

    extent = max(5 * step, (cuts[-1] - cuts[0]) / 2)
    lower = decimal(quantity.get("minimum", cuts[0] - extent if cuts[0] < 0 else 0))
    upper = decimal(quantity["maximum"]) if "maximum" in quantity else None
    if cuts[0] < lower or (upper is not None and cuts[-1] > upper):
        raise GraphError(f"{quantity['id']}: a threshold lies outside the reporting domain")
    neighbours = [(ceil(cut) - step, floor(cut) + step) for cut in cuts]
    regions = [max(ceil(lower), floor(cuts[0] - extent))]
    for start, end in zip(cuts, cuts[1:]):
        point = floor((start + end) / 2)
        if point <= start:
            point = floor(start) + step
        regions.append(point if start < point < end else None)
    above = ceil(cuts[-1] + extent)
    regions.append(above if upper is None else min(above, floor(upper)))
    # Edge regions can be empty for a count threshold at zero or a bounded
    # fraction at one. Exact thresholds remain available as boundary points.
    if regions[0] >= cuts[0]:
        regions[0] = None
    if regions[-1] <= cuts[-1]:
        regions[-1] = None
    scope_neighbours = {grid(value) + offset * step for value in map(decimal, scope.values())
                        for grid in (floor, ceil) for offset in (-1, 0, 1)}
    candidates = {*cuts, *(decimal(point) for point in interior), *(v for v in regions if v is not None),
                  *(v for pair in neighbours for v in pair), *scope_neighbours}

    def feasible(value):
        return (value is not None and value >= lower and (upper is None or value <= upper)
                and in_scope(value, scope))

    return (sorted(value for value in candidates if feasible(value)),
            [value if feasible(value) else None for value in regions])


def design(package):
    quantities = quantity_map(package)
    cuts = boundaries(package)
    band = package["difference"]["band"]
    diff = package["difference"]
    fixed = package["fixed_context"]["values"]
    axes = {}
    for key, quantity in quantities.items():
        if key in package["categories"]:
            domain = [fixed[key]] if key in fixed else package["categories"][key]
            axes[key] = domain, domain
        elif key in fixed:
            value = as_value(fixed[key])
            axes[key] = [value], [value]
        else:
            interior = diff["interior_points"] if band and band["quantity"] == key else ()
            axes[key] = axis_grid(quantity, cuts[key], interior, step_for(package, quantity, cuts[key]),
                                  package["fixed_context"]["ranges"].get(key, {}))
    points = {}
    gaps = []

    def point(values):
        if values not in points:
            points[values] = {"values": dict(zip(axes, map(wire, values))),
                              "boundary": any(v in cuts[key] for key, v in zip(axes, values)),
                              "regions": None, "sweeps": []}
        return points[values]

    multiple = (diff["kind"] in {"structural", "timing"} or len(axes) > 1
                or any(row["statement"]["combine"] != "single" for row in package["criteria"]))
    if multiple:
        truth_axes = [truth_regions(package, key, values, regions) for key, (values, regions) in axes.items()]
        if prod(map(len, truth_axes)) > 4096:
            raise GraphError("truth table exceeds 4,096 reporting-grid cells")
        for indexed in product(*(tuple(enumerate(regions)) for regions in truth_axes)):
            indices, values = zip(*indexed)
            if None in values:
                gaps.append(dict(zip(axes, indices)))
            else:
                point(values)["regions"] = dict(zip(axes, indices))
    for index, (key, (values, _)) in enumerate(axes.items()):
        if key in fixed:
            continue
        other_regions = [
            tuple((i, v) for i, v in enumerate(truth_regions(package, other, values, regions)) if v is not None)
            for other, (values, regions) in axes.items() if other != key
        ]
        for other_context in product(*other_regions):
            indices, context = zip(*other_context) if other_context else ((), ())
            for value in values:
                coordinates = (*context[:index], value, *context[index:])
                point(coordinates)["sweeps"].append({"quantity": key, "context": list(indices)})
    statements = [row["statement"] for row in package["criteria"]]
    if diff["kind"] == "boundary_inclusion":
        if len(axes) != 1 or not _expected_boundary(package, points, statements, quantities):
            raise GraphError("boundary inclusion requires a shared source endpoint with the reviewed direction")
    disputed = diff["disputed_endpoints"]
    if disputed and not band:
        raise GraphError("a disputed endpoint requires a band")
    expected = diff["inside_confirms"]
    if band:
        if expected is None or not expected or max(expected) > len(statements) or len(expected) == len(statements):
            raise GraphError("the reviewed band must declare the bodies confirming inside")
        key = band["quantity"]
        if set(axes) - {key} - fixed.keys():
            raise GraphError("a band requires a fixed value for every other operand")
        if any(band[f"{edge}_inclusive"] for edge in disputed):
            raise GraphError("a disputed endpoint must be excluded from the band")
        lower, upper = (decimal(band[edge]) for edge in ("lower", "upper"))
        if not {lower, upper} <= set(axes[key][0]):
            raise GraphError("both band endpoints must be checked")
    issued = []
    for cell in sorted(points):
        row = points[cell]
        confirming = [idx for idx, statement in enumerate(statements, 1)
                      if evaluate(statement, row["values"], quantities)]
        row["confirms"] = confirming
        if band:
            swept = cell[list(axes).index(key)]
            if any(swept == decimal(band[edge]) for edge in disputed):
                continue
            inside = (lower < swept < upper or swept == lower and band["lower_inclusive"]
                      or swept == upper and band["upper_inclusive"])
            compare = sorted(expected)
            if (inside and confirming != compare
                    or swept in (lower, upper) and not inside and confirming == compare):
                raise GraphError(f"band direction mismatch at {swept}: confirming bodies {confirming}, expected {expected}")
        issued.append(row)
    if not any(0 < len(row["confirms"]) < len(statements) for row in issued):
        raise GraphError("registered criteria have the same executable decision function in the issued context")
    return issued, gaps


def truth_regions(package, key, values, regions):
    """Keep an exact threshold when it introduces a distinct literal outcome."""
    quantities = quantity_map(package)
    literals = [(OPERATORS[op["comparator"]][1], threshold(op, quantities))
                for criterion in package["criteria"] for op in criterion["statement"]["operands"]
                if op["quantity"] == key]

    def signature(value):
        return tuple(compare(value, bound) for compare, bound in literals)

    seen = {signature(value) for value in regions if value is not None}
    representatives = list(regions)
    for value in values:
        pattern = signature(value)
        if pattern not in seen:
            seen.add(pattern)
            representatives.append(value)
    return representatives


def _expected_boundary(package, points, statements, quantities):
    expected = package["difference"]["inside_confirms"]
    divisions = [row for row in points.values() if row["boundary"]]
    return len(divisions) == 1 and expected == [
        i for i, statement in enumerate(statements, 1) if evaluate(statement, divisions[0]["values"], quantities)]
