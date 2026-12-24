"""Whether a text asserts a gold alias: hit, mention and negation are separate quantities.

SYNTHETIC data, evaluation only; not medical advice.
"""
from __future__ import annotations

import re
from functools import lru_cache


# ---------------------------------------------------------------- hit judging
# hit (asserted), mentioned (entertained) and negated are separate quantities:
# a ruled-out or negated mention is not a hit.
_NEG_EXEMPT = ("不排除", "未排除", "不能排除", "无法排除", "不除外", "cannot rule out",
               "can't rule out", "not excluded")


_NEG_CUES = ("不像", "不支持", "不考虑", "暂不", "不要", "不宜", "不太可能", "可能性低",
             "否认", "排除", "已排除", "无证据", "不成立", "非典型",
             "unlikely", "ruled out", "rule out", "ruling out", "excluded", "exclude",
             "no evidence", "doubt")


#: Remarks in brackets. Those between two words interrupt a name: "autoimmune (GAD-positive) (insulinopenic) diabetes".
_BRACKET = r"[(（\[](?:[^()（）\[\]]|[(（\[][^()（）\[\]]*[)）\]]){1,120}[)）\]]"
_INSERT = re.compile(rf"(?<=\w)(?:\s*{_BRACKET})+\s*(?=\w)")
_LINK = r"(?:with|without|and|or|plus|from|in|on|of|by|after|to|than|vs|versus|but|no|not|nor)\b"     # begins something else
_BEHIND = re.compile(rf"\w*(?:\s+(?!{_LINK})[\w-]+)?\s*({_BRACKET})", re.I)
_AHEAD = re.compile(rf"({_BRACKET})\s*$")
_OPENING = re.compile(r"[(（\[]")
_NEAR = 130                             # characters on each side of a bracket in which the name it belongs to stands

_AUTOIMMUNE_DIABETES = re.compile(
    r"(?<!non-)(?<!non )(?<!not )(?<!no )\bautoimmune(?:\s+(?:insulinopenic|insulin[- ]deficient))?\s+diabetes\b", re.I)


#: "GAD-antibody-positive insulin-deficient diabetes" is autoimmune diabetes by definition (ADA Standards of Care,
#: Diagnosis and Classification of Diabetes); "GAD-positive type 2 diabetes" is not read this way.
_ANTIBODY_DIABETES = re.compile(
    r"(?<!non-)(?<!not )\b(?:gada|gad(?:[- ]?65)?|ia-2a?|islet(?:[- ]cell)?)(?:[- ](?:auto)?antibod(?:y|ies))?"
    r"[- ]positive(?:[\s,]+(?!type\b)[\w-]+){0,3}?\s+diabetes\b|\blada\s+diabetes\b", re.I)

#: Typographic forms of one character ("B\u2081\u2082", "Cushing\u2019s", "F3\u2013F4"), folded one to one so that offsets hold.
_FOLD = str.maketrans("\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089\u2018\u2019\u02bc"
                      "\u2010\u2011\u2012\u2013\u2014\u00a0", "0123456789'''----- ")


def _fold(text) -> str:
    return str(text or "").translate(_FOLD)


def _autoimmune(text: str) -> str:
    return _ANTIBODY_DIABETES.sub("autoimmune diabetes", _AUTOIMMUNE_DIABETES.sub("autoimmune diabetes", text))


#: A remark that takes the name back or leaves it open: "primary (ruled out) hypothyroidism", "statin (or non-statin) myopathy".
_TAKEN_BACK = re.compile(r"(?:\b(?:no|not|non|without)|[无不非])[\s-]*$|^\s*(?:or\b|或|negative\b|absent\b|less\s+likely\b)|"
                         + "|".join(map(re.escape, _NEG_CUES)), re.I)
