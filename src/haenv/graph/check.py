"""Check the graph files: every name resolves, every statement has a source, nothing is said twice."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

import yaml

from haenv.graph.model import RELATIONS, Graph, plain

#: Relation -> the kinds it starts from and leads to.
ENDS = {
    "shows": ({"condition"}, {"finding"}),
    "diagnosed_by": ({"condition"}, {"finding", "test"}),
    "tests": ({"condition"}, {"test"}),
    "also_check": ({"condition"}, {"test"}),
    "looks_like": ({"condition"}, {"condition"}),
    "clue": ({"condition"}, {"finding"}),
    "told_apart_by": ({"condition"}, {"test"}),
    "not_proof": ({"condition"}, {"finding", "test", "condition", "medicine"}),
    "goes_with": ({"condition"}, {"condition"}),
    "comes_from": ({"finding"}, {"test"}),
    "treats": ({"medicine"}, {"condition", "finding"}),
    "can_cause": ({"medicine"}, {"finding", "condition"}),
    "rule": ({"medicine"}, {"condition", "finding", "test", "medicine"}),
}
FINDINGS = {"symptom", "sign", "history", "result"}


class _Strict(yaml.SafeLoader):
    """Refuse a key that is written twice in one mapping."""


def _mapping(loader, node, deep=False):
    keys = Counter(loader.construct_object(key, deep=deep) for key, _ in node.value)
    if twice := [key for key, count in keys.items() if count > 1]:
        raise ValueError(f"written twice: {', '.join(map(str, twice))} (line {node.start_mark.line + 1})")
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def problems(folder: Path) -> list[str]:
    """What is wrong with the files in ``folder``, one sentence each; empty when they are sound."""
    found = []
    paths = sorted(folder.rglob("*.yaml"))
    for path in paths:
        try:
            yaml.load(path.read_text(encoding="utf-8"), Loader=_Strict)
        except (ValueError, yaml.YAMLError) as error:
            found.append(f"{path.relative_to(folder)}: {error}")
    if found:
        return found
    try:
        graph = Graph.read(folder)
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        return [f"cannot be read: {error!r}"]
    return _entries(graph) + _links(graph) + _sources(graph) + _pairs(graph)


def _entries(graph: Graph) -> list[str]:
    found = []
    names = Counter(plain(entry.name) for entry in graph.entries.values())
    owns: dict[tuple[str, str], str] = {}
    for entry in graph.entries.values():       # a condition and a finding may share plain words: high blood pressure, raised blood pressure
        for name in {(kind, word) for own in (entry.name, entry.zh, *entry.also) for kind, word in ((entry.kind, plain(own)), ("", own.casefold()))}:
            if owns.setdefault(name, entry.id) != entry.id and names[plain(name[1])] < 2:
                found.append(f"{entry.id}: {name[1]!r} is also a name of {owns[name]}")
    measured = {link.start for link in graph.links if link.relation == "comes_from"}
    for entry in graph.entries.values():
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", entry.id):
            found.append(f"{entry.id}: an id has small letters, digits and single hyphens")
        if names[plain(entry.name)] > 1:
            found.append(f"{entry.id}: another entry is called {entry.name!r} too")
        if not entry.zh:
            found.append(f"{entry.id}: no Chinese name")
        if entry.kind == "finding":
            if entry.group not in FINDINGS:
                found.append(f"{entry.id}: kind is {entry.group!r}, not one of {', '.join(sorted(FINDINGS))}")
            if entry.group == "result" and entry.id not in measured:
                found.append(f"{entry.id}: a result names the tests it comes from")
        for statement in (*entry.diagnosed_by, *entry.not_proof, *entry.rules):
            if not statement.zh:
                found.append(f"{entry.id}: no Chinese text for {statement.text!r}")
            found += [f"{entry.id}: {name!r} in {statement.text!r} has no entry"
                      for name in statement.about if name not in graph.entries]
            if not statement.sources:
                found.append(f"{entry.id}: no source for {statement.text!r}")
    return found


def _links(graph: Graph) -> list[str]:
    found = []
    for link in graph.links:
        place = f"{link.start} {link.relation} {link.end}"
        kinds = [graph.entries[key].kind if key in graph.entries else None for key in (link.start, link.end)]
        if None in kinds:
            found.append(f"{place}: {link.end if link.start in graph.entries else link.start!r} has no entry")
        elif any(kind not in allowed for kind, allowed in zip(kinds, ENDS[link.relation], strict=True)):
            found.append(f"{place}: leads from a {kinds[0]} to a {kinds[1]}")
        if link.start == link.end:
            found.append(f"{place}: links an entry to itself")
        if not link.sources and link.relation != "comes_from":
            found.append(f"{place}: no source")
        for names, kind in ((dict(link.clues), "finding"), (link.tests, "test")):
            found += [f"{place}: told apart by {name!r}, which is not a {kind}" for name in names
                      if name not in graph.entries or graph.entries[name].kind != kind]
        found += [f"{place}: {name} points to {to!r}, which is not one of the two" for name, to in link.clues
                  if to not in (link.start, link.end)]
        if link.relation == "looks_like" and not (link.clues or link.tests or link.text):
            found.append(f"{place}: does not say how the two are told apart")
        if bool(link.text) != bool(link.zh):
            found.append(f"{place}: the text is there in one language only")
    seen = Counter((link.relation, frozenset((link.start, link.end))) for link in graph.links
                   if link.relation in ("looks_like", "goes_with"))
    found += [f"{' and '.join(sorted(pair))}: {relation} is written on both sides; keep one" for (relation, pair), count
              in seen.items() if count > 1]
    linked = {key for link in graph.links for key in (link.start, link.end)}
    found += [f"{entry.id}: nothing points to it" for entry in graph.entries.values() if entry.id not in linked]
    return found


def _sources(graph: Graph) -> list[str]:
    cited = {citation.source for link in graph.links for citation in link.sources}
    cited |= {citation.source for entry in graph.entries.values()
              for statement in (*entry.diagnosed_by, *entry.not_proof, *entry.rules) for citation in statement.sources}
    found = [f"{name}: cited, but not in sources.yaml" for name in sorted(cited - graph.sources.keys())]
    found += [f"{name}: in sources.yaml, but cited nowhere" for name in sorted(graph.sources.keys() - cited)]
    urls = Counter(source.url for source in graph.sources.values())
    found += [f"{source.id}: {source.url} is listed twice" for source in graph.sources.values() if urls[source.url] > 1]
    return found + [f"{source.id}: the address does not start with https://" for source in graph.sources.values()
                    if not source.url.startswith("https://")]


def _pairs(graph: Graph) -> list[str]:
    named = {name for entry in graph.of_kind("condition") for name in entry.guidelines_differ}
    found = [f"{name}: named by a condition, but not in guidelines-differ.yaml" for name in sorted(named - graph.differences.keys())]
    found += [f"{name}: in guidelines-differ.yaml, but no condition names it" for name in sorted(graph.differences.keys() - named)]
    names = {plain(name): entry.id for entry in graph.entries.values() for name in (entry.name, *entry.also)}
    for difference in graph.differences.values():
        if entry := names.get(plain(difference.name)):
            found.append(f"{difference.id}: {difference.name!r} is the name of {entry}; say what the guidelines differ about")
        if len({says.limit for says in difference.says}) < 2:
            found.append(f"{difference.id}: both guidelines say {difference.says[0].limit!r}")
        found += [f"{difference.id}: {says.limit_zh!r} is not {says.limit!r}" for says in difference.says
                  if _limits(says.limit) != _limits(says.limit_zh)]
    return found


def _limits(text: str) -> tuple[list[str], set[str]]:
    """The signs of a limit in their order, and the numbers after them."""
    return re.findall("[<>≤≥]", text), set(re.findall(r"[<>≤≥][^<>≤≥\d]*(\d[\d.]*)", text))


assert ENDS.keys() == RELATIONS.keys()
