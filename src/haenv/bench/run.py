"""Run the archived jobs with a shared ledger, or replay externally recorded answers."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
import fcntl
import hashlib
from itertools import count
import json
import lzma
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
from urllib.parse import urlsplit

import yaml

from haenv import __version__
from haenv.bench import endpoint, results, sets
from haenv.bench.sets import Question
from haenv.runtime.budget import BudgetLedger, store_of

SOLVER = "model-under-test"
SOLVER_KEY_ENV = "HAENV_BENCH_SOLVER_KEY"
FREE = {"input_per_million_usd": 0.0, "output_per_million_usd": 0.0}
JUDGE_KEY_ENV = "HAENV_BENCH_JUDGE_KEY"
JUDGE_URL = "https://api.deepseek.com/chat/completions"
JUDGE_MODEL = "deepseek-flash"


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def judge_address(url: str | None) -> str:
    """The judge's endpoint. DeepSeek's API answers under several paths; they are one judge."""
    url = endpoint.endpoint(url or JUDGE_URL)
    return JUDGE_URL if urlsplit(url).hostname == urlsplit(JUDGE_URL).hostname else url


@contextmanager
def lock(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "run.lock").open("a") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(f"a benchmark is already running in {folder}") from None
        yield


def read_answers(path: Path, qs: sets.QuestionSet) -> dict[str, dict]:
    answers: dict[str, dict] = {}
    with (lzma.open(path) if path.suffix == ".xz" else path.open("rb")) as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            where = f"{path}, line {number}"
            try:
                row = json.loads(line)
            except ValueError as error:
                raise ValueError(f"{where}: {error}") from None
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise ValueError(f'{where}: needs a string "id"')
            qid = row["id"]
            if qid not in qs.by_id:
                raise ValueError(f"{where}: unknown question id {qid}")
            if qid in answers:
                raise ValueError(f"{where}: a second answer for {qid}")
            answer, orders = row.get("answer"), row.get("purchases")
            if not isinstance(answer, (str, dict)):
                raise ValueError(f'{where}: "answer" must be a string or an object')
            if orders is not None and (not isinstance(orders, list) or not all(
                    isinstance(group, list) and all(isinstance(name, str) for name in group) for group in orders)):
                raise ValueError(f'{where}: "purchases" must be a list of lists of names')
            if isinstance(answer, dict):
                answer = json.dumps(answer, ensure_ascii=False)
            answers[qid] = {"answer": answer, "purchases": [group for group in (orders or []) if group]}
    return answers


def batch_folder(job: Path) -> Path:
    found = list((job.parent / "results").glob("*/*/*/cases.jsonl"))
    if len(found) != 1:
        raise ValueError(f"{job}: expected one archived batch, found {len(found)}")
    return found[0].parent


def deployment(concurrency: int, backend: str) -> dict:
    return {"backend_limits": {backend: concurrency, "relay": concurrency},
            "eval": {"elastic_max": concurrency, "workers": concurrency},
            "paid": {"global_request_limit": concurrency, "judge_reserved_lanes": 0,
                     "backend_request_limits": {backend: concurrency, "relay": min(concurrency, 6)}}}


def route_of(price: dict) -> str:
    """The route of the requests sent at this price. A later price uses another one: the runner keeps a tariff for each, the
    ledger counts them apart, and the receipts and answers so far stay as they are."""
    return "bench-" + digest(price)[:16]


def configure(a: argparse.Namespace, state: dict, out: Path, *, live: bool, price: dict | None,
              judge_enabled: bool) -> tuple[dict[str, str], list[str]]:
    from haenv.rl.judge import JUDGE_MODEL as judge_key

    price = (price or FREE) if live else {}
    backend = route_of(price)
    model, solver_backend, keys = {}, {}, {}
    judge_url, judge_model = state["judge_url"], state["judge_model"]
    relay = {"url": judge_url, "model_names": {judge_key: judge_model},
             "key_env": JUDGE_KEY_ENV, "key_env_pool": "", "no_proxy_host": endpoint.local_host(judge_url)}
    if judge_enabled:
        keys[JUDGE_KEY_ENV] = os.environ[a.judge_api_key_env]
    if live:
        url = state["endpoint"]
        keys[SOLVER_KEY_ENV] = endpoint.key_for(url, a.api_key_env)
        solver_backend = {"url": url, "api": state["api"], "key_env": SOLVER_KEY_ENV,
                          "echo_reasoning": state.get("echo_reasoning", True),
                          "no_proxy_host": endpoint.local_host(url),
                          "max_tokens_field": ("max_completion_tokens" if url.startswith("https://api.openai.com/")
                                               else "max_tokens")}
        model = {"backend": backend, "model": a.model, "max_tokens": a.max_tokens, "stream": a.stream,
                 "reasoning_effort": a.reasoning_effort, "extra_body": a.extra_body, "price": price,
                 "sampling": None if a.temperature is None else {"temperature": a.temperature}}
    secret_values = list(keys.values())
    if any(len(key) >= 8 and key in json.dumps(state) for key in secret_values):
        raise ValueError("an API key appears in the benchmark settings; pass keys through the environment")

    if live and "echo_reasoning" not in state:
        echo = True if a.no_preflight else endpoint.preflight(model, solver_backend, keys[SOLVER_KEY_ENV])
        if not echo:
            print("Preflight passed with reasoning echo disabled.")
        state["echo_reasoning"] = solver_backend["echo_reasoning"] = echo

    # Every rerun asks the questions without a reply again, however often that takes.
    overlay = {"backends": {"relay": relay}, "timeout_s": a.timeout, "paid": {"max_resends": 10_000}}
    if live:
        overlay["backends"][backend] = solver_backend
        overlay["models"] = {SOLVER: model}
    files = {"HAENV_CONFIG_OVERLAY": ("overlay.yaml", overlay),
             "HAENV_DEPLOY_CONFIG": ("deployment.yaml", deployment(a.concurrency, backend))}
    env = {k: v for k, v in os.environ.items() if not k.startswith("HAENV_")}
    for var, (name, config) in files.items():
        path = out / name
        path.write_text(yaml.safe_dump(config), encoding="utf-8")
        env[var] = str(path)
    env.update(keys, HAENV_CONFIG_LOCAL="off", HAENV_REDACT_RESPONSE_KEYS=",".join(keys),
               HAENV_RL_JUDGE="on" if judge_enabled else "off")
    return env, secret_values


def failure(log: Path, start: int, code: int) -> tuple[str, bool] | None:
    """What stopped a job that wrote its log from byte `start` on, and whether it was the budget.

    A job that only leaves questions open (exit 6) was not stopped, unless the budget refused the red-line judge: the
    job goes on without that verdict. Otherwise the last line that is not a progress note says why.
    """
    with log.open("rb") as stream:
        stream.seek(start)
        text = stream.read().decode("utf-8", "replace")
    if code == 6:
        return (("the budget does not cover the judge's next request", True)
                if "judge call failed (BudgetCapReached" in text else None)
    last = next((line for line in reversed(text.splitlines()) if line.strip() and not line.startswith("[haenv]")), "")
    if "BudgetCapReached" in last:
        return "the budget does not cover the next request, which is reserved at its longest reply (--max-tokens at --price-out)", True
    return last, False


def launches(jobs: dict[str, Path], out: Path, env: dict[str, str], secrets: list[str],
             commands: dict[str, list[str]], resume: str, progress) -> tuple[dict[str, int], set[str]]:
    """Run the jobs side by side: their exit codes, and those that the budget stopped."""
    logs = out / "logs"
    logs.mkdir(exist_ok=True)
    children: dict[str, subprocess.Popen] = {}
    begin: dict[str, int] = {}
    terminal = sys.stderr.isatty()
    try:
        for job, command in commands.items():
            with (logs / f"{job}.log").open("ab") as log:
                begin[job] = log.tell()
                children[job] = subprocess.Popen(command, env={**env, "HAENV_OUTPUT_ROOT": str(jobs[job].parent)},
                                                 stdout=log, stderr=subprocess.STDOUT)
        next_update = time.monotonic()
        while any(child.poll() is None for child in children.values()):
            if time.monotonic() >= next_update:
                print(("\r" if terminal else "") + progress(), end="" if terminal else "\n",
                      file=sys.stderr, flush=True)
                next_update = time.monotonic() + (2 if terminal else 30)
            time.sleep(0.2)
    finally:
        for child in children.values():
            if child.poll() is None:
                child.terminate()
        for child in children.values():
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        if terminal and children:
            print(file=sys.stderr)
    codes = {job: int(child.returncode) for job, child in children.items()}
    stops = {job: stop for job, code in codes.items()
             if code and (stop := failure(logs / f"{job}.log", begin[job], code))}
    for job, (why, _) in stops.items():
        print(f"{job} stopped: {endpoint.redact(why, secrets)} (log: {logs / f'{job}.log'})", file=sys.stderr)
    if not all(by_budget for _, by_budget in stops.values()):
        print(f"Resume with {endpoint.redact(resume, secrets)}", file=sys.stderr)
    return codes, {job for job, (_, by_budget) in stops.items() if by_budget}


def usage(folders: dict[str, Path]) -> tuple[Counter, Counter]:
    """Tokens of the replies that arrived, of the model and of the judge, each with the dollars on its receipts and the
    number of replies that came without a token count."""
    model, judge = (Counter(input=0, output=0, usd=0.0, uncounted=0) for _ in range(2))
    for folder in folders.values():
        for totals, directory in ((model, folder / "solver-accounting" / "receipts"), (judge, folder / "redline-judge")):
            for reply in directory.glob("*.json"):
                if "." in reply.stem:                   # the receipt of a reply, or a request without one
                    continue
                receipt = reply.with_suffix(".billing.json")
                charge = results.read(receipt) if receipt.is_file() else {}
                totals["uncounted"] += charge.get("prompt_tokens") is None
                totals["input"] += charge.get("prompt_tokens") or 0
                totals["output"] += charge.get("output_tokens") or 0
                totals["usd"] += float(charge.get("actual_usd") or charge.get("upper_bound_usd") or 0)
    return model, judge


def cost(replies: Counter, verdicts: Counter, price: dict | None) -> float:
    """Dollars of the verdicts and, at `price`, of the model's replies."""
    model = (replies["input"] * price["input_per_million_usd"] + replies["output"] * price["output_per_million_usd"]) if price else 0
    return verdicts["usd"] + model / 1e6


