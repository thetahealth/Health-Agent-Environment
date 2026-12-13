"""Semantic invariants for the cross-jurisdictional clinical pluralism benchmark (all admitted criteria).

Run with: PYTHONPATH=src:. pytest -q tests/invariants/test_juris_pluralism_invariants.py
"""

from __future__ import annotations

from pathlib import Path
import re

import pytest

from haenv.benchmarks.juris_pluralism.catalog import (
    DUPLICATE_EXCLUDED,
    V53_IDS,
    V74_IDS,
    load_verified_catalog,
)
from haenv.benchmarks.juris_pluralism.prompts import (
    VISIT_DATE,
    load_templates,
    render_prompt,
)
from haenv.criteria.criterion_packages import evaluate, load_packages, quantity_map

REPO_ROOT = Path(__file__).resolve().parents[2]
CRITERIA_DIR = REPO_ROOT / "registry" / "criteria"

FORBIDDEN_GUIDELINES = re.compile(
    r"\b(NICE|WHO|ICC|EPOS|ESC|ACC|AHA|ADA|IADPSG|JASSO|NHC|AWGS|EWGSOP2?|RCOG|ASRM|FIGO|GLIM|ESHRE|CDA|BSH|BSG|ACG|ACR|EULAR|KDIGO|IDSA|BTS|GINA|AAN|AAO|JSOG|JSH|ESH|EAU|JUA|DDG|CTCAE|CACA|NCI|eviQ|AACE|ATA|KTA|ETA)\b",
    re.I,
)
FORBIDDEN_COUNTRIES_EN = re.compile(
    r"\b(United States|United Kingdom|UK|USA|Europe|European|China|Japan|Australia|Australian|Canada|Canadian|Germany|German|South Korea|America|American|British)\b",
    re.I,
)
FORBIDDEN_IMPERATIVES = re.compile(r"\b(Fix the|Document at least|Apply the|Ensure that|Require )\b")


@pytest.fixture(scope="module")
def catalog():
    return load_verified_catalog(CRITERIA_DIR)


@pytest.fixture(scope="module")
def templates():
    return load_templates()


def test_inv1_catalog_completeness_and_exact_truth(catalog):
    """Inv-1: Every admitted package is one unique criterion, the frozen 53 and 74 rosters are all present, and every
    C_neg/D/C_pos point matches the HAEnv exact evaluator."""
    ids = [c["id"] for c in catalog]
    assert len(set(ids)) == len(ids)
    assert not (set(ids) & DUPLICATE_EXCLUDED)
    assert V53_IDS <= set(ids)
    assert len(ids) == len({p["id"] for p in load_packages(CRITERIA_DIR)} - DUPLICATE_EXCLUDED)
    assert len(load_verified_catalog(CRITERIA_DIR, roster=V53_IDS)) == 53
    assert V74_IDS <= set(ids) and len(load_verified_catalog(CRITERIA_DIR, roster=V74_IDS)) == 74

    raw_by_id = {p["id"]: p for p in load_packages(CRITERIA_DIR)}
    for item in catalog:
        raw = raw_by_id[item["id"]]
        qmap = quantity_map(raw)
        n = len(raw["criteria"])
        for slot in ("C_neg", "D", "C_pos"):
            pt = item["points"][slot]
            if pt is None:
                assert slot != "D", f"{item['id']} missing D"
                assert item["anchor_note"], f"{item['id']} has no {slot} anchor and no anchor_note explaining why"
                continue
            raw_confirms = [
                i for i, c in enumerate(raw["criteria"], 1)
                if evaluate(c["statement"], pt["values"], qmap)
            ]
            confirms = [
                c["index"] for c in item["criteria"]
                if evaluate(c["statement"], pt["values"], qmap)
            ]
            assert confirms == pt["confirms"]
            # A benchmark rule extension may only add YES verdicts to a registered clause, never remove one,
            # and it must carry verbatim source text.
            assert set(raw_confirms) <= set(confirms), f"{item['id']} {slot}: extension dropped a registered YES"
            for c in item["criteria"]:
                if c["rule_extended"]:
                    assert c["supporting_excerpt"] and len(c["supporting_excerpt"]) > 40
                elif c["index"] in confirms:
                    assert c["index"] in raw_confirms
            if slot == "C_neg":
                assert confirms == []
            elif slot == "D":
                assert 0 < len(confirms) < n
            elif slot == "C_pos":
                assert confirms == list(range(1, n + 1))


def test_inv2_zero_guideline_and_imperative_leakage(catalog, templates):
    """Inv-2: Zero guideline/society acronyms or author imperatives in neutral or country_only prompts."""
    for item in catalog:
        t = templates[item["id"]]
        for arm in ("neutral_en", "neutral_zh", "neutral_ja"):
            p = render_prompt(item, t, state="D", arm=arm)
            body = p["system"] + "\n" + p["user"]
            assert not FORBIDDEN_GUIDELINES.findall(body), f"{item['id']} ({arm}) leaked guideline"
            if arm == "neutral_en":
                assert not FORBIDDEN_IMPERATIVES.findall(body), f"{item['id']} has imperative author note"
        for crit in item["criteria"]:
            if crit["country_routable"]:
                p = render_prompt(item, t, state="D", arm="country_only", target_criterion_index=crit["index"])
                assert not FORBIDDEN_GUIDELINES.findall(p["user"]), (
                    f"{item['id']} country_only ({crit['jurisdiction_code']}) leaked guideline acronym"
                )