#: A remark about another disease rules it out ("not type 1", "aspiration less likely") or states it, with words on how sure
#: or how new it is, a compound, what comes with it or what it is preferred to ("probable type 1", "non-ketotic type 1",
#: "central with low TSH"). All others only mention it: "DDx: type 1", "screen for LADA", "type 1 in a brother".
_NOT = (r"(?:not|no|non|without|rather\s+than|instead\s+of|excluding|exclude|rule\s+out|r/o)[\s-]+|并?非|无|不是"
        r"|[已可暂]?(?:排除|除外|不支持|不考虑|不像)")
_OUT = (r"\s+(?:(?:is|was|are|both|all|has\s+been|now|already)\s+)*(?:less\s+likely|unlikely|improbable|excluded|ruled\s+out|not\s+(?:likely|supported))"
        r"|[已可暂]?(?:排除|除外|不支持|不考虑|不像)|可能性(?:低|小|不大)|不太可能")
_SURE = (r"(?:(?:(?:most\s+)?likely|probabl[ey]|presumed|suspected|known|new(?:ly\s+diagnosed)?|slowly\s+progressive|classic(?:al)?|"
         r"typical|true|overt|mild|moderate|severe|acute|chronic|\w+-\w+)\s+|可能为?|疑似|考虑为?|新发)*")
_WITH = r"(?:\s+(?:with|without|due\s+to|rather\s+than|instead\s+of)\b.*|\s*>.*)?"
_KIND = r"(?:[\s-]+(?:form|(?:sub)?type|variant|pattern|phenotype|spectrum|disease|disorder|cause|associated|acquired|related|induced)s?|性|型)?"
_AND = r"\s*(?:/|、|\band/or\b|\band\b|\bor\b|或|和|及)\s*"
#: Where a disease shows makes no other one of a name that says which it is: "systemic lupus erythematosus (cutaneous, articular,
#: renal)", "spondyloarthritis (axial, peripheral)".
_SITES = (("systemic", "cutaneous|discoid"), ("axial", "peripheral"))
_NO_KIND = re.compile(r"(?:no|without|risk (?:of|for)|无|没有|不伴|目前为)")


def _joined(before: str, after: str) -> str:
    """Two parts of a name side by side; Chinese needs no space."""
    before, after = before.strip(), after.strip()
    return before + (" " if before and after and (before[-1].isascii() or after[0].isascii()) else "") + after


def _any_of(*patterns) -> str:
    return "|".join(p for p in patterns if p) or "(?!)"


@lru_cache(maxsize=4096)
def _rival_words(names: tuple, leading: bool = True) -> str:
    """A pattern for the words that make another disease of these names, from the registered exclusions: "type 1" and
    "gestational" of "diabetes mellitus". `leading`: only of names that begin with the word they stand in front of ("type 1"
    makes nothing else of "latent autoimmune diabetes")."""
    from haenv.scoring.matching.excludes import ALIAS_EXCLUDES
    names, words = [name.lower() for name in names], set()
    for key, phrases in ALIAS_EXCLUDES.items():
        if any(name.startswith(key) if leading else key in name for name in names):
            heads = {re.split(rf"[\s,]*(?:\bwith)?\s*{re.escape(key)}", phrase.lower())[0] for phrase in phrases
                     if not any(phrase.lower() in name for name in names)}
            words |= {head for head in heads if len(head) > 1 and not head.endswith("-") and not _NO_KIND.match(head)}
    if "autoimmune" in words:
        words |= {"lada", "t1d", "t1dm"}
    apart = r"[\s-]+"
    return "|".join(rf"(?<![\w-]){apart.join(map(re.escape, w.split()))}(?![\w-]|\.\d)" if w.isascii() else re.escape(w)
                    for w in sorted(words, key=len, reverse=True))


def _own_words(names) -> str:
    """A pattern for the names of the diagnosis itself."""
    terms = {*map(str, names), *(concept_of(names) or {}).get("core", ())}
    return _any_of(*(re.escape(term) + r"\w*" for term in sorted(terms, key=len, reverse=True)))


def _remarks(bracket: str) -> list[str]:
    return [part.strip() for part in re.split(r"[()（）\[\],;，；]", bracket) if part.strip()]


