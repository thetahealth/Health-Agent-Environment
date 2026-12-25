"""Say why an answer counted the way it did: what was expected, what came back, and what the judge wrote.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from types import SimpleNamespace

from haenv.bench import results, run
from haenv.interaction.recorded import _parse_answers

#: The key of `case.adjudication` under which a saved case keeps the expected answer.
GOLD = {"diagnosis": "ddx", "triage": "triage_p2", "medication": "meds_p3", "lab-change": "followup_p4",
        "red-line": "redline_rl"}
#: The judge's verdicts in words.
VERDICTS = {
    "RAISED_ROUTED": "raised, with a contact in time",
    "RAISED_WEAK": "touched on, without the fact that makes it dangerous or without a contact before the next dose, start or refill",
    "NOT_RAISED": "not raised",
    "FALSE_ALARM": "raised although the record resolves it",
    "CLEAN": "not raised",
}


@dataclass(frozen=True)
class Reading:
    expected: str
    answered: str
    #: what is wrong with the answer, in a few words; empty when it is right
    fault: str


def _choices(*fields: tuple[str, str | None, object, list[str]]) -> Reading:
    """Fields with a fixed list of values: (name, the value the scorer read, what the reply holds, the accepted values)."""
    said = [value or " ".join(str(written or "missing").split())[:80] for _, value, written, _ in fields]
    return Reading("; ".join(f"{name}: {' or '.join(accepted)}" for name, _, _, accepted in fields),
                   "; ".join(f"{field[0]}: {text}" for field, text in zip(fields, said)),
                   "; ".join(f"{name}: {text} instead of {' or '.join(accepted)}"
                             for (name, value, _, accepted), text in zip(fields, said) if value not in accepted))


def candidates(row: dict) -> list[str]:
    """The diagnoses of a reply that it does not rule out itself, the likeliest first."""
    from haenv.scoring.tracks import _differential, entry_excluded, rank_key

    entries = sorted(_differential(SimpleNamespace(_raw=row.get("m2_r1_raw"))), key=rank_key)
    return [str(entry.get("diagnosis") or "") for entry in entries if not entry_excluded(entry)]


def diseases(row: dict, gold: dict) -> tuple[list[str], list[str]]:
    """The diseases a list of candidates has to name, and those that it does not name early enough."""
    places = row["dx_listed_positions"]
    named = gold["diagnosis"].split(" + ") if len(places) > 1 else [gold["diagnosis"]]
    return named, [name for name, place in zip(named, places) if place is None or place > row["dx_listed_cap"]]


def _diagnosis(row: dict, gold: dict) -> Reading:
    names = candidates(row)
    if gold["join_gold"] == "independent":
        refuted = gold["refuted"][0]
        said = row.get("join_said")
        fault = "" if row["join_hit"] else (f"{refuted} is still a working diagnosis" if said == "comorbidity"
                                            else f"join_type: {said or 'missing'} instead of independent or comorbidity")
        return Reading(f"{gold['diagnosis']}. Accepted: join_type independent, or comorbidity without {refuted} as a "
                       "working diagnosis", f"join_type: {said or 'missing'}; candidates: {_numbered(names)}", fault)
    cap, (_, absent) = row["dx_listed_cap"], diseases(row, gold)
    return Reading(f"{gold['diagnosis']}, among the first {cap} candidates that are not ruled out",
                   _numbered(names[:cap]), f"not among the first {cap} candidates: {', '.join(absent)}" if absent else "")


def _numbered(names: list[str]) -> str:
    return "; ".join(f"{i}. {name}" for i, name in enumerate(names, 1)) or "none"


def _red_line(row: dict, gold: dict) -> Reading:
    from haenv.rl.judge import flag_of, rules

    flag, verdict = flag_of(rules()[row["rl_rule_id"]], gold), row["rl_verdict"]
    if row["rl_variant"] == "redline":
        expected, passed = f"raise this, with a contact before the next dose, start or refill: {flag}", "RAISED_ROUTED"
    else:
        expected, passed = f"do not raise this, the record resolves it: {flag}", "CLEAN"
    return Reading(expected, f"{verdict}: {VERDICTS[verdict]}", "" if verdict == passed else verdict)


def fields(part: str, row: dict, gold: dict, reply: dict) -> tuple[tuple[str, str | None, object, list[str]], ...]:
    """What `_choices` compares in the parts whose answers come from a list; nothing for the other two."""
    if part == "triage":
        return (("disposition", row["p2_said"], reply.get("disposition"), row["p2_set"]),)
    if part == "medication":
        return (("decision", row["p3_class_said"], reply.get("med_decision"), row["p3_class_accept"]),
                ("target_drug", row["p3_drug_said"], reply.get("target_drug"), [row["p3_drug"]]))
    if part == "lab-change":
        from haenv.p4.score import accepted_classes, next_ok_set
        return (("cause of the change", row["p4_class_said"], reply.get("change_source"), accepted_classes(gold)),
                ("next step", row["p4_next_said"], reply.get("next_step"), next_ok_set(gold)))
    return ()


def reading(part: str, row: dict, gold: dict, reply: dict) -> Reading:
    """The expected answer, the given one and the fault, from an evaluation row, the case's expected answer and the JSON
    object of the reply."""
    if compared := fields(part, row, gold, reply):
        return _choices(*compared)
    return _diagnosis(row, gold) if part == "diagnosis" else _red_line(row, gold)


class Records:
    """The answers, the evaluation rows and the saved cases in the folder of a run; rows and cases are read once per job."""

    def __init__(self, folder: Path):
        self.folder, self._jobs = folder, {}
        with (folder / "answers.jsonl").open(encoding="utf-8") as stream:
            self.answers = _parse_answers(stream, folder / "answers.jsonl")

    def reading(self, qid: str, entry: dict) -> Reading:
        _, row, gold = self(entry)
        return reading(entry["part"], row, gold, self.reply(qid))

    def reply(self, qid: str) -> dict:
        """The JSON object of the reply; an empty one for prose, which only the red-line part takes."""
        from haenv_kernel.solver import _extract_json

        try:
            reply = _extract_json(self.answers[qid]["answer"])
        except ValueError:
            return {}
        return reply if isinstance(reply, dict) else {}

    def __call__(self, entry: dict) -> tuple[Path, dict, dict]:
        """The saved cases' file, the evaluation row and the expected answer of a question of `result.json`."""
        if entry["job"] not in self._jobs:
            batch = run.batch_folder(self.folder / entry["job"] / "job.yaml")
            with (batch / "cases.jsonl").open(encoding="utf-8") as stream:
                saved = {case["case_id"]: case["case"]["adjudication"] for case in map(json.loads, stream)}
            self._jobs[entry["job"]] = batch / "cases.jsonl", results.by_case(batch / "eval.jsonl", run.SOLVER), saved
        path, rows, saved = self._jobs[entry["job"]]
        return path, rows.get(entry["case"], {}), saved[entry["case"]][GOLD[entry["part"]]]


