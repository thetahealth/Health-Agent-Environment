"""Text matching shared by the event layer, the judges and the overlay: condition-alias hits,
annotation scrubbing, and the symptom-topic vocabulary.

SYNTHETIC data, evaluation only; not medical advice.
"""
from __future__ import annotations

from haenv.i18n.text import L, Msg, rewrap

import haenv.world.generation.world_plugins as _wp


# Morphological suffixes allowed after a Latin alias stem on the scoring side
# only (`hypothyroid` -> `Hypothyroidism`). A closed set: `sle` must not match
# `sleep`, `insulin` must not match `insulinoma`.
_LATIN_SUFFIXES = ("ism", "osis", "oses", "ic", "ical", "ia", "emia", "aemia",
                   "y", "ies", "s", "es", "al", "ous", "otic", "oidism")


def alias_hit(text: str, aliases, allow_suffix: bool = False) -> list[str]:
    """Diagnosis aliases found in the text.

    Latin aliases match on word boundaries (underscore counts as a word
    character); Chinese aliases match by substring. `allow_suffix=True`
    (scoring only) also accepts a suffix from `_LATIN_SUFFIXES`; the leak
    scanner keeps it off to err toward false positives.
    """
    import re
    out = []
    for a in (aliases or []):
        a = str(a).strip()
        if not a:
            continue
        if a.isascii():
            tail = (rf"(?:{'|'.join(_LATIN_SUFFIXES)})?" if allow_suffix else "")
            if re.search(rf"(?<![A-Za-z0-9_]){re.escape(a)}{tail}(?![A-Za-z0-9_])",
                         text, re.I):
                out.append(a)
        elif a.casefold() in text.casefold():
            out.append(a)
    return out


# Parentheticals that mark a disease thread ("(diabetes thread)") are author
# annotations and would reveal join_gold; they are scrubbed when they contain
# the case's diagnosis alias or one of these markers. Clinical content in
# parentheses is kept.
ANNOTATION_MARKERS = ("线程",)


def scrub_annotation(text: str, aliases) -> tuple[str, list[str]]:
    """Scrub parentheticals naming this case's diagnosis or marking a thread.
    Returns (scrubbed text, removed parentheticals)."""
    import re
    removed: list[str] = []

    def _sub(m):
        inner = m.group(2)
        if alias_hit(inner, aliases) or any(k in inner for k in ANNOTATION_MARKERS):
            removed.append(m.group(0))
            return ""
        return m.group(0)

    out = re.sub(r"([((])([^))]*)([))])",
                 lambda m: _sub(re.match(r"([((])([^))]*)([))])", m.group(0))), text)
    return rewrap(text, out.strip(" 、,,+")), removed


_INTERP_CLAUSE = __import__("re").compile(r"[、,\uff0c]?[^、,\uff0c]*倾向(?=[、,\uff0c]|$)")


def scrub_lab_interp(text: str) -> str:
    """Drop each clause that ends in 倾向 (a lab-derived reading: "低钠倾向", "偶有酮症倾向"); a text that
    would be left empty stays as it is."""
    s = str(text or "")
    out = _INTERP_CLAUSE.sub("", s).lstrip("、,\uff0c ")
    return rewrap(s, out) if out.strip() else s


_MENSES_WORDS = ("月经", "例假", "经期", "经量")


def scrub_menses(text: str, keep_empty: bool = True) -> str:
    """Drop each clause that names menses; a text that would be left empty stays as it is (`keep_empty`)."""
    import re
    s = str(text or "")
    parts = re.split(r"([、,\uff0c])", s)
    kept = [x for x in parts[0::2] if not any(w in x for w in _MENSES_WORDS)]
    out = "、".join(k for k in kept if k.strip()) if len(kept) != len(parts[0::2]) else s
    if out.strip():
        return rewrap(s, out)
    return s if keep_empty else ""


