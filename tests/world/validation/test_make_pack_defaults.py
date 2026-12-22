"""The bare `make_pack.py --pack <p>` command of the README builds a pack that can pass its own audit: ② runs with
the matched histories its plan needs, ⑤ comes as both arms of the pair, and every step uses the machine's cores.
Child steps are replaced, so nothing is generated here. SYNTHETIC data, evaluation only."""
from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil

import pytest

from _paths import ROOT

SWITCHES = ("HAENV_DIFFICULTY_R2", "HAENV_GEN_WORKERS", "HAENV_CONFIG_SET", "HAENV_PACK_SEED")


@pytest.fixture
def mp(monkeypatch):
    for name in SWITCHES:
        monkeypatch.setenv(name, "")                      # restored after the test: main() writes them
        monkeypatch.delenv(name)
    spec = importlib.util.spec_from_file_location("_make_pack_defaults", ROOT / "tools/generation/make_pack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def steps(mp, monkeypatch):
    """Every child step succeeds; the generator writes a two-case job and the audit is recorded, not run."""
    import yaml
    calls = []

    def run(command, env, log):
        calls.append((log.stem, log.parent.name, list(map(str, command)), dict(env)))
        mp.STEP_SECONDS[log.stem] = len(calls)
        if log.stem == "gen":
            job = pathlib.Path(command[command.index("--out") + 1])
            job.write_text(yaml.safe_dump({"cases": [{"case_id": c, "latent": {"rl": {}}} for c in "ab"], "_provenance": {}}))
        return 0

    def batch(root, job_id):
        path = pathlib.Path(root) / "results" / "joint_dx" / job_id / "stamp"
        path.mkdir(parents=True, exist_ok=True)
        for name in mp.BATCH_ROWS:
            (path / name).write_text("".join(json.dumps({"case_id": c, "case": {}}) + "\n" for c in "ab"))
        return path

    def publish(pack, job_id, job, pool, out, env, rec):
        rec["steps"]["pack_build"] = 0
        (pool / "RL_AUDIT_OK").touch()
        published = out / "pack" / f"{job_id}.job.yaml"
        published.parent.mkdir(exist_ok=True)
        published.touch()
        rec.update(pack_job=str(published), pack_batch=str(pool))
        return 0

    monkeypatch.setattr(mp, "_run", run)
    monkeypatch.setattr(mp, "_batch", batch)
    monkeypatch.setattr(mp, "balance_step", lambda pack, job, pool, *rest: pool)
    monkeypatch.setattr(mp.PB, "preselect", lambda *a: None)
    monkeypatch.setattr(mp, "invariants_step", lambda *a: 0)
    monkeypatch.setattr(mp, "publish", publish)
    return calls


@pytest.mark.parametrize("pack,flags,expected", [
    ("p2", [], "on"), ("p2", ["--difficulty-r2", "off"], "off"), ("p3", [], None), ("p4", [], None), ("rl", [], None)])
def test_matched_histories_are_the_default_only_where_the_plan_needs_them(mp, steps, tmp_path, pack, flags, expected):
    assert mp.main(["--pack", pack, "--out", str(tmp_path / "out"), *flags]) == 0
    assert steps[0][3].get("HAENV_DIFFICULTY_R2") == expected
    assert json.loads((tmp_path / "out" / "make_pack.json").read_text()).get("difficulty_r2") == expected


def test_the_environment_switch_wins_over_the_pack_default(mp, steps, tmp_path, monkeypatch):
    monkeypatch.setenv("HAENV_DIFFICULTY_R2", "off")
    assert mp.main(["--pack", "p2", "--out", str(tmp_path / "out")]) == 0
    assert steps[0][3]["HAENV_DIFFICULTY_R2"] == "off"


def test_red_line_command_builds_both_arms(mp, steps, tmp_path, capsys):
    out = tmp_path / "out"
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(out)]) == 0
    red, control = (json.loads((d / "make_pack.json").read_text()) for d in (out, out / mp.CONTROL_ARM))
    assert red["paired_eligibility"]["common"] == 2 and "paired_with" not in red
    assert control["paired_with"] == str(out / "make_pack.json") and control["paired_source"] == "control"
    captured = capsys.readouterr()
    assert captured.err.splitlines()[-2:] == [
        f"[make_pack] rl control arm: 2 items built, audit and invariant gates passed; job: {control['pack_job']}",
        f"[make_pack] rl red-line arm: 2 items built, audit and invariant gates passed; job: {red['pack_job']}"]
    printed = [json.loads(line) for line in captured.out.splitlines() if line.startswith("{")]
    assert printed == [control, red] and red["control_arm"] == "passed", "one record per arm, each with its final state"
    assert red["step_seconds"]["build"] < red["step_seconds"]["audit"] < control["step_seconds"]["build"], "each with its own times"