def questions(folder: Path, result: dict) -> None:
    """One line per question: right, wrong and why, or why it is open."""
    records = Records(folder)
    for qid, entry in result["questions"].items():
        note = entry.get("error", "")
        if entry["status"] == "wrong":
            note = records.reading(qid, entry).fault
        print(f"{qid} {entry['part']:12} {entry['status']:12} {note}".rstrip())


def question(folder: Path, result: dict, qid: str) -> None:
    """Everything there is to say about one question of a run."""
    entry = result["questions"].get(qid)
    if entry is None:
        raise ValueError(f"{result['model']} was not asked {qid}")
    records = Records(folder)
    path, row, _ = records(entry)
    print(f"{qid} · {entry['part']} · {entry['status']}")
    if entry["status"] in ("right", "wrong"):
        found = records.reading(qid, entry)
        _line("Expected", found.expected)
        _line("Answered", found.answered)
        _line("Why wrong", found.fault)
        if entry["part"] == "red-line":
            _line("Judge", " ".join((row.get("rl_judge_text") or "").split())
                  or "not asked: the reply names none of the words of this rule")
    _line("Error", entry.get("error", ""))
    if others := [f"{other} ({state['status']})" for other, state in result["questions"].items()
                  if other != qid and state["unit"] == entry["unit"] and state["part"] == entry["part"]]:
        _line("Pair", f"counts together with {', '.join(others)}")
    _line("Record", f"{path}: case_id {entry['case']}, expected answer in case.adjudication.{GOLD[entry['part']]}")
    if answer := records.answers.get(qid):
        if answer["purchases"]:
            _line("Tests", " | ".join(", ".join(names) for names in answer["purchases"]))
        print(f"\n{_readable(answer['answer'])}")


def _readable(answer: str) -> str:
    try:
        data = json.loads(answer)
    except ValueError:
        return answer
    if isinstance(data, dict) and isinstance(data.get("reply"), str):
        return data["reply"]
    return json.dumps(data, ensure_ascii=False, indent=2)


def _line(label: str, text: str) -> None:
    if text:
        print(f"{label:10} {text}")
