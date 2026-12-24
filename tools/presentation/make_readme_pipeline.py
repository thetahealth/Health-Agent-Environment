"""Draw the README's five-step figure: define, render, check, run, score.

    python tools/presentation/make_readme_pipeline.py --fonts DIR --chrome PATH     # docs/figures/readme_hero{,_dark}.png

The patient is the one of `make_readme_meds_patient.py`, copied here with a thinned pulse series. Step 5 states the
scoring of the current board (`docs/bench.md`).

SYNTHETIC data, evaluation use only, not medical advice.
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
from pathlib import Path

from tools.presentation.make_bench_board import render

ROOT = _repository_root(__file__)
FIGURES = {"light": "readme_hero.png", "dark": "readme_hero_dark.png"}
WIDTH, HEIGHT = 1000, 336

THEMES = {
    "light": dict(page="#ffffff", subtle="#f6f8fa", ink="#1f2328", ink2="#59636e", faint="#818b98", line="#d1d9e0",
                  grid="#e8ecf0", seen="#257de0", hidden="#e8590c", ok="#1a7f37", bad="#cf222e"),
    "dark": dict(page="#0d1117", subtle="#151b23", ink="#f0f6fc", ink2="#9198a1", faint="#6e7681", line="#3d444d",
                 grid="#21262d", seen="#4a9af0", hidden="#f0883e", ok="#3fb950", bad="#f85149"),
}

#: Case PT-97085b0038dfc7ffee08 of the public-seed medication pool: days are relative to the first dose of the course.
DAY_0, VISIT = -347, 84
HBA1C = [(-332, 8.4), (-245, 7.4), (-158, 7.4), (84, 7.6)]
EVENTS, OTHER_DRUG = [3, 7, 14, 25, 37, 63, 75, 79], [0, 35]
PULSE = [
    (-347, 61.8), (-341, 64.2), (-335, 65.2), (-329, 62.5), (-323, 62.5), (-316, 64.9), (-310, 62.8), (-304, 63.5),
    (-298, 62.9), (-292, 64.3), (-286, 63.1), (-280, 63.1), (-267, 62.7), (-259, 64.6), (-253, 65.5), (-247, 63.8),
    (-241, 61.5), (-234, 64.3), (-228, 65), (-222, 62.6), (-216, 62), (-210, 64.5), (-204, 64.5), (-198, 63.2),
    (-192, 63.3), (-186, 62), (-180, 62.7), (-174, 61.8), (-168, 64.4), (-162, 64.2), (-156, 60.9), (-150, 66),
    (-144, 65.6), (-138, 61.7), (-132, 62.3), (-126, 62.6), (-120, 62.8), (-114, 64.7), (-108, 63.5), (-102, 61.6),
    (-96, 63.8), (-90, 61.6), (-84, 63.7), (-78, 64.6), (-72, 64.2), (-66, 61.4), (-60, 63.8), (-53, 64), (-46,
    65.1), (-40, 63.6), (-34, 60.4), (-28, 60.1), (-22, 63.2), (-16, 63.1), (-10, 62.4), (-4, 63.8), (2, 63.6), (8,
    62.7), (14, 61.9), (21, 63.1), (27, 63), (33, 69.8), (40, 63.4), (46, 62), (53, 63.1), (59, 63.2), (65, 60.3),
    (71, 62.9), (77, 63.5)]

STEPS = [("DEFINE", "A hidden patient state"), ("RENDER", "Years of dated records"), ("CHECK", "Release checks"),
         ("RUN", "The agent under test"), ("SCORE", "Code + one LLM judge")]
CARD, GAP, TOP, TALL = 176, 30, 8, 236


def svg(theme: str) -> str:
    c, out = THEMES[theme], []

    def text(x, y, words, size=11.5, fill="ink", weight=400, anchor="start", spacing=0):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{c.get(fill, fill)}" '
                   f'text-anchor="{anchor}" letter-spacing="{spacing}">{html.escape(words)}</text>')

    def head(x, y, words, fill="faint"):
        text(x, y, words, 10.5, fill, 600, spacing=0.6)

    def box(x, y, w, h, fill="none", stroke="none", r=0.0, sw=1.0):
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{c.get(fill, fill)}" '
                   f'stroke="{c.get(stroke, stroke)}" stroke-width="{sw}"/>')

    def path(d, stroke, sw=1.0, dash=""):
        out.append(f'<path d="{d}" fill="none" stroke="{c[stroke]}" stroke-width="{sw}" stroke-linejoin="round" '
                   f'stroke-linecap="round"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')

    def lock(x, y):
        box(x, y, 9, 7, "hidden", r=1.5)
        path(f"M{x + 2:.1f},{y:.1f} v-2.2 a2.5,2.5 0 0 1 5,0 v2.2", "hidden", 1.4)

    left = [0.75 + i * (CARD + GAP) for i in range(5)]
    for i, (name, line) in enumerate(STEPS):
        x = left[i]
        box(x, TOP, CARD - 1.5, TALL, "page", "line", 10)
        out.append(f'<circle cx="{x + 22}" cy="{TOP + 24}" r="10.5" fill="none" stroke="{c["ink"]}" stroke-width="1.3"/>')
        text(x + 22, TOP + 28.3, str(i + 1), 12, weight=600, anchor="middle")
        text(x + 40, TOP + 28.3, name, weight=700, spacing=0.9)
        text(x + 14, TOP + 54, line, 12.5, "ink2")
        path(f"M{x + 14},{TOP + 68} H{x + CARD - 15.5}", "grid")
        if i < 4:
            path(f"M{x + CARD + 10.2:.1f},{TOP + TALL / 2 - 6} l7,6 l-7,6", "faint", 1.6)

    # 1 define: what the job states and what stays hidden
    x, y = left[0] + 14, TOP + 88
    head(x, y, "Facts")
    for k, (name, value) in enumerate([("condition", "type 2 diabetes"), ("drug", "gliclazide"), ("dose", "120 mg/d")]):
        text(x, y + 19 + k * 18, name, fill="ink2")
        text(x + 147, y + 19 + k * 18, value, weight=500, anchor="end")
    lock(x, y + 70)
    head(x + 14, y + 78, "Latent variables", "hidden")
    for k, (name, value) in enumerate([("adherence", "54%"), ("true HbA1c", "7.5%")]):
        text(x, y + 97 + k * 18, name, fill="ink2")
        text(x + 147, y + 97 + k * 18, value, weight=500, anchor="end")

    # 2 render: three lanes of that patient, cut at the visit
    x, y = left[1] + 14, TOP + 80
    at = lambda day: x + (day - DAY_0) / (VISIT + 55 - DAY_0) * 147
    box(at(VISIT), y - 2, x + 147 - at(VISIT), 116, "subtle")
    low, high = min(v for _, v in HBA1C) - 0.3, max(v for _, v in HBA1C) + 0.3
    for day, value in HBA1C:
        box(at(day) - 3.5, y + 22.5 - (value - low) / (high - low) * 24, 7, 7, "seen", r=1.5)
    text(x, y + 40, "labs", 10.5, "faint")
    low, high = min(v for _, v in PULSE), max(v for _, v in PULSE)
    path("M" + " L".join(f"{at(day):.1f},{y + 68 - (v - low) / (high - low) * 18:.1f}" for day, v in PULSE), "seen", 1.2)
    text(x, y + 84, "wearable", 10.5, "faint")
    for days, colour in ((EVENTS, "seen"), (OTHER_DRUG, "ink2")):
        for day in days:
            path(f"M{at(day):.1f},{y + 96} v12", colour, 1.6)
    text(x, y + 108, "events", 10.5, "faint")
    path(f"M{at(VISIT):.1f},{y - 2} v116", "ink", 1.3)
    text(at(VISIT) + 5, y + 10, "T", weight=700)

    # 3 check
    x, y = left[2] + 14, TOP + 92
    for k, line in enumerate(["premise of the job", "every stream and event", "leak probe on prompts", "pack-level audit"]):
        path(f"M{x:.1f},{y + k * 23 - 4} l3.2,3.4 l6.2,-7.2", "ok", 1.8)
        text(x + 17, y + k * 23, line)
    path(f"M{x + 1:.1f},{y + 90} l8,8 m0,-8 l-8,8", "bad", 1.7)
    text(x + 17, y + 98, "a failing case is refused", fill="ink2")

    # 4 run
    x, y = left[3] + 14, TOP + 88
    head(x, y, "Sees")
    text(x, y + 19, "the record up to T")
    head(x, y + 44, "Returns")
    text(x, y + 63, "one clinical decision")
    for word, dx, dy, w in (("uptitrate", 0, 0, 56), ("maintain", 61, 0, 57), ("switch", 0, 24, 47), ("check adherence", 0, 48, 101)):
        chosen = word == "check adherence"
        box(x + dx, y + 76 + dy, w, 19, "seen" if chosen else "none", "none" if chosen else "line", 9.5)
        text(x + dx + w / 2, y + 89.3 + dy, word, 10.5, "#ffffff" if chosen else "ink2", 500, "middle")

    # 5 score
    x, y = left[4] + 14, TOP + 88
    for k, (packs, what, judge, w) in enumerate([("Packs ①–④", "decision", "code", 37), ("Pack ⑤", "free-text reply", "LLM judge", 62)]):
        head(x, y + k * 44, packs)
        text(x, y + 19 + k * 44, what)
        box(x + 147 - w, y + 6.5 + k * 44, w, 17, "subtle", "line", 4)
        text(x + 147 - w / 2, y + 18.4 + k * 44, judge, 10, "ink2", 500, "middle")
    path(f"M{x},{y + 80} h147", "grid")
    text(x, y + 102, "right or wrong", weight=500)
    text(x, y + 120, "five packs, equal weight", fill="ink2")

    # the hidden answer goes from step 1 to step 5, below the cards
    low, rail, a, b = TOP + TALL, TOP + TALL + 52, left[0] + CARD / 2, left[4] + CARD / 2
    path(f"M{a},{low + 1} V{rail - 8} a8,8 0 0 0 8,8 H{b - 8} a8,8 0 0 0 8,-8 V{low + 9}", "hidden", 1.8, "1 5")
    path(f"M{b - 5},{low + 10} l5,-7 l5,7", "hidden", 1.8)
    w, middle = 504, (a + b) / 2
    box(middle - w / 2, rail - 14, w, 28, "page", "hidden", 14, 1.3)
    lock(middle - w / 2 + 14, rail - 2.5)
    text(middle - w / 2 + 31, rail + 4.3, "Hidden gold, derived by code from the same state before any record is rendered", 12, weight=500)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
            f'font-family="Inter, sans-serif" style="background:{c["page"]}">{"".join(out)}</svg>')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", type=Path, required=True)
    ap.add_argument("--chrome", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "docs/figures")
    a = ap.parse_args(argv)
    for theme, name in FIGURES.items():
        print(render(svg(theme), WIDTH, HEIGHT, a.out / name, a.fonts, a.chrome))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
