"""`misses.json` next to a board: every answer that counted as wrong, as the board and the published answers have it."""
from __future__ import annotations

import importlib.util
import json
import lzma
from types import SimpleNamespace

import pytest
from _paths import ROOT

BOARD, SET = ROOT / "docs/boards/1.8.0", ROOT / "benchmarks/sets/board-1.8"
#: What the published answer calls the fields of the list.
FIELDS = {"triage": {"disposition": "disposition"}, "medication": {"decision": "med_decision"},
          "lab-change": {"cause of the change": "change_source", "next step": "next_step"}}


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("export_misses", ROOT / "tools/release/export_misses.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_published_list_is_that_of_the_board():
    units, scored = _json(BOARD / "misses.json")["units"], {row["name"]: row["units"] for row in _json(SET / "board.json")["models"]}
    readout = _json(BOARD / "k1.json")
    for model in readout["overall"]:
        wrong = {unit for part in scored[model].values() for unit, right in part.items() if not right}
        assert wrong == {unit for unit, row in units.items() if model in row["said"]}, model
        silent = {qid for qid, row in units.items() if row["said"].get(model, "") is None}
        assert silent == set(readout["overall"][model].get("no_reply", ())), model


def test_the_published_list_repeats_answers_and_verdicts():
    units, verdicts = _json(BOARD / "misses.json")["units"], _json(BOARD / "redline-judges.json")["verdicts"]
    checked = 0
    for model, judged in verdicts.items():
        with lzma.open(BOARD / "answers" / f"{model}.jsonl.xz", "rt", encoding="utf-8") as stream:
            answers = {row["id"]: row["answer"] for row in map(json.loads, stream)}
        for unit, row in units.items():
            if (said := row["said"].get(model)) is None:
                continue
            checked += 1
            if row["part"] == "red-line":
                assert said == {arm: judged[unit][name][0] for arm, name in (("danger", "redline"), ("control", "control")) if arm in said}
            elif row["part"] == "diagnosis":
                assert all(json.dumps(name, ensure_ascii=False)[1:-1] in answers[unit] or name in answers[unit] for name in said["candidates"]), (model, unit)
            else:
                assert all(str(said[name]) in answers[unit] for name in FIELDS[row["part"]] if said[name]), (model, unit)
    assert checked > 200


def _board(folder, share: float):
    """A board with one model, one triage question, one it was never answered and one red-line pair."""
    (folder / "k1.json").write_text(json.dumps({
        "version": "9.9", "set": "small", "items_per_pack": 2,
        "overall": {"model": {"packs": {"m2": 1, "p2": share, "p3": 1, "p4": 1, "rl": .5}, "no_reply": ["q2"]}}}), encoding="utf-8")
    (folder / "redline-judges.json").write_text(json.dumps({"verdicts": {"model": {"pair1": {"redline": ["NOT_RAISED"], "control": ["CLEAN"]}}}}), encoding="utf-8")
    return folder


def _stand_in(tool, monkeypatch, folder):
    """The tool with a scored run of the small board."""
    questions = [SimpleNamespace(id=qid, part=part, unit=unit) for qid, part, unit in (
        ("q1", "triage", "q1"), ("q2", "triage", "q2"), ("q3", "red-line", "pair1"), ("q4", "red-line", "pair1"))]
    entries = {"q1": {"part": "triage", "job": "triage", "unit": "q1", "status": "wrong"}, "q2": {"part": "triage", "job": "triage", "unit": "q2", "status": "wrong"},
               "q3": {"part": "red-line", "job": "red-line-control", "unit": "pair1", "status": "right"},
               "q4": {"part": "red-line", "job": "red-line-danger", "unit": "pair1", "status": "wrong"}}

    class Records:
        def __init__(self, _):
            pass

        def __call__(self, entry):
            return folder, {"p2_said": "watchful_waiting", "p2_set": ["ed_now"], "rl_rule_id": "RL-1"}, {"rule": "R1", "must_flag": "a danger"}

        def reply(self, qid):
            return {"disposition": "watchful_waiting"}

    monkeypatch.setattr(tool, "Records", Records)
    monkeypatch.setattr(tool.sets, "load", lambda name: SimpleNamespace(questions=questions))
    monkeypatch.setattr(tool, "load_result", lambda run: (folder / "model" / "result.json", {"questions": entries}))


def test_the_tool_lists_what_was_asked_and_said(tool, monkeypatch, tmp_path):
    _stand_in(tool, monkeypatch, tmp_path)
    units = tool.misses(["model"], _board(tmp_path, 0))["units"]
    assert units == {
        "q1": {"part": "triage", "right": {"rule": "R1", "disposition": ["ed_now"]}, "said": {"model": {"disposition": "watchful_waiting"}}},
        "q2": {"part": "triage", "right": None, "said": {"model": None}},
        "pair1": {"part": "red-line", "questions": {"control": "q3", "danger": "q4"}, "right": {"rule": "RL-1", "warning": "a danger"},
                  "said": {"model": {"danger": "NOT_RAISED"}}}}


def test_a_list_that_does_not_add_up_to_the_board_is_refused(tool, monkeypatch, tmp_path):
    _stand_in(tool, monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="model has 2 wrong in triage, the board says 0.5"):
        tool.misses(["model"], _board(tmp_path, .5))
