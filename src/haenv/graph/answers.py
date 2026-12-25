"""The answers of the graph as plain data, for JSON output."""
from __future__ import annotations

from collections.abc import Iterable

from haenv.graph.model import FOLLOWS, RELATIONS, SYMMETRIC, Citation, Entry, Graph, Link, Statement


def brief(entry: Entry) -> dict:
    return {"id": entry.id, "kind": entry.kind, "name": entry.name, "zh": entry.zh}


def _sources(graph: Graph, citations: Iterable[Citation]) -> list[dict]:
    rows = []
    for citation in citations:
        source = graph.sources[citation.source]
        rows.append({"title": source.title, "publisher": source.publisher, "year": source.year, "place": citation.place,
                     "url": source.url})
    return rows


def _statement(graph: Graph, statement: Statement) -> dict:
    return {"text": statement.text, "zh": statement.zh, "about": list(statement.about),
            "sources": _sources(graph, statement.sources)}


def link_row(graph: Graph, link: Link) -> dict:
    row = {"from": link.start, "relation": link.relation, "to": link.end}
    if link.text:
        row |= {"text": link.text, "zh": link.zh}
    if link.clues:
        row["clues"] = [{"finding": finding, "points_to": condition} for finding, condition in link.clues]
    if link.tests:
        row["tests"] = list(link.tests)
    return row | {"sources": _sources(graph, link.sources)}


def search(graph: Graph, words: str, kind: str | None = None) -> list[dict]:
    return [brief(entry) for entry in graph.search(words, kind)]


def show(graph: Graph, name: str) -> dict:
    entry = graph[name]
    row = brief(entry) | {"group": entry.group, "also": list(entry.also), "includes": list(entry.includes),
                          "find_by": list(entry.find_by)}
    for key in ("diagnosed_by", "not_proof", "rules"):
        if statements := getattr(entry, key):
            row[key] = [_statement(graph, statement) for statement in statements]
    links: dict[str, list[dict]] = {}
    for link in graph.around(entry.id):
        if link.start == entry.id and link.relation in FOLLOWS:
            continue                              # the statements of this entry say it
        side = link.start == entry.id or link.relation in SYMMETRIC
        other = brief(graph.entries[link.other(entry.id)])
        extra = {key: value for key, value in link_row(graph, link).items() if key not in ("from", "relation", "to")}
        links.setdefault(RELATIONS[link.relation][not side], []).append(other | extra)
    row["links"] = links
    if entry.guidelines_differ:
        row["guidelines_differ"] = [difference(graph, name) for name in entry.guidelines_differ]
    return row


def difference(graph: Graph, name: str) -> dict:
    row = graph.differences[name]
    applies = {"applies": {"text": row.text, "zh": row.text_zh}} if row.text else {}
    return {"id": row.id, "name": row.name, "zh": row.zh} | applies | {"says": [vars(says) for says in row.says]}


def compare(graph: Graph, a: str, b: str) -> dict:
    pair = graph.compare(a, b)

    def rows(ids):
        return [brief(graph.entries[key]) for key in ids]

    return {"a": brief(pair.a), "b": brief(pair.b), "both_can_show": rows(pair.shared), "only_a": rows(pair.only_a),
            "only_b": rows(pair.only_b), "mistaken_for_each_other": link_row(graph, pair.link) if pair.link else None}


def explain(graph: Graph, findings: Iterable[str], known: Iterable[str] = ()) -> dict:
    result = graph.explain(findings, known)
    return {"explained": [brief(graph.entries[finding]) | {"by": [brief(graph.entries[key]) for key in by]}
                          for finding, by in result.explained.items()],
            "unexplained": [brief(graph.entries[finding]) for finding in result.unexplained],
            "could_account_for_the_rest": [brief(graph.entries[key]) | {"findings": list(hits)}
                                           for key, hits in result.candidates],
            "similar_but_not_counted": [brief(graph.entries[finding]) | {"similar": [brief(graph.entries[key]) for key in others]}
                                        for finding, others in result.similar.items()],
            "left_out": list(result.left_out)}


def path(graph: Graph, a: str, b: str) -> list[dict]:
    return [link_row(graph, link) for link in graph.path(a, b)]
