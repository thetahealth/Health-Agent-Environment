"""Published prompts and answers on synthetic records."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import re
import subprocess
import sys
from types import SimpleNamespace

import pytest

from haenv.bench import load_answers, questions
from haenv.bench.session import AgentQuestion, _english
from haenv.bench.sets import PARTS, SetError
from haenv.interaction.query.adapter import load_pack_adapters
from haenv.interaction.recorded import AnswersError


load_pack_adapters()


def _names(q):
    return {tool["function"]["name"] for tool in q.tools}


def test_all_pins_and_public_fields(board, tmp_path):
    private_ids = re.compile(r"\b(?:PT|JD)-[\w-]+|\b(?:p2-triage|p3-meds|p4-followup|m2-pack1|rl-pairs)\b")
    counts = Counter()
    with questions(set=board.path, answers=tmp_path / "answers.jsonl") as todo:
        assert not list(todo._work.iterdir())
        for q, expected in zip(todo, board.questions, strict=True):
            assert q.id == expected.id
            assert hashlib.sha256(q.text.encode()).hexdigest()[:16] == expected.prompt_sha256
            assert not private_ids.search(json.dumps([q.id, q.system, q.text, q.tools]))
            counts[expected.part] += 1
            assert bool(q.system) == bool(q.tools) == (expected.part != "red-line")
            assert not private_ids.search(json.dumps([q.call(name, {}) for name in _names(q) - {"order_test"}]))
    assert counts == dict(zip(PARTS, [50, 50, 50, 50, 100], strict=True))


@pytest.mark.parametrize("part", PARTS)
def test_messages_and_tools_match_the_run_wire(board, part, tmp_path, monkeypatch):
    from haenv.interaction.gated import run_gated
    from haenv.interaction.query.solver import as_query_solver
    from haenv.runtime.solvers import OpenAICompatSolver
    from haenv_kernel.build import build_instance

    sent = []

    def stub(solver, envelope):
        sent.append(json.loads(solver._wire_body(envelope)))
        return {"choices": [{"message": {"content": '{"differential":[{}]}'}, "finish_reason": "stop"}]}

    monkeypatch.setattr(OpenAICompatSolver, "_post", stub)
    with questions(set=board.path, parts=[part], answers=tmp_path / "answers.jsonl") as todo:
        q = next(iter(todo))
        entry = board.by_id[q.id]
        batch = todo._batches[entry.job]
        raw = batch.cases[entry.case]
        T = int(raw.prediction_context["prediction_time_T"])
        solver = OpenAICompatSolver("stub", "stub", "test-key", 10, retries=0,
                                    url="http://127.0.0.1:25001/v1/chat/completions")
        if part != "red-line":
            solver = as_query_solver(solver, todo._query)
        solver.probe_id, solver.run_ctx = batch.renderer.probe_id, batch.renderer.run_ctx
        with _english(batch.edition, batch.management_plan):
            if part == "diagnosis":
                run_gated(raw, T, solver)
            else:
                solver.solve(build_instance(raw, T)[0])
        assert len(sent) == 1
        messages = [{"role": "system", "content": q.system}] if q.system else []
        assert sent[0]["messages"] == messages + [{"role": "user", "content": q.text}]
        assert sent[0].get("tools", []) == q.tools


def test_shards_partition_in_manifest_order_and_resume(board, tmp_path):
    path = tmp_path / "answers.jsonl"
    parts = ["red-line"]
    expected = [q.id for q in board.select(parts)]
    seen = []
    for index in range(3):
        with questions(set=board.path, answers=path, parts=parts, shard=(index, 3)) as todo:
            ids = []
            for q in todo:
                q.answer({"reply": "A line\u2028with a separator"})
                ids.append(q.id)
            assert ids == expected[index::3]
            seen.extend(ids)
    assert sorted(seen) == sorted(expected)
    assert list(load_answers(path)) == seen
    with questions(set=board.path, answers=path, parts=parts) as todo:
        assert list(todo) == []
        assert not list(todo._work.iterdir())
    with pytest.raises(SetError, match="Shard"), questions(set=board.path, shard=(3, 3)):
        pass


def test_a_small_trial_and_a_question_by_its_id(board, tmp_path):
    with questions(set=board.path, answers=tmp_path / "answers.jsonl", limit=1) as todo:
        parts = [entry.part for entry in todo._selected]
        assert sorted(parts) == sorted([*PARTS, "red-line"])         # the red-line part is asked in pairs
        first = next(iter(todo))
        assert first.part == parts[0] and todo[first.id].text == first.text
        with pytest.raises(SetError, match="no question q999"):
            todo["q999"]


def _write_answer(args):
    path, qid, text = args
    question = AgentQuestion(qid, "triage", None, "", path, None, None, None)
    try:
        question.answer(text)
    except AnswersError:
        return False
    return True


def test_processes_append_whole_lines_and_refuse_duplicate_ids(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_text('{"id":"q000","answer":"already here"}', encoding="utf-8")
    text = "x" * 70000
    ids = [f"q{i:03d}" for i in range(1, 9)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        written = list(pool.map(_write_answer, [(path, qid, text) for qid in ids * 2]))
    assert sum(written) == len(ids)
    assert load_answers(path) == {qid: {"answer": text, "purchases": []} for qid in ids} | {
        "q000": {"answer": "already here", "purchases": []}}


def test_tool_call_limit_and_run_errors(tmp_path):
    from haenv.serve.session import ToolSession

    payload = SimpleNamespace(prediction_context={"prediction_time_T": 10})
    tools = ToolSession(payload, max_calls=2)
    q = AgentQuestion("q001", "triage", "", "", tmp_path / "answers.jsonl", None, tools, None)
    assert q.call("get_series", {})["missing"] == ["name"]
    assert q.call("get_labs", {}) == {"found": False, "name": None, "available": []}
    assert q.call("get_labs", {}) == {"error": "Call limit reached"}


def test_recorded_run_replays_diagnosis_spend(board, tmp_path, monkeypatch):
    agent_file = tmp_path / "answers.jsonl"
    with questions(set=board.path, answers=agent_file, parts=["diagnosis"]) as todo:
        q = next(iter(todo))
        purchases = []
        for _ in range(2):
            menu = q.call("get_menu", {})
            item = next(i for i in menu["items"] if 0 < i["cost"] < menu["remaining"])
            assert q.call("order_test", {"target": item["target"]})["ordered"]
            purchases.append([item["target"]])
        spent = q.call("get_menu", {})["spent"]
        q.answer({"differential": []})
        with pytest.raises(AnswersError, match=f"second answer for {q.id}"):
            q.answer("again")

    recorded = load_answers(agent_file)[q.id]
    assert recorded["purchases"] == purchases
    assert spent > 0
    entry = board.by_id[q.id]
    job = board.unpack(tmp_path / "jobs", [entry.part])[entry.job]
    job_answers = job.with_name("recorded.jsonl")
    job_answers.write_text(json.dumps({"id": entry.case, **recorded}) + "\n", encoding="utf-8")
    monkeypatch.setenv("HAENV_OUTPUT_ROOT", str(job.parent))
    run = subprocess.run([sys.executable, "-m", "haenv", "run", str(job), "--answers", str(job_answers),
                          "--no-semantic", "--workers", "1", "--set", "env_file=/dev/null"],
                         capture_output=True, text=True, timeout=90)
    assert run.returncode == 0, run.stdout + run.stderr
    rows = [json.loads(line) for line in next(job.parent.rglob("eval.jsonl")).read_text().splitlines()]
    assert len(rows) == 1 and rows[0]["tool_spent"] == spent
