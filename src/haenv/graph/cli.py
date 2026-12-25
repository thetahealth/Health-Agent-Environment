"""Look up the clinical graph: conditions, what they show, how they are diagnosed, and where each statement comes from."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import sys

from haenv.graph import answers, check, export, text
from haenv.graph.model import Graph, folder, load

#: What each question asks of the graph; `answers` and `text` both have a function of its name.
QUESTIONS = {
    "search": lambda a: (" ".join(a.words), a.kind),
    "show": lambda a: (" ".join(a.name),),
    "compare": lambda a: (a.a, a.b),
    "explain": lambda a: (a.findings, a.known),
    "path": lambda a: (a.a, a.b),
}


def names(value: str) -> list[str]:
    return [name.strip() for name in value.split(",") if name.strip()]


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="haenv graph", description=__doc__)
    commands = root.add_subparsers(dest="command")
    find = commands.add_parser("search", help="find entries by name")
    find.add_argument("words", nargs="+")
    find.add_argument("--kind", choices=("condition", "finding", "test", "medicine"))
    show = commands.add_parser("show", help="everything the graph says about one entry, with its sources")
    show.add_argument("name", nargs="+", help="id, name, other name or Chinese name")
    versus = commands.add_parser("compare", help="what two conditions share, and what tells them apart")
    versus.add_argument("a")
    versus.add_argument("b")
    why = commands.add_parser("explain", help="which findings the known conditions and medicines account for, and what is left")
    why.add_argument("findings", type=names, metavar="FINDING,...")
    why.add_argument("--known", type=names, default=[], metavar="NAME,...", help="conditions and medicines already known")
    way = commands.add_parser("path", help="how two entries are connected")
    way.add_argument("a")
    way.add_argument("b")
    for command in (find, show, versus, why, way):
        command.add_argument("--json", action="store_true", help="print JSON, with the Chinese texts")
    save = commands.add_parser("export", help="write the whole graph as JSON, GraphML, CSV or an Obsidian vault")
    save.add_argument("--format", choices=tuple(export.FORMATS), default="json")
    save.add_argument("-o", "--out", type=Path, metavar="PATH", help="file, or folder for csv and obsidian (default: haenv-graph...)")
    commands.add_parser("mcp", help="serve the graph to an agent over MCP")
    sound = commands.add_parser("check", help="check the graph files after an edit")
    sound.add_argument("folder", nargs="?", type=Path, help="default: the graph of this version")
    return root


def overview(graph: Graph) -> None:
    kinds = Counter(entry.kind for entry in graph.entries.values() if entry.described)
    print(f"{kinds['condition']} conditions, {kinds['finding']} symptoms, signs and results, {kinds['test']} tests, "
          f"{kinds['medicine']} medicines")
    print(f"{graph.statements} statements, each with its source ({len(graph.sources)} public guidelines, reference pages, papers and labels)")
    print(f"{len(graph.differences)} places where two current guidelines draw the line differently\n")
    for command in ("haenv graph show iron-deficiency anaemia", "haenv graph compare hypothyroidism depression",
                    'haenv graph explain "tiredness, high TSH, low ferritin" --known hypothyroidism',
                    "haenv graph export --format obsidian"):
        print(f"  {command}")
    print("\nEducation and evaluation only, not medical advice.")


def answer(graph: Graph, a: argparse.Namespace) -> int:
    """Print the answer to a question; 1 when a search finds nothing."""
    asked = QUESTIONS[a.command](a)
    if a.json:
        said = getattr(answers, a.command)(graph, *asked)
        print(json.dumps(said, ensure_ascii=False, indent=2))
        return int(said == [] and a.command == "search")
    said = getattr(text, a.command)(graph, *asked, width=min(shutil.get_terminal_size((100, 20)).columns, 110))
    print(said)
    return int(said == text.NOTHING)


def main(argv: list[str] | None = None) -> int:
    a, code = parser().parse_args(argv), 0
    try:
        if a.command == "check":
            found = check.problems(a.folder or folder())
            print("\n".join(found) if found else "The graph files are sound.")
            return int(bool(found))
        graph = load()
        if a.command == "mcp":
            from haenv.graph.mcp_server import serve
            serve(graph)
            return 0
        if a.command == "export":
            print(export.write(graph, a.format, a.out))
        elif a.command:
            code = answer(graph, a)
        else:
            overview(graph)
        sys.stdout.flush()
    except BrokenPipeError:                       # `haenv graph show ... | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        print(f"haenv graph: {error.args[0] if isinstance(error, KeyError) else error}", file=sys.stderr)
        return 2
    return code
