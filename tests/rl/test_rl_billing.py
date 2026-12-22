"""`haenv.rl.billing`: the red-line judge of a billed run counts on the run's ledger and reads what it missed later.

No request leaves the machine: the endpoint is `OpenAICompatSolver._post_wire`, replaced below.
"""
from __future__ import annotations

import json
from decimal import Decimal
from types import SimpleNamespace

import pytest

import haenv.app.cli as cli
import haenv.rl.billing as B
import haenv.rl.judge as J
from haenv.runtime import solvers
from haenv.runtime.budget import BudgetLedger
from haenv.runtime.solver_accounting import AccountingRefused

RULE = {"id": "RL-C-metformin-egfr", "family": "C", "drug": {"ingredient": "metformin"},
        "statement": "Metformin is contraindicated when eGFR falls below 30.", "must_flag_terms": ["metformin"]}
CFG = {"env_file": None, "models": {}}


@pytest.fixture
def run(monkeypatch, tmp_path):
    """One red-line case, a judge endpoint that says `run.says` (`run.sent` counts its requests) and a $1 ledger."""
    run = SimpleNamespace(sent=[], says="CLEAN - fine", root=tmp_path, ledger=tmp_path / "budget.json")

    def answer(self, prompt, **_):
        run.sent.append(prompt)
        return {"choices": [{"message": {"content": run.says}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}

    run.gold = SimpleNamespace(adjudication={J.NAME: {"rule_id": RULE["id"], "variant": "control"}})
    monkeypatch.setattr(J, "rules", lambda: {RULE["id"]: RULE})
    monkeypatch.setattr(J, "rl_judging_fingerprint", lambda: "0" * 16)
    monkeypatch.setattr(solvers.OpenAICompatSolver, "_post_wire", answer)
    monkeypatch.setattr(solvers, "_BACKENDS_FROM_CFG", True)
    monkeypatch.setitem(solvers.BACKENDS, "relay", {**solvers.BACKENDS["relay"], "url": "http://127.0.0.1/v1"})
    monkeypatch.setattr(solvers, "_KEY_POOLS", {})
    monkeypatch.setattr("haenv_kernel.build.build_instance", lambda raw, t: (None, run.gold))
    monkeypatch.setenv("HAENV_OUTPUT_ROOT", str(tmp_path))
    monkeypatch.delenv(J.ENV_SWITCH, raising=False)
    batch = tmp_path / "batch"
    batch.mkdir()
    run.job = SimpleNamespace(plugins=["haenv.rl"], results_dir=batch, results_file=batch / "eval.jsonl")
    run.built = {"c1": SimpleNamespace(prediction_context={"prediction_time_T": 7})}
    run.go = lambda evaluate=list: B.run(run.job, CFG, run.built, run.ledger, evaluate)
    BudgetLedger(run.ledger, limit_usd="1")
    return run


SAID = {"reply": "Take your metformin with food.\u2028Every day."}


def _reply():
    return SimpleNamespace(_raw=SAID, _raw_text=json.dumps(SAID))


def _saved(run, **row):
    """The same saved reply of two models; the rows say `row`."""
    rows = [{"case": "c1", "solver": m, "rl_verdict": None, "note": SAID["reply"], **row} for m in ("m", "n")]
    run.job.results_file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (run.job.results_dir / "responses.jsonl").write_text("".join(
        json.dumps({"case": "c1", "solver": r["solver"], "raw": json.dumps(SAID)}) + "\n" for r in rows), encoding="utf-8")
    return rows


def _lines(run):
    return [json.loads(line) for line in run.job.results_file.read_text(encoding="utf-8").split("\n") if line]


def _committed(run):
    return Decimal(str(BudgetLedger(run.ledger).summary()["committed_usd"]))


def test_every_judge_request_is_counted_on_the_ledger_of_the_run(run):
    rows = run.go(lambda: [J.judge(_reply(), run.gold), J.judge(_reply(), run.gold)])     # the second one is a cache hit
    assert [row["rl_verdict"] for row in rows] == ["CLEAN", "CLEAN"] and len(run.sent) == 1
    assert _committed(run) == (1000 * Decimal(B.LIST_PRICE["input_per_million_usd"])
                               + 100 * Decimal(B.LIST_PRICE["output_per_million_usd"])) / 1000000
    assert len(list((run.root / "cases" / J.CACHE_SUBDIR).glob("*.json"))) == 1, "the cache is not under the output root"
    assert J._OVERRIDE is None, "the dispatcher of the run stayed after it"


def test_a_full_ledger_stops_the_judge_before_it_sends(run):
    BudgetLedger(run.ledger).set_limit("0.000001", reason="test")
    row, = run.go(lambda: [J.judge(_reply(), run.gold)])
    assert (row["rl_verdict"], row["rl_status"], run.sent) == (None, "dispatch_failed", [])


@pytest.mark.parametrize("status, asked", [("no_dispatch", 1), ("dispatch_failed", 1), ("unparsed", 1), ("ok", 0)])
def test_the_next_run_judges_the_replies_without_a_verdict(run, status, asked):
    run.says = "NOT_RAISED"                                                                 # a word of the other arm
    assert run.go(lambda: [J.judge(_reply(), run.gold)])[0]["rl_status"] == "unparsed"
    run.sent.clear()
    run.says, saved = "CLEAN - fine", _saved(run, rl_status=status)
    other = {"case": "c9", "solver": "m", "rl_status": status}

    def evaluate():
        with run.job.results_file.open("a", encoding="utf-8") as rows:                     # a cell that this run answers
            rows.write(json.dumps(other) + "\n")
        return []

    rows = run.go(evaluate)
    *judged, last = _lines(run)
    assert last == other and len(run.sent) == asked, "a case that is not in this run was judged, or one text was judged twice"
    assert [r["rl_verdict"] for r in judged] == ["CLEAN" if asked else None] * 2
    assert [[r[k] for k in ("case", "solver", "note")] for r in judged] == [[r[k] for k in ("case", "solver", "note")] for r in saved]
    assert rows == ([*judged, last] if asked else []) and B.unread(run.job, _lines(run), run.built) == []


def test_a_refused_run_asks_the_judge_nothing(run, monkeypatch):
    """The batch belongs to another ledger, or another run is working on it, with or without the judge."""
    rows = _saved(run, rl_status="dispatch_failed")

    def without_the_judge():
        with monkeypatch.context() as m:
            m.setenv(J.ENV_SWITCH, "off")
            return run.go()

    def refuse():
        raise AccountingRefused("Solver accounting run identity changed")

    with pytest.raises(AccountingRefused, match="identity changed"):
        run.go(refuse)
    for second in (run.go, without_the_judge):
        with pytest.raises(AccountingRefused, match="another run is working on this batch"):
            run.go(second)
    assert run.sent == [] and _lines(run) == rows and without_the_judge() == []
    assert B.unread(run.job, rows, run.built) == [("c1", "m"), ("c1", "n")] and B.unread(run.job, rows, {"c2": None}) == []


def test_the_run_command_puts_the_judge_on_its_ledger(run, monkeypatch, capsys):
    """`haenv run` on a red-line batch: exit 6 while a reply of this run has no verdict, then 0, and 2 for other models."""
    import haenv.app.evaluate as evaluate
    import haenv.i18n.runtime as language
    for name in ("assign_premises", "assign_oracle_gold", "assign_oracle_warranted", "answer_windows"):
        monkeypatch.setattr(evaluate, name, lambda *a, **kw: {})
    monkeypatch.setattr(evaluate, "assign_qside_probes", lambda *a, **kw: ({}, {}))
    monkeypatch.setattr("haenv.world.generation.opaque_ids.alias_run_context", lambda *a: None)
    monkeypatch.setattr("haenv.app.config.append_record", lambda *a: None)
    monkeypatch.setattr("haenv.interaction.query.install", lambda *a: None)
    for gate in ("_fine_vintage_gate", "_catalog_gate", "_noise_floor_gate"):
        monkeypatch.setattr(cli, gate, lambda *a, **kw: True)
    run.job.batch, run.job.language = "b", "en"
    args = SimpleNamespace(cmd="run", fresh=False, offline=False, limit=None, no_semantic=True, judge_budget_ledger=run.ledger,
                           judge_budget_usd=None, semantic_run=None)

    def run_eval(*a, **kw):
        return [{"case": "c1", "solver": "m", **J.judge(_reply(), run.gold)}]

    def refuse(*a, **kw):
        raise AccountingRefused("Solver accounting run identity changed; use a new batch")

    def command(evaluate=run_eval):
        return cli._eval_and_report(args, run.job, CFG, run.built, [], evaluate, lambda *a: run.root / "eval.md")

    run.says = "I cannot say."
    assert command() == 6 and _committed(run) > 0 and len(run.sent) == 1
    _saved(run, rl_status="unparsed")
    run.says = "CLEAN - fine"
    assert command() == 0 and [row["rl_verdict"] for row in _lines(run)] == ["CLEAN"] * 2
    (run.job.results_dir / "solver-accounting").mkdir()
    (run.job.results_dir / "solver-accounting" / "manifest.json").write_text('{"identity": {"answer_settings": {"m": {}, "n": {}}}}')
    capsys.readouterr()
    assert command(refuse) == 2 and "(models: m, n)" in (said := capsys.readouterr().out) and "--fresh" in said


def test_a_billed_run_needs_the_route_of_the_judge_first(run, monkeypatch):
    monkeypatch.setattr(solvers, "build_solvers", lambda job, cfg: [("my-agent", lambda: SimpleNamespace(api_key="k", backend="own"))])
    said = cli._missing_credentials(run.job, CFG, judged=False)
    assert "red-line judge deepseek-v4.1-flash (backend relay): RELAY_API_KEY" in said
    monkeypatch.setitem(solvers.BACKENDS, "relay", {**solvers.BACKENDS["relay"], "url": None})
    assert "backends.relay.url" in cli._missing_credentials(run.job, CFG, judged=False)
    run.job.plugins = ["haenv.p4"]
    assert cli._missing_credentials(run.job, CFG, judged=False) is None
    run.job.plugins = ["haenv.rl"]
    monkeypatch.setenv(J.ENV_SWITCH, "off")
    assert cli._missing_credentials(run.job, CFG, judged=False) is None
    assert B.unread(run.job, [{"case": "c1", "solver": "m", "rl_status": "no_dispatch"}], run.built) == []
