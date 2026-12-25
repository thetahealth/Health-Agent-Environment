"""The title picture of the README: it moves by its own style sheet, asks nothing of the page and ends complete."""
from __future__ import annotations

from itertools import pairwise
import re
import xml.etree.ElementTree as ElementTree

import pytest
from _paths import ROOT


def _picture(theme: str) -> str:
    return (ROOT / f"docs/figures/readme_banner_{theme}.svg").read_text(encoding="utf-8")


@pytest.fixture(params=["light", "dark"])
def picture(request) -> str:
    return _picture(request.param)


def test_it_needs_no_script_font_or_other_file(picture):
    ElementTree.fromstring(picture)
    assert not re.findall(r"<script|<image|<text|href=\"(?!#)|url\((?!#)|@import|@font-face", picture)
    assert len(picture) < 40_000


def test_it_stands_complete_where_nothing_may_move(picture):
    assert "@media(prefers-reduced-motion:reduce){*{animation:none!important}}" in picture
    moved, edge = map(int, re.search(r'<g class="page" transform="translate\((\d+) 0\)"><rect x="(\d+)"', picture).groups())
    lines = re.search(r'<g class="record">(.*?)<g class="page"', picture)[1]
    ends = [float(way.split("L")[-1].split()[0]) for way in re.findall(r'<path d="M([^"]+)"', lines)]
    assert len(ends) == 3 and max(ends) <= moved + edge


def test_the_moments_of_every_animation_are_in_order(picture):
    """A browser sorts moments that are out of order, and then something else moves than what was drawn."""
    played = dict(re.findall(r"@keyframes ([\w-]+)\{((?:[\d.]+%\{[^}]*\})+)\}", picture))
    assert played.keys() == set(re.findall(r' class="([\w-]+)"', picture))
    for name, frames in played.items():
        moments = [float(share) for share in re.findall(r"([\d.]+)%\{", frames)]
        assert (moments[0], moments[-1]) == (0, 100) and all(earlier < later for earlier, later in pairwise(moments)), name


def test_light_and_dark_are_one_drawing_in_two_sets_of_colours():
    light, dark = (re.sub(r"#[0-9a-fA-F]{6}\b", "#", _picture(theme)) for theme in ("light", "dark"))
    assert light == dark


@pytest.mark.parametrize("name", ["README.md", "README.zh-CN.md"])
def test_both_readmes_open_with_it(name):
    shown = re.findall(r'/docs/figures/([^"]+)"', (ROOT / name).read_text(encoding="utf-8").partition("</picture>")[0])
    assert shown == ["readme_banner_dark.svg", "readme_banner_light.svg", "readme_banner_light.png"]
