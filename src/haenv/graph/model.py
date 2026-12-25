"""Read the graph files and answer questions about them."""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cached_property, lru_cache
from math import log
from pathlib import Path
import difflib
import re

import yaml

from haenv.locations import data_root

_Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

#: Relation -> how it reads from its start and from its end.
RELATIONS = {
    "shows": ("can show", "can be a sign of"),
    "diagnosed_by": ("diagnosed by", "helps to diagnose"),
    "tests": ("looked for with", "used to look for"),
    "also_check": ("also checked with", "also checked in"),
    "looks_like": ("can be mistaken for", "can be mistaken for"),
    "clue": ("set apart by", "points to"),
    "told_apart_by": ("told apart with", "helps to tell apart"),
    "not_proof": ("has a caution about", "named in a caution for"),
    "goes_with": ("can come together with", "can come together with"),
    "comes_from": ("comes from", "can give"),
    "treats": ("treats", "treated with"),
    "can_cause": ("can cause", "can be caused by"),
    "rule": ("has a rule about", "named in a rule for"),
}
SYMMETRIC = frozenset({"looks_like", "goes_with"})
#: These follow from the statements of the entry they start from, so an answer shows them at the other end only.
FOLLOWS = frozenset({"diagnosed_by", "clue", "told_apart_by", "not_proof", "rule"})


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    publisher: str
    url: str
    year: int | None = None

    def __str__(self) -> str:
        return ". ".join(str(part) for part in (self.title, self.publisher, self.year) if part)


@dataclass(frozen=True)
class Citation:
    """A source and the place in it: ``nice-ng145 § 1.2``."""

    source: str
    place: str | None = None

    @classmethod
    def read(cls, text: str) -> Citation:
        source, _, place = text.partition(" § ")
        return cls(source, place or None)

    def __str__(self) -> str:
        return f"{self.source} § {self.place}" if self.place else self.source


@dataclass(frozen=True)
class Statement:
    """A sentence, the entries it is about and the sources it comes from."""

    text: str
    zh: str
    about: tuple[str, ...]
    sources: tuple[Citation, ...]


@dataclass(frozen=True)
class Entry:
    """A condition, finding, test or medicine."""

    id: str
    kind: str
    name: str
    zh: str
    group: str = ""                          # area, type of finding, what a test is done on, medicine class
    also: tuple[str, ...] = ()               # other names of the same thing
    includes: tuple[str, ...] = ()           # narrower things this entry covers
    find_by: tuple[str, ...] = ()            # words people look it up by that mean something broader, older or related
    diagnosed_by: tuple[Statement, ...] = ()
    not_proof: tuple[Statement, ...] = ()
    rules: tuple[Statement, ...] = ()
    guidelines_differ: tuple[str, ...] = ()
    described: bool = True                   # False: other entries point here, but it has no entry of its own


@dataclass(frozen=True)
class Link:
    start: str
    relation: str
    end: str
    sources: tuple[Citation, ...] = ()
    text: str = ""
    zh: str = ""
    clues: tuple[tuple[str, str], ...] = ()  # look-alikes: a finding, and the one of the two that it points to
    tests: tuple[str, ...] = ()              # look-alikes: tests that help to tell the two apart
    derived: bool = False                    # follows from another statement, so it is not one of its own

    def other(self, entry: str) -> str:
        return self.end if entry == self.start else self.start

    def reads(self, entry: str) -> str:
        return RELATIONS[self.relation][entry != self.start]


@dataclass(frozen=True)
class Position:
    """Where one guideline draws the line."""

    body: str
    where: str
    year: int
    limit: str
    limit_zh: str
    url: str


@dataclass(frozen=True)
class Difference:
    """The same question answered differently by two current guidelines."""

    id: str
    name: str
    zh: str
    says: tuple[Position, ...]
    text: str = ""                           # who the row is about, where the limits alone could be misread
    text_zh: str = ""