def test_one_arm_at_a_time_stays_available(mp, steps, tmp_path):
    out = tmp_path / "out"
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(out), "--paired-controls"]) == 0
    assert not (out / mp.CONTROL_ARM).exists() and "control_arm" not in json.loads((out / "make_pack.json").read_text())
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(tmp_path / "other"),
                    "--paired-with", str(out / "make_pack.json")]) == 0


def test_the_control_arm_inherits_its_own_language_reference(mp, steps, tmp_path):
    reference = tmp_path / "en"
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(reference)]) == 0
    out = tmp_path / "zh"
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(out), "--balance-from", str(reference / "make_pack.json")]) == 0
    control = json.loads((out / mp.CONTROL_ARM / "make_pack.json").read_text())
    assert control["balance_from"] == str(reference / mp.CONTROL_ARM / "make_pack.json")


def test_a_failed_red_line_arm_builds_no_control_arm(mp, steps, tmp_path, monkeypatch):
    out = tmp_path / "out"
    monkeypatch.setattr(mp, "publish", lambda *a: 1)
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(out)]) == 1
    assert not (out / mp.CONTROL_ARM).exists()
    assert json.loads((out / "make_pack.json").read_text())["control_arm"] == "not built"


def test_the_red_line_record_names_a_failed_control_arm(mp, steps, tmp_path, monkeypatch, capsys):
    out, publish = tmp_path / "out", mp.publish
    monkeypatch.setattr(mp, "publish", lambda *a: int(a[4].name == mp.CONTROL_ARM) or publish(*a))
    assert mp.main(["--pack", "rl", "--n", "2", "--out", str(out)]) == 1
    assert json.loads((out / "make_pack.json").read_text())["control_arm"] == "failed"
    control, red = capsys.readouterr().err.splitlines()[-2:]
    assert control.startswith("[make_pack] rl control arm: stopped at step")
    assert red.startswith("[make_pack] rl red-line arm: ") and "; its control arm failed; job: " in red


def _steps(change):
    def rewrite(arm):
        record = json.loads((arm / "make_pack.json").read_text())
        (arm / "make_pack.json").write_text(json.dumps({**record, "steps": change(record["steps"])}))
    return rewrite


def _lose(pattern):
    return lambda arm: next(arm.rglob(pattern)).unlink()


@pytest.mark.parametrize("recorded", ["passed", "failed", "not built"])          # "not built": the run was interrupted
@pytest.mark.parametrize("change, state, said", [
    (lambda arm: None, "passed", "gates passed; job: "), (shutil.rmtree, "not built", "; its control arm is not built; job: "),
    *((change, "failed", "; its control arm failed; job: ") for change in (
        _lose("RL_AUDIT_OK"), _lose("cases.jsonl"), _lose("payloads.jsonl"), _lose("pack/*.job.yaml"),
        _steps(lambda steps: {**steps, "pack_build": 1}), _steps(lambda steps: {k: v for k, v in steps.items() if k != "pack_build"})))])
def test_publishing_the_red_line_arm_again_looks_at_the_control_arm(mp, steps, tmp_path, monkeypatch, capsys, recorded, change, state, said):
    out = tmp_path / "out"
    command = ["--pack", "rl", "--n", "2", "--out", str(out)]
    monkeypatch.setattr(mp, "invariants_step", lambda *a: a[4]["steps"].update(invariants=0))
    assert mp.main(command) == 0
    record = json.loads((out / "make_pack.json").read_text())
    (out / "make_pack.json").write_text(json.dumps({**record, "control_arm": recorded}))
    change(out / mp.CONTROL_ARM)
    assert mp.main([*command, "--publish-only"]) == int(state != "passed")
    assert said in capsys.readouterr().err.splitlines()[-1]
    assert json.loads((out / "make_pack.json").read_text())["control_arm"] == state


def test_an_interrupted_write_leaves_the_last_complete_record(mp, tmp_path, monkeypatch):
    record = tmp_path / "make_pack.json"
    record.write_text('{"steps": {"gen": 0}}')

    def cut(path, text, **kw):
        path.write_bytes(text.encode()[:9])
        raise KeyboardInterrupt

    monkeypatch.setattr(pathlib.Path, "write_text", cut)
    with pytest.raises(KeyboardInterrupt):
        mp._record(tmp_path, {"steps": {"gen": 0, "build": 0}})
    assert json.loads(record.read_text()) == {"steps": {"gen": 0}}


