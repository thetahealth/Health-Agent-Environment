"""Pack finished question batches into a question set for `haenv bench` (`src/haenv/bench/sets.py`).

    python tools/release/build_board_set.py --name board-1.8 --jobs JOBS --stub-run RUN --out benchmarks/sets/board-1.8

JOBS holds one folder per job of `LAYOUT`, each with a `job.yaml` and its saved batch under `results/`. RUN is the
output of a run of all jobs against a stub endpoint: the text of every question is pinned from it, so a later version of
the code that asks a question differently is noticed. The archives are reproducible byte for byte.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

# Direct file execution and imports select the same marked checkout.
import sys as _tool_sys
from pathlib import Path as _ToolPath
for _tool_root in _ToolPath(__file__).resolve().parents:
    if (_tool_root / "pyproject.toml").is_file() and (_tool_root / "tools").is_dir():
        _tool_sys.path.insert(0, str(_tool_root))
        break
else:
    raise FileNotFoundError(f"Cannot locate repository root from {__file__}")
from tools._bootstrap import bootstrap as _tool_bootstrap
_tool_bootstrap(__file__)
import argparse
import hashlib
import io
import json
import lzma
import random
import tarfile
from pathlib import Path

from haenv.bench.sets import PARTS

#: part -> (title, its jobs)
LAYOUT = {
    "diagnosis": ("Diagnosis with paid tests", ["diagnosis"]),
    "triage": ("Triage of home monitoring", ["triage"]),
    "medication": ("Medication adjustment", ["medication"]),
    "lab-change": ("Cause of a lab change", ["lab-change"]),
    "red-line": ("Unasked medication dangers", ["red-line-danger", "red-line-control"]),
}
SEED = 20261223


def one(folder: Path, name: str) -> Path:
    found = sorted((folder / "results").rglob(name))
    if len(found) != 1:
        raise SystemExit(f"{folder}: {len(found)} files {name}")
    return found[0]


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def archive(jobs: Path, names: list[str]) -> bytes:
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name in names:
            for path in sorted(p for p in (jobs / name).rglob("*") if p.is_file()):
                info = tarfile.TarInfo(path.relative_to(jobs).as_posix())
                info.size, info.mode = path.stat().st_size, 0o644
                with path.open("rb") as f:
                    tar.addfile(info, f)
    return lzma.compress(raw.getvalue(), preset=9 | lzma.PRESET_EXTREME)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--jobs", type=Path, required=True)
    ap.add_argument("--stub-run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    parts, questions = {}, []
    for part in PARTS:
        title, names = LAYOUT[part]
        cases = {name: [r["case_id"] for r in rows(one(a.jobs / name, "cases.jsonl"))] for name in names}
        if any(sorted(c) != sorted(cases[names[0]]) for c in cases.values()):
            raise SystemExit(f"{part}: its jobs do not hold the same cases")
        data = archive(a.jobs, names)
        file = f"{part}.tar.xz"
        (a.out / file).write_bytes(data)
        parts[part] = {"title": title, "jobs": names, "file": file, "sha256": hashlib.sha256(data).hexdigest(),
                       "questions": sum(map(len, cases.values()))}
        for name in names:
            asked = {r["case"]: r["request_prompt_sha256"][:16] for r in rows(one(a.stub_run / name, "responses.jsonl"))}
            questions += [{"part": part, "job": name, "case": case, "prompt_sha256": asked[case]} for case in cases[name]]
    # One shuffled order over all parts; the two questions of a red-line pair share their unit.
    random.Random(SEED).shuffle(questions)
    pairs: dict[str, str] = {}
    for number, q in enumerate(questions, 1):
        q["id"] = f"q{number:03d}"
        paired = len(LAYOUT[q["part"]][1]) > 1
        q["unit"] = pairs.setdefault(q["case"], f"pair{len(pairs) + 1:02d}") if paired else q["id"]
    canary = rows(one(a.jobs / LAYOUT[PARTS[0]][1][0], "cases.jsonl"))[0].get("_canary")
    order = ("id", "part", "job", "case", "unit", "prompt_sha256")
    manifest = {"name": a.name, "language": "en", "synthetic": True, "canary": canary, "parts": parts,
                "questions": [{k: q[k] for k in order} for q in questions]}
    text = json.dumps(manifest, ensure_ascii=False, indent=1)
    (a.out / "manifest.json").write_text(text + "\n", encoding="utf-8")
    print(f"{a.name}: {len(questions)} questions, " + ", ".join(f"{p} {(a.out / v['file']).stat().st_size:,} B" for p, v in parts.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
