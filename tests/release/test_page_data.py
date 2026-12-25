"""The data of the patient page, and the port of the generator that runs in the browser."""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess

import pytest
from _paths import ROOT

from web.demo import page_data

DEMO = ROOT / "web/demo"


@pytest.fixture(scope="module")
def cases():
    return json.loads(page_data.DATA.read_text(encoding="utf-8"))["golden"]["cases"]


def test_the_data_is_what_the_package_computes():
    assert page_data.main(["--check"]) == 0


@pytest.mark.parametrize(("path", "steps", "same"), [
    ("/personas/DEMO-01/response/low", 1, True), ("/personas/DEMO-01/response/by_drug/metformin", 1, True),
    ("/personas/DEMO-01/response/low", 5, False), ("/personas/DEMO-01/response/by_drug/metformin", 5, False),
    ("/personas/DEMO-01/response/other", 1, False), ("/personas/DEMO-01/descent_k", 1, False), ("/kernel/ar_phi", 1, False),
    ("/wnoise/consts/sd_frac", 1, False), ("/golden/cases/0/weight/0/1", 1, False),
])
def test_only_a_drug_response_may_differ_and_only_in_its_last_place(path, steps, same):
    value = 1.0
    for _ in range(steps):
        value = math.nextafter(value, math.inf)
    assert (list(page_data.differences(1.0, value, path)) == []) is same


def test_a_difference_is_named_by_its_place():
    want = {"a": [1, {"b": 2}], "c": 3}
    assert list(page_data.differences(want, want)) == []
    assert list(page_data.differences(want, {"a": [1, {"b": 2.5}], "d": 3})) == ["/a/1/b is 2.5, computed 2", "/c is missing", "/d is not computed any more"]
    assert list(page_data.differences([1, 2], [1])) == [" is [1], computed [1, 2]"]


def test_the_golden_cases_reach_what_the_page_can_set(cases):
    assert {1, 2, 3, 7} <= {case["params"]["measure_per_week"] for case in cases}
    assert {"semaglutide", "tirzepatide", "metformin", "dulaglutide"} <= {case["params"]["drug"] for case in cases}
    assert all(case["dose"] and len(case["observed"]) == len(case["weight"]) for case in cases)
    assert any(seen != true for case in cases for seen, true in zip(case["observed"], case["weight"]))      # the scale's noise
    refused = {reason for case in cases for reason in case["gate"]}
    assert refused >= {"weekly_delta_exceeds_physio", "anchor_not_honored", "outcome_declared_not_derived", "drug_not_indicated"}
    assert any(not case["gate"] for case in cases)


def test_weight_goes_up_again_only_where_the_patient_regains(cases):
    """The day-to-day changes stay below 0.25 kg; the smallest regain is above 1 kg."""
    for case in cases:
        weights = [value for _, value in case["weight"]]
        rise = max(weights[weights.index(min(weights)):]) - min(weights)
        assert (rise > .5) == (case["params"]["outcome"] == "regain"), case["label"]


@pytest.mark.parametrize(("outcome", "driver", "low"), [
    ("regain", "poor_medication_adherence", .55), ("regain", "unknown_or_multifactorial", .8),
    ("maintain", "unknown_or_multifactorial", .95), ("maintain", "poor_medication_adherence", .4)])
def test_the_adherence_line_is_that_of_the_generator(outcome, driver, low):
    from haenv.app.job import CaseSpec
    from haenv.world.generation.build import premise_spec

    case = CaseSpec(case_id="ADH-01", raw={"disease": "T2D", "drug": "semaglutide", "sex": "F", "age_range": "45-49", "start_weight": 92.0,
                                           "nadir_weight": 80.0, "sampling_days": 1, "devices": ["smart_scale", "lab_panel"]},
                    latent={"index_time_T": 84, "course_end_day": 365, "outcome": outcome, "driver": driver, "adherence_low": low})
    generated = premise_spec(case, T=84)["adherence"]["trajectory"]
    assert [(point["day"], point["level"]) for point in generated] == [(point["ts"], point["value"]) for point in page_data._adh_traj(84, 365, low, outcome, driver)]


def test_the_port_draws_no_random_number():
    code = re.sub(r"/\*[\s\S]*?\*/|//.*", "", (DEMO / "gen.mjs").read_text(encoding="utf-8"))
    assert not re.search(r"Math\.random|crypto|blake2b|sha-?256", code, re.I)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_port_computes_the_golden_cases():
    done = subprocess.run(["node", str(DEMO / "gen_check.mjs")], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