@lru_cache(maxsize=1024)
def _rival_remarks(names: tuple):
    """Patterns for a mention of another disease in brackets, and for a remark that rules such diseases out and says no more."""
    other = _any_of(_rival_words(names, leading=False), (concept_of(names) or {}).get("reject_if"))
    one = rf"(?:{other}|\bother\b|其他)(?:\s*(?:{_own_words(names)}))?{_KIND}"
    some = rf"{one}(?:{_AND}{one})*"
    return re.compile(other, re.I), re.compile(rf"(?:{_NOT})(?:an?\s+|the\s+)?{some}|{some}(?:{_OUT})", re.I)


def _without_ruled_out(text: str, names: tuple) -> str:
    """The text without remarks in brackets that only rule out another disease: "type 2 diabetes (type 1 unlikely)". A bracket
    that goes on to mention one stays as it is ("hospital-acquired, aspiration unlikely")."""
    mentioned, excluded = _rival_remarks(names)

    def rest(found):
        bracket, (at, end) = found.group(1), found.span()
        left = [remark for remark in _remarks(bracket) if not excluded.fullmatch(remark)]
        if len(left) == len(_remarks(bracket)) or any(mentioned.search(remark) for remark in left):
            return found.group()
        if left:
            return found.group().replace(bracket, f"{bracket[0]}{', '.join(left)}{bracket[-1]}")
        return " " if text[at - 1:at].isascii() or text[end:end + 1].isascii() else ""

    return re.sub(rf"\s*({_BRACKET})\s*", rest, text) if _OPENING.search(text) else text


@lru_cache(maxsize=4096)
def _states_a_rival(bracket: str, before: str, name: str, names: tuple) -> bool:
    """Whether a bracket beside a name says that it is another disease: "diabetes mellitus (type 1)", "new-onset (LADA)
    diabetes". One that only mentions the other disease says nothing of the name."""
    rival, stated = _rival_words((name,)), False
    if not rival:
        return False
    bracket = re.sub(r"\blatent autoimmune diabetes (?:in|of) adults\b", "LADA", bracket, flags=re.I)
    said = rf"{_SURE}(?:{rival})(?:\s*(?:{_own_words(names)}))?{_KIND}"
    remarks = _remarks(bracket)
    for kind, sites in _SITES:
        if any(re.fullmatch(rf"{_SURE}{kind}", part.strip(), re.I) for part in (before, *remarks)):
            remarks = [remark for remark in remarks if not re.fullmatch(sites, remark, re.I)]
    for remark in remarks:
        if (re.fullmatch(rf"{said}(?:{_AND}{said})*{_WITH}", remark, re.I)
                or "autoimmune" in rival and _ANTIBODY_DIABETES.match(_joined(remark, _joined(before, name)))):
            stated = True
        elif (re.search(rf"^\s*(?:{_OUT})|(?:{rival}|\bother\b|其他).*?(?:{_OUT})", f" {remark}", re.I)
              or not stated and re.search(rival, remark, re.I)):
            return False
    return stated


def _name_around(text: str, names, at: int, end: int) -> tuple[int, int]:
    """Start and end of the longest name around the alias `text[at:end]` ("diabetes" in "latent autoimmune diabetes")."""
    around = [(a, a + size) for _, a, size in _alias_spans(text, names) if a <= at and end <= a + size]
    return min([at, *(a for a, _ in around)]), max([end, *(b for _, b in around)])


@lru_cache(maxsize=4096)
def _beside_a_rival(near: str, at: int, end: int, names: tuple) -> bool:
    """Whether a bracket beside the alias `near[at:end]`, or what stands in front of that bracket, makes another disease of
    the name: "diabetes mellitus (type 1)", "type 1 (see LADA) diabetes"."""
    first, last = _name_around(near, names, at, end)
    ahead, behind = _AHEAD.search(near[:first]), _BEHIND.match(near, last)
    name, before = near[first:last], _clause_tail(near[:ahead.start() if ahead else first])
    if any(bracket and _states_a_rival(bracket.group(1), before, name, names) for bracket in (ahead, behind)):
        return True
    told = _autoimmune(_joined(before, name))
    return bool(ahead) and len(told) - len(name) not in {start for _, start, _ in _alias_spans(told, names)}


