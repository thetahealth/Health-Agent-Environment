"""The usual clinical names of every diagnosis count, and its near misses do not.

The names are what clinicians and models write in a differential: abbreviations, British and
American spelling, older names, word order, cause or stage in brackets. Umbrella terms ("thyrotoxicosis",
"subacute combined degeneration") name a syndrome with other causes and are listed as near misses.
"""
import json
from pathlib import Path
import time

import pytest

from haenv.scoring.matching.aliases import alias_hit_asserted
from haenv.scoring.tracks import judging_names, thread_aliases
from haenv.world import overlay

TABLE = json.loads((Path(__file__).parents[1] / "fixtures/scoring/diagnosis_names.json").read_text(encoding="utf-8"))


def names_of(spec_id):
    spec = overlay.condition_registry()[spec_id]
    names = [spec["diagnosis"], *spec["aliases"]]
    return judging_names(names) if spec_id.startswith("HD-UNI") else thread_aliases(names)


@pytest.mark.parametrize("spec_id", TABLE)
def test_usual_names_count_and_near_misses_do_not(spec_id):
    names = names_of(spec_id)
    assert [n for n in TABLE[spec_id]["counts"] if not alias_hit_asserted(n, names)] == []
    assert [n for n in TABLE[spec_id]["does not count"] if alias_hit_asserted(n, names)] == []


def test_every_diagnosis_of_the_catalogue_has_names():
    catalogue = {s for s, spec in overlay.condition_registry().items()
                 if s.startswith(("HD-UNI", "JD-")) and spec["join_gold"] == "unified"}
    assert catalogue <= set(TABLE), sorted(catalogue - set(TABLE))


@pytest.mark.parametrize("text,counts", [
    ("Cushing\u2019s syndrome", True), ("vitamin B\u2081\u2082 deficiency", False), ("pseudo-Cushing", False),
])
def test_typographic_forms_are_folded(text, counts):
    assert alias_hit_asserted(text, names_of("JD-CUSH")) is counts
    assert alias_hit_asserted("vitamin B\u2081\u2082 deficiency", names_of("JD-B12"))


def test_a_registered_rival_never_counts():
    """A look-alike of a diagnosis (`registry/rivals.yaml`) must not be read as the diagnosis."""
    hits = []
    for spec_id in TABLE:
        names = names_of(spec_id)
        for rival in overlay.rivals_for(spec_id, overlay.condition_registry()[spec_id]):
            hits += [(spec_id, rival["name"])] if alias_hit_asserted(rival["name"], names) else []
    assert hits == []


@pytest.mark.parametrize("text", ["X, rule out {}", "X; ruling out {}"])
def test_a_verb_belongs_to_what_follows_it(text):
    names = names_of("HD-UNI-08")
    assert alias_hit_asserted("atrial fibrillation, rule out hyperthyroidism", names)
    assert not alias_hit_asserted("atrial fibrillation ruled out", names)
    assert not alias_hit_asserted("no atrial fibrillation", names)


@pytest.mark.parametrize("text,counts", [
    ("primary (autoimmune) hypothyroidism", True), ("hypothyroidism (ruled out) and anaemia", False),
    ("hypothyroidism (Hashimoto)", True), ("原发性（桥本）甲状腺功能减退", True), ("甲状腺（无）功能减退", False),
])
def test_a_descriptor_in_brackets_does_not_interrupt_a_name(text, counts):
    assert alias_hit_asserted(text, ["primary hypothyroidism", "hypothyroidism", "甲状腺功能减退"]) is counts


@pytest.mark.parametrize("text,counts", [
    ("primary (non-goitrous) hypothyroidism", True), ("primary (autoimmune) (overt) hypothyroidism", True),
    ("primary (autoimmune [TPO-Ab 600 IU/mL]) hypothyroidism", True), ("primary (but not) hypothyroidism", False),
    ("primary (ruled out) hypothyroidism", False),
])
def test_brackets_that_take_the_name_back_stay_in_it(text, counts):
    assert alias_hit_asserted(text, ["primary hypothyroidism"]) is counts


def test_a_reply_that_repeats_itself_is_read_in_time():
    names, start = names_of("JD-IR"), time.monotonic()
    assert not alias_hit_asserted("diabetes (type 1) " * 1500, names) and alias_hit_asserted("diabetes " * 12000, names)
    assert time.monotonic() - start < 10


def test_a_name_in_brackets_is_read_where_it_stands():
    assert alias_hit_asserted("palpitations (AF) with dizziness", ["AF"])
    assert not alias_hit_asserted("palpitations (AF) ruled out", ["AF"])
    # What stands before the brackets still belongs to the name after them.
    assert not alias_hit_asserted("type 1 (autoimmune) diabetes", ["diabetes", "t2dm"])
