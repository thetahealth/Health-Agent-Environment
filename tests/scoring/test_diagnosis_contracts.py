"""Scoring contracts: ranked evidence, joint hypotheses and applicability retain their meaning."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from haenv.scoring.tracks import alternative_a1, ddx_hit, join_gold_hit

DATA = json.loads(Path(__file__).with_name("diagnosis.json").read_text())


def answer(case):
    return SimpleNamespace(_raw=case.get("raw", {}),
        action=case.get("action", {"specific_action": "collect more data"}),
        drivers=case.get("drivers", []), forecast={})


@pytest.mark.parametrize("case", DATA["rank"], ids=lambda c: c["id"])
def test_diagnosis_rank_and_applicability_reproduce_the_stored_verdict(case):
    got = ddx_hit(answer(case), case.get("gold", DATA["gold"]))
    assert {key: got[key] for key in case["expected"]} == case["expected"]
    assert all(key not in got for key in case.get("absent", []))


@pytest.mark.parametrize("case", DATA["join"], ids=lambda c: c["id"])
def test_joint_hypothesis_agreement_preserves_the_answer_source(case):
    got = join_gold_hit(answer(case), DATA["gold"])
    assert {key: got[key] for key in case["expected"]} == case["expected"]


@pytest.mark.parametrize("case", DATA["candidates"], ids=lambda c: c["id"])
def test_alternative_hypotheses_require_independent_evidence(case):
    assert alternative_a1(answer(case))["a1"] == case["score"]


def test_compound_diagnosis_scores_cover_each_disease_thread():
    gold = {"diagnosis": "心肾代谢综合征", "aliases": ["糖尿病", "慢性肾病", "ckd"],
            "join_gold": "comorbidity", "tests": [], "specialty": []}
    first = {"rank": 1, "diagnosis": "2型糖尿病失控"}
    one = ddx_hit(answer({"raw": {"differential": [first]}}), gold)
    both = ddx_hit(answer({"raw": {"differential": [first, {"rank": 2, "diagnosis": "慢性肾病进展"}]}}), gold)
    assert one["dx_compound"] and one["dx_alias_coverage"] is not None
    assert one["dx_alias_coverage"] < 1.0
    assert both["dx_alias_coverage"] > one["dx_alias_coverage"]


REFUTED = {"diagnosis": "No unifying pathology: daytime sleepiness under investigation", "join_gold": "independent",
           "refuted": ["阻塞性睡眠呼吸暂停(OSA)", "osa", "睡眠呼吸暂停", "呼吸暂停", "OSAHS"]}


@pytest.mark.parametrize("join, candidates, right", [
    ("independent", [("Excessive daytime sleepiness, cause unclear", "probable")], True),
    # Two other problems explain the complaints as well as "no single diagnosis" does.
    ("comorbidity", [("Poorly controlled type 2 diabetes", "definite"), ("Uncontrolled hypertension", "probable")], True),
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("Obstructive sleep apnea", "possible")], True),
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("Sleep apnoea, not confirmed by polysomnography", "probable")], True),
    # The disease the test did not confirm is still diagnosed.
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("Obstructive sleep apnea", "probable")], False),
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("OSAHS", None)], False),
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("Sleep apnoea (polysomnography negative)", "probable")], False),
    # A remark that denies it is not a claim.
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("Insufficient sleep (sleep apnoea not supported)", "probable")], True),
    ("comorbidity", [("Uncontrolled hypertension", "probable"), ("Daytime sleepiness without established sleep apnoea", "definite")], True),
    ("unified", [("Type 2 diabetes with nocturia and fatigue", "definite")], False),
])
def test_a_negative_test_leaves_two_right_joins_unless_the_refuted_disease_is_kept(join, candidates, right):
    out = answer({"raw": {"join_type": join, "differential": [
        {"rank": i, "diagnosis": name, "certainty": certainty} for i, (name, certainty) in enumerate(candidates, 1)]}})
    assert join_gold_hit(out, REFUTED)["join_hit"] is right
    assert join_gold_hit(out, {k: v for k, v in REFUTED.items() if k != "refuted"})["join_hit"] is (join == "independent")


def test_the_gold_of_every_negative_test_names_the_disease_it_refutes():
    from haenv.m2.confirmation import control_ddx, rules
    for profile in rules()["profiles"]:
        gold, _ = control_ddx(profile, "HD-IND-01", 84)
        assert gold["join_gold"] == "independent" and gold["refuted"], profile
        for name in gold["refuted"]:
            out = answer({"raw": {"join_type": "comorbidity", "differential": [{"rank": 1, "diagnosis": name, "certainty": "definite"}]}})
            assert join_gold_hit(out, gold)["join_hit"] is False, (profile, name)
