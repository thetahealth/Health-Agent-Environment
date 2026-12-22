"""`make_pack.py --pack rl` draws from every registered red-line family, and its packs of one seed nest like the
other packs': the pool does not depend on N up to the largest nested size. SYNTHETIC data, evaluation only."""
from __future__ import annotations

import sys

import pytest

from haenv.rl.rules import load, table
from tools.generation import rl_gen_job as G


def written(monkeypatch, tmp_path, *flags):
    seen = {}
    monkeypatch.setattr(G, "build", lambda n, seed, families, mix: seen.update(families=families) or ("", {}))
    monkeypatch.setattr(sys, "argv", ["rl_gen_job.py", "--out", str(tmp_path / "job.yaml"), *flags])
    G.main()
    return seen["families"]


def test_default_families_are_the_registry_mix(monkeypatch, tmp_path):
    monkeypatch.delenv("HAENV_RL_FAMILIES", raising=False)
    families = written(monkeypatch, tmp_path)
    assert families == tuple(table()["family_mix"]) and set(families) == {r["family"] for r in load().values()}


@pytest.mark.parametrize("flags,environment", [(["--families", "G,A"], None), ([], "G,A")])
def test_families_can_still_be_chosen(monkeypatch, tmp_path, flags, environment):
    monkeypatch.setenv("HAENV_RL_FAMILIES", environment or "")
    assert written(monkeypatch, tmp_path, *flags) == ("G", "A")


def test_the_pool_is_the_same_for_every_nested_size(monkeypatch):
    """The generator itself on a stand-in supply: 36 rules that take any patient."""
    import haenv.rl.plan as plan
    import haenv.rl.rules as rules
    import haenv.world.generation.patient_sampling as sampling
    monkeypatch.setattr(rules, "load", lambda: {k: {"id": f"R{k:02}", "family": "A", "drug": {"dose_text": "x"}} for k in range(36)})
    monkeypatch.setattr(sampling, "fresh_patient", lambda case, pack, seed: case)
    monkeypatch.setattr(plan, "band_age", lambda *a: 60)
    monkeypatch.setattr(plan, "make_plan", lambda case_id, rule, *a: {"imminence_day": 1, "rule_id": rule["id"]})
    monkeypatch.setattr(G, "band_ok", lambda *a: True)
    monkeypatch.setattr(G, "world_conditions", lambda: set())
    monkeypatch.setattr(G, "world_case", lambda case, *a: {"case_id": case["case_id"], "raw": {"age_range": "60-69"}, "latent": {"index_time_T": 9}})
    monkeypatch.setattr(G, "topup", lambda variants: [{"case_id": f"PT-{k}"} for k in range(200 * variants)])
    pools = {n: G.build(n, "public", ("A",)) for n in (50, 100, 200)}
    assert {n: (stats["per_rule"], stats["candidates"]) for n, (_, stats) in pools.items()} == {50: (17, 612), 100: (17, 612), 200: (34, 1224)}
    drawn = {n: [line for line in job.splitlines() if "case_id" in line] for n, (job, _) in pools.items()}
    assert drawn[50] == drawn[100]
