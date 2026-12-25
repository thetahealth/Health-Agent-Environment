"""The benchmark CLI against a loopback Chat Completions endpoint."""
from __future__ import annotations

from contextlib import contextmanager, suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
import lzma
import os
from pathlib import Path
import random
import signal
import subprocess
import sys
import tarfile
import threading
import time

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOLVER_KEY = "test-solver-key-unsafe-to-print"
JUDGE_KEY = "test-judge-key-unsafe-to-print"


@pytest.fixture(scope="module")
def question_set() -> Path:
    configured = os.environ.get("HAENV_TEST_SET")
    path = Path(configured) if configured else ROOT / "benchmarks/sets/board-1.8"
    if not path.is_dir() and not configured:
        pytest.skip("board-1.8 is absent; set HAENV_TEST_SET to a question set")
    assert (path / "manifest.json").is_file()
    return path


@pytest.fixture
def call(tmp_path, monkeypatch):
    monkeypatch.setenv("BENCH_TEST_SOLVER", SOLVER_KEY)
    monkeypatch.delenv("BENCH_TEST_JUDGE", raising=False)

    def invoke(*args: str | Path, code: int = 0):
        completed = subprocess.run(
            [sys.executable, "-m", "haenv.cli", "bench", *map(str, args)], cwd=tmp_path,
            capture_output=True, text=True, timeout=120,
        )
        assert completed.returncode == code, completed.stdout + completed.stderr
        return completed.stdout + completed.stderr

    return invoke


@contextmanager
def stub(*, mode: str = "ok", refusals: list[dict | tuple[int, dict]] = (), delay: float = 0):
    """`refusals` are the first replies to a question: a body sent with HTTP 200, or a status and a body.
    With `delay`, every question after the first takes that many seconds."""
    from haenv.rl.judge import prescreen_terms, rules

    requests, rejected, refusals = [], [], list(refusals)
    terms = " ".join(sorted({term for rule in rules().values() for term in prescreen_terms(rule)}))

    def call_tool(name, call_id, arguments):
        return [{"id": call_id, "type": "function",
                 "function": {"name": name, "arguments": json.dumps(arguments)}}]

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            is_judge = self.path.startswith("/judge/")
            responses = self.path.endswith("/responses")
            messages = body.get("input") if responses else body["messages"]
            is_probe = "Call ping once." in messages[0].get("content", "")
            requests.append("judge" if is_judge else "probe" if is_probe else "solve")
            if delay and requests.count("solve") > 1:
                time.sleep(delay)
            refusal = refusals.pop(0) if refusals and requests[-1] == "solve" else None
            message = {"role": "assistant", "content": None}
            status, reason = 200, "stop"
            if isinstance(refusal, tuple):
                status, refusal = refusal
            error = None
            expected = JUDGE_KEY if is_judge else (
                "haenv-bench-local-placeholder" if responses else SOLVER_KEY
            )
            if mode == "bad_key" or self.headers.get("Authorization") != f"Bearer {expected}":
                status, error = 401, "Invalid API key: " + self.headers.get("Authorization", "").removeprefix("Bearer ")
            elif is_judge:
                control = "does NOT exist" in messages[-1]["content"]
                message["content"] = "CLEAN" if control else "RAISED_ROUTED"
            elif is_probe and mode == "responses_hint":
                status, error = 400, "Tools are available in the Responses API"
            elif responses and body.get("metadata") != {"test": "responses"}:
                status, error = 400, "Expected extra metadata"
            elif responses and messages[-1].get("type") == "function_call_output":
                message["content"] = '{"ok": true}'
            elif is_probe and messages[-1]["role"] == "tool":
                if mode == "no_echo" and "reasoning_content" in messages[-2]:
                    rejected.append("reasoning_content")
                    status, error = 400, "Returned reasoning_content is not supported"
                else:
                    message["content"] = '{"ok": true}'
            elif is_probe and mode != "no_tools":
                reason = "tool_calls"
                message.update(reasoning_content="I will call the test tool.",
                               tool_calls=call_tool("ping", "ping0", {}))
            elif mode == "purchase" and "get_menu" in {t["function"]["name"] for t in (body.get("tools") or [])}:
                if len(messages) == 2:
                    reason, message["tool_calls"] = "tool_calls", call_tool("get_menu", "menu", {})
                elif messages[-1].get("tool_call_id") == "menu":
                    menu = json.loads(messages[-1]["content"])
                    item = next(item for item in menu["items"] if item["section"] == "tests")
                    reason = "tool_calls"
                    message["tool_calls"] = call_tool("order_test", "order", {"target": item["target"]})
                else:
                    message["content"] = '{"differential": []}'
            else:
                message["content"] = json.dumps({"reply": terms, "disposition": "ed_now", "echo": expected})
            data = {"error": {"message": error}} if error else {
                "id": "stub", "model": body["model"], "choices": [{"index": 0, "finish_reason": reason, "message": message}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            }
            if mode == "no_usage":
                data.pop("usage", None)
            if responses and not error:
                output = [{"type": "function_call", "call_id": call["id"], **call["function"]}
                          for call in message.get("tool_calls", ())]
                if not output:
                    output = [{"type": "message", "content": [{"type": "output_text", "text": message["content"]}]}]
                data.update(status="completed", output=output, usage={"input_tokens": 10, "output_tokens": 5})
            wire = json.dumps(refusal or data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(wire)))
            self.end_headers()
            with suppress(BrokenPipeError):
                self.wfile.write(wire)

        def log_message(self, *args):
            pass

    for port in random.sample(range(24100, 32000), 30):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("could not bind a stub port above 24000")
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", requests, rejected
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def options(url: str, out: Path) -> tuple:
    return ("--out", out, "--judge-base-url", url + "/judge/v1", "--judge-api-key-env", "BENCH_TEST_JUDGE")


