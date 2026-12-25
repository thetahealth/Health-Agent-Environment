"""Serve the graph to an agent over MCP stdio.

An agent that reads the graph is looking up the answers: leave this server out when an agent takes
``haenv bench``, or report the run as one with the graph.
"""
from __future__ import annotations

from haenv.graph import text
from haenv.graph.model import Graph

_NAME = {"type": "string", "description": "id, name, other name or Chinese name"}
_NAMES = {"type": "array", "items": {"type": "string"}}

TOOLS = {
    "search_graph": ("Find conditions, findings, tests and medicines by name.",
                     {"words": {"type": "string"}, "kind": {"enum": ["condition", "finding", "test", "medicine"]}}, ["words"],
                     text.search),
    "show_entry": ("Everything the graph says about one entry: how a condition is diagnosed, what is not proof, what it shows, what it "
                   "is mistaken for, where guidelines differ, and the source of each statement.",
                   {"name": _NAME}, ["name"], text.show),
    "compare_conditions": ("What two conditions share, what only one of them shows, and what tells them apart.",
                           {"a": _NAME, "b": _NAME}, ["a", "b"], text.compare),
    "explain_findings": ("Which findings the known conditions and medicines account for, and which conditions could account for the "
                         "rest.", {"findings": _NAMES, "known": _NAMES}, ["findings"], text.explain),
    "find_path": ("A shortest chain of links between two entries.", {"a": _NAME, "b": _NAME}, ["a", "b"], text.path),
}


def call(graph: Graph, name: str, arguments: dict | None = None) -> tuple[str, bool]:
    """The answer of a tool in words, and whether it is an error."""
    if name not in TOOLS:
        return f"No tool called {name!r}; there are {', '.join(TOOLS)}.", True
    _, fields, required, function = TOOLS[name]
    arguments = arguments or {}
    if not set(required) <= arguments.keys() <= fields.keys():
        return f"{name} takes {', '.join(field if field in required else f'{field} (optional)' for field in fields)}.", True
    try:
        return function(graph, **arguments), False
    except (KeyError, ValueError) as error:
        return str(error.args[0] if error.args else error), True


def create_server(graph: Graph):
    try:
        from mcp.server import Server
        from mcp.types import CallToolResult, TextContent, Tool
    except ImportError as exc:
        raise RuntimeError('MCP serving requires the optional extra: pip install "haenv[serve]"') from exc

    server = Server("haenv-graph")

    @server.list_tools()
    async def list_tools():
        return [Tool(name=name, description=about, inputSchema={"type": "object", "properties": fields, "required": required})
                for name, (about, fields, required, _) in TOOLS.items()]

    @server.call_tool()
    async def answer(name, arguments):
        said, error = call(graph, name, arguments)
        return CallToolResult(content=[TextContent(type="text", text=said)], isError=error)

    return server


def serve(graph: Graph) -> None:
    """Serve on standard input and output until the client disconnects."""
    from haenv.serve.mcp_server import run_stdio

    run_stdio(create_server(graph))
