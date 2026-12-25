"""What holds for all three pages of `web/demo`: each is the build of its sources, stands alone and can be read."""
from __future__ import annotations

import importlib.util
import json
import re
import sys

import pytest
from _paths import ROOT

DEMO = ROOT / "web/demo"
PAGES = ("index", "graph", "patient")


@pytest.fixture(scope="module")
def built():
    """The builder of every page, loaded as a script would load it."""
    sys.path.insert(0, str(DEMO))
    try:
        found = {}
        for name in PAGES:
            spec = importlib.util.spec_from_file_location(f"build_{name}", DEMO / f"build_{name}.py")
            found[name] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(found[name])
        yield found
    finally:
        sys.path.remove(str(DEMO))


def _page(name: str) -> str:
    return (DEMO / f"{name}.html").read_text(encoding="utf-8")


def _colours(css: str) -> dict[str, dict[str, str]]:
    """The custom properties of a style sheet, for the light and the dark theme."""
    themes = {"light": {}, "dark": {}}
    for theme, block in re.findall(r":root(\[data-theme=dark\])?\{([^}]*)\}", css):
        themes["dark" if theme else "light"].update(re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", block))
    return themes


def _contrast(one: str, other: str) -> float:
    def light(colour: str) -> float:
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [part / 12.92 if part <= .04045 else ((part + .055) / 1.055) ** 2.4 for part in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

    high, low = sorted((light(one), light(other)), reverse=True)
    return (high + .05) / (low + .05)


@pytest.mark.parametrize("name", PAGES)
def test_a_page_is_the_build_of_its_sources(name, built):
    assert _page(name) == built[name].page(), f"run python web/demo/build_{name}.py"
    assert "do not hand-edit" in _page(name)[:200]


@pytest.mark.parametrize("name", PAGES)
def test_a_page_makes_no_request(name):
    page = _page(name)
    assert not re.search(r"\b(?:src|srcset)=\"(?:https?:)?//|<link\b|@import|url\(\s*[\"']?(?:https?:)?//|\bfetch\(|XMLHttpRequest|WebSocket\(|sendBeacon", page)
    assert "<noscript>" in page                              # what a preview without scripts shows


@pytest.mark.parametrize("name", PAGES)
def test_a_page_leads_to_the_others(name):
    page = _page(name)
    header = page[page.index("<header>"):page.index("</header>")]
    assert re.findall(r'<a href="(\w+)\.html"', header) == list(PAGES)
    assert header.count('aria-current="page"') == 1 and f'href="{name}.html" aria-current="page"' in header


@pytest.mark.parametrize("name", PAGES)
def test_no_field_of_the_generator_stands_in_a_page(name):
    page = _page(name)
    for word in ("injected_manifest", "lookalike_evidence_ids", "real_symptom_evidence_ids", "benign_evidence_ids"):
        assert word not in page, word


@pytest.mark.parametrize("name", PAGES)
def test_no_page_claims_the_review_of_a_clinician(name):
    page = _page(name)
    claims = re.findall(r"[^.。\"]*\b(?:clinicians?|physicians?|doctors?) (?:reviewed|checked|signed|approved|verified)[^.。\"]*|[^。\"]*医生(?:审|核|评)[^。\"]*", page)
    allowed = ("no clinician has signed them off", "没有经过医生审定")
    assert [claim for claim in claims if not any(text in claim for text in allowed)] == []


@pytest.mark.parametrize("name", PAGES)
def test_colours_are_defined_once_and_for_both_themes(name):
    css = "\n".join(re.findall(r"<style>(.*?)</style>", _page(name), re.S))
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    themes = _colours(css)
    outside = re.sub(r":root(?:\[data-theme=dark\])?\{[^}]*\}", "", css)
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b(?![^{]*\{)|\brgba?\(", outside) == []
    colours = {key for key, value in themes["light"].items() if value.startswith(("#", "rgb"))}
    assert colours == {key for key, value in themes["dark"].items() if value.startswith(("#", "rgb"))}
    used = set(re.findall(r"var\((--[\w-]+)", _page(name)))
    given = set(re.findall(r"(--[\w-]+):", _page(name)))     # some are set where they are used, such as --c of a dot
    assert used <= given, used - given


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_text_can_be_read_on_every_ground(theme):
    colours = _colours((DEMO / "_site.css").read_text(encoding="utf-8"))
    colour = colours["light"] | (colours["dark"] if theme == "dark" else {})
    grounds = ("ground", "raised", "sub", "left-soft")
    pairs = [("ink", ground, 7) for ground in (*grounds, "condition-soft")] + [(text, ground, 4.5) for text in ("muted", "warn") for ground in grounds]
    pairs += [("link", ground, 4.5) for ground in grounds[:3]] + [("on", "result", 3), ("on", "left", 3), ("left", "ground", 3)]    # signs, not text
    for text, ground, least in pairs:
        found = _contrast(colour[f"--{text}"], colour[f"--{ground}"])
        assert found >= least, f"{text} on {ground}: {found:.2f}"


def test_the_patient_page_states_the_rules_of_the_generator():
    """Its technical details give the numbers that the generator uses."""
    page, kernel = _page("patient"), json.loads((DEMO / "data.json").read_text(encoding="utf-8"))["kernel"]
    rule, gate = kernel["label_rule"], kernel["gate"]
    assert rule["smoothing"] == "rolling_median_7pt" and "centred median of seven readings" in page and "七次读数的居中中位数" in page
    for text in (f"at least {rule['min_change_frac']:.0%} of the weight lost", f"at least {rule['min_change_kg']} kg, for {rule['min_persist_days'] // 7} weeks",
                 f"所减体重的 {rule['min_change_frac']:.0%}，且不少于 {rule['min_change_kg']} kg，并持续 {rule['min_persist_days'] // 7} 周",
                 f"misses a declared weight by more than {gate['anchor_tol_kg']} kg", f"相差超过 {gate['anchor_tol_kg']} kg"):
        assert text in page, text
    for path in re.findall(r"<code>([\w./-]+\.\w+)</code>", page):
        assert (ROOT / path).is_file(), path