def spent(ledger: Path, price: dict | None = None, earlier=()) -> tuple[float, float, float]:
    """Dollars on the ledger: for the replies that arrived; at most for requests whose cost is unknown; in all.

    The ledger holds each request at the price of its time. One of unknown cost, sent at an `earlier` price, costs at `price`
    at most as many times more as the price rose."""
    if not store_of(ledger).is_file():
        return 0.0, 0.0, 0.0
    routes = BudgetLedger(ledger, limit_usd=None, counted_backends=None).summary()["by_backend"]
    rise = {route_of(old): max((price[k] / old[k] for k in old if old[k]), default=1) for old in earlier}
    booked = sum(float(route["committed_usd"]) for route in routes.values())
    unknown = {name: float(route["unknown_capped_usd"]) + float(route["in_flight_usd"]) for name, route in routes.items()}
    return booked - sum(unknown.values()), sum(usd * rise.get(name, 1) for name, usd in unknown.items()), booked


def execute(a: argparse.Namespace, argv: list[str]) -> int:
    qs = sets.load(a.set)
    live = a.command == "run"
    records = {} if live else read_answers(a.answers, qs)
    asked = qs.select(a.parts, a.limit)
    model = a.model if live else a.name or a.answers.name.removesuffix(".xz").removesuffix(".jsonl")
    folder = (a.out or results.folder_of(a.name or model)).resolve()
    state = {"haenv": __version__, "kind": "endpoint" if live else "answers", "model": model, "set": qs.name,
             "set_sha256": digest(qs.manifest), "judge_url": judge_address(a.judge_base_url),
             "judge_model": a.judge_model or JUDGE_MODEL}
    if live:
        if a.stream and a.api == "responses":
            raise ValueError("--stream requires --api chat")
        if (a.price_in is None) != (a.price_out is None):
            raise ValueError("give --price-in and --price-out together; 0 is a price")
        state.update(endpoint=endpoint.endpoint(a.base_url, a.api), api=a.api, max_tokens=a.max_tokens,
                     reasoning_effort=a.reasoning_effort, temperature=a.temperature, stream=a.stream,
                     extra_body=a.extra_body)

    with lock(folder):
        return _execute(a, argv, qs, asked, folder, state, records, live=live)


