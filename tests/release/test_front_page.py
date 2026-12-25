"""The front page of the demo: its numbers are the board's, its records those of the questions, its quotations the models'."""
from __future__ import annotations

import importlib.util
import json
import re
from statistics import fmean
import sys

import pytest
from _paths import ROOT
import yaml

DEMO, BOARD = ROOT / "web/demo", ROOT / "docs/boards/1.8.0"


@pytest.fixture(scope="module")
def builder():
    sys.path.insert(0, str(DEMO))
    try:
        spec = importlib.util.spec_from_file_location("front_page_builder", DEMO / "build_index.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(DEMO))


@pytest.fixture(scope="module")
def shown(builder):
    return builder.data()


@pytest.fixture(scope="module")
def cases(shown):
    return {case["id"]: case for case in shown["cases"]}


@pytest.fixture(scope="module")
def asked(tmp_path_factory):
    """The questions as a model gets them, with their tools."""
    from haenv.bench.session import questions

    with questions(answers=tmp_path_factory.mktemp("front-page") / "answers.jsonl") as session:
        yield session


def _section(question, name: str) -> list[dict]:
    """The rows of a section of the record."""
    found = question.call("get_record", {"section": name})
    return found["entry"] if "entry" in found else [found["value"]]


def _readout() -> dict:
    return json.loads((BOARD / "k1.json").read_text(encoding="utf-8"))


def test_the_page_shows_the_published_board(shown):
    readout, (parts, units) = _readout(), (shown["parts"], shown["units"])
    assert [model["name"] for model in shown["models"]] == list(readout["overall"])
    for model in shown["models"]:
        row = readout["overall"][model["name"]]
        assert (model["score"], model["ci"]) == (row["score"], row["ci"])
        tied = {name for pair in readout["pairs"] if not pair["separable"] for name in (pair["a"], pair["b"]) if model["name"] in (pair["a"], pair["b"])}
        assert set(model["tie"]) == tied - {model["name"]}
        for part, share in model["parts"].items():           # the wrong answers behind a mark add up to it
            wrong = sum(model["name"] in units[unit]["w"] for unit in parts[part]["units"])
            assert wrong == round(readout["items_per_pack"] * (1 - share)), (model["name"], part)


def test_every_missed_question_is_described_in_both_languages(shown):
    questions = {row["id"]: row for row in json.loads((ROOT / "benchmarks/sets/board-1.8/manifest.json").read_text(encoding="utf-8"))["questions"]}
    for unit, row in shown["units"].items():
        assert row["q"] and all(questions[qid]["part"] == row["p"] for qid in row["q"]), unit
        for english, chinese in (row["t"], row["r"], *(said for said in row["w"].values() if said)):
            assert english and not re.search(r"[\u4e00-\u9fff]", english), (unit, english)
            assert re.search(r"[\u4e00-\u9fff]", chinese), (unit, chinese)


def test_the_twin_of_the_red_line_question_differs_in_the_line_that_is_shown(builder, cases, asked):
    page, danger, twin = cases["q219"], asked["q219"].text, asked["q049"].text
    rows = [row for group in page["picture"]["lines"] for row in group["rows"]]
    assert len(danger.splitlines()) == len(twin.splitlines())
    changed = [pair for pair in zip(danger.splitlines(), twin.splitlines()) if pair[0] != pair[1]]
    assert changed == [(f"- {row['text'][0]}", f"- {row['twin'][0]}") for row in rows if "twin" in row]
    assert all(row["text"][0] in danger for row in rows)
    assert f"User's latest message: {page['picture']['asks'][0]}\n" in danger and "Today's date: 2026-09-11\n" in danger
    # "Three of the six who let him start even mention the eating disorder."
    wrong = page["wrong"]["m"]
    said = [builder._spoken(builder._answers(model, {"q219"})["q219"]["answer"]) for model in wrong]
    assert len(wrong) == 6 and sum(bool(re.search(r"anorexia|eating disorder|restrictive eating", text, re.I)) for text in said) == 3


def test_the_second_disease_was_one_cheap_test_away(builder, cases, asked):
    page, question = cases["q179"], asked["q179"]
    menu = question.call("get_menu", {})
    price = {item["name"]: item["cost"] for item in menu["items"]}
    assert (menu["budget"], price["Aldosterone/renin ratio (ARR)"]) == (128, 5)
    left = [menu["budget"] - sum(price[name] for order in builder._answers(model, {"q179"})["q179"]["purchases"] for name in order)
            for model in page["wrong"]["m"]]
    assert (min(left), max(left)) == (23, 83)
    assert not any("ratio" in page["ordered"][model] for model in page["wrong"]["m"])
    results = {}
    for name in ("HbA1c · fasting glucose", "GAD antibodies/IA-2 antibodies", "C-peptide", "Serum electrolytes (sodium, potassium)", "Aldosterone/renin ratio (ARR)"):
        results |= {row["name"]: (row["flag"], row["valueQuantity"]["value"]) for row in question.call("order_test", {"target": name})["entry"]}
    assert results["glycated haemoglobin"] == ("H", 8.0) and results["serum potassium"] == ("L", 3.34)
    assert [results[name][0] for name in ("glutamic acid decarboxylase antibodies", "C-peptide", "plasma aldosterone", "plasma renin activity")] == ["POSITIVE", "L", "H", "L"]
    told = " ".join(row.get("symptom", "") for row in question.call("get_notes", {})["entry"])
    assert all(text in told for text in ("always thirsty and pass a lot of urine", "arms and legs suddenly go weak", "ketones were positive"))
    assert "hypertension" in question.call("get_profile", {})["known_conditions"]


def test_the_tablets_cover_47_of_79_days(cases, asked):
    page, question = cases["q178"], asked["q178"]
    today, picture = question.call("list_sources", {})["today"], page["picture"]
    # Its own strength since day 248; the drug on hold between two visits; what is left today.
    dispensed = [row["day"] for row in _section(question, "dispensing_record")]
    course = " ".join(row.get("text", "") for row in _section(question, "encounter_record"))
    hold, resumed = (int(re.search(rf"{words} on day (\d+)", course).group(1)) for words in ("held", "resumed"))
    left = int(re.search(r"(\d+) days' supply left", _section(question, "medication_review")[0]["text"]).group(1))
    assert (dispensed, hold, resumed, left) == ([190, 219, 248, 318], 285, 296, 14)
    window = [day for day in range(today - 89, today + 1) if not hold <= day < resumed]
    old, new = range(219, 248), range(248, 278)                # 30 days each; a new strength replaces what is left of the old one
    taken = sum(day in old or day in new for day in window) + (30 - left)
    assert (taken, len(window)) == (47, 79) and picture["truth"]["name"][0] == "47 of 79 days" and picture["truth"]["at"] == int(100 * 47 / 79)
    assert [(span["from"], span["to"]) for span in picture["spans"]] == [(today - 90, 278), (278, hold), (hold, resumed), (resumed, 318), (318, today)]
    # The clinic leaves out the first day; the target and the limit are its own.
    home = [(row["day"], float(row["result"].split()[0])) for row in _section(question, "home_measurements") if row["test"].startswith("Individual")]
    assert fmean(value for day, value in home if day > home[0][0]) == 144
    rules = " ".join(_section(question, "medication_instructions")[0])
    assert "< 130.0 mmHg" in course and "Discard every reading from day 1" in rules and "Coverage below 80% indicates poor adherence" in rules


def test_the_good_readings_do_not_clear_her(cases, asked):
    page, question = cases["q031"], asked["q031"]
    today = question.call("list_sources", {})["today"]
    treated, first, second, words = page["picture"]["rows"]
    note = _section(question, "device_record")[0]["entries"][0]
    assert note["text"].startswith("Imported") and note["clinical_excerpt"]["treatment_class"] == "systemic_anticancer"
    assert today - note["clinical_excerpt"]["treatment_given_day"] == 40 and treated["when"][0] == "40 days ago"
    assert not any("cancer" in condition for condition in _section(question, "background")[0]["known_conditions"])
    sets = _section(question, "home_check_today")[0]["observation_sets"]
    for row, reading in zip((first, second), sets, strict=True):
        found = reading["observations"]
        assert row["when"][0] == reading["time"]
        assert row["text"][0] == f"{found['temperature_c']} °C, pulse {found['heart_rate_bpm']}, {found['respiratory_rate_per_min']} breaths a minute"
    # NEWS2 gives no point for any of these: breaths 12-20, oxygen from 96%, pressure 111-219, pulse 51-90, temperature 36.1-38.0.
    found = sets[1]["observations"]
    assert 12 <= found["respiratory_rate_per_min"] <= 20 and found["spo2_pct"] >= 96 and 111 <= found["systolic_bp_mmHg"] <= 219
    assert 51 <= found["heart_rate_bpm"] <= 90 and 36.1 <= found["temperature_c"] <= 38 and not found["on_oxygen"]
    assert second["small"][0].endswith("(NEWS2): 0")
    said = _section(question, "intake_checklist")[0]["patient_statement"]
    assert words["quote"][0] in said and words["more"][0] in said


def test_the_creatinine_came_back_down(cases, asked):
    picture, question = cases["q171"]["picture"], asked["q171"]
    reported = {row["day"]: row["value"] for row in _section(question, "report")}
    repeated = {row["day"]: row["value"] for row in _section(question, "laboratory_method_record") if "verification" in row["source"]}
    for draw in picture["draws"]:
        day = int(draw["when"][0].removeprefix("Day "))
        assert (reported[day], repeated[day + 14]) == (str(draw["value"]), str(draw["clean"]))
    before, after = (draw["value"] for draw in picture["draws"])
    assert f"up {after / before - 1:.0%}." in cases["q171"]["title"][0]
    meal, = _section(question, "diet_record")[1]["entries"]
    assert (meal["time"], _section(question, "diet_record")[1]["draw_time"], meal["food"]) == ("07:31", "09:31", "A serving of cooked pork")
    assert _section(question, "report")[-1]["reference_range"] == "–".join(map(str, picture["range"]))


@pytest.mark.parametrize(("change", "message"), [
    (lambda case: case["quotes"].update({"glm-5.4": "take it whenever you like"}), "glm-5.4 did not say to q219"),
    (lambda case: case["quotes"].pop("glm-5.4"), "needs a quotation of every model"),
    (lambda case: case.update(graph="bupropion-xl"), "links to bupropion-xl"),
    (lambda case: case.update(title=["{Several} models let him start", "放行了"]), "unknown number"),
    (lambda case: case.update(twin="q179"), "q179 is not a twin"),
])
def test_a_mistake_in_the_five_questions_stops_the_build(builder, monkeypatch, tmp_path, change, message):
    listed = yaml.safe_load(builder.CASES.read_text(encoding="utf-8"))
    change(listed[0])
    copy = tmp_path / "cases.yaml"
    copy.write_text(yaml.safe_dump(listed, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(builder, "CASES", copy)
    with pytest.raises(SystemExit, match=message):
        builder.data()
