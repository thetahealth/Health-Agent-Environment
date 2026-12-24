"""Display a published board and pair its units with locally scored units."""
from __future__ import annotations

from haenv.bench import results, scores, sets


def load_board(name: str) -> dict:
    qs = sets.load(name)
    path = qs.path / "board.json"
    board = results.read(path)
    if board.get("set") != qs.name:
        raise ValueError(f"{path} names a different question set")
    return board


def units_of(entry: dict) -> dict[str, dict[str, int]]:
    units = entry.get("units") or {}
    return {part: units[part] for part in sets.PARTS if part in units}


def entry_of(name: str, set_name: str) -> dict:
    """The entry of `board:MODEL` in the shape of a saved run."""
    board, model = load_board(set_name), name.removeprefix("board:")
    entry = next((e for e in board["models"] if e["name"] == model), None)
    if entry is None:
        raise ValueError(f"{board['set']} has no board model {model}; it has {', '.join(e['name'] for e in board['models'])}")
    return {**entry, "model": model, "set": board["set"], "comparable": True, "scores": scores.summary(units_of(entry))}


def compare(a: str, b: str, *, set_name: str, fail_if_worse: bool) -> int:
    names, entries = [], []
    for identifier in (a, b):
        if identifier.startswith("board:"):
            entries.append(entry_of(identifier, set_name))
            names.append(entries[-1]["model"])
        else:
            path, result = results.load_result(identifier)
            entries.append(result)
            names.append(results.title(path, result))
    first, second = entries
    if first["set"] != second["set"]:
        raise ValueError(f"cannot compare different sets ({first['set']} and {second['set']})")
    sha_a, sha_b = (x.get("settings", {}).get("set_sha256") for x in (first, second))
    if sha_a and sha_b and sha_a != sha_b:
        raise ValueError(f"cannot compare different manifests for {first['set']}")
    paired = scores.difference(units_of(first), units_of(second))
    if not paired:
        raise ValueError("these runs share no finished part")
    whole, interval = len(paired) == len(sets.PARTS) + 1, paired["overall"]["ci95"]
    if fail_if_worse and not interval:
        raise ValueError(f"--fail-if-worse needs {scores.ENOUGH} questions (pairs in red-line) of each compared part in both runs")
    print(f"{first['set']} · {names[0]} minus {names[1]} (percentage points)")
    if not first["comparable"] or not second["comparable"]:
        print("Includes local results marked as not comparable to the published board")
    print(f"{'Part':15} {'Difference (95% CI)':27} {'Units':>5} {'Only A':>7} {'Only B':>7}")
    for part, row in paired.items():
        entries = [row] if part != "overall" else [e for k, e in paired.items() if k != "overall"]
        label = part.capitalize() if part != "overall" or whole else "Mean"
        change = f"{100 * row['difference']:+.1f}" + ("" if not row["ci95"] else " [{:+.1f}, {:+.1f}]".format(*(100 * x for x in row["ci95"])))
        print(f"{label:15} {change:27} {sum(e['n'] for e in entries):5} "
              f"{sum(e['only_a'] for e in entries):7} {sum(e['only_b'] for e in entries):7}")
    if not interval:
        print(f"{'Overall' if whole else 'Mean'} without an interval: a part has fewer than {scores.ENOUGH} questions")
    return int(fail_if_worse and interval[1] < 0)


def board(set_name: str, identifiers: list[str]) -> None:
    published = load_board(set_name)
    entries = [{**e, "scores": scores.summary(units_of(e)), "source": e.get("provider") or "board"}
               for e in published["models"]]
    apart = []
    for identifier in identifiers:
        path, result = results.load_result(identifier)
        if result["set"] != published["set"]:
            raise ValueError(f"{identifier} uses {result['set']}; the board uses {published['set']}")
        name = results.title(path, result)
        if "overall" not in result["scores"] or len(result["questions"]) < result["set_questions"]:
            apart.append(f"{name}: not ranked ({'; '.join(result['not_comparable'])}); see haenv bench show {identifier}")
            continue
        source = "local" if result["comparable"] else "local, not comparable"
        entries.append({**result, "name": name, "source": source})
    entries.sort(key=lambda entry: entry["scores"]["overall"]["score"], reverse=True)
    judge = published["judge"].get("model")
    print(f"{published['set']} · {published['date']}" + (f" · Judge {judge}" if judge else ""))
    width = max([len("Model"), *(len(entry["name"]) for entry in entries)])
    parts = [p for p in sets.PARTS if any(p in e["scores"] for e in entries)]
    print(f"{'Model':{width}}  " + "  ".join(f"{p.capitalize():>10}" for p in (*parts, "overall"))
          + f"  {'Overall 95% CI':>16}  {'USD':>7}  Source")
    for entry in entries:
        values = [f"{entry['scores'][part]['score'] * 100:.1f}" if part in entry["scores"] else "—"
                  for part in (*parts, "overall")]
        limits = entry["scores"]["overall"]["ci95"]
        interval = "[{:.1f}, {:.1f}]".format(*(100 * x for x in limits)) if limits else "—"
        known = entry["settings"].get("price") and not entry.get("replies_without_tokens")
        cost = f"{entry['cost_usd']:.2f}" if known else "—"
        print(f"{entry['name']:{width}}  " + "  ".join(f"{v:>10}" for v in values)
              + f"  {interval:>16}  {cost:>7}  {entry['source']}")
    for entry in entries:
        if ids := entry.get("no_reply"):
            print(f"{entry['name']}: no reply from its endpoint to {', '.join(ids)}; counted as wrong")
    for line in apart:
        print(line)