def _resumed(out: Path, state: dict, records: dict[str, dict], qs: sets.QuestionSet) -> dict:
    """The saved settings of the run in `out` ({} for a new one). Raises when this command does not continue it."""
    path = out / "settings.json"
    if not path.is_file():
        return {}
    old = results.read(path)
    if old.get("haenv") != __version__:
        raise ValueError(f"{out} was made with haenv {old.get('haenv')}: finish it with that version, or score its answers "
                         f"with {__version__} (haenv bench score {out / 'answers.jsonl'} --name NEW)")
    for key, value in state.items():
        if old.get(key) != value:
            raise ValueError(f"{key} differs from the saved settings in {out}; use --name for another run")
    if old["kind"] == "answers":
        for qid, answer in read_answers(out / "answers.jsonl", qs).items():
            if qid in old["asked"] and records.get(qid) != answer:
                raise ValueError(f"the answer to {qid} is not the one scored in {out}; use --name for another run")
    return old


def _execute(a: argparse.Namespace, argv: list[str], qs: sets.QuestionSet, asked: list[Question], out: Path,
             state: dict, records: dict[str, dict], *, live: bool) -> int:
    from haenv.rl.judge import JUDGE_MODEL as judge_key

    start = time.monotonic()
    old = _resumed(out, state, records, qs)
    if live and old:
        state["echo_reasoning"] = old["echo_reasoning"]
    # A run covers what any of its commands asked for: a small trial grows into the whole set.
    ids = {q.id for q in asked}
    questions = [q for q in qs.questions if q.id in ids or q.id in old.get("asked", ())]
    parts = [part for part in sets.PARTS if any(q.part == part for q in questions)]
    judge_enabled = (any(q.part == "red-line" for q in asked) and not a.no_judge
                     and bool(os.environ.get(a.judge_api_key_env)))
    # The price and the budget given last hold for every reply of the run, and for the commands that do not repeat them.
    price = ({"input_per_million_usd": a.price_in, "output_per_million_usd": a.price_out}
             if live and a.price_in is not None else old.get("price"))
    earlier = [past for past in (*old.get("earlier_prices", ()), old.get("price")) if past and past != price]
    allowed = a.budget_usd or Decimal(old.get("budget_usd", "100"))
    if live and a.budget_usd is not None and not price:
        raise ValueError("--budget-usd needs --price-in and --price-out, or it cannot tell when to stop")
    env, secrets = configure(a, state, out, live=live, price=price, judge_enabled=judge_enabled)
    started = old.get("started") or now()
    if not live:
        results.write_lines(out / "answers.jsonl", [{"id": qid, **records[qid]} for qid in sorted(records)])
    jobs = qs.unpack(out, parts)
    missing = set() if live else {q.id for q in questions} - records.keys()
    folders = {job: batch_folder(path) for job, path in jobs.items()}
    commands = {}
    ledger = out / "ledger.json"
    budget, risen = None, 0.0
    if (live or store_of(ledger).is_file()
            or (judge_enabled and any(q.part == "red-line" and q.id in records for q in asked))):
        budget = BudgetLedger(ledger, limit_usd=None if store_of(ledger).is_file() else str(allowed), counted_backends=None)
        # The ledger holds each reply at the price known when it came, the budget is for all of them at the last price.
        replies, (arrived, unknown, booked) = cost(*usage(folders), price), spent(ledger, price, earlier)
        risen = replies - arrived
        limit = max(allowed - Decimal(str(round(replies + unknown - booked, 2))), Decimal("0.000001"))
        if budget.limit != limit:
            budget.set_limit(str(limit), reason="haenv bench --budget-usd")
    results.write(out / "settings.json", {**state, "started": started, "price": price, "earlier_prices": earlier,
                                          "budget_usd": str(allowed),
                                          "asked": [q.id for q in questions]})

    for job, path in jobs.items():
        chosen = [q for q in asked if q.job == job]
        if not chosen:
            continue
        with_judge = judge_enabled and chosen[0].part == "red-line"
        names = ([SOLVER_KEY_ENV] if live else []) + ([JUDGE_KEY_ENV] if with_judge else [])
        command = [sys.executable, "-m", "haenv.cli", "run", str(path), "--models", SOLVER,
                   "--no-semantic", "--set", "verbose=1", "--set", "env_file=" + json.dumps("env:" + ",".join(names)),
                   "--lang", qs.manifest.get("language", "en"), "--batch", folders[job].name]
        if live:
            command += ["--cases", ",".join(q.case for q in chosen)]
        else:
            rows = [{"id": q.case, **records[q.id]} for q in chosen if q.id in records]
            if not rows:
                continue
            answers = path.parent / "recorded.jsonl"
            results.write_lines(answers, rows)
            command += ["--answers", str(answers)]
        if live or with_judge:
            command += ["--judge-budget-ledger", str(ledger), "--judge-budget-usd", str(budget.limit)]
        commands[job] = command

    def progress() -> str:
        rows = {job: results.by_case(folders[job] / "eval.jsonl", SOLVER) for job in commands}
        answered = Counter(q.part for q in asked if results.scores.answered(rows.get(q.job, {}).get(q.case)))
        total = Counter(q.part for q in asked)
        return " · ".join([*(f"{part} {answered[part]}/{total[part]}" for part in parts if total[part]),
                           *([f"${risen + spent(ledger)[0]:.2f}"] if price else [])])

    interrupted, codes, unpaid = False, {}, set()
    try:
        codes, unpaid = launches(jobs, out, env, secrets, commands, shlex.join(["haenv", "bench", *argv]), progress)
    except KeyboardInterrupt:
        interrupted = True
    result_path = out / "result.json"
    old_result = results.read(result_path) if result_path.is_file() else {}
    judged = judge_enabled or old_result.get("judge", {}).get("enabled", False)
    data, answers = results.collect(questions, folders, solver=SOLVER, parts=parts, live=live,
                                    judge_enabled=judged, missing=missing, partial=a.partial)
    board_judge = state["judge_url"] == JUDGE_URL and state["judge_model"] == JUDGE_MODEL
    is_complete = data["complete"] and not interrupted and all(code == 0 for code in codes.values())
    replies, verdicts = usage(folders)
    known, at_most = cost(replies, verdicts, price), spent(ledger, price, earlier)[1]
    used = {kind: replies[kind] + verdicts[kind] for kind in ("input", "output")}
    uncounted = replies["uncounted"] + verdicts["uncounted"]
    apart = []
    if len(questions) < len(qs.questions):
        apart.append(f"{len(questions)} of {len(qs.questions)} questions")
    if missing:
        apart.append(f"{len(missing)} answers are missing")
    if not is_complete:
        apart.append("not finished")
    if data["prompt_mismatches"]:
        apart.append("some prompts are not the published ones")
    if "red-line" in parts and not board_judge:
        apart.append("not the board's judge")
    result = {**data, **{key: state[key] for key in ("set", "haenv", "model", "kind")},
              "settings": {**state, "price": price},
              "judge": {"model": judge_key if board_judge else state["judge_model"], "api_model": state["judge_model"],
                        "endpoint": state["judge_url"], "board": board_judge, "enabled": judged} if "red-line" in parts else {},
              "started": started, "finished": now(), "complete": is_complete, "set_questions": len(qs.questions),
              "comparable": not apart, "not_comparable": apart,
              "tokens": {**used, "total": sum(used.values())}, "cost_usd": known,
              **({"replies_without_tokens": uncounted} if uncounted else {}),
              **({"cost_unknown_usd": at_most} if at_most else {}),
              "seconds": old_result.get("seconds", 0) + round(time.monotonic() - start, 2)}
    for entry in result["questions"].values():
        if "error" in entry:
            entry["error"] = endpoint.redact(entry["error"], secrets)
    if live:
        results.write_lines(out / "answers.jsonl", answers)
    results.write(result_path, result)
    results.print_summary(result, out)
    for line in _next_steps(a, qs, result, ids, missing, unpaid, judge_enabled=judge_enabled, interrupted=interrupted):
        print(line)
    return 0 if is_complete else 2 if 2 in codes.values() else 6


