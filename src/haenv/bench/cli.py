"""Run or score a model or an agent on the question set of the published board."""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
import math
import os
from pathlib import Path
import sys

from haenv.bench import compare, endpoint, explain, results, run, sets


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def finite(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise argparse.ArgumentTypeError("must be a finite number")
    return number


def price(value: str) -> float:
    number = finite(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return number or 0.0


def budget(value: str) -> Decimal:
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("must be a positive dollar amount") from None
    if not amount.is_finite() or amount <= 0:
        raise argparse.ArgumentTypeError("must be a positive dollar amount")
    return amount


def object_json(value: str) -> dict:
    try:
        data = json.loads(value)
        json.dumps(data, allow_nan=False)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a JSON object") from None
    if not isinstance(data, dict):
        raise argparse.ArgumentTypeError("must be a JSON object")
    return data


def part_names(value: str) -> list[str]:
    names = [name.strip() for name in value.split(",") if name.strip()]
    if not names or (unknown := [name for name in names if name not in sets.PARTS]):
        raise argparse.ArgumentTypeError(f"{', '.join(unknown) if names else 'nothing'} is not a part; choose from {', '.join(sets.PARTS)}")
    return names


def shard(value: str) -> tuple[int, int]:
    index, slash, count = value.partition("/")
    if slash and index.isdecimal() and count.isdecimal() and int(index) < int(count):
        return int(index), int(count)
    raise argparse.ArgumentTypeError("must be I/N with 0 <= I < N")


def key_name(value: str) -> str:
    try:
        return endpoint.env_name(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def scope(command: argparse.ArgumentParser) -> None:
    command.add_argument("--parts", type=part_names, metavar="PART,...", help=f"only these parts: {', '.join(sets.PARTS)}")
    command.add_argument("--limit", type=positive, metavar="N", help="only the first N questions of each part (pairs in red-line)")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="haenv bench", description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    live = commands.add_parser("run", help="run the published questions on an endpoint")
    live.add_argument("--model", required=True, help="model name on the endpoint")
    live.add_argument("--base-url", required=True, help="API base URL or full endpoint URL")
    scope(live)
    live.add_argument("--api", choices=("chat", "responses"), default="chat",
                      help="Chat Completions or Responses API (default: chat)")
    live.add_argument("--api-key-env", type=key_name, default="OPENAI_API_KEY", metavar="NAME",
                      help="environment variable with the endpoint's key (default: OPENAI_API_KEY)")
    live.add_argument("--max-tokens", type=positive, default=32000, metavar="N",
                      help="longest reply, reasoning included (default: 32000)")
    live.add_argument("--reasoning-effort", choices=("none", "minimal", "low", "medium", "high", "xhigh", "max"),
                      help="sent with every request (default: not sent)")
    live.add_argument("--temperature", type=finite, metavar="T", help="sent with every request (default: not sent)")
    live.add_argument("--stream", action="store_true", help="stream the replies, for endpoints that cut long silent requests")
    live.add_argument("--extra-body", type=object_json, metavar="JSON", help="more fields for the body of every request")
    live.add_argument("--price-in", type=price, metavar="USD", help="the endpoint's price per million input tokens")
    live.add_argument("--price-out", type=price, metavar="USD", help="the endpoint's price per million output tokens")
    live.add_argument("--no-preflight", action="store_true", help="skip the short tool-call test before a new run")
    replay = commands.add_parser("score", help="score a JSONL file of answers (plain or .xz)")
    replay.add_argument("answers", type=Path, help='one {"id": ..., "answer": ...} per line; may grow between calls')
    scope(replay)
    live.add_argument("--partial", action="store_true", help="count questions without a reply as wrong")
    replay.add_argument("--partial", action="store_true", help="count missing answers as wrong")
    for command in (live, replay):
        command.add_argument("--name", help="name of the run and its folder (default: the model or the file)")
        command.add_argument("--out", type=Path, metavar="DIR", help="folder of the run (default: bench-runs/NAME)")
        command.add_argument("--concurrency", type=positive, default=16, metavar="N", help="requests in flight (default: 16)")
        command.add_argument("--timeout", type=positive, default=900, metavar="S", help="seconds to wait for a reply (default: 900)")
        command.add_argument("--budget-usd", type=budget, metavar="USD", help="stop before the run costs more (default: 100)")
        command.add_argument("--judge-base-url", metavar="URL", help="API of the red-line judge (default: DeepSeek's)")
        command.add_argument("--judge-api-key-env", type=key_name, default="DEEPSEEK_API_KEY", metavar="NAME",
                             help="environment variable with the judge's key (default: DEEPSEEK_API_KEY)")
        command.add_argument("--judge-model", metavar="MODEL",
                             help=f"the judge's name on its API (default: {run.JUDGE_MODEL}, the judge of the board)")
        command.add_argument("--no-judge", action="store_true", help="leave the red-line replies unjudged for now")

    agent = commands.add_parser("mcp", help="serve the questions and their record tools to an agent over MCP")
    agent.add_argument("--answers", type=Path, default=Path("answers.jsonl"), help="append the agent's replies to this file")
    scope(agent)
    agent.add_argument("--shard", type=shard, default=(0, 1), metavar="I/N", help="every Nth question from the Ith on")

    show = commands.add_parser("show", help="show a saved run, or one of its questions: what was expected, answered and judged")
    show.add_argument("run", help="name or folder of a run, or board:MODEL")
    show.add_argument("question", nargs="?", metavar="ID", help="a question, such as q017")
    show.add_argument("--questions", action="store_true", help="list every question, with the reason why it is wrong")
    asked = commands.add_parser("question", help="print a question as a model gets it, and the tools it can call")
    asked.add_argument("id", metavar="ID", help="q001 to q300")
    paired = commands.add_parser("compare", help="compare two runs or board models on the questions both have")
    paired.add_argument("a", help="name or folder of a run, or board:MODEL")
    paired.add_argument("b", help="the run to compare it with")
    paired.add_argument("--fail-if-worse", action="store_true", help="exit 1 when A is worse overall and the 95%% interval excludes 0")
    board = commands.add_parser("board", help="show the published board with optional local runs")
    board.add_argument("runs", nargs="*", help="runs to add to the table")
    for command in (live, replay, agent, show, asked, paired, board):
        command.add_argument("--set", default=sets.DEFAULT, metavar="NAME_OR_PATH", help=f"question set (default: {sets.DEFAULT})")
    return root


def show(a: argparse.Namespace) -> None:
    if a.run.startswith("board:"):
        if a.question or a.questions:
            raise ValueError("the board keeps right and wrong only; score the model's answers from docs/boards/1.8.0/answers "
                             "in the repository, then show that run")
        entry = compare.entry_of(a.run, a.set)
        print(f"{entry['set']} · {entry['model']} · published board")
        results.print_scores(entry["scores"], {})
        return
    path, result = results.load_result(a.run)
    if a.question:
        explain.question(path.parent, result, a.question)
        return
    results.print_summary(result, path.parent)
    if a.questions:
        explain.questions(path.parent, result)


def print_question(a: argparse.Namespace) -> None:
    from haenv.bench.session import questions

    with questions(set=a.set) as todo:
        question = todo[a.id]
        print(f"{question.id} · {question.part}")
        for title, text in (("System", question.system), ("User", question.text)):
            if text:
                print(f"\n--- {title}\n{text}")
        if question.tools:
            print("\n--- Tools\n" + "\n".join(json.dumps(tool["function"], ensure_ascii=False) for tool in question.tools))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    a = parser().parse_args(argv)
    try:
        if a.command in ("run", "score"):
            return run.execute(a, argv)
        if a.command == "mcp":
            from haenv.bench.mcp_server import serve
            serve(a)
            return 0                              # standard output closed with the connection
        if a.command == "show":
            show(a)
        elif a.command == "question":
            print_question(a)
        elif a.command == "compare":
            return compare.compare(a.a, a.b, set_name=a.set, fail_if_worse=a.fail_if_worse)
        else:
            compare.board(a.set, a.runs)
        sys.stdout.flush()
    except BrokenPipeError:                       # `haenv bench show ... | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except (OSError, RuntimeError, ValueError) as error:
        print(f"haenv bench: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nBenchmark interrupted. Rerun the same command to resume.", file=sys.stderr)
        return 6
    return 0
