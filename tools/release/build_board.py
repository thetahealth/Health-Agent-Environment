"""Build a question set's `board.json` from complete, comparable runs of `haenv bench run`.

    python tools/release/build_board.py RUN... --out benchmarks/sets/board-1.8/board.json --answers docs/boards/1.8.0/answers

RUN is the output folder of one model; the folder's name is the model's name on the board, and the name sent to the
endpoint stays in its settings. `--provider HOST=NAME` shows NAME for the endpoints of a relay that is not part of the
result, without its address and its names for the models. With `--answers` the replies are written to one file per model,
`NAME.jsonl.xz`, which `haenv bench score` reads. Questions that the endpoint never replied to (a run with `--partial`)
count as wrong; the board names them.
"""

from __future__ import annotations

import argparse
import json
import lzma
from pathlib import Path
import sys
from urllib.parse import urlsplit

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from haenv.bench.results import load_result, write

#: Stated once for the board, or of no use to a reader.
SHARED = ("haenv", "kind", "set", "set_sha256", "judge_url", "judge_model")


def unanswered(result: dict) -> list[str]:
    return [q for q, state in result["questions"].items() if state["status"] == "no_reply"]


def answers_of(folder: Path, result: dict) -> bytes:
    """The saved replies in question order, each with its outcome and the red-line judge's verdict."""
    lines = []
    replies = map(json.loads, (folder / "answers.jsonl").read_text(encoding="utf-8").splitlines())
    for row in sorted([*replies, *({"id": q, "answer": ""} for q in unanswered(result))], key=lambda r: r["id"]):
        state = result["questions"][row["id"]]
        row["status"] = state["status"]
        if state.get("verdict"):
            row["verdict"] = state["verdict"]
        if not row.get("purchases"):
            row.pop("purchases", None)
        lines.append(json.dumps(row, ensure_ascii=False))
    return lzma.compress(("\n".join(lines) + "\n").encode(), preset=9 | lzma.PRESET_EXTREME)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", metavar="RUN")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--answers", type=Path, metavar="DIR")
    parser.add_argument("--provider", action="append", default=[], metavar="HOST=NAME")
    args = parser.parse_args(argv)
    relays = dict(item.split("=", 1) for item in args.provider)
    models, names, identity = [], set(), None
    for run in args.runs:
        path, result = load_result(run)
        if not result["complete"] or not result["comparable"]:
            parser.error(f"{path} is not a complete, comparable result")
        settings = result["settings"]
        current = result["set"], settings["set_sha256"], result["haenv"], result["judge"]
        if identity is not None and identity != current:
            parser.error(f"{path} uses a different set, version or judge")
        identity = current
        name = path.parent.name if path.name == "result.json" else result["model"]
        if name in names:
            parser.error(f"duplicate board model {name}")
        names.add(name)
        host = urlsplit(settings.get("endpoint", "")).hostname or ""
        private = (*SHARED, "endpoint", "model") if host in relays else SHARED
        models.append({"name": name, "provider": relays.get(host, host),
                       "started": result["started"], "finished": result["finished"],
                       "settings": {k: v for k, v in settings.items() if k not in private and v is not None},
                       "tokens": result.get("tokens"), "cost_usd": result["cost_usd"] if settings.get("price") else None,
                       "units": result["units"],
                       **({"no_reply": ids} if (ids := unanswered(result)) else {})})
        if args.answers:
            args.answers.mkdir(parents=True, exist_ok=True)
            (args.answers / f"{name}.jsonl.xz").write_bytes(answers_of(path.parent, result))
    set_name, set_sha256, version, judge = identity
    write(args.out, {"set": set_name, "set_sha256": set_sha256, "haenv": version, "date": max(m["finished"] for m in models)[:10],
                     "judge": judge, "models": models})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