def _next_steps(a: argparse.Namespace, qs: sets.QuestionSet, result: dict, asked: set[str], missing: set[str],
                unpaid: set[str], *, judge_enabled: bool, interrupted: bool) -> list[str]:
    """What is still open, and which command goes on with it."""
    if interrupted:
        return ["Interrupted. Rerun the same command to go on."]
    lines, state = [], {qid: entry["status"] for qid, entry in result["questions"].items()}
    if unpaid:
        return ["The budget stopped the run. Raise --budget-usd and rerun the command to go on."]
    if refused := [entry["overall"] for entry in result["questions"].values() if entry["status"] == "stopped"]:
        checks = ", ".join(sorted({overall.removeprefix("ABORT(").rstrip(")") for overall in refused}))
        lines.append(f"haenv itself refused {len(refused)} question{'s' if len(refused) > 1 else ''} (check: {checks}), which "
                     "counts neither for nor against the model: the question set does not fit this version of haenv. "
                     "Run the set with the version it was made with, into a new --out.")
    if missing:
        if not a.partial:
            lines.append("Missing answers: " + ", ".join(sorted(missing)[:5]) + (" …" if len(missing) > 5 else "")
                         + ". Add them to the file and rerun the same command, or count them as wrong with --partial.")
    elif waiting := [qid for qid, status in state.items() if status == "no_reply" and qid in asked]:
        errors = [error for qid in waiting if (error := result["questions"][qid].get("error"))]
        why = Counter(error.partition(": ")[2] for error in errors).most_common(1)
        lines.append(f"{len(waiting)} question{'s have' if len(waiting) > 1 else ' has'} no reply from the endpoint"
                     f"{f' ({why[0][0]})' if why else ''}. Rerun the same command to ask again"
                     + ("; until then a missing reply counts as wrong." if a.partial else
                        ", or with --partial to count a missing reply as wrong."))
    for part in sets.PARTS:
        if left := {qid for qid, entry in result["questions"].items() if entry["part"] == part and qid not in (asked | missing)
                    and entry["status"] in ("no_reply", "no_verdict")}:
            limit = next(n for n in count(1) if left <= {q.id for q in qs.select([part], n)})
            lines.append(f"{len(left)} {part} question{'s' if len(left) > 1 else ''} of an earlier command still open: "
                         f"go on with --parts {part} --limit {limit}.")
    unread = [qid for qid, status in state.items() if status == "no_verdict" and qid in asked]
    if unread and not judge_enabled:
        lines.append(f"Set {a.judge_api_key_env} and rerun the same command{', omitting --no-judge' if a.no_judge else ''} "
                     "to finish judging.")
    elif unread:
        lines.append("Rerun the same command to finish judging the saved replies.")
    return lines
