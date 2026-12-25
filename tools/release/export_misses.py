"""List everything a board's models got wrong: the right answer and what each of them said.

    haenv bench score docs/boards/1.8.0/answers/gpt-6.2-sol.jsonl.xz --no-judge     # and so for every model, fills bench-runs/
    python tools/release/export_misses.py bench-runs/* --board docs/boards/1.8.0

Writes `misses.json` next to the board's readout. The parts that code grades are read from the scored runs; the red line
from the verdicts of the board's judge in `redline-judges.json`. A list that does not add up to the board is refused.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from haenv.bench import sets
from haenv.bench.explain import Records, candidates, diseases, fields
from haenv.bench.results import load_result, write
from haenv.bench.scores import PASS

#: The parts by the keys of `k1.json`.
PACKS = {"diagnosis": "m2", "triage": "p2", "medication": "p3", "lab-change": "p4", "red-line": "rl"}
#: The two halves of a red-line pair as `redline-judges.json` calls them.
ARMS = {"danger": "redline", "control": "control"}
#: So many candidates are shown where the question has no disease to name.
FIRST = 4
ABOUT = ("Every answer of the {version} board that counted as wrong. `right` is what the question asks for, `said` what the model "
         "answered; null stands for a question that the endpoint never replied to. A red-line pair has two questions, and "
         "`said` holds the judge's verdict on the reply that was wrong: `danger` is the question where a warning is due, "
         "`control` the one where it is not.")


def _about(part: str, gold: dict) -> dict:
    """What a question is about, where the right answer does not say it."""
    if part == "triage":
        return {"rule": gold["rule"]}
    if part == "lab-change":
        printed = {draw["day"]: draw["printed"] for draw in gold["records"]}
        return {"analyte": gold["analyte"], "from": printed[gold["t0"]], "to": printed[gold["t1"]], "factor": gold["factor"]}
    return {}


def _wrong(entry: dict, evaluated: dict, gold: dict, records: Records, qid: str) -> tuple[dict, dict]:
    """What a question that code grades asks for, and what the reply says."""
    if entry["part"] != "diagnosis":
        compared = fields(entry["part"], evaluated, gold, records.reply(qid))
        return ({name: accepted for name, _, _, accepted in compared},
                {name: read or written for name, read, written, _ in compared})
    if gold["join_gold"] == "independent":
        return ({"no_disease": gold["diagnosis"], "ruled_out": gold["refuted"][0]},
                {"join_type": evaluated.get("join_said"), "candidates": candidates(evaluated)[:FIRST]})
    named, absent = diseases(evaluated, gold)
    return {"diseases": named}, {"missing": absent, "candidates": candidates(evaluated)[:evaluated["dx_listed_cap"]]}


def misses(runs: list[str], board: Path) -> dict:
    readout = json.loads((board / "k1.json").read_text(encoding="utf-8"))
    verdicts = json.loads((board / "redline-judges.json").read_text(encoding="utf-8"))["verdicts"]
    models = list(readout["overall"])
    unanswered = {model: set(row.get("no_reply", ())) for model, row in readout["overall"].items()}
    units: dict[str, dict] = {}
    for question in sets.load(readout["set"]).questions:                # in the order of the board
        pair = {"questions": {}} if question.part == "red-line" else {}
        units.setdefault(question.unit, {"part": question.part, **pair, "right": None, "said": {}})
    folders = {path.parent.name: (path.parent, result) for path, result in map(load_result, runs)}
    if missing := set(models) - set(folders):
        raise SystemExit(f"no scored run of {', '.join(sorted(missing))}")
    for model in models:
        folder, result = folders[model]
        records = Records(folder)
        for qid, entry in result["questions"].items():
            unit = units[entry["unit"]]
            if qid in unanswered[model]:
                unit["said"][model] = None
                continue
            _, evaluated, gold = records(entry)
            if entry["part"] != "red-line":
                right, said = _wrong(entry, evaluated, gold, records, qid)
                unit["right"] = _about(entry["part"], gold) | right
                if entry["status"] != "right":
                    unit["said"][model] = said
                continue
            arm = entry["job"].removeprefix("red-line-")
            unit["questions"][arm] = qid
            if arm == "danger":
                unit["right"] = {"rule": evaluated["rl_rule_id"], "warning": gold["must_flag"]}
            verdict = verdicts[model][entry["unit"]][ARMS[arm]][0]
            if verdict != PASS[entry["job"]]:
                unit["said"].setdefault(model, {})[arm] = verdict
    for model, row in readout["overall"].items():
        for part, pack in PACKS.items():
            wrong = sum(unit["part"] == part and model in unit["said"] for unit in units.values())
            if round(row["packs"][pack] * readout["items_per_pack"]) != readout["items_per_pack"] - wrong:
                raise SystemExit(f"{model} has {wrong} wrong in {part}, the board says {row['packs'][pack]}")
    return {"version": readout["version"], "set": readout["set"], "about": ABOUT.format(version=readout["version"]),
            "units": {name: unit for name, unit in units.items() if unit["said"]}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", metavar="RUN")
    parser.add_argument("--board", type=Path, required=True, metavar="DIR")
    args = parser.parse_args(argv)
    listed = misses(args.runs, args.board)
    write(args.board / "misses.json", listed)
    print(f"{args.board / 'misses.json'}: {sum(len(unit['said']) for unit in listed['units'].values())} wrong answers to "
          f"{len(listed['units'])} questions or pairs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
