"""The facts behind the diagnosis answers name where they were read, and the published page is the registry's."""
import re

import pytest

from haenv.resources.registry import load_findings
from haenv.world.overlay import condition_registry
from tools.presentation import diagnosis_evidence_page as page

DOC = page.load()


def test_every_fact_names_a_source_and_every_disagreement_its_resolution():
    for fact in page.rows(DOC):
        assert fact["fact"].strip() and fact["result"] in page.RESULTS, fact
        assert ("resolution" in fact) == ("action" in fact) == (fact["result"] != "supported"), fact["fact"]
        assert fact.get("resolution", "open") in page.OUTCOMES, fact["fact"]
        assert fact["sources"] or fact["result"] == "no_source", fact["fact"]
        for s in fact["sources"]:
            assert s["source"] in DOC["sources"] and s["locator"].strip(), fact["fact"]
            assert len(s.get("quote", "").split()) <= 45, fact["fact"]


def test_every_source_is_used_and_has_an_address():
    used = {s["source"] for f in page.rows(DOC) for s in f["sources"]}
    assert used == set(DOC["sources"])
    for source in DOC["sources"].values():
        assert source["citation"].strip() and re.fullmatch(r"https://\S+", source["url"]), source


def test_a_publisher_that_reserves_reproduction_is_not_quoted():
    reserved = {k for k, s in DOC["sources"].items() if "ESC Guidelines for the management of heart failure" in s["citation"]}
    assert reserved
    assert not [s for f in page.rows(DOC) for s in f["sources"] if s["source"] in reserved and "quote" in s]


def test_published_page_matches_the_registry():
    assert page.PAGE.read_text(encoding="utf-8") == page.page()


# The registry says what the check concluded. Each pair fails when a correction is undone.
ROLES = {("HD-UNI-01", "DuodenalBiopsy"): "confirmatory", ("HD-UNI-02", "Capillaroscopy"): "confirmatory", ("HD-UNI-02", "ANA"): "supportive",
         ("HD-UNI-03", "SIJMRI"): "confirmatory", ("HD-UNI-03", "HLAB27"): "confirmatory", ("HD-UNI-04", "BronchoBiopsy"): "confirmatory",
         ("HD-UNI-04", "Ca"): "supportive", ("HD-UNI-06", "PancreaticMassImaging"): "confirmatory", ("HD-UNI-06", "CA199"): "supportive",
         ("JD-LADA", "Insulin"): "supportive", ("JD-B12", "Hcy_total"): "supportive", ("JD-CUSH", "Cortisol_am"): "supportive",
         ("JD-CUSH", "ACTH"): "supportive", ("JD-PCOS", "SHBG"): "supportive", ("JD-PCOS", "Insulin"): "supportive"}


@pytest.mark.parametrize("condition, finding", sorted(ROLES))
def test_role_follows_the_check(condition, finding):
    from haenv.resources.registry import load_condition_findings
    rows = {r["id"]: r for r in load_condition_findings(load_findings())[condition]["findings"]}
    assert rows[finding]["role"] == ROLES[condition, finding]


@pytest.mark.parametrize("condition, finding", [("JD-GRAVES", "TG"), ("HD-UNI-11", "ALP"), ("HD-UNI-11", "GGT"), ("HD-UNI-12", "TG")])
def test_a_contradicted_finding_is_not_declared(condition, finding):
    from haenv.resources.registry import load_condition_findings
    assert finding not in {r["id"] for r in load_condition_findings(load_findings())[condition]["findings"]}


def test_copd_starts_at_35():
    assert condition_registry()["HD-UNI-17"]["min_age"] == 35
