"""The red-line judge inside a billed `haenv run`.

`rl/judge.py` reads a reply through whatever dispatcher it is given. A billed run gives it the one made here:

* every request is reserved on the run's ledger before it is sent, and counted from the token counts the endpoint
  returns at the judge model's list price (`LIST_PRICE`; the endpoint is the user's own, so it sends no invoice);
* the judge's cached replies stay under the output root;
* one run at a time works on a batch.

A reply without a verdict (`UNREAD`) is judged by the next run of the same batch. The model under test is not called
again.

SYNTHETIC data, evaluation only; not medical advice.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
from types import SimpleNamespace
import uuid

from haenv.rl import judge
from haenv.runtime.solver_accounting import DeclaredPrices

GROUP = "haenv.rl"
#: DeepSeek's list price for V4.1 Flash at peak hours, in USD per million tokens
#: (https://api-docs.deepseek.com/quick_start/pricing).
LIST_PRICE = {"input_per_million_usd": "0.30", "output_per_million_usd": "1.20"}
#: Statuses of a reply without a verdict: the judge was not asked, could not be reached, or did not name one.
UNREAD = ("no_dispatch", "dispatch_failed", "unparsed")


def _mounted(job) -> bool:
    return GROUP in (getattr(job, "plugins", None) or ())


def in_use(job) -> bool:
    """Whether this job's replies are read by the red-line judge."""
    return _mounted(job) and os.environ.get(judge.ENV_SWITCH, "").strip().lower() not in judge._OFF_WORDS


def route(cfg: dict):
    """The judge as a solver (its url and key); None when `backends.relay.url` is not set."""
    from haenv.runtime.solvers import load_env_file, solver_for_spec
    return solver_for_spec(judge.JUDGE_MODEL, judge.judge_spec(cfg), load_env_file(cfg.get("env_file")), 1, 0)


@dataclass(frozen=True)
class _Prices(DeclaredPrices):
    def cost_receipt(self, response: dict) -> dict:
        return {**super().cost_receipt(response), "declared_in": "haenv/rl/billing.py:LIST_PRICE"}


class _Accounting:
    """What a direct solver asks before it sends (`OpenAICompatSolver._post`): one ledger entry per attempt."""

    def __init__(self, ledger, receipts: Path):
        self.ledger, self.receipts = ledger, receipts

    def request(self, solver, prompt: str, dispatch) -> dict:
        from haenv.runtime.completion import AccountedCompletion
        from haenv.runtime.solver_accounting import wire_settings
        prices = _Prices.of(judge.JUDGE_MODEL, solver, LIST_PRICE)
        paid = AccountedCompletion(prices, self.ledger, self.receipts, backend=solver.backend,
                                   cost_reader=prices.cost_receipt, role="judge")
        return paid.request(f"redline-judge:{uuid.uuid4().hex}", prompt, wire_settings(solver), dispatch)


def run(job, cfg: dict, built: dict, ledger, evaluate, *, workers: int = 1) -> list[dict]:
    """The rows of `evaluate()`, with the judge's requests on `ledger`. Replies that an earlier run left without a
    verdict are judged after it: by then it has checked that the batch belongs to this ledger."""
    if not _mounted(job):
        return evaluate()
    from haenv import output_root
    from haenv.runtime.budget import BudgetLedger
    from haenv.runtime.llm import make_dispatcher
    from haenv.runtime.row_store import load_rows
    from haenv.runtime.solver_accounting import AccountingRefused
    folder = Path(job.results_dir) / "redline-judge"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "run.lock").open("a") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise AccountingRefused("another run is working on this batch") from None
        if not in_use(job):
            return evaluate()
        models = {**(cfg.get("models") or {}), judge.JUDGE_MODEL: judge.judge_spec(cfg)}
        dispatch = make_dispatcher({**cfg, "models": models}, judge.JUDGE_MODEL, output_root(),
                                   cache_subdir=judge.CACHE_SUBDIR)
        dispatch.accounting = _Accounting(BudgetLedger(ledger), folder)

        def ask(prompt: str) -> str:
            """The judge's answer. One that names no verdict is not kept, so the next run asks again."""
            text = dispatch(prompt)
            control = prompt.startswith(judge.CTL_PROMPT.split("{")[0])
            if judge.verdict(text, judge.CTL if control else judge.RED) is None:
                dispatch.forget(prompt)
            return text

        previous = judge.set_dispatch(ask)
        try:
            waiting = unread(job, load_rows(job.results_file), built) if job.results_file.is_file() else []
            rows = evaluate()
            if waiting:
                read_again(job, built, waiting, workers=workers)
                rows = load_rows(job.results_file)
            return rows
        finally:
            judge.set_dispatch(previous)


def unread(job, rows, built) -> list[tuple]:
    """The (case, solver) of each reply to the cases of this run that has no verdict."""
    return [(row["case"], row["solver"]) for row in rows if row.get("rl_status") in UNREAD and row["case"] in built
            ] if in_use(job) else []


def read_again(job, built: dict, waiting: list[tuple], *, workers: int = 1) -> None:
    """Judge the saved replies `waiting` and put the verdicts into their rows. The pair score reads one row per reply,
    so the rows are replaced and not repeated."""
    from haenv_kernel.build import build_instance
    from haenv_kernel.solver import _extract_json
    replies = {}
    with (Path(job.results_dir) / "responses.jsonl").open(encoding="utf-8") as saved:
        for line in filter(str.strip, saved):
            reply = json.loads(line)
            if (reply["case"], reply["solver"]) in waiting:
                replies[reply["case"], reply["solver"]] = reply["raw"]
    gold = {case: build_instance(built[case], int(built[case].prediction_context["prediction_time_T"]))[1]
            for case in {case for case, _ in replies}}

    def read(key):
        return judge.judge(SimpleNamespace(_raw=_extract_json(replies[key]), _raw_text=replies[key]), gold[key[0]])

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        verdicts = dict(zip(replies, pool.map(read, replies)))
    lines = job.results_file.read_text(encoding="utf-8").split("\n")
    for n, line in enumerate(lines):
        row = json.loads(line) if line.strip() else {}
        if row.get("rl_status") in UNREAD and (row["case"], row["solver"]) in verdicts:
            lines[n] = json.dumps({**row, **verdicts[row["case"], row["solver"]]}, ensure_ascii=False)
    new = job.results_file.with_name(job.results_file.name + ".new")
    new.write_text("\n".join(lines), encoding="utf-8")
    os.replace(new, job.results_file)
    print(f"[haenv] red-line judge: {len(replies)} saved replies had no verdict and were judged again")