@dataclass(frozen=True)
class Comparison:
    a: Entry
    b: Entry
    shared: tuple[str, ...]
    only_a: tuple[str, ...]
    only_b: tuple[str, ...]
    link: Link | None


@dataclass(frozen=True)
class Explanation:
    """What the known conditions and medicines account for, and what could account for the rest."""

    explained: Mapping[str, tuple[str, ...]]
    unexplained: tuple[str, ...]
    candidates: tuple[tuple[str, tuple[str, ...]], ...] = field(default=())
    #: Why a name that was asked about has no part in the answer, in words.
    left_out: tuple[str, ...] = field(default=())
    #: Findings that go by the same words as one that was asked about, and were not asked about themselves.
    similar: Mapping[str, tuple[str, ...]] = field(default_factory=dict)


def _tuple(value) -> tuple:
    return () if value is None else (value,) if isinstance(value, str) else tuple(value)


def _citations(value) -> tuple[Citation, ...]:
    return tuple(Citation.read(text) for text in _tuple(value))


def _statements(rows, about: str) -> tuple[Statement, ...]:
    return tuple(Statement(row["text"], row["zh"], _tuple(row.get(about)), _citations(row["source"])) for row in rows or ())


#: Names that keep their capital inside a sentence.
_PROPER = ("Addison", "Barrett", "Clostridioides", "Cushing", "Epstein", "Graves", "Helicobacter", "Raynaud",
           "Trichomonas", "Wolff")


def _inside(name: str) -> str:
    """The name as it is written inside a sentence: ``Low ferritin`` -> ``low ferritin``; ``TSH`` and ``HbA1c`` stay."""
    first = name.split()[0]
    keep = first.startswith(_PROPER) or first[1:2] == "-" or any(letter.isupper() or letter.isdigit() for letter in first[1:])
    return name if keep else name[:1].lower() + name[1:]


#: Words that say nothing about an entry when only some of the words fit.
_SMALL = frozenset("a an and at by for from in is it my no not of on or than that the to when with without".split())


#: One word for the ways to say that a result is high or low.
_SAME = {**dict.fromkeys(("raised", "elevated", "increased"), "high"), **dict.fromkeys(("decreased", "reduced"), "low")}


def _words(text: str) -> list[str]:
    """The words of a name in one spelling. Anaemia is anemia, tumour is tumor, Cushing's is Cushing, ulcers is ulcer and
    raised is high; 铁蛋白降低 is 低铁蛋白. Hyphens part words, and so does the step from Chinese to other letters, so that
    a space there makes no difference."""
    text = re.sub(r"['’]s\b", "", re.sub("[ao]e", "e", text.casefold()).replace("our", "or"))
    text = re.sub("[升增偏]高", "高", re.sub("[降减偏]低", "低", text))
    words = re.findall(r"[\u3400-\u9fff]+|[^\W_\u3400-\u9fff]+", text)
    return [_SAME.get(word) or re.sub("^([a-z]{2,}[a-hj-rtv-z])s$", r"\1", re.sub("^(.{2,})([高低])$", r"\2\1", word)) for word in words]


def _within(word: str, part: str) -> bool:
    """A short word has to begin the other one: UTI is not in Semaglutide."""
    return part.startswith(word) or (len(word) > 3 or not word.isascii()) and word in part


def _begins(word: str, part: str) -> bool:
    """What counts when only some of the words fit. Chinese runs its words together: 咳嗽有痰 has 咳嗽 in it."""
    return part.startswith(word) or not part.isascii() and len(part) > 1 and part in word


def plain(name: str) -> str:
    """What two ways of writing the same name have in common, whatever the order of the words."""
    return " ".join(sorted(_words(name)))