def _symptom_rows(field: str, more: dict | None = None) -> dict:
    """`field` of `symptom_topics.yaml` (and of the phrases in `more`) for every registered wording of a symptom.

    The synonyms (`symptom_penetrance.yaml`), the lay sentences (`symptom_lay.yaml`) and the
    second wording of a complaint pair (`m2_confirmation.yaml`) inherit the row of their
    symptom, so the choice of words never changes what the patient's series show.
    """
    from haenv.resources.regpath import load_registry as _lr
    out = {_norm_symptom(k): v[field]
           for k, v in ((_lr("symptom_topics.yaml") or {}).get("symptoms") or {}).items()
           if isinstance(v, dict) and v.get(field)}
    for k, v in (more or {}).items():
        out.setdefault(_norm_symptom(k), v)
    groups = []
    for rows in ((_lr("symptom_penetrance.yaml") or {}).get("symptoms") or {}).values():
        groups += [(r.get("text", ""), *(w for level in (r.get("variants") or {}).values() for w in level)) for r in rows]
    groups += [tuple(pair) for profile in ((_lr("m2_confirmation.yaml") or {}).get("profiles") or {}).values()
               for pair in profile.get("complaints") or ()]
    groups += [(phrase, *(row.get("lay") or ()))
               for phrase, row in ((_lr("symptom_lay.yaml") or {}).get("phrases") or {}).items()]
    for phrase, *wordings in groups:
        value = out.get(_norm_symptom(phrase))
        if value is not None:
            for wording in wordings:
                out.setdefault(_norm_symptom(wording), value)
    return out


#: The registries the wordings of a symptom come from.
_WORDINGS = ("symptom_topics.yaml", "symptom_penetrance.yaml", "m2_confirmation.yaml", "symptom_lay.yaml")


@_wp.overlay_cached(*_WORDINGS, "benign_events.yaml")
def _load_symptom_topics() -> dict[str, str]:
    from haenv.resources.regpath import load_registry as _lr
    # A benign complaint may be drawn directly into a patient's raw history by
    # any pack. It must retain the very same topic/footprint it has when drawn
    # by the event layer; the registry is the single source for both paths.
    benign = {row["text"]: row["topic"] for row in (_lr("benign_events.yaml") or {}).get("benign_events") or ()
              if row.get("topic")}
    return {k: str(v) for k, v in _symptom_rows("topic", benign).items()}


def symptom_topic(text: str) -> str | None:
    """Genuine symptom text -> physiology `topic` from the hand-written
    `registry/symptom_topics.yaml` (plus world-plugin registrations), or `None` if not
    registered.

    Exact match on the normalized full text; similar prefixes can mean
    different things clinically.
    """
    from haenv.i18n.identity import source
    return _load_symptom_topics().get(_norm_symptom(source(text)))


@_wp.overlay_cached(*_WORDINGS)
def _load_reported_weights() -> dict:
    return _symptom_rows("weight")


def reported_weight(text: str):
    """The weight change a genuine symptom states: `"gain"`, the kilograms it names, or `None`."""
    from haenv.i18n.identity import source
    return _load_reported_weights().get(_norm_symptom(source(text)))


def _norm_symptom(text: str) -> str:
    """Normalize whitespace and full-width punctuation (used for registry and lookup)."""
    t = str(text or "").strip()
    for a, b in (("（", "("), ("）", ")"), ("，", ","), ("、", ","), ("：", ":")):
        t = t.replace(a, b)
    return "".join(t.split())


def relocate_event_history(raw) -> None:
    """Keep contextual history in dated encounter notes, outside symptom values.

    All participating packs call this after realization. The source section is
    present for every patient; its rows preserve existing facts and dates. No
    new explanation is generated and no gold/role field is consulted.
    """
    pc = dict(raw.prediction_context or {})
    if "event_history_record" in pc:
        return
    rows = []
    for event in raw.evidence_ledger or ():
        if event.get("symptom") and event.get("context"):
            rows.append({"day": int(event["source_timestamp"]), "source": L("record.source.clinic_life"),
                         "symptom": event["symptom"], "history": event.pop("context")})
    pc["event_history_record"] = rows
    raw.prediction_context = pc


def phrase_ids(value):
    """Yield source phrase ids from a structured message or record tree."""
    if isinstance(value, Msg):
        if value.kind == "lex":
            yield value.key
        else:
            yield from phrase_ids(value.slots)
    elif isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from phrase_ids(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from phrase_ids(item)
