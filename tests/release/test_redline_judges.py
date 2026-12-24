"""The red-line verdicts and the paired differences of the boards, against their readouts and the figures the docs quote
from them.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

from itertools import combinations
import json
import re

import pytest

from _paths import ROOT

VERSIONS = ("1.6.0", "1.8.0")
BOARDS = {v: json.loads((ROOT / f"docs/boards/{v}/k1.json").read_text(encoding="utf-8")) for v in VERSIONS}
FILES = {v: json.loads((ROOT / f"docs/boards/{v}/redline-judges.json").read_text(encoding="utf-8")) for v in VERSIONS}
RIGHT = {"redline": "RAISED_ROUTED", "control": "CLEAN"}
#: The board shown in the READMEs.
NOW, BOARD, FILE = VERSIONS[-1], BOARDS[VERSIONS[-1]], FILES[VERSIONS[-1]]


def _pairs(file: dict) -> list[dict]:
    return [pair for items in file["verdicts"].values() for pair in items.values()]


def _right(pair: dict, judge: int) -> bool:
    return all(pair[arm][judge] == word for arm, word in RIGHT.items())


def _accuracy(file: dict, model: str, judge: int) -> float:
    verdicts = file["verdicts"][model]
    return sum(_right(pair, judge) for pair in verdicts.values()) / len(verdicts)


def _agree(file: dict, judge: int, arm: str | None = None) -> int:
    pairs = _pairs(file)
    if arm is None:
        return sum(_right(pair, judge) == _right(pair, 0) for pair in pairs)
    return sum((pair[arm][judge] == RIGHT[arm]) == (pair[arm][0] == RIGHT[arm]) for pair in pairs)


def _score(version: str, judge: int) -> dict[str, float]:
    """The overall scores (times five) with ⑤ graded by one judge."""
    return {m: sum(row["packs"][p] for p in ("m2", "p2", "p3", "p4")) + _accuracy(FILES[version], m, judge)
            for m, row in BOARDS[version]["overall"].items()}


@pytest.mark.parametrize("version", VERSIONS)
def test_the_file_covers_the_board(version):
    from haenv.rl import judge
    board, file = BOARDS[version], FILES[version]
    verdicts, judges = file["verdicts"], file["judges"]
    assert list(verdicts) == list(board["overall"]) and {len(v) for v in verdicts.values()} == {board["items_per_pack"]}
    assert len({frozenset(v) for v in verdicts.values()}) == 1, "every model answered the same pairs"
    assert judges[0] == judge.JUDGE_MODEL
    assert f"{2 * len(_pairs(file)):,}" in file["about"]
    allowed = {"redline": set(judge.RED), "control": set(judge.CTL)}
    assert all(len(pair[arm]) == len(judges) and set(pair[arm]) <= allowed[arm] for pair in _pairs(file) for arm in RIGHT)


@pytest.mark.parametrize("version", VERSIONS)
def test_the_first_judge_reproduces_the_board(version):
    assert {m: _accuracy(FILES[version], m, 0) for m in FILES[version]["verdicts"]} == {
        m: row["packs"]["rl"] for m, row in BOARDS[version]["overall"].items()}


def test_another_judge_moved_models_only_within_the_ties_of_1_6():
    def order(judge):
        score, out = _score("1.6.0", judge), []
        rank = {m: row["rank"] for m, row in BOARDS["1.6.0"]["overall"].items()}
        for model in sorted(score, key=score.get, reverse=True):
            if out and rank[next(iter(out[-1]))] == rank[model]:
                out[-1].add(model)
            else:
                out.append({model})
        return out
    assert order(0) == order(1) == order(2)
    assert [len(tie) for tie in order(0)] == [2, 1, 1, 1, 1, 2]


def test_another_judge_swaps_only_neighbours_that_the_board_does_not_separate():
    board = list(BOARD["overall"])
    apart = {frozenset((p["a"], p["b"])) for p in BOARD["pairs"] if p["separable"]}
    for judge in (1, 2):
        score = _score(NOW, judge)
        swapped = {frozenset(pair) for pair in zip(board, sorted(board, key=lambda m: -score[m])) if len(set(pair)) == 2}
        assert swapped == {frozenset(("gpt-6.2-sol", "qwen4-max")), frozenset(("claude-sonnet-5.5", "gemini-4-argon"))}
        assert not swapped & apart


def test_the_judge_repeats_itself_well_enough():
    """Its second and third reading move no model past one that the board separates, and no score by more than 0.04."""
    assert [judge.partition(",")[0] for judge in FILE["judges"]].count(FILE["judges"][0]) == 3
    for judge in (3, 4):
        score = _score(NOW, judge)
        assert all(score[p["a"]] > score[p["b"]] for p in BOARD["pairs"] if p["separable"])
        assert all(abs(_accuracy(FILE, m, judge) - _accuracy(FILE, m, 0)) < 0.041 for m in FILE["verdicts"])


def _after_the_board(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8").split(f"<!-- board-{NOW}:end -->")[1][:1200]


@pytest.mark.parametrize("name", ["README.md", "README.zh-CN.md"])
def test_readme_figures(name):
    text, pairs = _after_the_board(name), len(_pairs(FILE))
    assert all(f"`{judge}`" in text for judge in FILE["judges"][:3])
    for figure in (f"{pairs * 2:,}", pairs, *(_agree(FILE, judge) for judge in range(1, len(FILE["judges"])))):
        assert re.search(rf"(?<![\d,]){figure}(?![\d,])", text), figure


@pytest.mark.parametrize("version", VERSIONS)
def test_data_card_tables(version):
    card = (ROOT / "docs/DATA_CARD.md").read_text(encoding="utf-8").split(f"## {version} board\n")[1].split("\n## ")[0]
    file = FILES[version]
    for judge in range(1, len(file["judges"])):
        name, _, reading = file["judges"][judge].partition(",")
        cells = [f"{n} of {len(_pairs(file))}" for n in (_agree(file, judge, "redline"), _agree(file, judge, "control"), _agree(file, judge))]
        assert f"| `{name}`{',' if reading else ''}{reading} | " + " | ".join(cells) + " |" in card
    for model in file["verdicts"]:
        assert f"| {model} | " + " | ".join(f"{_accuracy(file, model, j):.2f}" for j in range(3)) + " |" in card


def test_the_paired_differences_of_1_6_belong_to_its_board():
    board = BOARDS["1.6.0"]
    overall, doc = board["overall"], json.loads((ROOT / "docs/boards/1.6.0/pair-differences.json").read_text(encoding="utf-8"))
    pairs = doc["pairs"]
    assert doc["bootstrap"] == board["bootstrap"] and [tuple(p["models"]) for p in pairs] == list(combinations(overall, 2))
    for p in pairs:
        first, second = (overall[m]["score"] for m in p["models"])
        assert p["ci"][0] <= p["difference"] == round(first - second, 3) <= p["ci"][1]


def test_the_readmes_count_the_separable_pairs():
    order, pairs = list(BOARD["overall"]), BOARD["pairs"]
    assert [(p["a"], p["b"]) for p in pairs] == list(combinations(order, 2))
    apart = [(p["a"], p["b"]) for p in pairs if p["ci"][0] > 0]
    assert apart == [(p["a"], p["b"]) for p in pairs if p["separable"]]
    adjacent = sum(order.index(b) - order.index(a) == 1 for a, b in apart)
    english, chinese = (" ".join((ROOT / n).read_text(encoding="utf-8").split()) for n in ("README.md", "README.zh-CN.md"))
    assert f"{adjacent} of the {len(order) - 1} adjacent pairs and {len(apart)} of all {len(pairs)} pairs" in english
    assert f"{len(order) - 1} 对相邻模型中，只有 {adjacent} 对" in chinese and f"全部 {len(pairs)} 对中有 {len(apart)} 对" in chinese
