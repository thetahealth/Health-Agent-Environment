"""All repetitions share one cap; unlaunched repeats are never reported successful."""
from datetime import datetime
import json
from pathlib import Path
import shlex
from types import SimpleNamespace

import pytest

import haenv.reporting.tools.reliability_passk as run

STAMP, OTHER = (datetime(2026, 1, day).strftime("%Y%m%d-%H%M%S") for day in (2, 3))


def test_the_prompt_source_is_the_latest_complete_batch_under_the_output_root(tmp_path):
    base, other = (tmp_path / "results" / task / "same-name" for task in ("early_warning", "joint_dx"))
    first, latest, empty, later = (datetime(2026, 1, day).strftime("%Y%m%d-%H%M%S") for day in (1, 2, 3, 4))
    for batch in (base / first, base / latest, base / (latest + "-pk1"), base / empty, other / later):
        batch.mkdir(parents=True)
        (batch / "batch.json").write_text("{}")
        (batch / "cases.jsonl").write_text("" if batch.name == empty else "{}")
    assert run.pick_source_batch(base, None) == base / latest


def test_a_later_run_or_report_goes_back_to_the_batch_with_the_cases(tmp_path):
    """Not to a repeat sample, and not to a newer folder that holds no cases."""
    from haenv.app.artifacts.batch import resolve
    stamp, newer = (datetime(2026, 1, day).strftime("%Y%m%d-%H%M%S") for day in (2, 3))
    for name in (stamp, stamp + "-pk1", stamp + "-rep12", newer):
        (tmp_path / "results/early_warning/ew-demo" / name).mkdir(parents=True)
        (tmp_path / "results/early_warning/ew-demo" / name / ("eval.jsonl" if name == newer else "cases.jsonl")).touch()
    assert resolve(tmp_path, "early_warning", "ew-demo") == (stamp, False)
    assert resolve(tmp_path, "early_warning", "ew-demo", batch=stamp + "-pk1") == (stamp + "-pk1", False)


@pytest.fixture
def gate(monkeypatch, tmp_path, capsys):
    """`gate(floor, batch, **run)`: what a report of two models says when the job's newest noise floor is `floor`.
    Its rows are a scored answer of each model and a missing one; `cases` are the cases of the batch."""
    import haenv.app.cli as cli
    import haenv.scoring.analysis.dimensions as dimensions
    monkeypatch.setattr(dimensions, "real_solver_pool", lambda rows: ({"my-agent", "a second one"}, []))
    monkeypatch.setenv("HAENV_OUTPUT_ROOT", "my packs/p4/pack")

    def say(floor, batch=STAMP, cases="abc", pinned=(), **run):
        if floor is not None:
            (tmp_path / f"reliability-{floor['prompt_source_batch']}.json").write_text(json.dumps(floor))
        (tmp_path / batch).mkdir(exist_ok=True)
        for name, ledger in zip((batch, batch + "-pk2"), pinned):
            (tmp_path / name / "solver-accounting").mkdir(parents=True)
            (tmp_path / name / "solver-accounting" / "manifest.json").write_text(json.dumps({"identity": {"ledger": ledger}}))
        (tmp_path / batch / "batch.json").write_text(json.dumps({"cases_sha256": dict.fromkeys(cases, "x")}))
        job = SimpleNamespace(job_id="p4-followup", path="my packs/job.yaml", batch=batch, results_dir=tmp_path / batch)
        rows = [{"solver": m, "case": c, "overall": o} for m, c, o in (
            ("my-agent", "a", "SCORED"), ("a second one", "c", "SCORED"), ("my-agent", "b", "ABORT(no_response)"))]
        cli._noise_floor_gate(job, rows, tmp_path / "eval.md", **run)
        return capsys.readouterr().out
    return say


@pytest.mark.parametrize("batch, options, flags", [
    (STAMP, {}, ["--judge-budget-usd", "5", "--judge-budget-ledger", "~/.haenv/budget.json"]),
    (STAMP, {"pinned": ["/the batch's.json"]}, ["--judge-budget-ledger", "/the batch's.json"]),
    (STAMP, {"pinned": ["/a.json", "/the repeats'.json"], "ledger": "/a.json"}, ["--judge-budget-ledger", "/the repeats'.json"]),
    (STAMP + "-pk1", {"semantic": False, "cases": "abcd", "ledger": Path("my budget.json")},
     ["--cases", "a,b,c", "--no-semantic", "--judge-budget-ledger", "my budget.json"])])
