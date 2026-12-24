"""Render patient wording from final measured state, never tier."""
from __future__ import annotations

from haenv.i18n.text import J, L, Msg
# Keep existing helper imports compatible; judging imports their pure owner.
from haenv.p2.statement_contracts import contracts, permits, raised_temperature, violations


def _leaves(message):
    if isinstance(message, Msg) and message.kind == 'join':
        return [leaf for m in message.slots['items'] for leaf in _leaves(m)]
    return [message]


def without_repeats(message, reports):
    """The message without the family's own words for what one of the `reports` states: one fall, told once."""
    from haenv.i18n.identity import source
    from haenv.p2 import rules as R
    context = R.table()["clinical_context"]
    said = {source(L(s)) for key, family in (("p2.reading.head", "head_statement"), ("p2.reading.unwell", "unwell_statement"))
            if L(key) in reports for s in context[family]}
    return J("sentences", [m for m in _leaves(message) if source(m) not in said])


def measured_message(block, cid):
    from haenv.p2 import render as RD
    cfg = contracts()
    leaves = []
    for m in _leaves(block['message']):
        key = getattr(m, 'key', '')
        if key in cfg['phrases'] and not permits(cfg['phrases'][key], block):
            continue
        leaves.append(m)
    if raised_temperature(block):
        leaves.append(L(RD.B.pick(cfg['required']['raised_temperature'], 'p2-measured-fever', cid)))
    return J('sentences', leaves)
