"""Write the whole graph to files other tools read."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import re
from xml.sax.saxutils import escape, quoteattr

from haenv.graph import answers
from haenv.graph.model import FOLLOWS, RELATIONS, SYMMETRIC, Graph


def as_json(graph: Graph, path: Path) -> None:
    data = {
        "entries": [answers.brief(entry) | {"group": entry.group, "also": entry.also, "includes": entry.includes,
                                            "find_by": entry.find_by,
                                            "diagnosed_by": [_cited(row) for row in entry.diagnosed_by],
                                            "not_proof": [_cited(row) for row in entry.not_proof],
                                            "rules": [_cited(row) for row in entry.rules],
                                            "guidelines_differ": entry.guidelines_differ}
                    for entry in graph.entries.values()],
        "links": [{"from": link.start, "relation": link.relation, "to": link.end, "text": link.text, "zh": link.zh,
                   "clues": dict(link.clues), "tests": link.tests, "sources": [str(citation) for citation in link.sources]}
                  for link in graph.links],
        "guidelines_differ": [answers.difference(graph, name) for name in graph.differences],
        "sources": [vars(source) for source in graph.sources.values()],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _cited(statement) -> dict:
    return {"text": statement.text, "zh": statement.zh, "about": statement.about,
            "sources": [str(citation) for citation in statement.sources]}


def as_graphml(graph: Graph, path: Path) -> None:
    keys = {"node": ("name", "zh", "kind", "group"), "edge": ("relation", "sources")}
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">']
    lines += [f'  <key id="{key}" for="{where}" attr.name="{key}" attr.type="string"/>' for where, names in keys.items() for key in names]
    lines.append('  <graph id="haenv" edgedefault="directed">')

    def data(row, names):
        return "".join(f'<data key="{name}">{escape(row[name])}</data>' for name in names if row[name])

    lines += [f"    <node id={quoteattr(entry.id)}>{data(vars(entry), keys['node'])}</node>" for entry in graph.entries.values()]
    lines += [f"    <edge source={quoteattr(link.start)} target={quoteattr(link.end)}>"
              + data({"relation": link.relation, "sources": "; ".join(map(str, link.sources))}, keys["edge"]) + "</edge>"
              for link in graph.links]
    path.write_text("\n".join([*lines, "  </graph>", "</graphml>"]) + "\n", encoding="utf-8")


def as_csv(graph: Graph, path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    said = [(entry.id, field, row) for entry in graph.entries.values() for field in ("diagnosed_by", "not_proof", "rules")
            for row in getattr(entry, field)]
    tables = {
        "entries.csv": (("id", "kind", "name", "zh", "group"), [vars(entry) for entry in graph.entries.values()]),
        "statements.csv": (("entry", "field", "text", "zh", "about", "sources"),
                           [{"entry": key, "field": field, "text": row.text, "zh": row.zh, "about": "; ".join(row.about),
                             "sources": "; ".join(map(str, row.sources))} for key, field, row in said]),
        "differences.csv": (("id", "name", "zh", "applies", "body", "where", "year", "limit", "limit_zh", "url"),
                            [{"id": row.id, "name": row.name, "zh": row.zh, "applies": row.text, **vars(says)}
                             for row in graph.differences.values() for says in row.says]),
        "links.csv": (("from", "relation", "to", "sources"),
                      [{"from": link.start, "relation": link.relation, "to": link.end, "sources": "; ".join(map(str, link.sources))}
                       for link in graph.links]),
        "sources.csv": (("id", "title", "publisher", "year", "url"), [vars(source) for source in graph.sources.values()]),
    }
    for name, (columns, rows) in tables.items():
        with open(path / name, "w", encoding="utf-8", newline="") as stream:
            table = csv.DictWriter(stream, columns, extrasaction="ignore")
            table.writeheader()
            table.writerows(rows)


def as_obsidian(graph: Graph, path: Path) -> None:
    """One note per entry with links between them; Obsidian's graph view then draws the graph."""
    titles = {entry.id: re.sub(r'[\\/:*?"<>|#^\[\]]+', "-", entry.name) for entry in graph.entries.values()}
    for entry in graph.entries.values():
        note = [f"---\naliases: {json.dumps([entry.zh, *entry.also, *entry.includes, *entry.find_by], ensure_ascii=False)}\ntags: [{entry.kind}]\n---"]
        cited = []

        def mark(citations):
            cited.extend(citations)
            return " ".join(f"[^{citation.source}]" for citation in dict.fromkeys(citations))

        for title, statements in (("How it is diagnosed", entry.diagnosed_by), ("What can mislead", entry.not_proof), ("Rules", entry.rules)):
            if statements:
                note.append(f"## {title}\n" + "\n".join(f"- {row.text} {mark(row.sources)}" for row in statements))
        for relation, readings in RELATIONS.items():
            for back in (False, True):
                links = [link for link in graph.around(entry.id, relation) if (link.start != entry.id) == back or relation in SYMMETRIC]
                if links and relation not in (SYMMETRIC if back else FOLLOWS):
                    note.append(f"## {readings[back][0].upper()}{readings[back][1:]}\n" + "\n".join(
                        f"- [[{titles[link.other(entry.id)]}]] {graph.apart(link) if relation == 'looks_like' else link.text} {mark(link.sources)}".rstrip()
                        for link in links))
        if entry.guidelines_differ:
            note.append("## Guidelines differ\n" + "\n".join(
                f"- {graph.differences[name].name}: " + "; ".join(f"[{says.body}, {says.year}]({says.url}): {says.limit}"
                                                                   for says in graph.differences[name].says)
                + (f". {graph.differences[name].text}" if graph.differences[name].text else "")
                for name in entry.guidelines_differ))
        note.append("\n".join(f"[^{key}]: [{graph.sources[key]}]({graph.sources[key].url})"
                              for key in dict.fromkeys(citation.source for citation in cited)))
        target = path / f"{entry.kind}s"
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{titles[entry.id]}.md").write_text("\n\n".join(note) + "\n", encoding="utf-8")


#: Format -> writer and default name.
FORMATS = {
    "json": (as_json, "haenv-graph.json"),
    "graphml": (as_graphml, "haenv-graph.graphml"),
    "csv": (as_csv, "haenv-graph"),
    "obsidian": (as_obsidian, "haenv-graph"),
}


def write(graph: Graph, form: str, out: Path | None = None) -> Path:
    writer, name = FORMATS[form]
    path = out or Path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    writer(graph, path)
    return path