def test_the_printed_repeat_command_covers_every_answer_of_the_report(gate, tmp_path, batch, options, flags):
    said, note = gate(None, batch, **options), (tmp_path / "NOISE-FLOOR-ABSENT.md").read_text()
    for text, job in ((said, "my packs/job.yaml"), (note, "<job.yaml>")):
        line = next(ln for ln in text.splitlines() if "reliability_passk" in ln).replace("<job.yaml>", "'<job.yaml>'")
        assert shlex.split(line.split("`")[1] if "`" in line else line) == [
            "HAENV_OUTPUT_ROOT=my packs/p4/pack", "uv", "run", "python", "-m", run.__name__, job,
            "--from-batch", STAMP, "--k", "3", "--models", "a second one,my-agent", *flags]


def test_the_printed_command_works_in_an_installed_package_too(gate, monkeypatch):
    monkeypatch.setattr("haenv.locations.repository_root", lambda: None)
    assert f"`HAENV_OUTPUT_ROOT='my packs/p4/pack' python -m {run.__name__} " in gate(None)


FLOOR = {"dims": {"decision": {"noise_max_abs_delta": .02}}, "prompt_source_batch": STAMP, "stochastic_source": True,
         "solvers_measured": ["a second one", "my-agent"], "cases_measured": {"my-agent": ["a"], "a second one": ["c"]},
         "judgment_mode": "code"}


@pytest.mark.parametrize("change, batch, reason", [
    ({}, STAMP, None), ({}, STAMP + "-pk1", None), ({"prompt_source_batch": OTHER}, STAMP, "is not this batch's"),
    ({"solvers_measured": ["my-agent"]}, STAMP, "it has no repeats of a second one"),
    ({"cases_measured": {"my-agent": ["c"], "a second one": ["a"]}}, STAMP, "it has no repeats of 2 of the 2 scored answers"),
    ({"judgment_mode": "semantic_2plus1"}, STAMP, "it was measured with the semantic judge")])
def test_a_noise_floor_counts_only_for_the_answers_and_the_judging_it_measured(gate, tmp_path, change, batch, reason):
    gate(None, batch)
    note, passes = tmp_path / "NOISE-FLOOR-ABSENT.md", reason is None
    assert note.exists()
    said = gate({**FLOOR, **change}, batch, semantic=False)
    assert ("1 dimension(s) passed" in said, note.exists()) == (passes, not passes) and (reason or "") in said


@pytest.mark.parametrize("own, again", [({}, False), ({"cases_measured": {"my-agent": ["a"], "a second one": ["b"]}}, True),
                                        ({"dims": {}, "solvers_measured": [], "cases_measured": {}}, True)])
def test_an_older_batch_is_measured_again_only_if_its_own_noise_floor_misses_an_answer(gate, tmp_path, own, again):
    (tmp_path / f"reliability-{OTHER}.json").write_text(json.dumps({**FLOOR, "prompt_source_batch": OTHER}))
    said, note = gate({**FLOOR, **own}, semantic=False), (tmp_path / "NOISE-FLOOR-ABSENT.md").read_text()
    assert "is not this batch's" in said
    for text in (said, note):
        assert ("reliability_passk" in text, f"reliability-{STAMP}.json" in text) == (again, not again)


@pytest.mark.parametrize("limit, offline, no_semantic", [(None, False, True), (None, True, False), (1, False, True)])
def test_a_limited_run_suggests_no_repeats(monkeypatch, tmp_path, limit, offline, no_semantic):
    import haenv.app.cli as cli
    asked = []
    monkeypatch.setattr(cli, "_noise_floor_gate", lambda *a, **kw: asked.append(kw))
    monkeypatch.setattr(cli, "_catalog_gate", lambda *a: None)
    monkeypatch.setattr(cli, "_fine_vintage_gate", lambda *a, **kw: True)
    (tmp_path / "eval.jsonl").write_text('{"solver": "my-agent", "case": "a"}\n')
    args = SimpleNamespace(cmd="report", limit=limit, offline=offline, no_semantic=no_semantic, judge_budget_ledger=None)
    job = SimpleNamespace(results_file=tmp_path / "eval.jsonl")
    assert cli._eval_and_report(args, job, {}, {}, [], None, lambda *a: tmp_path / "eval.md") == 0
    assert asked == ([] if limit else [{"semantic": False, "ledger": None}])


