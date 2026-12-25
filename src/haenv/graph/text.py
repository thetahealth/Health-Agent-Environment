"""The answers of the graph in words, for the command line and for an agent over MCP."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
import textwrap

from haenv.graph.model import FOLLOWS, RELATIONS, SYMMETRIC, Citation, Entry, Graph, Link

AREAS = {
    "blood": "blood", "brain-mind": "brain and mind", "eyes": "eyes", "gut-liver": "gut and liver",
    "heart": "heart and vessels", "hormones": "hormones", "immune-joints": "immune system, joints and skin",
    "infection": "infections", "kidney": "kidneys and urine", "lungs-sleep": "lungs and sleep",
    "metabolism": "metabolism and nutrition", "womens-health": "women's health and pregnancy",
}
NOTHING = "Nothing by this name."


class Page:
    """Lines for a terminal of this width, or unwrapped for a program. Sources get their numbers as they are cited."""

    def __init__(self, graph: Graph, width: int | None = None):
        self.graph, self.width = graph, width
        self._lines: list[str] = []
        self._cited: dict[str, int] = {}

    def __call__(self, line: str = "", indent: int = 0, hang: int = 0) -> None:
        start = " " * indent
        self._lines.append(textwrap.fill(line, self.width, initial_indent=start, subsequent_indent=start + " " * hang,
                                         break_long_words=False, break_on_hyphens=False) if self.width else start + line)

    def head(self, title: str) -> None:
        self()
        self(title[:1].upper() + title[1:])

    def cite(self, citations: Iterable[Citation]) -> str:
        numbers = {self._cited.setdefault(citation.source, len(self._cited) + 1) for citation in citations}
        return "".join(f"[{number}]" for number in sorted(numbers))

    def names(self, ids: Iterable[str]) -> str:
        return ", ".join(self.graph.entries[key].name for key in ids)

    def __str__(self) -> str:
        """The lines, with the sources under them."""
        page = Page(self.graph, self.width)
        for source, number in self._cited.items():
            row = self.graph.sources[source]
            page(f"[{number}] {row}. {row.url}", 2, 4)
        return "\n".join(self._lines + (["", "Sources", *page._lines] if page._lines else []))


def search(graph: Graph, words: str, kind: str | None = None, *, width: int | None = None) -> str:
    return "\n".join(f"{entry.id:<42} {entry.kind:<10} {entry.name}" for entry in graph.search(words, kind)) or NOTHING


def show(graph: Graph, name: str, *, width: int | None = None) -> str:
    entry, page = graph[name], Page(graph, width)
    page(" · ".join(part for part in (f"{entry.name} ({entry.id})", entry.kind, AREAS.get(entry.group, entry.group)) if part))
    for label, others in (("Also called", entry.also), ("Includes", entry.includes), ("Also looked up as", entry.find_by)):
        if others:
            page(f"{label} {', '.join(others)}.")
    if not entry.described:
        page("Other entries point here; it has no entry of its own.")
    for title, statements in (("How it is diagnosed", entry.diagnosed_by), ("What can mislead", entry.not_proof), ("Rules", entry.rules)):
        if statements:
            page.head(title)
        for statement in statements:
            page(f"- {statement.text} {page.cite(statement.sources)}", 2, 2)
    for relation, title, links in _sides(graph, entry):
        page.head(title)
        if relation in ("looks_like", "not_proof", "rule"):
            for link in links:
                words = graph.apart(link) if relation == "looks_like" else link.text
                page(f"- {graph.entries[link.other(entry.id)].name}. {words}".rstrip(". ") + f". {page.cite(link.sources)}", 2, 2)
        else:
            page(", ".join(f"{graph.entries[link.other(entry.id)].name}{f' ({link.text})' if link.text else ''} "
                           f"{page.cite(link.sources)}".rstrip() for link in links), 2)
    if entry.guidelines_differ:
        page.head("Guidelines differ")
        for row in (graph.differences[key] for key in entry.guidelines_differ):
            page(f"- {row.name}: " + "; ".join(f"{says.limit} ({says.body}, {says.year})" for says in row.says)
                 + (f". {row.text}" if row.text else ""), 2, 2)
    return str(page)


def _sides(graph: Graph, entry: Entry) -> Iterator[tuple[str, str, list[Link]]]:
    """The links of an entry by what they say, seen from it."""
    for relation, (forward, back) in RELATIONS.items():
        links = graph.around(entry.id, relation)
        if relation in SYMMETRIC:
            sides = [(forward, list(links))]
        else:
            sides = [(forward, [link for link in links if link.start == entry.id and relation not in FOLLOWS]),
                     (back, [link for link in links if link.start != entry.id])]
        yield from ((relation, title, side) for title, side in sides if side)


def compare(graph: Graph, a: str, b: str, *, width: int | None = None) -> str:
    pair, page = graph.compare(a, b), Page(graph, width)
    page(f"{pair.a.name} and {pair.b.name}")
    page()
    for title, ids in (("Both can show", pair.shared), (f"Only {pair.a.name}", pair.only_a), (f"Only {pair.b.name}", pair.only_b)):
        page(title)
        page(page.names(ids) or "nothing in the graph", 2)
    if pair.link:
        page.head("Can be mistaken for each other")
        page(f"{graph.apart(pair.link)} {page.cite(pair.link.sources)}".strip(), 2)
        page("A clue points one way; it does not rule the other condition out, and both can be present.", 2)
    return str(page)


def explain(graph: Graph, findings: Iterable[str], known: Iterable[str] = (), *, width: int | None = None) -> str:
    result, page = graph.explain(findings, known), Page(graph, width)
    for finding, by in result.explained.items():
        page(f"{graph.entries[finding].name}: {page.names(by)}")
    for finding in result.unexplained:
        page(f"{graph.entries[finding].name}: not explained yet")
    if result.candidates:
        page.head("What could account for the rest")
        for key, hits in result.candidates:
            page(f"- {graph.entries[key].name}: {page.names(hits)}", 2, 2)
    if result.similar:
        page.head("Similar findings that were not counted")
        for finding, others in result.similar.items():
            page(f"- {graph.entries[finding].name}: {page.names(others)}", 2, 2)
    if result.left_out:
        page.head("Left out")
        for reason in result.left_out:
            page(f"- {reason[:1].upper()}{reason[1:]}.".replace("?.", "?"), 2, 2)
    return str(page)


def path(graph: Graph, a: str, b: str, *, width: int | None = None) -> str:
    here, chain = graph[a], graph.path(a, b)
    if not chain and here != graph[b]:
        return f"{here.name} and {graph[b].name} are not connected."
    lines = [here.name]
    for link in chain:
        there = graph.entries[link.other(here.id)]
        lines.append(f"  {link.reads(here.id)} {there.name}")
        here = there
    return "\n".join(lines)
