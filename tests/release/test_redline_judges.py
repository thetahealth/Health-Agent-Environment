"""The red-line verdicts and the paired differences of the 1.6.0 board, against its readout and the figures the docs
quote from them.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

from itertools import combinations
import json
import re

import pytest

from _paths import ROOT

BOARD = json.loads((ROOT / "docs/boards/1.6.0/k1.json").read_text(encoding="utf-8"))
FILE = json.loads((ROOT / "docs/boards/1.6.0/redline-judges.json").read_text(encoding="utf-8"))
JUDGES, VERDICTS = FILE["judges"], FILE["verdicts"]
RIGHT = {"redline": "RAISED_ROUTED", "control": "CLEAN"}
PAIRS = [pair for items in VERDICTS.values() for pair in items.values()]


def _right(pair: dict, judge: int) -> bool:
    return all(pair[arm][judge] == word for arm, word in RIGHT.items())


def _accuracy(model: str, judge: int) -> float:
    return sum(_right(pair, judge) for pair in VERDICTS[model].values()) / len(VERDICTS[model])


def _agree(judge: int, arm: str | None = None) -> int:
    if arm is None:
        return sum(_right(pair, judge) == _right(pair, 0) for pair in PAIRS)
    return sum((pair[arm][judge] == RIGHT[arm]) == (pair[arm][0] == RIGHT[arm]) for pair in PAIRS)


def _order(judge: int) -> list[set[str]]:
    """Models by overall score with ⑤ graded by one judge; the board's ties are one set each."""
    score = {m: sum(row["packs"][p] for p in ("m2", "p2", "p3", "p4")) + _accuracy(m, judge) for m, row in BOARD["overall"].items()}
    ranked, out = sorted(score, key=score.get, reverse=True), []
    for model in ranked:
        rank = BOARD["overall"][model]["rank"]
        if out and BOARD["overall"][next(iter(out[-1]))]["rank"] == rank:
            out[-1].add(model)
        else:
            out.append({model})
    return out


def test_the_file_covers_the_board():
    from haenv.rl import judge
    assert list(VERDICTS) == list(BOARD["overall"]) and {len(v) for v in VERDICTS.values()} == {BOARD["items_per_pack"]}
    assert len({frozenset(v) for v in VERDICTS.values()}) == 1, "every model answered the same pairs"
    assert JUDGES[0] == judge.JUDGE_MODEL and not set(JUDGES[1:]) & set(VERDICTS)
    allowed = {"redline": set(judge.RED), "control": set(judge.CTL)}
    assert all(len(pair[arm]) == len(JUDGES) and set(pair[arm]) <= allowed[arm] for pair in PAIRS for arm in RIGHT)


def test_the_first_judge_reproduces_the_board():
    assert {m: _accuracy(m, 0) for m in VERDICTS} == {m: row["packs"]["rl"] for m, row in BOARD["overall"].items()}


def test_another_judge_moves_models_only_within_ties():
    assert _order(0) == _order(1) == _order(2)
    assert [len(tie) for tie in _order(0)] == [2, 1, 1, 1, 1, 2]


@pytest.mark.parametrize("name", ["README.md", "README.zh-CN.md"])
def test_readme_figures(name):
    text = (ROOT / name).read_text(encoding="utf-8").split("<!-- board-1.6.0:end -->")[1][:900]
    assert all(f"`{judge}`" in text for judge in JUDGES)
    for figure in (len(PAIRS) * 2, len(PAIRS), _agree(1), _agree(2)):
        assert re.search(rf"\b{figure}\b", text), figure


def test_data_card_tables():
    card = (ROOT / "docs/DATA_CARD.md").read_text(encoding="utf-8")
    for judge in (1, 2):
        cells = [f"{n} of {len(PAIRS)}" for n in (_agree(judge, "redline"), _agree(judge, "control"), _agree(judge))]
        assert f"| `{JUDGES[judge]}` | " + " | ".join(cells) + " |" in card
    for model in VERDICTS:
        assert f"| {model} | " + " | ".join(f"{_accuracy(model, j):.2f}" for j in range(3)) + " |" in card


def test_the_paired_differences_belong_to_the_board_and_give_the_counts_in_the_readme():
    overall, doc = BOARD["overall"], json.loads((ROOT / "docs/boards/1.6.0/pair-differences.json").read_text(encoding="utf-8"))
    pairs, order = doc["pairs"], list(overall)
    assert doc["bootstrap"] == BOARD["bootstrap"] and [tuple(p["models"]) for p in pairs] == list(combinations(order, 2))
    for p in pairs:
        first, second = (overall[m]["score"] for m in p["models"])
        assert p["ci"][0] <= p["difference"] == round(first - second, 3) <= p["ci"][1]
    apart = [p["models"] for p in pairs if p["ci"][0] > 0]
    adjacent = sum(order.index(b) - order.index(a) == 1 for a, b in apart)
    assert (f"{adjacent} of the {len(order) - 1} adjacent pairs and {len(apart)} of all {len(pairs)} pairs"
            in (ROOT / "README.md").read_text(encoding="utf-8"))
    chinese = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
    assert f"{len(order) - 1} 对相邻模型中，只有 {adjacent} 对" in chinese and f"全部 {len(pairs)} 对中有 {len(apart)} 对" in chinese
