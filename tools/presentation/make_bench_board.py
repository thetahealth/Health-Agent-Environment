"""Write what is shown of a published question set's board: both README tables, the summary that the demo page reads,
and the figure in light and dark.

    python tools/presentation/make_bench_board.py --check                      # do the READMEs and the summary match the board?
    python tools/presentation/make_bench_board.py --write                      # refresh them
    python tools/presentation/make_bench_board.py --figure --fonts DIR --chrome PATH

Scores and intervals come from `haenv.bench.scores`, the code behind `haenv bench board`. The figure needs a headless
Chromium and a folder with the Inter fonts (Regular, Medium, SemiBold, Bold).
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
from tools._bootstrap import bootstrap as _tool_bootstrap, repository_root as _repository_root
_tool_bootstrap(__file__)

import argparse
import html
import json
import subprocess
import tempfile
from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations
from pathlib import Path

from haenv.bench import compare, scores
from haenv.bench.sets import DEFAULT, PARTS

ROOT = _repository_root(__file__)
VERSION = "1.8.0"
FIGURE = "docs/figures/readme_board_180{}.png"
#: The package page on PyPI shows the README too, and it has no files beside it.
RAW = "https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/"
SUMMARY = f"docs/boards/{VERSION}/k1.json"
#: The packs' codes in the generator, in the summaries of `docs/boards/` and on the demo page.
CODES = {"diagnosis": "m2", "triage": "p2", "medication": "p3", "lab-change": "p4", "red-line": "rl"}
LABELS = {"diagnosis": "Diagnosis", "triage": "Triage", "medication": "Medication", "lab-change": "Lab change", "red-line": "Red line"}
TEXTS = {
    "README.md": {
        "alt": "Overall scores with paired 95% intervals and the accuracy in each of the five packs for {n} models",
        "head": "| Rank | Model | Overall (95% CI) | ① | ② | ③ | ④ | ⑤ |",
        "note": "① Diagnosis · ② Triage · ③ Medication adjustment · ④ Lab-change attribution · ⑤ Red-line vigilance. "
                "Scores are the share of correct decisions; a red-line pair counts only when both replies are correct. "
                "Each interval belongs to one score; to compare two models, use the interval of their difference: "
                "<code>haenv bench compare board:{a} board:{b}</code>.",
        "no_reply": " The endpoint of {name} never replied to {n} of its questions; they count as wrong."},
    "README.zh-CN.md": {
        "alt": "{n} 个模型的总分与 95% 配对区间，以及五个题包各自的正确率",
        "head": "| 名次 | 模型 | 总分（95% 区间） | ① | ② | ③ | ④ | ⑤ |",
        "note": "① 诊断 · ② 分诊 · ③ 用药调整 · ④ 化验变化归因 · ⑤ 红线警觉。分数为决策正确的比例；红线题两条回复都正确才算这一对正确。"
                "每个区间只针对一个分数；要比较两个模型，请看两者分差的区间：<code>haenv bench compare board:{a} board:{b}</code>。",
        "no_reply": "{name} 有 {n} 道题始终没有得到服务商的答复，按答错计。"},
}
#: Page colours follow GitHub's light and dark README surfaces.
THEMES = {"": dict(page="#ffffff", ink="#1f2328", ink2="#59636e", faint="#818b98", line="#d1d9e0", grid="#e8ecf0", dot="#257de0", band="#cfe2f9"),
          "_dark": dict(page="#0d1117", ink="#f0f6fc", ink2="#9198a1", faint="#6e7681", line="#3d444d", grid="#21262d", dot="#4a9af0", band="#16325a")}
WEIGHTS = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold"}


def rounded(value: float, digits: int) -> str:
    return str(Decimal(str(value)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def standings(board: dict) -> list[dict]:
    """The models by overall score; equal scores share a rank, and `leads` marks those not separable from the first."""
    rows = [{"name": e["name"], "units": compare.units_of(e), "scores": scores.summary(compare.units_of(e)),
             "no_reply": e.get("no_reply", [])} for e in board["models"]]
    rows.sort(key=lambda r: (-r["scores"]["overall"]["score"], r["name"]))
    for r in rows:
        r["rank"] = 1 + sum(o["scores"]["overall"]["score"] > r["scores"]["overall"]["score"] for o in rows)
        r["leads"] = r is rows[0] or scores.difference(rows[0]["units"], r["units"])["overall"]["ci95"][0] <= 0
    return rows


def summary(board: dict, rows: list[dict]) -> str:
    """Scores, intervals and all pairwise differences as JSON (`k1`: one answer per question)."""
    def short(value):
        return [short(v) for v in value] if isinstance(value, list) else round(value, 6)

    def entry(row):
        per, overall = {CODES[p]: row["scores"][p] for p in PARTS}, row["scores"]["overall"]
        return {"rank": row["rank"], "leads": row["leads"], "score": short(overall["score"]), "ci": short(overall["ci95"]),
                "packs": {c: short(v["score"]) for c, v in per.items()}, "pack_ci": {c: short(v["ci95"]) for c, v in per.items()},
                **({"no_reply": row["no_reply"]} if row["no_reply"] else {})}

    pairs = []
    for a, b in combinations(rows, 2):
        gap = scores.difference(a["units"], b["units"])["overall"]
        pairs.append({"a": a["name"], "b": b["name"], "difference": short(gap["difference"]), "ci": short(gap["ci95"]),
                      "separable": gap["ci95"][0] > 0 or gap["ci95"][1] < 0})
    return json.dumps({"version": VERSION, "status": "final", "aggregation": "k1", "language": "en", "set": board["set"],
                       "set_sha256": board["set_sha256"], "packs": list(CODES.values()), "items_per_pack": 50,
                       "model_count": len(rows), "judge": board["judge"], "overall": {r["name"]: entry(r) for r in rows},
                       "pairs": pairs}, indent=1) + "\n"


def block(rows: list[dict], readme: str) -> str:
    text = TEXTS[readme]
    lines = ['<p align="center">', "  <picture>",
             f'    <source media="(prefers-color-scheme: dark)" srcset="{RAW}{FIGURE.format("_dark")}">',
             f'    <source media="(prefers-color-scheme: light)" srcset="{RAW}{FIGURE.format("")}">',
             f'    <img src="{RAW}{FIGURE.format("")}" alt="{text["alt"].format(n=len(rows))}" width="100%">', "  </picture>", "</p>", "",
             text["head"], "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        low, high = (rounded(v, 3) for v in r["scores"]["overall"]["ci95"])
        cells = [str(r["rank"]), r["name"], f'{rounded(r["scores"]["overall"]["score"], 3)} ({low}–{high})',
                 *(rounded(r["scores"][p]["score"], 3) for p in PARTS)]
        lines.append("| " + " | ".join(cells) + " |")
    note = text["note"].format(a=rows[0]["name"], b=rows[1]["name"]) + "".join(
        text["no_reply"].format(name=r["name"], n=len(r["no_reply"])) for r in rows if r["no_reply"])
    return "\n".join([*lines, "", f"<sub>{note}</sub>", ""])


def filled(readme: str, body: str) -> str:
    start, end = f"<!-- board-{VERSION}:start -->\n", f"<!-- board-{VERSION}:end -->"
    before, rest = readme.split(start, 1)
    return before + start + body + "\n" + end + rest.split(end, 1)[1]


def svg(rows: list[dict], theme: str) -> tuple[str, int, int]:
    t, out = THEMES[theme], []
    width, step, top = 1000, 40, 64
    height = top + step * len(rows) + 44
    left, right = 262, 524
    low = min(0.7, min(int(r["scores"]["overall"]["ci95"][0] * 10) for r in rows) / 10)
    x = lambda v: left + (v - low) / (1 - low) * (right - left)
    cell, gap, first = 60, 18, 612

    def text(px, py, s, size, fill, weight=400, anchor="start"):
        figures = ' style="font-variant-numeric: tabular-nums"' if str(s).replace(".", "").isdigit() else ""
        out.append(f'<text x="{px:.2f}" y="{py:.2f}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{figures}>{s}</text>')

    def line(x1, y1, x2, y2, stroke, size=1, extra=""):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" stroke-width="{size}" {extra}/>')

    text(16, 26, "#", 13, t["ink2"], 500)
    text(46, 26, "Model", 13, t["ink2"], 500)
    text(left, 26, f'Overall score<tspan dx="8" font-size="12.5" font-weight="400" fill="{t["faint"]}">95% paired bootstrap interval</tspan>', 13, t["ink2"], 500)
    for i, part in enumerate(PARTS):
        text(first + i * (cell + gap), 26, LABELS[part], 12.5, t["ink2"], 500)
    line(16, 42, width - 16, 42, t["line"])
    bottom = top + step * len(rows) - 8
    for tick in range(round(low * 10), 11):
        line(x(tick / 10), 50, x(tick / 10), bottom + 6, t["grid"])
        text(x(tick / 10), bottom + 25, f"{tick / 10:.2f}", 12.5, t["faint"], anchor="middle")
    best = {p: max(r["scores"][p]["score"] for r in rows) for p in PARTS}
    for j, r in enumerate(rows):
        y, overall = top + j * step + 10, r["scores"]["overall"]
        if j:
            line(16, y - 14, width - 16, y - 14, t["grid"])
        text(16, y + 5, r["rank"], 13, t["faint"], 500)
        text(46, y + 5, html.escape(r["name"]), 14, t["ink"], 600 if r["leads"] else 500)
        line(x(overall["ci95"][0]), y, x(overall["ci95"][1]), y, t["band"], 6, 'stroke-linecap="round"')
        out.append(f'<circle cx="{x(overall["score"]):.2f}" cy="{y}" r="6.5" fill="{t["dot"]}" stroke="{t["page"]}" stroke-width="2"/>')
        text(584, y + 5, rounded(overall["score"], 3), 14, t["ink"], 600, "end")
        for i, part in enumerate(PARTS):
            px, value = first + i * (cell + gap), r["scores"][part]["score"]
            lead = value == best[part]
            text(px, y + 1, rounded(value, 2), 13, t["ink"] if lead else t["ink2"], 600 if lead else 400)
            for size, fill in ((cell, t["grid"]), (cell * value, t["dot"])):
                out.append(f'<rect x="{px}" y="{y + 8}" width="{size:.2f}" height="4" rx="2" fill="{fill}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'font-family="Inter, sans-serif"><rect width="{width}" height="{height}" fill="{t["page"]}"/>'
            f'{"".join(out)}</svg>'), width, height


def render(image: str, width: int, height: int, target: Path, fonts: Path, chrome: Path) -> Path:
    """Save an SVG as a PNG at twice its size, with the Inter fonts of `fonts`."""
    missing = [n for n in WEIGHTS.values() if not (fonts / f"Inter-{n}.ttf").is_file()]
    if missing:
        raise SystemExit(f"{fonts} lacks Inter-{', Inter-'.join(missing)}")
    faces = "".join(f"@font-face{{font-family:Inter;font-weight:{w};src:url('file://{(fonts / f'Inter-{n}.ttf').resolve()}')}}" for w, n in WEIGHTS.items())
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "figure.html"
        page.write_text(f"<!doctype html><meta charset=utf-8><style>{faces}html,body{{margin:0}}svg{{display:block}}</style>{image}", encoding="utf-8")
        subprocess.run([str(chrome), "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=2", f"--window-size={width},{height}",
                        "--virtual-time-budget=2000", f"--screenshot={target.resolve()}", page.as_uri()], check=True, capture_output=True)
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default=DEFAULT, help="name or folder of the question set")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--figure", action="store_true")
    ap.add_argument("--fonts", type=Path)
    ap.add_argument("--chrome", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "docs/figures")
    a = ap.parse_args(argv)
    board = compare.load_board(a.set)
    rows, stale = standings(board), []
    for name in (*TEXTS, SUMMARY) if a.check or a.write else ():
        path = ROOT / name
        now = path.read_text(encoding="utf-8") if path.is_file() else ""
        new = summary(board, rows) if name == SUMMARY else filled(now, block(rows, name))
        if new != now and a.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new, encoding="utf-8")
        elif new != now:
            stale.append(name)
    if a.figure:
        if not a.fonts or not a.chrome:
            ap.error("--figure needs --fonts and --chrome")
        for theme in THEMES:
            print(render(*svg(rows, theme), a.out / Path(FIGURE.format(theme)).name, a.fonts, a.chrome))
    if stale:
        print(f"{', '.join(stale)}: not the shipped board; run --write")
    return int(bool(stale))


if __name__ == "__main__":
    raise SystemExit(main())
