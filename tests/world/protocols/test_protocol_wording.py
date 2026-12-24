"""What a model reads in the clinic protocol library: clinic wording, no note of the authors to themselves."""
import re

import pytest

from haenv import i18n
from haenv.i18n.runtime import runtime_text
from haenv.p4.protocols import document
from haenv.world.protocols import library

NOTES = re.compile(r"synthetic|pending|provisional|clinical review|laboratory review|in this batch|generation|registry|"
                   r"acceptance set|this pack|construct|\.yaml|-999|"
                   r"合成|待.{0,6}复核|需(?:临床|检验科)(?:复核|评审)|暂定|本批|本包|出题|生成|登记表|判分|刀刃", re.I)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from strings(v)


@pytest.fixture(params=["en", "zh"])
def documents(request, monkeypatch):
    before = i18n.current()
    i18n.set_current(request.param)
    library.catalog.cache_clear()
    yield [*runtime_text(library.catalog()), runtime_text(document())]
    i18n.set_current(before)
    library.catalog.cache_clear()


def test_no_document_carries_a_working_note(documents):
    hits = [(d["protocol_id"], s[:160]) for d in documents for s in strings(d) if NOTES.search(s)]
    assert not hits, hits[:5]


def test_every_document_has_the_same_fields_and_a_source(documents):
    fields = {"protocol_id", "name", "topics", "keywords", "applies", "excludes", "steps", "exceptions", "sources"}
    for d in documents:
        assert set(d) == fields and d["sources"], d["protocol_id"]


def test_sentences_are_not_doubled(documents):
    """No step repeats its own heading, no source ends in two full stops."""
    for d in documents:
        for s in strings(d):
            head, _, rest = re.split(r"(: |：)", s, maxsplit=1) if re.search(r": |：", s) else (s, "", "")
            assert not (len(head) > 12 and rest.startswith(head)), s[:120]
            assert not re.search(r"(?<!\.)\.\.(?!\.)|。。", s), s[-120:]


def test_open_score_bands_print_as_bounds():
    assert runtime_text(library._band(-999, 8, 3)) != runtime_text(library._band(-999, 9, 3))
    for lo, hi in ((-999, 8), (25, 999), (9, 11)):
        assert "999" not in str(runtime_text(library._band(lo, hi, 3)))