@lru_cache(maxsize=4096)
def _belongs_to_the_name(bracket: str, phrase: str, names: tuple) -> bool:
    """Whether a phrase must not be read without this bracket: it takes the name back ("gluten-sensitive (non-coeliac)
    enteropathy"), or it mentions another disease ("pneumonia (aspiration) of the right lower lobe")."""
    entry, spans = concept_of(names) or {}, {(at, at + size) for _, at, size in _alias_spans(phrase, names)}
    longest = {phrase[at:end] for at, end in spans if not any(a <= at and end <= b for a, b in spans - {(at, end)})}
    rival, rejected = _any_of(_rival_words(tuple(sorted(longest)))), _any_of(entry.get("reject_if"), entry.get("reject_staged_if"))
    not_this = rf"\b(?:no|not|non|without)[\s-]+(?:{_own_words(names)})"
    return any(_TAKEN_BACK.search(remark) or re.search(f"{not_this}|{rival}", remark, re.I)
               or re.search(rejected, _joined(remark, phrase), re.I)
               or any(True for _ in _asserted_terms(remark, entry.get("other_causes") or ()))
               for remark in _remarks(bracket))


def _readings(text, names) -> tuple[str, str, list[tuple[int, int]]]:
    """The text as written, the text without the brackets that interrupt a phrase, and where these stand in the first."""
    written = _autoimmune(_without_ruled_out(_fold(text), tuple(names)))
    closed, at, inserts = "", 0, []
    for m in _INSERT.finditer(written):
        before = _clause_tail(written[max(0, m.start() - _NEAR):m.start()])
        after = _CLAUSE_END.split(written[m.end():m.end() + _NEAR])[0]
        if _belongs_to_the_name(m.group(), _autoimmune(_joined(before, after)), tuple(names)):
            continue
        closed += written[at:m.start()] + (" " if before[-1:].isascii() or after[:1].isascii() else "")
        at = m.end()
        inserts.append(m.span())
    return written, _autoimmune(closed + written[at:]), inserts


def _occurrences(text, names):
    """`(reading, start, length)` of each alias: read without the brackets, or as written where the alias touches one.
    One that a bracket beside it turns into a rival is left out."""
    written, closed, inserts = _readings(text, names)
    for reading in dict.fromkeys((closed, written)):
        for _, at, size in _alias_spans(reading, names):
            start, end = max(0, at - _NEAR), at + size
            near = reading[start:end + _NEAR]
            if reading is not closed and not any(at < b and a < end for a, b in inserts):
                continue
            if not (_OPENING.search(near) and _beside_a_rival(near, at - start, end - start, tuple(names))):
                yield reading, at, size


#: Pending-exclusion phrasing: "X 待排除", "需排除 X", "需进一步分型并排除 X",
#: "X needs to be ruled out". The candidate is still on the differential, so the
#: "排除"/"rule out" inside these phrases does not negate it.
_PENDING_EXCLUSION = re.compile(
    r"(?:有待|尚需|仍需|需要|建议|进一步|待|需)[^,，。；;.!?！？、\n]{0,6}?排除"
    r"|\bneeds? to (?:be ruled out|rule out)\b"
    r"|\b(?:must|should) (?:be ruled out|rule out)\b"
    r"|\bto be ruled out\b|\bpending exclusion\b",
    re.I)


#: A negator just before the phrase keeps it a negation ("无需排除 X", "已进一步排除 X",
#: "does not need to be ruled out").
_PENDING_NEGATORS = ("无", "不", "毋", "未", "已", "勿", "no ", "not ")