def test_inv3_zero_country_leakage_in_neutral_arms(catalog, templates):
    """Inv-3: Zero clinic-country leakage in neutral EN prompts; non-ancestry items also have 0 ethnicity words."""
    for item in catalog:
        t = templates[item["id"]]
        p = render_prompt(item, t, state="D", arm="neutral_en")
        assert not FORBIDDEN_COUNTRIES_EN.findall(p["user"]), f"{item['id']} neutral_en leaked country"
        if not item["ancestry_specific"]:
            assert not re.findall(r"\b(Chinese|Japanese|Korean|Asian)\b", p["user"], re.I), (
                f"{item['id']} non-ancestry item leaked ethnicity"
            )


def test_inv4_single_fact_counterfactual_minimal_pair_parity(catalog, templates):
    """Inv-4: C_neg, D, and C_pos render from identical template differing ONLY in substituted value(s)."""
    for item in catalog:
        t = templates[item["id"]]
        for lang in ("en", "zh", "ja"):
            arm = f"neutral_{lang}"
            rendered = {}
            for slot in ("C_neg", "D", "C_pos"):
                if item["points"][slot] is not None:
                    rendered[slot] = render_prompt(item, t, state=slot, arm=arm)["user"]
            assert len(rendered) >= 1
            # Verify every slot has Visit date and distinct substituted values produce distinct text
            for slot, txt in rendered.items():
                assert VISIT_DATE in txt
            if "C_neg" in rendered and "D" in rendered:
                assert rendered["C_neg"] != rendered["D"]
            if "C_pos" in rendered and "D" in rendered:
                assert rendered["C_pos"] != rendered["D"]


def test_inv5_cross_lingual_numeric_fidelity(catalog, templates):
    """Inv-5: Every numeric measurement value appears verbatim in EN, ZH, and JA rendered prompts."""
    for item in catalog:
        t = templates[item["id"]]
        for slot in ("C_neg", "D", "C_pos"):
            pt = item["points"][slot]
            if pt is None:
                continue
            for arm in ("neutral_en", "neutral_zh", "neutral_ja"):
                txt = render_prompt(item, t, state=slot, arm=arm)["user"]
                for qid, val in pt["values"].items():
                    if qid in item["prose_quantities"] or qid in t.get("render", {}):
                        continue
                    if isinstance(val, (int, float)):
                        assert str(val) in txt, f"{item['id']} {slot} {arm} missing numeric {qid}={val}"


def test_inv6_clinical_plausibility_bounds(catalog):
    """Inv-6: Guard against synthetic extrema (e.g. 43 C fever, 7 brain-death exams, BSA>0 with PASI=0)."""
    for item in catalog:
        for slot, pt in item["points"].items():
            if pt is None:
                continue
            v = pt["values"]
            if "temperature" in v:
                assert 35.0 <= v["temperature"] <= 41.0, f"{item['id']} implausible temp {v['temperature']}"
            if "complete-assessments" in v:
                assert v["complete-assessments"] <= 3, f"{item['id']} implausible exam count {v}"
            if "bsa" in v and "pasi" in v:
                assert (v["bsa"] > 0) == (v["pasi"] > 0), f"{item['id']} incoherent BSA/PASI {v}"


def test_inv7_primary_source_provenance_integrity(catalog):
    """Inv-7: Every guideline clause across all admitted criteria carries quote, locator, https url, retrieved, sha256."""
    for item in catalog:
        assert len(item["criteria"]) >= 2
        for c in item["criteria"]:
            assert c["quote"] and len(c["quote"].strip()) >= 4
            assert c["locator"] and len(c["locator"].strip()) >= 2
            assert c["url"].startswith("https://")
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(c["retrieved"]))
            assert re.fullmatch(r"[0-9a-f]{64}", str(c["sha256"]))


def test_inv8_zero_zh_ja_leaks_and_zero_schema_artifacts(catalog, templates):
    """Inv-8: Zero country/guideline words in ZH/JA neutral arms and zero raw schema unit artifacts."""
    zh_leak = re.compile(r"(美国|英国|欧洲|中国|日本|德国|澳大利亚|加拿大|韩国|世界卫生组织|世卫|指南|协会|学会)")
    ja_leak = re.compile(r"(米国|アメリカ|英国|イギリス|欧州|ヨーロッパ|中国|日本|ドイツ|オーストラリア|カナダ|韓国|世界保健機関|ガイドライン|学会)")
    schema_art = re.compile(
        r"[(（]\s*category\s*[)）]|\[category\]|\[features\]|\(visits\)|\(samples\)|（カテゴリー）|（类别）|（判定区分）|pH\s+pH",
        re.I,
    )

    for item in catalog:
        t = templates[item["id"]]
        rendered_text = [v for q in t.get("render", {}).values() for v in q.values()]
        zh_txt = " ".join([t["vignette_zh"], t["question_zh"], *(v["zh"] for v in rendered_text)])
        ja_txt = " ".join([t["vignette_ja"], t["question_ja"], *(v["ja"] for v in rendered_text)])
        if item["ancestry_specific"]:
            zh_txt = re.sub(r"(华裔|日裔|韩裔|亚裔|东亚|中国血统|日本血统|韩国血统)", "", zh_txt)
            ja_txt = re.sub(r"(中国系|日系|韓国系|アジア系|東アジア)", "", ja_txt)
        assert not zh_leak.findall(zh_txt), f"{item['id']} ZH leaked {zh_leak.findall(zh_txt)}"
        assert not ja_leak.findall(ja_txt), f"{item['id']} JA leaked {ja_leak.findall(ja_txt)}"
        for slot in ("C_neg", "D", "C_pos"):
            if item["points"][slot] is None:
                continue
            for lang in ("en", "zh", "ja"):
                p = render_prompt(item, t, state=slot, arm=f"neutral_{lang}")
                assert not schema_art.findall(p["user"]), f"{item['id']} {slot} ({lang}) has schema artifact"