class Graph:
    """Entries, the links between them, and the sources behind both."""

    def __init__(self, entries: Iterable[Entry], links: Iterable[Link], sources: Iterable[Source],
                 differences: Iterable[Difference] = ()):
        self.entries: dict[str, Entry] = {}
        for entry in entries:
            if entry.id in self.entries:
                raise ValueError(f"{entry.id} is the id of two entries")
            self.entries[entry.id] = entry
        self.links = tuple(links)
        self.sources = {source.id: source for source in sources}
        self.differences = {difference.id: difference for difference in differences}

    @classmethod
    def read(cls, folder: Path) -> Graph:
        def table(name: str) -> dict:
            with open(folder / name, encoding="utf-8") as stream:
                return yaml.load(stream, Loader=_Loader) or {}

        entries: list[Entry] = []
        links: list[Link] = []

        def add(key: str, kind: str, row: dict, group: str = "", **more) -> None:
            entries.append(Entry(key, kind, row["name"], row["zh"], group, _tuple(row.get("also")),
                                 _tuple(row.get("includes")), _tuple(row.get("find_by")), **more))

        def link(start: str, row: dict, *relations: str) -> None:
            for relation in relations:
                for end, refs in (row.get(relation) or {}).items():
                    detail = refs if isinstance(refs, dict) else {"source": refs}
                    links.append(Link(start, relation, end, _citations(detail["source"]), detail.get("text", ""),
                                      detail.get("zh", "")))

        def named(relation: str, start: str, statements: tuple[Statement, ...]) -> None:
            links.extend(Link(start, relation, end, row.sources, row.text, row.zh, derived=True) for row in statements for end in row.about)

        findings = table("findings.yaml")
        for path in sorted((folder / "conditions").glob("*.yaml")):
            area = path.stem
            for key, row in table(f"conditions/{path.name}").items():
                diagnosis, cautions = _statements(row.get("diagnosed_by"), "needs"), _statements(row.get("not_proof"), "about")
                add(key, "condition", row, "" if area == "named-only" else area, diagnosed_by=diagnosis, not_proof=cautions,
                    guidelines_differ=_tuple(row.get("guidelines_differ")), described=area != "named-only")
                link(key, row, "shows", "also_check")
                also = row.get("also_check") or {}
                link(key, row, "tests")
                tests = set(row.get("tests") or ())
                for statement in diagnosis:      # how a condition is diagnosed also says which tests look for it
                    for needed in statement.about:
                        links.append(Link(key, "diagnosed_by", needed, statement.sources, derived=True))
                        for test in _tuple(findings[needed].get("from")) if needed in findings else (needed,):
                            if test not in also and test not in tests:
                                tests.add(test)
                                links.append(Link(key, "tests", test, statement.sources, derived=True))
                links.extend(Link(key, "looks_like", end, _citations(pair["source"]), pair.get("text", ""),
                                  pair.get("zh", ""), tuple((pair.get("clues") or {}).items()), _tuple(pair.get("tests")))
                             for end, pair in (row.get("looks_like") or {}).items())
                link(key, row, "goes_with")
                named("not_proof", key, cautions)
        for key, row in findings.items():
            add(key, "finding", row, row["kind"])
            links.extend(Link(key, "comes_from", test, derived=True) for test in _tuple(row.get("from")))
        for key, row in table("tests.yaml").items():
            add(key, "test", row, row["how"])
        for key, row in table("medicines.yaml").items():
            rules = _statements(row.get("rules"), "about")
            add(key, "medicine", row, row["class"], rules=rules)
            link(key, row, "treats", "can_cause")
            named("rule", key, rules)
        by_id = {entry.id: entry for entry in entries}
        for pair in [link for link in links if link.relation == "looks_like"]:
            for finding, condition in pair.clues:
                other = by_id.get(pair.other(condition))
                links.append(Link(condition, "clue", finding, pair.sources, f"rather than {_inside(other.name)}" if other else "",
                                  f"而不是{other.zh}" if other else "", derived=True))
            other = by_id.get(pair.end)
            links.extend(Link(pair.start, "told_apart_by", test, pair.sources, f"from {_inside(other.name)}" if other else "",
                              f"与{other.zh}区分" if other else "", derived=True) for test in pair.tests)
        sources = [Source(key, row["title"], row["publisher"], row["url"], row.get("year"))
                   for key, row in table("sources.yaml").items()]
        differences = [Difference(key, row["name"], row["zh"], tuple(Position(**says) for says in row["says"]),
                                  *(row.get("applies") or {}).values())
                       for key, row in table("guidelines-differ.yaml").items()]
        return cls(entries, dict.fromkeys(links), sources, differences)

    # ------------------------------------------------------------------ lookup

    @cached_property
    def _named(self) -> dict[str, list[tuple[int, str, Entry]]]:
        """For every name in plain words, the entries it can mean: by their name, another name, their id, a word they are found by."""
        named: dict[str, list[tuple[int, str, Entry]]] = {}
        for entry in self.entries.values():
            for rank, names in enumerate(((entry.name, entry.zh), entry.also, (entry.id,), (*entry.find_by, *entry.includes))):
                for name in names:
                    named.setdefault(plain(name), []).append((rank, name.casefold(), entry))
        return named

    @cached_property
    def _alike(self) -> dict[str, tuple[str, ...]]:
        """Findings that share a word people use for them: a rash can also be hives or scaly patches."""
        alike: dict[str, dict[str, None]] = {}
        for rows in self._named.values():
            group = [entry.id for _, _, entry in rows if entry.kind == "finding"]
            for key in group:
                alike.setdefault(key, {}).update(dict.fromkeys(other for other in group if other != key))
        return {key: tuple(others) for key, others in alike.items()}

    def _find(self, name: str, *kinds: str) -> Entry | None:
        """The entry of these kinds that a name means; none when it is only a word that several entries are found by."""
        if name in self.entries and self.entries[name].kind in (kinds or self.entries[name].kind):
            return self.entries[name]
        rows = [((written != name.casefold(), rank), entry) for rank, written, entry in self._named.get(plain(name), ())
                if not kinds or entry.kind in kinds]
        best = min((key for key, _ in rows), default=None)
        found = {entry.id: entry for key, entry in rows if key == best}
        return None if not found or best[1] == 3 and len(found) > 1 else next(iter(found.values()))

    @cached_property
    def _around(self) -> dict[str, tuple[Link, ...]]:
        around: dict[str, list[Link]] = {key: [] for key in self.entries}
        for link in self.links:
            around[link.start].append(link)
            around[link.end].append(link)
        return {key: tuple(links) for key, links in around.items()}

    def __getitem__(self, name: str) -> Entry:
        """The entry with this id, name, other name or Chinese name."""
        if entry := self._find(name):
            return entry
        inside, partly = self._near(_words(name))
        alike = [self._find(match) for match in difflib.get_close_matches(plain(name), self._named, 3, 0.6)]
        near = self._full(name) or inside or partly or [entry for entry in alike if entry]
        near = list(dict.fromkeys(entry.name for entry in near))[:3]
        raise KeyError(f"no entry called {name!r}" + (f"; did you mean {', '.join(near)}?" if near else ""))

    def __contains__(self, name: str) -> bool:
        return self._find(name) is not None

    def __len__(self) -> int:
        return len(self.entries)

    @property
    def statements(self) -> int:
        """How many statements the files hold; each has its own sources."""
        return sum(not link.derived for link in self.links) + sum(
            len(entry.diagnosed_by) + len(entry.not_proof) + len(entry.rules) for entry in self.entries.values())

    def of_kind(self, kind: str) -> list[Entry]:
        return [entry for entry in self.entries.values() if entry.kind == kind]

    @cached_property
    def _spellings(self) -> dict[str, list[tuple[list[str], str]]]:
        """The words of every name of an entry, and the name as it is written when the entry is called so, not only found by
        it; a medicine is found by its class too."""
        return {entry.id: [(list(dict.fromkeys(_words(name))), written) for written, name in (
            *((name.casefold(), name) for name in (entry.name, *entry.also, entry.zh, entry.id.replace("-", " "))),
            *(("", name) for name in (*entry.includes, *entry.find_by, *((entry.group,) if entry.kind == "medicine" else ()))))]
                for entry in self.entries.values()}

    def search(self, words: str, kind: str | None = None) -> list[Entry]:
        """Entries with a name that holds every word, closest names first; when there is none, those that come near."""
        if full := self._full(words, kind):
            return full
        inside, partly = self._near(list(dict.fromkeys(_words(words))), kind)
        return list(dict.fromkeys(inside + partly))

    def _full(self, words: str, kind: str | None = None) -> list[Entry]:
        """Entries with a name that holds every word: first what is called exactly so, then what is found by it."""
        said, wanted, rows = words.strip().casefold(), list(dict.fromkeys(_words(words))), []
        for have, written, key in self._names(kind):
            if wanted and all(any(_within(word, part) for part in have) for word in wanted):
                far = 3 if have != wanted else 2 if not written else int(written != said)
                rows.append(((far, not all(any(part.startswith(word) for part in have) for word in wanted), len(have)), key))
        return self._ranked(rows)

    def _names(self, kind: str | None) -> list[tuple[list[str], str, str]]:
        return [(have, written, entry.id) for entry in self.entries.values() if kind in (None, entry.kind)
                for have, written in self._spellings[entry.id]]

    def _ranked(self, rows: list[tuple[tuple, str]]) -> list[Entry]:
        return [self.entries[key] for key in dict.fromkeys(key for _, key in sorted(rows, key=lambda row: row[0]))]

    def _near(self, wanted: list[str], kind: str | None = None) -> tuple[list[Entry], list[Entry]]:
        """Entries with a name that lies whole within the words, and entries that hold the rarest of them."""
        wanted = [word for word in wanted if word not in _SMALL]
        rows, holders = [], {word: set() for word in wanted}
        for have, _, key in self._names(kind):
            parts = [part for part in have if part not in _SMALL]
            if held := [word for word in wanted if any(_begins(word, part) for part in parts)]:
                rows.append((held, all(any(_begins(word, part) for word in held) for part in parts), len(parts), key))
                for word in held:
                    holders[word].add(key)
        rare = {word: log(len(self) / len(keys)) for word, keys in holders.items() if keys}
        worth = [(whole, (-sum(rare[word] for word in held), length), key) for held, whole, length, key in rows]
        least = min((rank[0] for _, rank, _ in worth), default=0) / 2
        return (self._ranked([(rank, key) for whole, rank, key in worth if whole]),
                self._ranked([(rank, key) for whole, rank, key in worth if not whole and rank[0] <= least]))

    def around(self, name: str, *relations: str) -> tuple[Link, ...]:
        """The links of an entry, in both directions; with relations, only those."""
        links = self._around[self[name].id]
        return tuple(link for link in links if link.relation in relations) if relations else links

    def names(self, name: str, relation: str) -> tuple[str, ...]:
        """The entries that a relation leads to from here."""
        entry = self[name].id
        return tuple(dict.fromkeys(link.other(entry) for link in self.around(entry, relation)
                                   if relation in SYMMETRIC or link.start == entry))

    def apart(self, link: Link) -> str:
        """How the two conditions of a look-alike pair are told apart, in words."""
        points: dict[str, list[str]] = {}
        for finding, condition in link.clues:
            points.setdefault(condition, []).append(_inside(self.entries[finding].name))
        parts = [f"points to {_inside(self.entries[condition].name)}: {', '.join(found)}" for condition, found in points.items()]
        if link.tests:
            parts.append(f"what helps to tell them apart: {', '.join(_inside(self.entries[test].name) for test in link.tests)}")
        words = "; ".join(parts)
        return " ".join(part for part in (f"{words[:1].upper()}{words[1:]}." if words else "", link.text) if part)

    # --------------------------------------------------------------- questions

    def compare(self, a: str, b: str) -> Comparison:
        """What two conditions share, what only one of them shows, and how they are told apart."""
        first, second = self[a], self[b]
        for entry in (first, second):
            if entry.kind != "condition":
                raise ValueError(f"{entry.name} is a {entry.kind}; compare two conditions")
        left, right = self.names(first.id, "shows"), self.names(second.id, "shows")
        link = next((link for link in self.around(first.id, "looks_like") if link.other(first.id) == second.id), None)
        return Comparison(first, second, tuple(x for x in left if x in right), tuple(x for x in left if x not in right),
                          tuple(x for x in right if x not in left), link)

    def explain(self, findings: Iterable[str], known: Iterable[str] = (), limit: int = 10) -> Explanation:
        """Which findings the known conditions and medicines account for, and what could account for the rest."""
        left_out: list[str] = []

        def entries(names: Iterable[str], kinds: tuple[str, ...], called: str) -> list[Entry]:
            found = []
            for name in names:
                try:
                    entry = self._find(name, *kinds) or self[name]
                except KeyError as error:
                    left_out.append(error.args[0])
                    continue
                if entry.kind in kinds:
                    found.append(entry)
                elif entry.kind == "test" and (links := self.around(entry.id, "comes_from")):
                    left_out.append(f"{entry.name} is a test; name its result: "
                                    + ", ".join(self.entries[link.start].name for link in links))
                else:
                    left_out.append(f"{entry.name} is a {entry.kind}, not a {called}")
            return list(dict.fromkeys(found))

        seen = [entry.id for entry in entries(findings, ("finding",), "symptom, sign or result")]
        if not seen:
            raise ValueError("; ".join(left_out) or "name at least one symptom, sign or result")
        have = {}
        for entry in entries(known, ("condition", "medicine"), "condition or medicine"):
            if entry.kind == "condition":
                have[entry.id] = set(self.names(entry.id, "shows"))
            else:                              # what a medicine causes, and what a condition it causes shows
                caused = self.names(entry.id, "can_cause")
                have[entry.id] = {*caused, *(shown for key in caused if self.entries[key].kind == "condition"
                                             for shown in self.names(key, "shows"))}
        explained = {finding: tuple(key for key, shown in have.items() if finding in shown) for finding in seen}
        rest = tuple(finding for finding, by in explained.items() if not by)
        covers = []
        for entry in self.of_kind("condition"):
            shown = self.names(entry.id, "shows")
            if entry.id not in have and (hits := tuple(finding for finding in rest if finding in shown)):
                covers.append((-len(hits), len(shown), entry.id, hits))
        similar = {finding: others for finding in seen
                   if (others := tuple(other for other in self._alike.get(finding, ()) if other not in seen))}
        return Explanation({finding: by for finding, by in explained.items() if by}, rest,
                           tuple((key, hits) for *_, key, hits in sorted(covers)[:limit]), tuple(left_out), similar)

    def path(self, a: str, b: str) -> tuple[Link, ...]:
        """A shortest chain of links between two entries; empty when there is none."""
        start, goal = self[a].id, self[b].id
        came: dict[str, Link | None] = {start: None}
        queue = deque([start])
        while queue and goal not in came:
            here = queue.popleft()
            for link in self._around[here]:
                there = link.other(here)
                if there not in came:
                    came[there] = link
                    queue.append(there)
        chain, here = [], goal
        while (link := came.get(here)) is not None:
            chain.append(link)
            here = link.other(here)
        return tuple(reversed(chain))


def folder() -> Path:
    """The folder of the graph files: the repository's ``graph/`` or the installed copy."""
    return data_root() / "graph"


@lru_cache(maxsize=1)
def load() -> Graph:
    """The graph that ships with this version."""
    return Graph.read(folder())