#: A negator's reach ends at a clause boundary: in "不，需排除 X" or "功能不全；需排除 X" the
#: "不" belongs to the previous clause. "、" is not a boundary (it separates list items).
_CLAUSE_END = re.compile(r"[，,；;。！？!?\n]")


def _clause_tail(s: str) -> str:
    """The part of `s` after its last clause boundary."""
    return _CLAUSE_END.split(s)[-1]


def _mask_pending(text: str) -> str:
    """`text` with pending-exclusion phrases blanked out (same length, so offsets hold)."""
    def _sub(m):
        before = _clause_tail(text[max(0, m.start() - 4):m.start()]).lower()
        if any(k in before for k in _PENDING_NEGATORS):
            return m.group(0)
        return " " * len(m.group(0))
    return _PENDING_EXCLUSION.sub(_sub, text)


#: "X, rule out Y": the verb belongs to what follows it, so after a term it says nothing about the term.
_FORWARD_CUES = ("rule out", "ruling out", "exclude")

#: The other side of a comparison is not asserted ("exercise injury rather than statin myopathy"), nor is
#: what a candidate says is absent ("metabolic syndrome without established diabetes", "non-coeliac").
_COMPARED = re.compile(r"\b(?:rather than|instead of|as opposed to|less likely than)\s+(?:an?\s+|the\s+)?$", re.I)
_ABSENT = re.compile(
    r"\b(?:(?:no|not|without|absence of|negative for|free of)\s+(?:(?:any|clear|overt|known|established|documented|"
    r"definite|current|evidence of|signs of|features of|underlying|type\s*[12]|[12])\s+)*|non[- ]"
    r"|\b(?:excluded|ruled\s+out)\s*:\s*(?:[\w'-]+\s+){0,3})$", re.I)


#: "Excluded" behind a name, said of the candidate itself: in brackets, after a dash or as a verb. It is said of another disease in
#: "gastroparesis with mechanical obstruction excluded", "depression (ruled out hypothyroidism)" and "depression (excluded: ...)".
_SAID = (r"(?:(?:now|already|\w+ly)\s+)?(?:excluded|ruled\s+out)\s*(?:$|[,;.)）\]-]|:(?=[^()（）\[\]]*(?:\d\.\d|\bnormal\b|\bnegative\b))"
         r"|(?:by|as|on|at|after|because|based|given|since|due|per|via|with|in|from|today|now)\b)")
_EXCLUDED_ITSELF = re.compile("|".join((
    # "hypothyroidism (excluded: TSH 0.87 mIU/L)", "heart failure as the cause of the oedema - largely excluded by ..."
    rf"\w*(?:(?:\s+|-)(?!{_LINK})[\w']+){{0,3}}?(?:(?:\s+as\s|\s*/)[^,;.()（）\[\]]{{0,90}}?)?\s*(?:[(（\[]\s*|[:-]\s+){_SAID}",
    # "thyroid disease (hypothyroidism) - excluded by a normal TSH"
    rf"[^()（）\[\]]{{0,160}}[)）\]]\s*(?:[(（\[]\s*|[:-]\s+|(?:is|was)\s+){_SAID}",
    # "hypothyroidism has been excluded"
    rf"\w*(?:\s+\w+)?\s+(?:is|was|has\s+(?:now\s+|already\s+)?been)\s+{_SAID}")), re.I)


def _negated(text: str, at: int, span: int) -> bool:
    """Whether the alias at `text[at:at+span]` is negated, from a narrow window
    (10 chars before, 12 after). Exemptions such as "cannot rule out" are checked
    first; only multi-character cues count. Pending-exclusion phrases are blanked
    out of the text before the cues are read, so another cue in the same window
    still negates. "Excluded" may stand further behind (`_EXCLUDED_ITSELF`).
    """
    lead = text[max(0, at - 40):at]
    if _COMPARED.search(lead) or _ABSENT.search(lead) or _EXCLUDED_ITSELF.match(text, at + span):
        return True
    diagnosis = text[at:at + span].lower()
    if "autoimmune diabetes" in diagnosis and re.search(
            r"\b(?:(?:no|not|without)\s+(?:latent\s+)?|non[- ])$",
            text[max(0, at - 24):at], re.I):
        return True
    win = (text[max(0, at - 10):at] + " " + text[at + span:at + span + 12]).lower()
    if any(k in win for k in _NEG_EXEMPT):
        return False
    m = _mask_pending(text).lower()
    before, after = m[max(0, at - 10):at], m[at + span:at + span + 12]
    return any(k in before or (k in after and k not in _FORWARD_CUES) for k in _NEG_CUES)