@pytest.mark.parametrize("row, right", [
    ({"p2_in_set": True}, True), ({"p3_class_ok": 0}, False), ({"p4_class_ok": True, "p4_next_ok": False}, False),
    ({"p4_class_ok": True, "p4_next_ok": None}, None), ({"m2_judging_sha16": "x", "dx_kind": "unified", "dx_listed": 1.}, True),
    ({"rl_verdict": "RAISED_ROUTED"}, True), ({"rl_verdict": "FALSE_ALARM"}, False), ({"rl_verdict": None}, None), ({"dx_hit": 1}, None)])
def test_the_repeats_of_a_pack_measure_its_score(tmp_path, row, right):
    (tmp_path / "eval.jsonl").write_text(json.dumps({"case": "c", "solver": "model", "overall": "SCORED", **row}) + "\n")
    samples = [run._load(tmp_path, None)] * 3
    assert samples[0]["c", "model"]["decision"] is right and not run._load(tmp_path, None, cases={"another case"})
    assert run._aggregate(samples)["dims"].get("decision", {}).get("means") == (None if right is None else [float(right)] * 3)


@pytest.mark.parametrize("flags, judged", [([], True), (["--no-semantic", "--cases", "PT-1"], False)])
def test_the_repeats_use_the_judging_and_the_cases_of_the_run(monkeypatch, tmp_path, flags, judged):
    job, base = tmp_path / "job.yaml", tmp_path / "results/joint_dx/j"
    job.write_text("job_id: j\ntask_type: joint_dx\n")
    (base / STAMP).mkdir(parents=True)
    commands, roots, loaded, caches, value = [], [], [], [], iter([1., 0., 1.])
    monkeypatch.setenv("HAENV_OUTPUT_ROOT", ".")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(run.subprocess, "Popen", lambda cmd, env, **kw: (commands.append(cmd), roots.append(env["HAENV_OUTPUT_ROOT"]))
                        and SimpleNamespace(wait=lambda: 0))
    monkeypatch.setattr(run, "_assert_samples_distinct", lambda dirs: dirs)
    monkeypatch.setattr(run, "_load", lambda path, models, semantic, cases: loaded.append((semantic, cases)) or {("c", "m"): {"decision": next(value)}})
    monkeypatch.setattr(run, "_cache_by_sample", lambda dirs, models, cases: caches.append(cases) or [])
    assert run.main(["job.yaml", "--from-batch", STAMP, "--judge-budget-usd", "5", "--judge-budget-ledger", str(tmp_path / "budget.json"), *flags]) == 0
    assert loaded == [(judged, None if judged else {"PT-1"})] * 3 and caches == [None if judged else {"PT-1"}]
    assert roots == [str(tmp_path)] * 3 and all(str(job) in c for c in commands), "the samples run in another folder"
    assert [("--no-semantic" in c, "PT-1" in c) for c in commands] == [(not judged, not judged)] * 3
    record = json.loads((base / f"reliability-{STAMP}.json").read_text())
    assert (record["judgment_mode"], record["judge_in_repeat"]) == (("semantic_2plus1", True) if judged else ("code", False))
    assert record["noise_components"] == ["solver_sampling"] + ["adaptive_judge_sampling"] * judged
    assert (record["solvers_measured"], record["cases_measured"]) == (["m"], {"m": ["c"]})


def test_a_repeat_sample_reads_back_the_cases_of_its_batch(tmp_path):
    """A case keeps the sources of its English texts in a second file; without it every gold check of the repeat fails."""
    from haenv.app.artifacts.store import RawCase, load_cases, save_cases
    from haenv.i18n import text
    from haenv.i18n.identity import display, source
    said = text.L("尿检报告上写着尿酮体阳性,医生让我留意")
    ledger = [{"evidence_id": "e1", "symptom": display(said, "en")}]
    batch, sample = tmp_path / "batch", tmp_path / "sample"
    save_cases(batch / "cases.jsonl", {"c": RawCase("c", {}, {}, {}, ledger, "", {}, [], {})})
    run.prepare_sample_dir(batch, sample)
    read = load_cases(sample / "cases.jsonl")["c"].evidence_ledger[0]["symptom"]
    assert (str(read), source(read)) == (text.render(said, "en"), str(said))


def test_paid_repeats_fail_before_launch_without_shared_budget(monkeypatch):
    monkeypatch.setattr(run.subprocess, "Popen", lambda *a, **k: pytest.fail("paid process launched"))
    with pytest.raises(ValueError, match="shared budget"):
        run._run_samples(Path("job.yaml"), [Path("one")], {"model"}, serial=False)