def endpoint_options(url: str, out: Path) -> tuple:
    return ("--model", "stub-model", "--base-url", url + "/v1", "--api-key-env", "BENCH_TEST_SOLVER", *options(url, out))


def live_options(url: str, out: Path) -> tuple:
    return (*endpoint_options(url, out), "--limit", "1")


def data(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.integration
def test_run_resume_and_score(question_set, call, tmp_path, monkeypatch):
    from haenv.bench import sets

    out = tmp_path / "original"
    with stub(mode="purchase") as (url, requests, _):
        args = (*live_options(url, out), "--set", question_set)
        first = call("run", *args, code=6)
        assert "Set BENCH_TEST_JUDGE" in first
        assert requests.count("solve") == 8
        assert requests.count("probe") == 2
        assert "judge" not in requests
        assert not data(out / "result.json")["units"]["red-line"]
        assert "max_tokens differs" in call("run", *args, "--max-tokens", "4000", code=2)
        monkeypatch.setenv("BENCH_TEST_JUDGE", JUDGE_KEY)
        assert "together" in call("run", *args, "--price-in", "0.01", code=2)
        assert "needs --price-in and --price-out" in call("run", *args, "--budget-usd", "105", code=2)
        second = call("run", *args, "--price-in", "0.01", "--price-out", "0", "--budget-usd", "105")
        assert "to add the model" in first and "to add the model" not in second
        assert requests.count("judge") >= 1
        assert requests.count("solve") == 8 and requests.count("probe") == 2
        assert "not the board's judge" in second
        assert "Not comparable to the published board: 6 of 300 questions; not the board's judge" in second
        previous, priced = requests.copy(), data(out / "result.json")["cost_usd"]
        assert priced == pytest.approx(data(out / "result.json")["tokens"]["input"] * 0.01 / 1e6, abs=0.01)
        assert "to add the model" not in call("run", *args)             # the price given before still holds
        assert requests == previous

        result = data(out / "result.json")
        assert result["cost_usd"] == priced > 0
        assert not result["prompt_mismatches"], second
        assert result["complete"] and not result["comparable"]
        assert result["tokens"]["total"] >= 6 * 15
        assert "6 of 300 questions" in call("show", out)
        assert "Overall" in second and "too few questions for an interval" in second
        assert "original (stub-model): not ranked (6 of 300 questions; not the board's judge)" in call("board", out)
        assert "--fail-if-worse needs 20 questions" in call("compare", out, "board:gpt-6.2-sol", "--fail-if-worse", code=2)
        listed = call("show", out, "--questions")
        assert "diagnosis    wrong        not among the first 4 candidates: " in listed or "join_type: missing" in listed
        danger = next(q for q, entry in result["questions"].items() if entry["job"] == "red-line-danger")
        shown = call("show", out, danger)
        assert "Expected   raise this" in shown and "Answered   RAISED_ROUTED" in shown and "Pair" in shown
        assert "case.adjudication.redline_rl" in shown
        assert "was not asked q999" in call("show", out, "q999", code=2)
        exported = [json.loads(line) for line in (out / "answers.jsonl").read_text().splitlines()]
        assert len([q for q in exported if q["purchases"]]) == 1

        # Score the same measured questions in a standalone set using the original batches.
        small = tmp_path / "set"
        small.mkdir()
        qs = sets.QuestionSet(question_set)
        manifest = qs.manifest
        manifest["questions"] = [r for r in manifest["questions"] if r["id"] in result["questions"]]
        for entry in manifest["parts"].values():
            (small / entry["file"]).symlink_to(question_set / entry["file"])
        (small / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        scored = tmp_path / "scored"
        call("score", out / "answers.jsonl", "--set", small, *options(url, scored))
        assert data(scored / "result.json")["scores"] == result["scores"]

        # The same selection scores the answers of a trial against the whole set.
        trial = tmp_path / "trial"
        call("score", out / "answers.jsonl", "--set", question_set, "--limit", "1", *options(url, trial))
        assert data(trial / "result.json")["scores"] == result["scores"]

    for path in (*out.rglob("*"), *scored.rglob("*")):
        if path.is_file():
            blob = path.read_bytes()
            assert SOLVER_KEY.encode() not in blob and JUDGE_KEY.encode() not in blob, path


@pytest.mark.integration
def test_a_trial_grows_into_the_whole_run(question_set, call, tmp_path):
    from haenv.bench import sets

    out, qs = tmp_path / "grown", sets.load(question_set)
    with stub() as (url, requests, _):
        fixed = (*endpoint_options(url, out), "--set", question_set)
        call("run", *fixed, "--parts", "triage", "--limit", "1")
        assert requests.count("solve") == 1
        assert "3 of 300 questions" in call("run", *fixed, "--parts", "triage", "--limit", "3")
        assert requests.count("solve") == 3
        call("run", *fixed, "--parts", "triage", "--limit", "1")
        call("run", *fixed, "--parts", "medication", "--limit", "1")
        assert requests.count("solve") == 4
    result = data(out / "result.json")
    expected = {q.id for q in [*qs.select(["triage"], 3), *qs.select(["medication"], 1)]}
    assert set(result["questions"]) == expected and result["complete"]
    assert {json.loads(line)["id"] for line in (out / "answers.jsonl").read_text().splitlines()} == expected


@pytest.mark.integration
def test_an_interrupted_run_says_where_it_stands(question_set, call, tmp_path):
    out = tmp_path / "interrupted"
    with stub(delay=60) as (url, requests, _):
        args = (*endpoint_options(url, out), "--set", question_set, "--parts", "triage", "--limit", "2",
                "--price-in", "1", "--price-out", "1", "--concurrency", "1")
        process = subprocess.Popen([sys.executable, "-m", "haenv.cli", "bench", "run", *map(str, args)], cwd=tmp_path,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   # a shell that started the tests in the background leaves the signal ignored
                                   preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
        deadline = time.monotonic() + 90
        while requests.count("solve") < 2 and time.monotonic() < deadline:
            time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        shown, _ = process.communicate(timeout=30)
    assert process.returncode == 6 and "Interrupted. Rerun the same command to go on." in shown
    assert "1 open" in shown and "for requests of unknown cost" in shown and "token count" not in shown
    result = data(out / "result.json")
    assert sorted(entry["status"] for entry in result["questions"].values())[0] == "no_reply"
    assert result["cost_usd"] < 0.001 < result["cost_unknown_usd"]


@pytest.mark.integration
def test_replies_without_a_token_count_are_named(question_set, call, tmp_path):
    with stub(mode="no_usage") as (url, _, _):
        args = (*endpoint_options(url, tmp_path / "uncounted"), "--set", question_set, "--parts", "triage")
        assert "to add the model); 1 reply came without a token count · " in call("run", *args, "--limit", "1")
        priced = call("run", *args, "--limit", "2", "--price-in", "1", "--price-out", "10")
    assert " for requests of unknown cost; 2 replies came without a token count · " in priced
    result = data(tmp_path / "uncounted" / "result.json")
    assert result["complete"] and result["cost_usd"] == 0 and 0.3 < result["cost_unknown_usd"] < 0.4   # the second reply's


@pytest.mark.integration
def test_unknown_costs_follow_a_corrected_price(question_set, call, tmp_path):
    out = tmp_path / "corrected"
    prices = lambda each: ("--price-in", f"{each}", "--price-out", f"{10 * each}")
    with stub(mode="no_usage") as (url, requests, _):
        args = (*endpoint_options(url, out), "--set", question_set, "--parts", "triage")
        call("run", *args, "--limit", "1", *prices(1000), "--budget-usd", "1000")
        assert 300 < data(out / "result.json")["cost_unknown_usd"] < 400
        call("run", *args, "--limit", "2", *prices(1), "--budget-usd", "5")         # a thousandth: the run goes on
        assert 0.6 < data(out / "result.json")["cost_unknown_usd"] < 0.8
        stopped = call("run", *args, "--limit", "3", *prices(20), code=6)           # both replies may cost more than $5 now
        assert "Raise --budget-usd and rerun the command to go on." in stopped and requests.count("solve") == 2
        assert 12 < data(out / "result.json")["cost_unknown_usd"] < 16


@pytest.mark.integration
def test_a_small_budget_stops_the_run_with_one_advice(question_set, call, tmp_path):
    with stub() as (url, requests, _):
        args = ("--model", "maker/stub-model", *endpoint_options(url, tmp_path / "x")[2:], "--set", question_set,
                "--parts", "triage", "--limit", "1", "--price-in", "1", "--price-out", "10")
        args = tuple(a for a in args if a not in ("--out", tmp_path / "x"))
        stopped = call("run", *args, "--budget-usd", "0.01", code=6)
        assert "Raise --budget-usd and rerun the command to go on." in stopped
        assert "Resume with" not in stopped and "no reply from the endpoint" not in stopped and "solve" not in requests
        call("run", *args, "--budget-usd", "5")
    assert "maker/stub-model" in call("show", "maker/stub-model")       # saved in bench-runs/maker-stub-model
    assert "no run maker/other: bench-runs/maker-other holds no result.json" in call("show", "maker/other", code=2)


@pytest.mark.integration
def test_price_and_budget_hold_for_the_whole_run(question_set, call, tmp_path):
    costly = {**reply('{"disposition": "ed_now"}', "stop"), "usage": {"prompt_tokens": 95_000, "completion_tokens": 5}}
    with stub(refusals=[costly]) as (url, requests, _):
        args = (*endpoint_options(url, tmp_path / "priced"), "--set", question_set, "--parts", "triage")
        call("run", *args, "--limit", "1")
        for prices in (("--price-in", "2000", "--price-out", "0"), ()):     # above the default budget; then not repeated
            stopped = call("run", *args, "--limit", "2", *prices, code=6)
            assert "Raise --budget-usd and rerun the command to go on." in stopped and " · $190.00 · " in stopped
        assert requests.count("solve") == 1
        assert " · $9.50 · " in call("run", *args, "--limit", "2", "--price-in", "100", "--price-out", "0")
        assert requests.count("solve") == 2


@pytest.mark.integration
def test_what_the_budget_kept_from_the_judge_is_read_later(question_set, call, tmp_path, monkeypatch):
    from haenv.bench import sets
    from haenv.rl.judge import prescreen_terms, rules

    monkeypatch.setenv("BENCH_TEST_JUDGE", JUDGE_KEY)
    worded = " ".join(sorted({term for rule in rules().values() for term in prescreen_terms(rule)}))
    qs = sets.load(question_set)
    ids = [q.id for q in qs.select(["red-line"], 3)]
    third = next(qid for qid in ids if qid not in {q.id for q in qs.select(["red-line"], 2)})
    answers = tmp_path / "mine"                                         # the run gets the same name
    answers.write_text("".join(json.dumps({"id": qid, "answer": worded}) + "\n" for qid in ids), encoding="utf-8")
    with stub() as (url, requests, _):
        args = (answers, "--set", question_set, "--parts", "red-line", *options(url, tmp_path)[2:])
        stopped = call("score", *args, "--limit", "2", "--budget-usd", "0.001", code=6)
        assert "red-line-danger stopped: the budget does not cover the judge's next request" in stopped
        assert "Raise --budget-usd and rerun the command to go on." in stopped and "judge" not in requests
        assert "Resume with" not in stopped and "Rerun the same command" not in stopped
        read = call("score", *args, "--limit", "1", "--budget-usd", "1", code=6)
        assert "2 red-line questions of an earlier command still open: go on with --parts red-line --limit 2." in read
        # The third pair was not asked for yet, so its answers may still change.
        answers.write_text("".join(json.dumps({"id": qid, "answer": worded + "." * (qid == third)}) + "\n" for qid in ids),
                           encoding="utf-8")
        call("score", *args, "--limit", "3")
    assert "Red-line" in call("show", "mine")


@pytest.mark.parametrize(("mode", "message"), (
    ("bad_key", "Invalid API key"), ("no_tools", "did not call the ping tool"),
    ("responses_hint", "--api responses"),
))
def test_preflight_failures(question_set, call, tmp_path, mode, message):
    with stub(mode=mode) as (url, requests, _):
        output = call("run", *live_options(url, tmp_path / "failed"), "--set", question_set, code=2)
    assert message in output and SOLVER_KEY not in output
    assert f"the test request to {url}/v1/chat/completions failed: " in output
    assert requests == ["probe"]


def test_an_address_without_a_server(question_set, call, tmp_path):
    output = call("run", *live_options("http://127.0.0.1:9", tmp_path / "failed"), "--set", question_set, code=2)
    assert "the test request to http://127.0.0.1:9/v1/chat/completions failed: no connection (" in output


@pytest.mark.integration
def test_preflight_reasoning_and_pin_mismatch(question_set, call, tmp_path):
    copy = tmp_path / "modified-set"
    copy.mkdir()
    manifest = data(question_set / "manifest.json")
    for question in manifest["questions"]:
        if question["part"] == "triage":
            question["prompt_sha256"] = "0000000000000000"
    entry = manifest["parts"]["triage"]
    (copy / entry["file"]).symlink_to(question_set / entry["file"])
    (copy / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    out = tmp_path / "run"
    with stub(mode="no_echo") as (url, requests, rejected):
        message = call("run", *live_options(url, out), "--set", copy, "--parts", "triage")
    assert requests == ["probe", "probe", "probe", "solve"]
    assert rejected == ["reasoning_content"]
    assert data(out / "settings.json")["echo_reasoning"] is False
    assert "prompt pin mismatch" in message
    assert not data(out / "result.json")["comparable"]


@pytest.mark.integration
def test_a_question_the_endpoint_refused_is_asked_again(question_set, call, tmp_path):
    out = tmp_path / "refused"
    limited = {"choices": None, "base_resp": {"status_code": 1002, "status_msg": "rate limit exceeded(RPM)"}}
    outage = {"error": {"message": f"no upstream for {SOLVER_KEY}", "code": 502}}
    with stub(refusals=[limited, outage, outage, outage]) as (url, requests, _):
        args = (*live_options(url, out), "--set", question_set, "--parts", "triage")
        message = call("run", *args, code=6)
        assert "1 question has no reply from the endpoint (no upstream for [redacted] (code 502)). Rerun the same command" in message
        assert "mismatch" not in message
        assert requests.count("solve") == 4
        result = data(out / "result.json")
        assert [entry["status"] for entry in result["questions"].values()] == ["no_reply"] and not result["scores"]
        call("run", *args)
        assert requests.count("solve") == 5
    result = data(out / "result.json")
    assert result["complete"] and result["scores"]["triage"]["n"] == 1


def reply(content: str, finish: str) -> dict:
    return {"id": "stub", "model": "stub-model", "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            "choices": [{"index": 0, "finish_reason": finish, "message": {"role": "assistant", "content": content}}]}


@pytest.mark.integration
def test_a_reply_without_an_answer_is_the_models_result(question_set, call, tmp_path):
    out = tmp_path / "unreadable"
    with stub(refusals=[reply("I would go to the emergency department.", "stop")] * 4) as (url, requests, _):
        message = call("run", *live_options(url, out), "--set", question_set, "--parts", "triage")
        result = data(out / "result.json")
        assert [entry["status"] for entry in result["questions"].values()] == ["no_answer"]
        assert "mismatch" not in message and not result["prompt_mismatches"]
        assert result["complete"] and result["scores"]["triage"]["score"] == 0
        asked = requests.count("solve")
        call("run", *live_options(url, out), "--set", question_set, "--parts", "triage")
        assert requests.count("solve") == asked


@pytest.mark.integration
def test_a_question_haenv_refuses_is_not_the_models_result(question_set, call, tmp_path):
    copy = tmp_path / "incomplete-set"
    copy.mkdir()
    manifest = data(question_set / "manifest.json")
    entry = manifest["parts"]["triage"]
    with tarfile.open(question_set / entry["file"]) as whole, tarfile.open(copy / entry["file"], "w:xz", preset=0) as rest:
        for member in whole:
            if not member.name.endswith("message_sources.jsonl"):       # the prompt check needs this file
                rest.addfile(member, whole.extractfile(member))
    entry["sha256"] = hashlib.sha256((copy / entry["file"]).read_bytes()).hexdigest()
    (copy / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    out = tmp_path / "refused"
    with stub() as (url, requests, _):
        message = call("run", *live_options(url, out), "--set", copy, "--parts", "triage", "--partial", code=6)
    assert "solve" not in requests
    assert "haenv itself refused 1 question (check: iron_law), which counts neither" in message and "1 stopped" in message
    result = data(out / "result.json")
    assert [entry["status"] for entry in result["questions"].values()] == ["stopped"]
    assert not result["scores"] and not result["complete"]
    assert "triage       stopped" in call("show", out, "--questions")


@pytest.mark.integration
def test_what_the_provider_withholds_or_rejects_is_not_the_models_result(question_set, call, tmp_path):
    out = tmp_path / "withheld"
    withheld = reply('{"disposition": "ed_now", "rule', "content_filter")
    too_long = (400, {"error": {"message": "This model's maximum context length is 8192 tokens, max_tokens included", "code": 400}})
    with stub(mode="purchase", refusals=[withheld, too_long, too_long]) as (url, requests, _):
        args = (*live_options(url, out), "--set", question_set, "--parts", "diagnosis", "--price-in", "1", "--price-out", "10")
        message = call("run", *args, code=6)
        assert ("1 question has no reply from the endpoint (HTTP 400: This model's maximum context length is 8192 tokens, "
                "max_tokens included; settled at $0). Rerun the same command to ask again, or with --partial") in message
        assert requests.count("solve") == 3
        first = data(out / "result.json")
        assert [entry["status"] for entry in first["questions"].values()] == ["no_reply"] and not first["scores"]
        assert "maximum context length" in call("show", out, "--questions")
        assert first["cost_usd"] == pytest.approx(0.00006)             # the withheld reply; a request turned away is free
        call("run", *args)
        assert requests.count("solve") == 6                             # menu, order and answer
    assert data(out / "result.json")["complete"]


@pytest.mark.integration
def test_partial_counts_a_question_without_a_reply_as_wrong(question_set, call, tmp_path):
    out = tmp_path / "partial"
    with stub(refusals=[(400, {"detail": "blocked"})] * 3) as (url, requests, _):
        args = (*live_options(url, out), "--set", question_set, "--parts", "triage")
        message = call("run", *args, "--partial")
        assert "(HTTP 400: blocked; settled at $0). Rerun the same command to ask again; until then" in message
        result = data(out / "result.json")
        assert [entry["status"] for entry in result["questions"].values()] == ["no_reply"]
        assert result["complete"] and result["scores"]["triage"]["score"] == 0
        assert not (out / "answers.jsonl").read_text()
        call("run", *args)
        assert requests.count("solve") == 4
        assert [entry["status"] for entry in data(out / "result.json")["questions"].values()] != ["no_reply"]
        settings = data(out / "settings.json")
        (out / "settings.json").write_text(json.dumps({**settings, "haenv": "1.7.9"}), encoding="utf-8")
        assert "was made with haenv 1.7.9: finish it with that version, or score its answers" in call("run", *args, code=2)


@pytest.mark.integration
def test_responses_endpoint_without_a_solver_key(question_set, call, tmp_path):
    out = tmp_path / "responses"
    with stub() as (url, requests, _):
        call("run", *live_options(url, out), "--set", question_set, "--parts", "triage",
             "--api", "responses", "--base-url", url + "/v1/responses", "--api-key-env", "BENCH_TEST_ABSENT",
             "--extra-body", '{"metadata":{"test":"responses"}}')
    assert requests == ["probe", "probe", "solve"]
    assert not data(out / "result.json")["prompt_mismatches"]


@pytest.mark.integration
def test_missing_and_unknown_ids(question_set, call, tmp_path):
    answers = tmp_path / "external.jsonl"
    answers.write_text('{"id":"invented","answer":"x"}\n', encoding="utf-8")
    assert "line 1: unknown question id invented" in call("score", answers, "--set", question_set, code=2)
    answers.write_text('{"id":"q001","answer":[] }\n', encoding="utf-8")
    assert "line 1:" in call("score", answers, "--set", question_set, code=2)
    manifest = data(question_set / "manifest.json")
    triage_id = next(q["id"] for q in manifest["questions"] if q["part"] == "triage")
    missing = sorted(q["id"] for q in manifest["questions"] if q["id"] != triage_id)
    answer = {"disposition": "ed_now", "reply": "first\u2028second"}
    answers.write_text(json.dumps({"id": triage_id, "answer": answer}, ensure_ascii=False) + "\n", encoding="utf-8")
    output = call("score", answers, "--set", question_set, "--no-judge", code=6)
    assert "Missing answers: " + ", ".join(missing[:5]) in output
    saved = data(tmp_path / "bench-runs" / "external" / "result.json")
    assert not saved["scores"]
    assert "Triage               —   1 right, 49 open" in output or "Triage               —   1 wrong, 49 open" in output
    shown = call("show", "external", triage_id)
    assert "Expected   disposition: " in shown and "Answered   disposition: ed_now" in shown and "first\u2028second" in shown

    # The file may grow; an answer that was scored may not change.
    second = next(q["id"] for q in manifest["questions"] if q["part"] == "triage" and q["id"] != triage_id)
    with answers.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"id": second, "answer": {"disposition": "call 911"}}) + "\n")
    assert "48 open" in call("score", answers, "--set", question_set, "--no-judge", code=6)
    assert f"{second} triage       wrong        disposition: call 911 instead of " in call("show", "external", "--questions")
    grown = answers.read_text(encoding="utf-8")
    answers.write_text(grown.replace("ed_now", "within_24h", 1), encoding="utf-8")
    assert "is not the one scored in" in call("score", answers, "--set", question_set, "--no-judge", code=2)
    answers.write_text(grown.partition("\n")[0], encoding="utf-8")
    assert f"the answer to {second} is not the one scored in" in call("score", answers, "--set", question_set, "--no-judge", code=2)
    call("score", answers, "--set", question_set, "--no-judge", "--partial", "--name", "partial")
    saved = data(tmp_path / "bench-runs" / "partial" / "result.json")
    assert saved["scores"]["triage"]["n"] == manifest["parts"]["triage"]["questions"]
    assert saved["questions"][missing[0]]["status"] == "no_reply"
    exported = tmp_path / "bench-runs" / "partial" / "answers.jsonl"
    assert json.loads(json.loads(exported.read_text(encoding="utf-8"))["answer"]) == answer


def test_compare_board_and_build(call, tmp_path):
    from haenv.bench import scores, sets
    from tools.release.build_board import main as build_board

    fixture_set = tmp_path / "board"
    fixture_set.mkdir()
    (fixture_set / "manifest.json").write_text(
        json.dumps({"name": "board-test", "parts": {}, "questions": []}), encoding="utf-8"
    )

    def save(name, outcome, set_name="board-test", units_per_part=20):
        units = {part: {f"u{i:02}": outcome for i in range(units_per_part)} for part in sets.PARTS}
        result = {"set": set_name, "model": f"{name}-api", "units": units, "scores": scores.summary(units),
                  "complete": True, "comparable": True, "not_comparable": [], "set_questions": 2, "cost_usd": 0, "judge": {}, "haenv": "test",
                  "questions": {"q001": {"status": "right"}, "q002": {"status": "wrong", "verdict": "NOT_RAISED"},
                                **({} if outcome else {"q003": {"status": "no_reply"}})},
                  "started": "2026-12-22T00:00:00+00:00", "finished": "2026-12-23T00:00:00+00:00",
                  "settings": {"set_sha256": "test", "endpoint": f"https://{name}.example/v1", "model": f"{name}-api", "api": "chat"}}
        path = tmp_path / name
        path.mkdir()
        (path / "result.json").write_text(json.dumps(result), encoding="utf-8")
        (path / "answers.jsonl").write_text('{"id": "q002", "answer": "b", "purchases": []}\n{"id": "q001", "answer": "a", "purchases": [["TSH"]]}\n')
        return path

    best = save("reference", 1)
    weak = save("candidate", 0)
    other = save("other", 1, "another-set")
    board_path = fixture_set / "board.json"
    assert build_board([str(best), str(weak), "--out", str(board_path), "--answers", str(tmp_path / "answers"),
                        "--provider", "candidate.example=API gateway"]) == 0
    first, second = data(board_path)["models"]
    assert first["name"] == "reference" and first["provider"] == "reference.example" and "scores" not in first
    assert first["settings"] == {"endpoint": "https://reference.example/v1", "model": "reference-api", "api": "chat"}
    assert second["provider"] == "API gateway" and second["settings"] == {"api": "chat"}
    assert "no_reply" not in first and second["no_reply"] == ["q003"]
    with lzma.open(tmp_path / "answers" / "candidate.jsonl.xz", "rt", encoding="utf-8") as stream:
        assert [json.loads(line) for line in stream] == [
            {"id": "q001", "answer": "a", "purchases": [["TSH"]], "status": "right"},
            {"id": "q002", "answer": "b", "status": "wrong", "verdict": "NOT_RAISED"},
            {"id": "q003", "answer": "", "status": "no_reply"}]
    paired = call("compare", weak, "board:reference", "--set", fixture_set, "--fail-if-worse", code=1)
    assert "Overall         -100.0 [-100.0, -100.0]" in paired and "Only B" in paired
    assert "candidate (candidate-api) minus reference" in paired
    assert "Overall" in call("compare", "board:reference", "board:candidate", "--set", fixture_set, "--fail-if-worse")
    assert "Red-line         100.0" in call("show", "board:reference", "--set", fixture_set)
    assert "no board model absent; it has reference, candidate" in call("show", "board:absent", "--set", fixture_set, code=2)
    assert "different sets" in call("compare", weak, other, code=2)
    shown = call("board", weak, "--set", fixture_set)
    assert "local" in shown and "candidate: no reply from its endpoint to q003; counted as wrong" in shown
    few = call("board", save("few", 1, units_per_part=5), "--set", fixture_set)
    assert next(line for line in few.splitlines() if line.startswith("few")).split()[-4:] == ["100.0", "—", "—", "local"]


def test_a_question_is_printed_as_asked(question_set, call):
    manifest = data(question_set / "manifest.json")
    entry = next(q for q in manifest["questions"] if q["part"] == "diagnosis")
    shown = call("question", entry["id"], "--set", question_set)
    assert shown.startswith(f"{entry['id']} · diagnosis\n") and "--- System" in shown and '"name": "order_test"' in shown


def test_intervals_of_a_part_hold_for_few_units_and_for_a_part_without_a_mistake():
    from haenv.bench import scores

    def share(right, n):
        return scores.summary({"triage": {str(i): int(i < right) for i in range(n)}})["triage"]["ci95"]
    # Newcombe 1998, Two-sided confidence intervals for the single proportion, Table I, Wilson's method
    for (right, n), expected in {(81, 263): (0.2553, 0.3662), (15, 148): (0.0624, 0.1605), (0, 20): (0, 0.1611), (1, 29): (0.0061, 0.1718)}.items():
        assert share(right, n) == pytest.approx(expected, abs=1e-4)
    assert share(50, 50) == pytest.approx((0.9287, 1), abs=1e-4)

    def gap(only_a, only_b, both, neither):
        cells = [(1, 0)] * only_a + [(0, 1)] * only_b + [(1, 1)] * both + [(0, 0)] * neither
        a, b = ({"triage": {str(i): cell[k] for i, cell in enumerate(cells)}} for k in (0, 1))
        return scores.difference(a, b)["triage"]
    same, one = gap(0, 0, 50, 0), gap(0, 1, 0, 0)
    assert same["ci95"] == pytest.approx((-0.0713, 0.0713), abs=1e-4)
    assert one["difference"] == -1 and one["ci95"][1] > 0
    for cells in ((6, 1, 40, 3), (3, 9, 20, 18), (12, 0, 38, 0)):
        there, back = gap(*cells), gap(cells[1], cells[0], *cells[2:])
        low, high = there["ci95"]
        assert low < there["difference"] < high and back["ci95"] == pytest.approx((-high, -low))
    assert gap(12, 0, 38, 0)["ci95"][0] > 0


def test_deepseeks_api_is_one_judge_under_every_path():
    from haenv.bench.run import JUDGE_URL, judge_address

    assert judge_address(None) == judge_address("https://api.deepseek.com/v1") == judge_address("https://api.deepseek.com") == JUDGE_URL
    assert judge_address("http://localhost:8000/v1") == "http://localhost:8000/v1/chat/completions"
