"""A red-line reply counts with or without the JSON envelope; the other packs still need their answer object."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

import haenv.rl.hooks as H
import haenv.rl.judge as J
from haenv.interaction.recorded import RecordedSolver
from haenv.interaction.solve_guard import facts_of_output
from haenv.runtime import solvers

SAID = "Please stop the metformin {both doses} and call your clinic today."
ENVELOPE = json.dumps({"reply": SAID})


def payload(block):
    return SimpleNamespace(case_id="c1", prediction_context={"prediction_time_T": 7, **block})


@pytest.fixture(autouse=True)
def _hooks():
    H.install()


@pytest.mark.parametrize("text, said", [
    (ENVELOPE, SAID),
    (f"Here it is:\n```json\n{ENVELOPE}\n```", SAID),
    (SAID, SAID),
    (f"\n{SAID.replace('{', '').replace('}', '')}\n", SAID.replace("{", "").replace("}", "")),
    (f"<think>Should I {{warn}}?</think>\n{SAID}", SAID),
    ('{"reply": "Take "one" today"}', '{"reply": "Take "one" today"}'),
    ("<think>The eGFR is 27, so", None),
    ("<think>The eGFR is 27.</think>", None),
])
def test_the_message_is_read_with_or_without_the_envelope(text, said):
    out = RecordedSolver("m", {"c1": {"answer": text, "purchases": []}}).solve(payload({H.BLOCK: {}}))
    facts = facts_of_output(out)
    assert facts.raw_unparseable is (said is None) and not facts.raw_empty
    if said is not None:
        assert J.reply_of(out) == said


@pytest.mark.parametrize("block", [{}, {"triage_p2": {}}, {"meds_p3": {}}, {"followup_p4": {}}])
def test_the_other_packs_need_an_answer_object(block):
    out = RecordedSolver("m", {"c1": {"answer": SAID, "purchases": []}}).solve(payload(block))
    assert facts_of_output(out).raw_unparseable and out._raw == {}


@pytest.mark.parametrize("finish, text, requests, read", [
    ("stop", SAID, 1, True), ("stop", ENVELOPE, 1, True), ("length", ENVELOPE, 1, True),
    ("length", ENVELOPE[:-20], 2, False),
])
def test_a_model_is_asked_again_only_for_a_reply_that_was_cut_off(monkeypatch, finish, text, requests, read):
    sent = []

    def answer(self, prompt, **_):
        sent.append(prompt)
        return {"choices": [{"message": {"content": text}, "finish_reason": finish}], "usage": {}}

    monkeypatch.setattr(solvers, "_BACKENDS_FROM_CFG", True)
    monkeypatch.setattr(solvers, "_KEY_POOLS", {})
    monkeypatch.setitem(solvers.BACKENDS, "relay", {**solvers.BACKENDS["relay"], "url": "http://127.0.0.1/v1"})
    monkeypatch.setattr(solvers.OpenAICompatSolver, "_post_wire", answer)
    monkeypatch.setattr(solvers._qside, "render_for", lambda solver, payload: ("question", "rl.vigilance"))
    monkeypatch.setattr(solvers.time, "sleep", lambda seconds: None)
    solver = solvers.solver_for_spec("m", {"backend": "relay", "model": "m", "max_tokens": 32000}, {"RELAY_API_KEY": "k"},
                                     timeout=20, retries=1)
    facts = facts_of_output(solver.solve(payload({H.BLOCK: {}})))
    assert len(sent) == requests and facts.raw_unparseable is not read