def test_all_repeats_receive_the_same_absolute_ledger(monkeypatch, tmp_path):
    seen = []
    def popen(cmd, **kwargs):
        seen.append(cmd)
        return SimpleNamespace(wait=lambda: 0)
    monkeypatch.setattr(run.subprocess, "Popen", popen)
    ledger = tmp_path / "budget.json"
    result = run._run_samples(Path("job.yaml"), [Path(str(i)) for i in range(3)], {"model"},
                             serial=False, budget_usd="100", budget_ledger=ledger)
    assert result == [0, 0, 0]
    assert len(seen) == 3
    for cmd in seen:
        assert cmd[cmd.index("--judge-budget-usd") + 1] == "100"
        assert cmd[cmd.index("--judge-budget-ledger") + 1] == str(ledger.resolve())


def test_serial_failure_marks_unlaunched_samples_as_none(monkeypatch):
    seen = []
    def execute(cmd, **kwargs):
        seen.append(cmd)
        return SimpleNamespace(returncode=6)
    monkeypatch.setattr(run.subprocess, "run", execute)
    codes = run._run_samples(Path("job.yaml"), [Path(str(i)) for i in range(3)], None,
                            serial=True, offline=True)
    assert codes == [6, None, None] and len(seen) == 1


def test_semantic_history_keeps_ranked_diagnosis_and_canonical_test_metrics():
    assert {"dx_hit", "tests_recall", "tests_precision", "disc_recall"} <= set(run.DIMS)
    assert "dx_hit" in run.BINARY


def test_the_cache_reading_covers_the_repeated_cases_only(tmp_path):
    billed = {"status": "measured", "in_fresh": 1, "in_cached": 3}
    (tmp_path / "eval.jsonl").write_text("".join(
        json.dumps({"case": case, "solver": "m", "billed": billed}) + "\n" for case in "abc"))
    assert [run._cache_by_sample([tmp_path], {"m"}, cases)[0]["n_rows_measured"] for cases in (None, {"a"})] == [3, 1]


def test_two_nonempty_runs_out_of_three_cannot_produce_a_noise_floor(monkeypatch, tmp_path):
    job = tmp_path / "job.yaml"
    job.write_text("job_id: j\ntask_type: joint_dx\n")
    source = tmp_path / "results/joint_dx/j/source"
    source.mkdir(parents=True)
    monkeypatch.setattr(run, "ROOT", tmp_path)
    monkeypatch.setenv("HAENV_OUTPUT_ROOT", str(tmp_path))
    monkeypatch.setattr(run, "pick_source_batch", lambda *a: source)
    monkeypatch.setattr(run, "_assert_samples_distinct", lambda dirs: dirs)
    monkeypatch.setattr(run, "_load", lambda path, models, **kw:
                        {} if path.name.endswith("pk3") else {("case", "model"): {"dx_hit": True}})
    monkeypatch.setattr(run, "_aggregate", lambda *a: pytest.fail("Aggregated only two usable repeats"))
    assert run.main([str(job), "--report-only"]) == 1


def test_semantic_reliability_never_reads_proxy_when_judgments_absent(tmp_path):
    (tmp_path / "eval.jsonl").write_text(json.dumps({"case": "c", "solver": "model",
        "geometry": "single", "gold_kind": "ddx:unified", "dx_hit": 1., "overall": "SCORED"}) + "\n")
    assert run._load(tmp_path, None, semantic=True) == {}


def test_not_applicable_atoms_never_count_as_failed_repetitions():
    samples = [{("a", "model"): {"dx_hit": 1.}, ("b", "model"): {"dx_hit": None}}
               for _ in range(3)]
    report = run._aggregate(samples)
    dim = report["dims"]["dx_hit"]
    assert dim["pass_k"]["pass^3"] == 1.
    assert dim["n_grids"] == 1 and dim["n_excluded_missing"] == 1


def test_missing_dimension_on_different_cases_is_not_noise():
    samples = [{("a", "model"): {"dx_hit": 1.}, ("b", "model"): {"dx_hit": None}},
               {("a", "model"): {"dx_hit": None}, ("b", "model"): {"dx_hit": 0.}}]
    report = run._aggregate(samples)
    assert "dx_hit" not in report["dims"]
    assert report["noise_floor_max"] is None
