"""Take a published question set over MCP stdio."""
from __future__ import annotations

import argparse
import json
import shlex
from types import SimpleNamespace

from haenv.bench.session import AgentQuestion, QuestionSession, _english, questions
from haenv.bench.sets import DEFAULT


def create_server(todo: QuestionSession, score_command: str):
    try:
        from mcp.server import Server
        from mcp.types import CallToolResult, TextContent, Tool
    except ImportError as exc:
        raise RuntimeError('MCP serving requires the optional extra: pip install "haenv[serve]"') from exc
    from haenv.interaction.query.gated import purchase_specs
    from haenv.interaction.query.tools import RecordStore

    server = Server("haenv-bench")
    current: AgentQuestion | None = None

    @server.list_tools()
    async def list_tools():
        with _english(None):
            store = RecordStore(SimpleNamespace(), 0, max_points=todo._query["max_points"])
            specs = [spec.neutral() for spec in store.common_specs(include_all=True) + purchase_specs({}, True)]
        return [
            Tool(name="next_question", description="Open or repeat the current unanswered question.",
                 inputSchema={"type": "object", "properties": {}}),
            Tool(name="submit_answer", description="Save the current question's final reply.",
                 inputSchema={"type": "object", "properties": {"answer": {"type": ["string", "object"]}},
                              "required": ["answer"]}),
            *(Tool(name=s["name"], description=s["description"], inputSchema=s["parameters"]) for s in specs),
        ]

    def reply(data: dict, error: bool = False):
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(data, ensure_ascii=False))],
                              isError=error)

    @server.call_tool(validate_input=False)
    async def call(name, arguments):
        nonlocal current
        if name == "next_question":
            remaining = todo._remaining()
            if not remaining:
                current = None
                return reply({"remaining": 0, "message": "No questions left.", "score_command": score_command})
            entry = remaining[0]
            if current is None or current.id != entry.id:
                current = todo._question(entry)
            return reply({"id": current.id, "system": current.system, "text": current.text,
                          "tools": [tool["function"]["name"] for tool in current.tools],
                          "remaining": len(remaining)})
        if current is None:
            return reply({"error": "Call next_question to open a question first"}, error=True)
        if name == "submit_answer":
            try:
                current.answer((arguments or {}).get("answer"))
            except (OSError, TypeError, ValueError) as exc:
                return reply({"error": str(exc)}, error=True)
            saved, current = current.id, None
            return reply({"id": saved, "saved": True})
        result, error = current._call(name, arguments)
        if name == "get_menu" and error == "unknown_tool":
            result = {"error": "This question has no purchase menu"}
        return reply(result, error=bool(error))

    return server


def serve(a: argparse.Namespace) -> None:
    """Serve the selected questions on standard input and output until the client disconnects."""
    from haenv.serve.mcp_server import run_stdio

    score = shlex.join(["haenv", "bench", "score", str(a.answers), *(["--set", a.set] if a.set != DEFAULT else []),
                        *(["--parts", ",".join(a.parts)] if a.parts else []), *(["--limit", str(a.limit)] if a.limit else [])])
    with questions(answers=a.answers, parts=a.parts, shard=a.shard, limit=a.limit, set=a.set) as todo:
        run_stdio(create_server(todo, score))