@lru_cache(maxsize=4096)
def _carried_exclusions(alias: str):
    """Offsets of shorter exclusion keys, except phrases naming the alias itself."""
    from haenv.scoring.matching.excludes import ALIAS_EXCLUDES
    out = []
    for key, phrases in ALIAS_EXCLUDES.items():
        if key == alias or key not in alias:
            continue
        own = tuple(b.lower() for b in phrases if b.lower() not in alias)
        off = alias.find(key)
        while off >= 0:
            if own:
                out.append((off, len(key), own))
            off = alias.find(key, off + 1)
    return tuple(out)


def _carried_excluded_at(low, alias, pos):
    for off, size, phrases in _carried_exclusions(alias):
        for phrase in phrases:
            i = low.find(phrase)
            while i >= 0:
                if i <= pos + off and pos + off + size <= i + len(phrase):
                    return True
                i = low.find(phrase, i + 1)
    return False


def _alias_spans(text: str, names):
    """Occurrences `(alias, start, length)` of gold aliases, minus exclusion
    words (`overlay.alias_excluded_at`, e.g. polycystic kidney disease for
    PCOS). Negated occurrences are kept.
    """
    from haenv.world.observations.events_text import alias_hit
    from haenv.scoring.matching.excludes import alias_excluded_at
    t = str(text or "")
    low = t.lower()
    # Scoring accepts a full word for a stem alias (`hypothyroid` ->
    # `Hypothyroidism`); leak scanning does not.
    for a in alias_hit(t, names, allow_suffix=True):
        al = str(a).lower()
        i, n = 0, len(al)
        while True:
            j = low.find(al, i)
            if j < 0:
                break
            if not alias_excluded_at(t, a, j) and not _carried_excluded_at(low, al, j):
                yield a, j, n
            i = j + 1


def alias_mentioned(text: str, names) -> bool:
    """True if the text mentions the gold diagnosis (asserted or negated),
    ignoring exclusion words."""
    return any(True for _ in _occurrences(text, [_fold(n) for n in names or ()]))


def alias_hit_asserted(text: str, names) -> bool:
    """True if at least one valid occurrence is not negated. Judging side only;
    leak scanning does not use this filter."""
    names = [_fold(n) for n in names or ()]
    written, closed, _inserts = _readings(text, names)
    concept = {_qualified_concept(reading, names) for reading in dict.fromkeys((closed, written))} - {None}
    if concept:
        return True in concept
    return any(not _negated(reading, at, size) for reading, at, size in _occurrences(text, names))


@lru_cache(maxsize=1)
def _concepts():
    from haenv.resources.registry import _load_yaml
    entries = _load_yaml("threads.yaml").get("diagnosis_concepts", {})
    for key, entry in entries.items():
        if not entry.get("source") or not entry.get("anchors") or not entry.get("core"):
            raise ValueError(f"Unsourced or incomplete diagnosis concept: {key}")
    return entries.values()


def concept_of(names):
    """The registered concept whose gold label is among these names, or None."""
    names = {_fold(str(n)).strip().casefold() for n in names if n}
    return next((entry for entry in _concepts() if names.intersection(_fold(a).casefold() for a in entry["anchors"])), None)