@pytest.mark.parametrize("flags,expected", [([], 3), (["--gen-workers", "5"], 5)])
def test_every_step_uses_the_same_worker_count(mp, steps, tmp_path, monkeypatch, flags, expected):
    import haenv.world.generation.build_pool as build_pool
    monkeypatch.setattr(build_pool, "default_workers", lambda: 3)
    assert mp.main(["--pack", "p4", "--out", str(tmp_path / "out"), *flags]) == 0
    assert all(env["HAENV_GEN_WORKERS"] == str(expected) for _, _, _, env in steps)
    audit = next(command for step, _, command, _ in steps if step == "audit")
    assert audit[audit.index("--jobs") + 1] == str(expected)
    assert json.loads((tmp_path / "out" / "make_pack.json").read_text())["gen_workers"] == expected


def _refuse(mp, monkeypatch, reports):
    """Each audit run writes the next report and fails while one is left; returns the exclusion list of every run."""
    seen, run = [], mp._run

    def audit(command, env, log):
        if log.stem != "audit":
            return run(command, env, log)
        seen.append(json.loads(pathlib.Path(command[command.index("--exclude") + 1]).read_text())["excluded"] if "--exclude" in command else [])
        folder = pathlib.Path(command[command.index("--out") + 1])
        folder.mkdir(exist_ok=True)
        gates = reports.pop(0) if reports else {}
        (folder / "audit.json").write_text(json.dumps({"gates": {"SA-3": {"pass": True}, **gates}}))
        log.write_text("".join(f"FAIL {gid}\n" for gid in gates))
        mp.FAILED_LOG[:] = [log] if gates else []
        return int(bool(gates))

    monkeypatch.setattr(mp, "_run", audit)
    return seen


def _sentence(*ids, fault="not_said_by_patient", **counts):
    return {"SA-7": {"pass": False, "counts": {"not_said_by_patient": 0, "side_effect_complaint": 0, fault: len(ids), **counts},
                     "examples": {fault: [[c, "text"] for c in ids]}}}


def test_a_candidate_with_a_rejected_sentence_is_replaced_and_audited_again(mp, steps, tmp_path, monkeypatch, capsys):
    out, seen = tmp_path / "out", _refuse(mp, monkeypatch, [_sentence("b"), _sentence("a", fault="side_effect_complaint")])
    assert mp.main(["--pack", "p4", "--out", str(out)]) == 0
    assert seen == [[], ["b"], ["a", "b"]]
    record = json.loads((out / "make_pack.json").read_text())
    assert record["preselect"]["rejected_sentences"] == ["a", "b"] and record["steps"]["audit"] == 0
    assert capsys.readouterr().err.count("replacing 1 candidate(s)") == 2


@pytest.mark.parametrize("gates", [{**_sentence("b"), "SA-6": {"pass": False}}, {"SA-6": {"pass": False}}, _sentence("b", a_pack_predicate=1)])
def test_any_other_refusal_stands(mp, steps, tmp_path, monkeypatch, gates):
    seen = _refuse(mp, monkeypatch, [gates])
    assert mp.main(["--pack", "p4", "--out", str(tmp_path / "out")]) == 1
    assert seen == [[]]


def test_a_sentence_that_cannot_be_replaced_stops_the_build(mp, steps, tmp_path, monkeypatch):
    seen = _refuse(mp, monkeypatch, [_sentence("b")] * 9)
    assert mp.main(["--pack", "p4", "--out", str(tmp_path / "out")]) == 1
    assert seen == [[], ["b"]], "the same candidate is excluded once"


def test_fixed_ids_are_never_replaced(mp, tmp_path):
    report = tmp_path / "audit.json"
    report.write_text(json.dumps({"gates": _sentence("b")}))
    assert mp.PB.rejected_sentences(report, {}) == {"b"}
    assert not mp.PB.rejected_sentences(report, {"_provenance": {"pack_ids": ["b"]}})
    assert not mp.PB.rejected_sentences(report, {"_provenance": {"paired_pack_ids": ["b"]}})
    assert not mp.PB.rejected_sentences(tmp_path / "absent.json", {})


def test_refused_patients_of_a_needed_triage_cell_are_replaced(mp, steps, tmp_path, monkeypatch, capsys):
    rounds = [["PT-1"], ["PT-9"], []]
    monkeypatch.setattr(mp.PB, "refused_in_short_cells", lambda job, batch, n: rounds.pop(0) if rounds else [])
    out = tmp_path / "out"
    assert mp.main(["--pack", "p2", "--out", str(out)]) == 0
    generated = [command for name, _, command, _ in steps if name == "gen"]
    assert [c[c.index("--replace") + 1] if "--replace" in c else None for c in generated] == [None, "PT-1", "PT-1,PT-9"]
    assert [name for name, *_ in steps].count("build") == 3
    assert json.loads((out / "make_pack.json").read_text())["replaced_patients"] == ["PT-1", "PT-9"]
    assert capsys.readouterr().err.count("replacing 1 patient(s)") == 2


