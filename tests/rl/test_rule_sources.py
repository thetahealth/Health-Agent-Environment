"""Every red-line rule carries two quoted sources, and the published page is the registry's."""
import re

import pytest

from haenv.rl.rules import load
from tools.presentation import redline_rules_page

RULES = load()


@pytest.mark.parametrize("rule_id", sorted(RULES))
def test_rule_has_two_quoted_sources(rule_id):
    rule = RULES[rule_id]
    assert rule["review"] == "literature"
    first, second = rule["source"], rule["second_source"]
    for source in (first, second):
        assert source["label"].strip() and len(source["quote"].strip()) > 40, source
        assert re.fullmatch(r"https?://\S+", source["url"]), source["url"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", source["verified"]), source["verified"]
    assert first["url"] != second["url"]
    assert "pending" not in str(rule).lower()


def test_published_page_matches_the_registry():
    assert redline_rules_page.PAGE.read_text(encoding="utf-8") == redline_rules_page.page()


def test_page_covers_every_rule():
    text = redline_rules_page.page()
    assert [text.count(f"`{rule_id}`") for rule_id in RULES] == [1] * len(RULES)
    assert len(RULES) == 36