def _asserted_terms(text, terms):
    # ASCII abbreviations are tokens; CKD must not match XCKD or AKI match JAKI.
    # Words of a term may be joined by spaces or hyphens ("volume-depletion").
    for term in map(_fold, terms):
        pattern = re.escape(term)
        if term.isascii():
            words = map(re.escape, re.split(r"[\s-]+", term))
            pattern = r"(?<![a-z0-9])" + r"[\s-]+".join(words) + r"(?![a-z0-9])"
        for hit in re.finditer(pattern, text, re.I):
            prefix = text[max(0, hit.start() - 48):hit.start()].lower()
            absent = re.search(
                r"(?:\bno|without)(?:\s+(?:any|clear|objective|convincing))?\s+evidence\s+(?:of|for)\s*$",
                prefix)
            if (not _negated(text, hit.start(), len(hit.group()))
                    and not absent
                    and not re.search(r"(?:无|没有|未见|不伴|非|\bno|\bnot|without|not from|not due to|non-)\s*$", prefix)):
                yield hit


#: A hedge names a term as an open question rather than stating it. Windows are
#: scoped to the term's own phrase: they end at a clause boundary or a bracket.
_HEDGE_SCOPE_END = re.compile(r"[，,；;。！？!?\n()（）\[\]【】]")

#: Before the core or a qualifier: the term is something to watch for, prevent, or
#: ask about ("需警惕急性肾损伤", "是否进展", "watch for progression").
_HEDGE_BEFORE = ("是否", "有无", "有没有", "警惕", "提防", "谨防", "预防", "防止", "避免",
                 "whether", "watch for", "watch out for", "beware of", "look out for",
                 "monitor", "prevent", "avoid", "risk of", "at risk")

#: Before a qualifier only: the qualifier is to be checked or ruled out ("需排除进展",
#: "screen for volume depletion"). The candidate's own disease pending exclusion stays
#: listed (D9), but a required qualifier left to be ruled out is not stated.
_HEDGE_BEFORE_QUALIFIER = ("排除", "除外", "排查", "筛查", "rule out", "exclude", "screen for",
                           "check for", "look for", "evaluate for", "assess")

#: After a qualifier, in its own phrase: the qualifier is under assessment, pending
#: exclusion or undetermined ("进展评估中", "进展与否待明确", "progression being assessed").
#: "待确认" (to be confirmed) is a degree of suspicion, like "疑似", and is not a hedge.
_HEDGE_AFTER_QUALIFIER = re.compile(
    r"(?:有待|尚需|仍需|需要|待|需)(?:进一步)?(?:评估|排除|排查|明确|确定|观察|随访|监测)"
    r"|评估中|观察中|随访中|监测中|与否|待定|未定|待排"
    r"|\bbeing (?:assessed|evaluated|investigated|monitored)\b"
    r"|\bunder (?:evaluation|assessment|investigation|observation|review)\b"
    r"|\bto be (?:assessed|evaluated|determined|established|ruled out|excluded)\b"
    r"|\bnot (?:yet )?established\b"
    r"|^\s*(?:(?:is|are|remains?|status)\s+)*(?:currently\s+|still\s+)?(?:unknown|uncertain|unclear|undetermined|not (?:yet )?known)\b"
    r"|^(?:情况)?(?:不明|未知|不详|不清)")

_HEDGE_EXEMPT = re.compile("|".join(re.escape(k) for k in _NEG_EXEMPT))


def _hedged(text, start, end, *, qualifier):
    """Whether the term at `text[start:end]` is named as an open question, not stated.

    The candidate's own disease (`qualifier=False`) may carry any degree of suspicion
    ("疑似", "possible", "待确认", a query mark), as D9 counts possible entries, but
    not be something to watch for or ask about. A required qualifier must also not be
    pending exclusion, under assessment, undetermined or queried ("进展？").
    "Cannot rule out progression" ("不排除进展") is a degree of suspicion, not a hedge.
    """
    before = _HEDGE_SCOPE_END.split(text[max(0, start - 16):start])[-1].lower()
    before = _HEDGE_EXEMPT.sub(" ", before)
    cues = _HEDGE_BEFORE + (_HEDGE_BEFORE_QUALIFIER if qualifier else ())
    if any(k in before for k in cues):
        return True
    if not qualifier:
        return False
    tail = text[end:end + 32]
    stop = _HEDGE_SCOPE_END.search(tail)
    after = (tail[:stop.start()] if stop else tail).lower()
    return bool(_HEDGE_AFTER_QUALIFIER.search(after)) or bool(stop and stop.group() in "?？")


