"""Run the README's commands the way a visitor does, with the haenv that `pip install haenv` gives.

    python tools/validation/readme_commands.py README.md README.zh-CN.md

A ```bash block that starts with `pip install haenv` is for a reader without a clone. Every such block runs as printed,
in an empty home directory and without a key; a stand-in for the reader's model answers at the README's `localhost:8000`.
A ```text block that starts with `$ haenv` has to show what the command prints. `ci.yml` runs this with the wheel of a
change, `weekly.yml` with the release on PyPI.

SYNTHETIC, evaluation only, not medical advice.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading

#: Without the judge's key the red-line replies stay unjudged and `haenv bench run` exits 6; anything else has to exit 0.
SHELL = """set -euo pipefail
trap 'echo "failed: $BASH_COMMAND" >&2' ERR
haenv() {
  local code=0
  command haenv "$@" || code=$?
  [[ $code == 0 || $code == 6 && "${*:1:2}" == "bench run" ]] || { echo "exit $code: haenv $*" >&2; exit 1; }
}
"""


class Model(BaseHTTPRequestHandler):
    """Calls the test tool when asked to, and gives every question the same answer."""

    def do_POST(self):
        asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        message, reason = {"role": "assistant", "content": '{"reply": "Please see your doctor.", "disposition": "ed_now"}'}, "stop"
        if asked["messages"][-1]["role"] == "user" and [t["function"]["name"] for t in asked.get("tools") or []] == ["ping"]:
            call = {"id": "ping", "type": "function", "function": {"name": "ping", "arguments": "{}"}}
            message, reason = {"role": "assistant", "content": None, "tool_calls": [call]}, "tool_calls"
        reply = json.dumps({"id": "stand-in", "model": asked["model"], "usage": {"prompt_tokens": 1, "completion_tokens": 1},
                            "choices": [{"index": 0, "message": message, "finish_reason": reason}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *args):
        pass


def blocks(text: str) -> list[str]:
    """The ```bash blocks for a reader without a clone."""
    found = re.findall(r"^```bash\n(.*?)^```", text, re.M | re.S)
    return [re.sub(r"(?m)^export DEEPSEEK_API_KEY=.*\n", "", block) for block in found if block.startswith("pip install haenv")]


def shown(text: str) -> list[tuple[str, str]]:
    """The commands whose output the README shows, each with that output."""
    return re.findall(r"^```text\n\$ (haenv [^\n]+)\n(.*?)^```", text, re.M | re.S)


def run(script: str, home: Path) -> subprocess.CompletedProcess:
    env = {name: value for name, value in os.environ.items() if name != "DEEPSEEK_API_KEY"}
    return subprocess.run(["bash", "-c", SHELL + script], cwd=home, env={**env, "HOME": str(home)},
                          capture_output=True, text=True)


def check(name: str, text: str, home: Path) -> list[str]:
    """What a visitor following this README runs into."""
    faults = []
    for script in blocks(text):
        done = run(script, home)
        print(f"{name}: {len(script.splitlines())} lines, exit {done.returncode}", flush=True)
        if done.returncode:
            faults.append(f"{name}: {done.stderr.strip()[-1500:]}")
    for command, output in shown(text):
        printed = run(command, home).stdout
        print(f"{name}: {command}", flush=True)
        if printed.strip() != output.strip():
            faults.append(f"{name}: `{command}` prints\n{printed.strip()}\nand not\n{output.strip()}")
    return faults if blocks(text) else [f"{name}: no commands found"]


def main(readmes: list[str]) -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as home:
        faults = [fault for path in readmes for fault in check(path, Path(path).read_text(encoding="utf-8"), Path(home))]
    print("\n".join(faults) or "every command works")
    return int(bool(faults))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
