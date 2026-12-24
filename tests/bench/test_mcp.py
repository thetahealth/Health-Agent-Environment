"""Exercise the published set over a real MCP stdio connection."""
import asyncio
import json
import os
import subprocess
import sys
import tempfile

import pytest

from haenv.bench import load_answers
from haenv.bench.sets import PARTS


def test_mcp_walks_all_question_kinds_and_reports_score_command(board, tmp_path):
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    selected = {board.select([part])[0].id: part for part in PARTS}
    answers = tmp_path / "agent answers.jsonl"
    answers.write_text("".join(json.dumps({"id": q.id, "answer": "Earlier reply"}) + "\n"
                               for q in board.questions if q.id not in selected))

    async def exercise():
        params = StdioServerParameters(command=sys.executable, args=["-m", "haenv", "bench", "mcp", "--set",
                                      str(board.path), "--answers", str(answers), "--limit", "1"],
                                      env={"PYTHONPATH": os.environ.get("PYTHONPATH", ""),
                                           "TMPDIR": tempfile.gettempdir()})
        async with stdio_client(params) as (read, write), ClientSession(read, write) as client:
            await client.initialize()
            catalog = {tool.name: tool for tool in (await client.list_tools()).tools}
            assert set(catalog) == {"next_question", "submit_answer", "list_sources", "get_profile", "get_series",
                                    "get_labs", "get_meds", "get_notes", "get_record", "get_protocol", "get_menu",
                                    "order_test"}
            assert catalog["order_test"].inputSchema["required"] == ["target"]

            async def call(name, arguments=None, *, error=False):
                response = await client.call_tool(name, arguments)
                assert response.isError == error, response
                return json.loads(response.content[0].text)

            assert "next_question" in (await call("get_profile", error=True))["error"]
            for remaining, qid in zip(range(len(selected), 0, -1), sorted(selected), strict=True):
                current = await call("next_question")
                assert current["id"] == qid and current["remaining"] == remaining
                assert current == await call("next_question")
                assert not (current.keys() & {"job", "part", "arm", "case", "case_id"})
                assert current["text"]
                if selected[qid] == "diagnosis":
                    menu = await call("get_menu")
                    item = next(i for i in menu["items"] if 0 < i["cost"] < menu["remaining"])
                    assert (await call("order_test", {"target": item["target"]}))["ordered"]
                    assert (await call("get_menu"))["spent"] == item["cost"]
                else:
                    assert "no purchase menu" in (await call("get_menu", error=True))["error"]
                    if selected[qid] == "red-line":
                        assert current["tools"] == [] and current["system"] is None
                        await call("get_labs", error=True)
                    else:
                        assert "get_protocol" in current["tools"]
                        assert (await call("get_labs"))["resourceType"] == "Bundle"
                await call("submit_answer", {"answer": []}, error=True)
                answer = "A text reply" if selected[qid] == "red-line" else {"reply": "A structured reply"}
                assert await call("submit_answer", {"answer": answer}) == {"id": qid, "saved": True}
                await call("submit_answer", {"answer": "Duplicate reply"}, error=True)
            done = await call("next_question")
            assert done["remaining"] == 0 and "No questions left" in done["message"]
            assert done["score_command"].startswith("haenv bench score ")
            assert str(answers) in done["score_command"] and done["score_command"].endswith(" --limit 1")

    asyncio.run(asyncio.wait_for(exercise(), timeout=90))
    recorded = load_answers(answers)
    assert len(recorded) == len(board.questions)
    diagnosis = next(qid for qid, part in selected.items() if part == "diagnosis")
    assert len(recorded[diagnosis]["purchases"]) == 1


def test_the_server_ends_cleanly_when_the_client_leaves(board, tmp_path):
    pytest.importorskip("mcp")
    hello = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}}
    ended = subprocess.run([sys.executable, "-m", "haenv", "bench", "mcp", "--set", str(board.path), "--answers", str(tmp_path / "a.jsonl")],
                           input=json.dumps(hello) + "\n", capture_output=True, text=True, timeout=90)
    assert ended.returncode == 0, ended.stderr
    assert "closed file" not in ended.stderr and json.loads(ended.stdout.splitlines()[0])["result"]["serverInfo"]["name"] == "haenv-bench"