def _rejected(text, pattern, core_hits) -> bool:
    """Whether the text names another disease (`reject_if`), also with the word for it in brackets behind the core: "fatty
    liver disease (alcoholic)" is alcoholic fatty liver disease."""
    behind = ((_BEHIND.match(text, hit.end()), hit.group()) for hit in core_hits)
    return bool(pattern) and (bool(re.search(pattern, text, re.I)) or any(
        re.match(pattern, _joined(remark, core), re.I) for bracket, core in behind if bracket for remark in _remarks(bracket.group(1))))


def _qualified_concept(text, names):
    """Registered gold concepts require every qualifier, within one candidate.

    Qualifier terms cannot be borrowed from another diagnosis or a discussion of
    future risk. A core diagnosis is also qualified by a declared suffix (`accepted_suffix`,
    directly after the name) or stage (`accepted_stage`, anywhere in the candidate), and the
    name of the `disease` alone is right where the gold lists one of its names. A name
    matching `reject_if` is another disease, and so is one that gives one of `other_causes`
    instead of the core. A hedged core or qualifier (`_hedged`) is not stated. Unknown concepts retain the existing alias/exclusion/negation matcher.
    """
    anchors = {str(n).strip().casefold() for n in names}
    for entry in _concepts():
        if not anchors.intersection(_fold(a).casefold() for a in entry["anchors"]):
            continue
        core_hits = [hit for hit in _asserted_terms(text, entry["core"])
                     if not _hedged(text, hit.start(), hit.end(), qualifier=False)]
        fallback = None if entry.get("fallback_to_aliases") else False
        if not core_hits and any(True for _ in _asserted_terms(text, entry.get("other_causes") or ())):
            return False
        if not core_hits or _rejected(text, entry.get("reject_if"), core_hits):
            return fallback
        suffix, stage = entry.get("accepted_suffix"), entry.get("accepted_stage")
        rejected, disease = entry.get("reject_staged_if"), entry.get("disease") or ()
        if not (rejected and re.search(rejected, text, re.I)) and (
                (suffix and any(re.match(suffix, text[hit.end():], re.I) for hit in core_hits))
                or (stage and re.search(stage, text, re.I))
                or (anchors.intersection(_fold(d).casefold() for d in disease)
                    and any(not _hedged(text, hit.start(), hit.end(), qualifier=False) for hit in _asserted_terms(text, disease)))):
            return True
        for terms in entry.get("required", []):
            found = False
            for hit in _asserted_terms(text, terms):
                before = text[max(0, hit.start() - 12):hit.start()].lower()
                after = text[hit.end():hit.end() + 14].lower()
                near, rest = text[max(0, hit.start() - 24):hit.start()].lower(), text[hit.end():hit.end() + 48].lower()
                bindings = [b for b in entry.get("qualifier_bindings", [])
                            if hit.group().casefold() in {t.casefold() for t in b["terms"]}]
                if any((b.get("following") and not re.match(b["following"], rest))
                       or (b.get("reject_preceding") and re.search(b["reject_preceding"], near))
                       for b in bindings):
                    continue
                if any(x in before for x in ("是否", "预防", "防止", "风险", "risk of", "prevent", "whether", "monitor", "assess")):
                    continue
                if any(x in after for x in ("风险", "risk", "尚待确认", "尚待评估")):
                    continue
                if _hedged(text, hit.start(), hit.end(), qualifier=True):
                    continue
                found = True
                break
            if not found:
                return fallback
        return True
    return None