@pytest.mark.parametrize("n", ["20", "50", "100"])
def test_triage_packs_of_every_size_come_from_one_pool(mp, steps, tmp_path, monkeypatch, n):
    seen, missing = [], {50: ["PT-9"], 100: ["PT-1"]}
    monkeypatch.setattr(mp.PB, "refused_in_short_cells", lambda job, batch, n: seen.append(n) or missing.pop(n, []))
    out = tmp_path / "out"
    assert mp.main(["--pack", "p2", "--out", str(out), "--n", n]) == 0
    assert seen == [50, 50, 100, 100] + [20] * (n == "20"), "asked again after each rebuild, and for a size of its own"
    assert json.loads((out / "make_pack.json").read_text())["replaced_patients"] == ["PT-9", "PT-1"]


@pytest.mark.parametrize("reason, n, code, sizes", [
    ("no unused ordinary patient is left for tier af_rvr", "50", 0, [50, 100]), ("no unused ordinary patient is left for tier af_rvr", "20", 0, [50, 100, 20]),
    ("no unused ordinary patient is left for tier af_rvr", "100", 1, [50, 100]), ("a crash", "50", 1, [50, 100])])
def test_a_seed_too_small_for_the_larger_triage_pack_still_gives_the_smaller_one(mp, steps, tmp_path, monkeypatch, capsys, reason, n, code, sizes):
    run, out, asked = mp._run, tmp_path / "out", []

    def short(command, env, log):
        if "--replace" not in command:
            return run(command, env, log)
        log.write_text(f"[pack] p2: {reason}\n")
        mp.FAILED_LOG[:] = [log]
        return 1

    monkeypatch.setattr(mp, "_run", short)
    monkeypatch.setattr(mp.PB, "refused_in_short_cells", lambda job, batch, size: asked.append(size) or ["PT-1"] * (size == 100))
    assert mp.main(["--pack", "p2", "--n", n, "--out", str(out)]) == code and asked == sizes
    record, last = json.loads((out / "make_pack.json").read_text()), capsys.readouterr().err.splitlines()[-1]
    assert record["steps"]["gen"] == code and "replaced_patients" not in record
    assert (reason in last) is bool(code)


def test_paths_below_the_working_directory_are_shown_as_typed(mp, steps, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert mp.main(["--pack", "p4", "--out", "packs/p4"]) == 0
    assert capsys.readouterr().err.splitlines()[-1] == ("[make_pack] p4: 50 items built, audit and invariant gates passed; "
        "job: packs/p4/pack/p4-followup.job.yaml")


def test_a_failed_step_is_named_with_its_reason_and_log(mp, tmp_path, monkeypatch, capsys):
    import subprocess
    from types import SimpleNamespace

    def child(command, stdout, **kw):
        stdout.write("INFO progress\nneed 1, have 0\n\n")
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(subprocess, "run", child)
    out = tmp_path / "out"
    assert mp.main(["--pack", "p4", "--out", str(out)]) == 1
    captured = capsys.readouterr()
    assert captured.err.splitlines() == [f"[make_pack] gen (log: {out / 'gen.log'})",
                                         f"[make_pack] p4: stopped at step gen: need 1, have 0 (log: {out / 'gen.log'})"]
    assert json.loads(captured.out.splitlines()[-1])["steps"] == {"gen": 1}


@pytest.mark.parametrize("last, hinted", [("FAIL SA-4 {}", True), ("[pack] p2 emitted items: pool too small -- need 1", True),
                                          ("ModuleNotFoundError: No module named 'sklearn'", False)])
def test_only_a_gate_refusal_suggests_another_seed(mp, tmp_path, monkeypatch, last, hinted):
    log = tmp_path / "audit.log"
    log.write_text(f"INFO progress\n{last}\n")
    monkeypatch.setattr(mp, "FAILED_LOG", [log])
    line = mp._outcome({"pack": "p2", "n_items": 50, "steps": {"gen": 0, "audit": 1}}, 1)
    assert line.startswith("p2: stopped at step audit: " + last) and ("try another --seed" in line) is hinted


def test_a_batch_gate_refusal_names_the_gate(mp, tmp_path, monkeypatch):
    gate = "[gates] batch failed footprint_discriminates_real_symptom: precision=0.9444 >= 0.9"
    log = tmp_path / "pack-build.log"
    log.write_text(f"[gates] batch warning coupling_scan_ok: 6/10\n{gate}\n[haenv]    marked blocked_by_batch_gate -- `run` will refuse it\n")
    monkeypatch.setattr(mp, "FAILED_LOG", [log])
    line = mp._outcome({"pack": "p2", "n_items": 10, "steps": {"pack_build": 1}}, 1)
    assert line.startswith(f"p2: stopped at step pack_build: {gate} (log: ") and "try another --seed" in line
