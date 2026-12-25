"""The map of the graph, its picture and the counts in the READMEs show what the files hold.

The page itself is tested with the other pages of the demo, in tests/release/test_demo_pages.py.
"""
import json
import math
import re
from pathlib import Path

import pytest

from haenv.graph import load

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "web/demo"


@pytest.fixture(scope="module")
def graph():
    return load()


@pytest.fixture(scope="module")
def dots():
    return json.loads((DEMO / "graph_layout.json").read_text(encoding="utf-8"))["dots"]


def test_every_entry_has_its_own_place_in_the_map(graph, dots):
    assert dots.keys() == {*graph.entries, *(f"differ:{row}" for row in graph.differences)}
    places = list(dots.values())
    assert min(math.dist(a[:2], b[:2]) - a[2] - b[2] for i, a in enumerate(places) for b in places[i + 1:]) > 0


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_the_picture_of_the_readme_is_of_this_graph(graph, dots, theme):
    picture = (ROOT / f"docs/figures/readme_graph_map_{theme}.svg").read_text(encoding="utf-8")
    pairs = {frozenset((link.start, link.end)) for link in graph.links}
    lines = re.search(r'<path class="lines" d="([^"]+)"', picture)[1]
    assert picture.count("h0") == len(dots)
    assert lines.count("l") == len(pairs) + sum(len(entry.guidelines_differ) for entry in graph.entries.values())
    assert not re.findall(r"<script|<image|<text|href=\"(?!#)|url\(|@import", picture)
    assert "prefers-reduced-motion" in picture and len(picture) < 100_000


@pytest.mark.parametrize(("name", "phrases"), [
    ("README.md", ("{condition} conditions, {finding} symptoms and results, {test} tests, {medicine} medicines, and {differences} questions",
                   "the {statements:,} statements")),
    ("README.zh-CN.md", ("{condition} 种疾病、{finding} 个症状与结果、{test} 项检查、{medicine} 种药物，以及 {differences} 处指南分歧",
                         "{statements:,} 条陈述")),
])
def test_the_readmes_count_what_the_files_hold(graph, name, phrases):
    said = {kind: sum(entry.described for entry in graph.of_kind(kind)) for kind in ("condition", "finding", "test", "medicine")}
    said |= {"differences": len(graph.differences), "statements": graph.statements}
    page = (ROOT / name).read_text(encoding="utf-8")
    assert not [phrase.format(**said) for phrase in phrases if phrase.format(**said) not in page]
