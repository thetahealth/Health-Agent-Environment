#!/usr/bin/env python
"""The clinical graph as one round map: its layout, and the animated picture of the README.

    # positions of every entry -> web/demo/graph_layout.json (also read by web/demo/build_graph.py)
    uv run --with numpy python tools/presentation/graph_map.py layout
    # docs/figures/readme_graph_map_{light,dark}.svg
    uv run --with numpy --with fonttools --with uharfbuzz python tools/presentation/graph_map.py picture --fonts DIR

Every dot is an entry of `graph/` or one of the questions two guidelines answer differently, and every line is a link
between them; nothing is drawn that the files do not hold. The whole map is pale. The picture lights up one question
after another with its answer. DIR holds Inter-Regular.ttf and Inter-SemiBold.ttf; the names are drawn as outlines, so
that they look the same on every machine.

Education and evaluation only, not medical advice.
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
from dataclasses import dataclass
from functools import cached_property
import gzip
import json
import math
from pathlib import Path

import numpy as np

from haenv.graph import load

ROOT = Path(_repository_root(__file__))
LAYOUT = ROOT / "web/demo/graph_layout.json"
FIGURES = ROOT / "docs/figures"

#: Kind of dot -> its name in the legend, drawn back to front in reverse order.
KINDS = {"condition": "Conditions", "result": "Tests and results", "symptom": "Symptoms and signs",
         "medicine": "Medicines", "difference": "Guidelines that differ"}
THEMES = {
    "light": dict(ground="#FFFFFF", ink="#1F2328", muted="#59636E", line="#5F7390", left="#E8590C", dots=.30, lines=.20,
                  condition="#257DE0", result="#00A884", symptom="#EE9B00", medicine="#6A4CE2", difference="#E56BA0"),
    "dark": dict(ground="#0D1117", ink="#F0F6FC", muted="#9DA7B3", line="#8FA3C0", left="#F0883E", dots=.36, lines=.20,
                 condition="#4C9BF0", result="#19BFA0", symptom="#E0A020", medicine="#9887EF", difference="#E8689F"),
}


@dataclass(frozen=True)
class Scene:
    """A question, the dot it is about, and the neighbours that get a name."""

    question: str
    about: str
    named: tuple[str, ...]


SCENES = (
    Scene("What can be behind tiredness?", "fatigue",
          ("hypothyroidism", "iron-deficiency-anaemia", "depression", "long-covid", "addison-disease", "atrial-fibrillation")),
    Scene("What can vitamin B12 deficiency look like?", "vitamin-b12-deficiency",
          ("numb-hands-and-feet", "poor-memory", "unsteady-gait", "sore-smooth-tongue", "low-b12", "high-homocysteine")),
    Scene("What does lisinopril do?", "lisinopril",
          ("hypertension", "heart-failure", "cough", "high-potassium", "angioedema", "sacubitril-valsartan")),
    Scene("Where does prediabetes begin?", "differ:prediabetes-hba1c-us-canada", ("prediabetes",)),
)
#: The last scene: a known condition explains two findings, and the third one leads to another condition.
LAST = "What is still unexplained?"
KNOWN, EXPLAINED, LEFT, BEHIND = "hypothyroidism", ("fatigue", "high-tsh"), "low-ferritin", "iron-deficiency-anaemia"
SHORT = {"numb-hands-and-feet": "Numb hands and feet",
         "chronic-kidney-disease": "Kidney disease", "differ:prediabetes-hba1c-us-canada": "Prediabetes by HbA1c"}


def dots_and_lines() -> tuple[list[dict], list[tuple[str, str]]]:
    """Every entry with its kind and name, and every pair of entries that has a link."""
    graph = load()
    dots = []
    for entry in graph.entries.values():
        kind = {"finding": "result" if entry.group == "result" else "symptom", "test": "result"}.get(entry.kind, entry.kind)
        dots.append({"id": entry.id, "kind": kind, "name": entry.name, "zh": entry.zh})
    dots += [{"id": f"differ:{row.id}", "kind": "difference", "name": row.name, "zh": row.zh} for row in graph.differences.values()]
    lines = {tuple(sorted((link.start, link.end))) for link in graph.links}
    lines |= {(entry.id, f"differ:{name}") for entry in graph.of_kind("condition") for name in entry.guidelines_differ}
    return dots, sorted(lines)


# ---------------------------------------------------------------------- layout

def _squared(x: np.ndarray) -> np.ndarray:
    norm = (x ** 2).sum(1)
    return np.maximum(norm[:, None] + norm[None] - 2 * (x @ x.T), 0)


def _apart(x: np.ndarray, gaps: np.ndarray, weight: np.ndarray, rounds: int, reach: float | None = None) -> None:
    """Move dots that touch away from each other, heavy ones less; keep all inside a circle."""
    for _ in range(rounds):
        i, j = np.nonzero(np.triu(_squared(x) < gaps ** 2, 1))
        if len(i):
            step = x[i] - x[j]
            length = np.sqrt((step ** 2).sum(-1)) + 1e-3
            push = (step / length[:, None]) * ((gaps[i, j] - length) * .7)[:, None]
            share = (weight[j] / (weight[i] + weight[j]))[:, None]
            np.add.at(x, i, push * share)
            np.add.at(x, j, -push * (1 - share))
        if reach:
            far = np.hypot(*x.T)
            x[far > reach] *= (reach / far[far > reach])[:, None]
        if not len(i):
            return


def arrange(seed: int, radius: float = 352.0, steps: int = 460) -> dict:
    """A force layout: links pull, dots push, everything is drawn to the middle; then the dots fill a circle evenly."""
    dots, lines = dots_and_lines()
    index = {dot["id"]: k for k, dot in enumerate(dots)}
    n = len(dots)
    a, b = np.array([(index[p], index[q]) for p, q in lines]).T
    degree = np.bincount(np.r_[a, b], minlength=n)
    root = np.sqrt(np.maximum(degree, 1))
    part = np.arange(n)                                       # connected parts; the small ones go to the rim
    while True:
        low, new = np.minimum(part[a], part[b]), part.copy()
        np.minimum.at(new, a, low)
        np.minimum.at(new, b, low)
        if (new == part).all():
            break
        part = new
    size = np.bincount(part, minlength=n)[part]
    main = size == size.max()
    rng = np.random.default_rng(seed)
    pull = np.where(main, .075, rng.uniform(.068, .112, n)[part]).astype(np.float32)
    turn, far = rng.uniform(0, 2 * np.pi, n), 300 * np.sqrt(rng.uniform(0, 1, n))
    turn[~main] = rng.uniform(0, 2 * np.pi, n)[part][~main] + rng.normal(0, .02, (~main).sum())
    far[~main] = 480
    x = np.c_[far * np.cos(turn), far * np.sin(turn)].astype(np.float32)
    speed = np.zeros_like(x)
    grip = 1 / np.sqrt(np.minimum(degree[a], degree[b]))
    rest = 20 + 2.4 * (root[a] + root[b])
    charge = 1 + .55 * root
    push = (np.outer(charge, charge) * 46).astype(np.float32)
    np.fill_diagonal(push, 0)
    for step in range(steps):
        away = push / (_squared(x) + 8)
        force = x * away.sum(1)[:, None] - away @ x
        along = x[b] - x[a]
        length = np.sqrt((along ** 2).sum(-1)) + 1e-3
        spring = (.55 * grip * (length - rest) / length)[:, None] * along
        np.add.at(force, a, spring)
        np.add.at(force, b, -spring)
        speed = (speed + (force - x * pull[:, None]) * .035) * .82
        speed *= np.minimum(1, (2 + 24 * (1 - step / steps)) / (np.sqrt((speed ** 2).sum(-1)) + 1e-6))[:, None]
        x += speed
    x -= x[main].mean(0)
    x *= radius / np.quantile(np.hypot(*x.T), .99)
    out = np.hypot(*x.T)
    rank = np.empty(n)
    rank[np.argsort(out)] = (np.arange(n) + .5) / n
    x *= ((.05 * out + .95 * radius * np.sqrt(rank)) / (out + 1e-6))[:, None]
    r = np.minimum(2.85 + 1.24 * (root - 1), 10.6)
    x = x.astype(float)
    _apart(x, r[:, None] + r[None] + 5.0, r ** 2, 220, radius + 10)
    _make_room(x, r, index, lines, radius)
    x -= (x.max(0) + x.min(0)) / 2
    return {"seed": seed, "radius": round(float(np.hypot(*x.T).max()), 1),
            "dots": {dot["id"]: [round(float(px), 1), round(float(py), 1), round(float(pr), 1)]
                     for dot, (px, py), pr in zip(dots, x, r, strict=True)}}


def _make_room(x: np.ndarray, r: np.ndarray, index: dict, lines: list, radius: float) -> None:
    """Spread the named neighbours of each scene around their dot, so that the names have room; the rest gives way."""
    pairs = [(index[a], index[b]) for a, b in lines]
    links = np.bincount([dot for pair in pairs for dot in pair], minlength=len(x))
    leaves: dict[int, list[int]] = {}
    for a, b in (*pairs, *((b, a) for a, b in pairs)):
        if links[b] == 1:
            leaves.setdefault(a, []).append(b)
    held: set[int] = set()

    def put(dot: int, middle: int, angle: float, distance: float) -> None:
        """Move a dot, with the dots that hang on it alone."""
        if dot not in held:
            step = x[middle] + distance * np.array([math.cos(angle), math.sin(angle)]) - x[dot]
            x[[dot, *(leaf for leaf in leaves.get(dot, ()) if leaf not in held)]] += step
            held.add(dot)

    def between(a: float, b: float) -> float:
        return abs((a - b + math.pi) % (2 * math.pi) - math.pi)

    held.update(index[name] for name in (KNOWN, BEHIND, EXPLAINED[0]))
    outward = x[index[BEHIND]] - x[index[KNOWN]]
    put(index[LEFT], index[BEHIND], math.atan2(outward[1], outward[0]) + .5, 112)
    for scene in SCENES:
        hub = index[scene.about]
        if hub not in held and links[hub] <= 2:              # a leaf is the subject: it moves away from its neighbour
            neighbour = index[scene.named[0]]
            put(hub, neighbour, math.atan2(x[neighbour][1], x[neighbour][0]) - .9, 104)
        held.add(hub)
        busy: list[float] = []
        for dot in sorted((index[name] for name in scene.named), key=lambda dot: (dot not in held, -links[dot])):
            step = x[dot] - x[hub]
            angle, distance = math.atan2(step[1], step[0]), float(np.hypot(*step))
            if dot not in held and not (62 < distance < 175 and all(between(angle, other) > .6 for other in busy)):
                def room(turn):
                    end = x[hub] + 96 * np.array([math.cos(turn), math.sin(turn)])
                    return min([between(turn, other) for other in busy] or [9]) - .02 * max(0, np.hypot(*end) - radius * .9)
                angle = max(np.arange(72) * math.pi / 36, key=room)
                put(dot, hub, angle, 88 + 12 * (len(busy) % 3))
            held.add(dot)
            busy.append(angle)
    weight = r ** 2
    weight[list(held)] = 1e9
    _apart(x, r[:, None] + r[None] + 5.0, weight, 260, radius)


# --------------------------------------------------------------------- picture

class Letters:
    """Text as outlines of Inter, shaped with HarfBuzz; a letter is stored once and used many times."""

    def __init__(self, fonts: Path, weights=((400, "Regular"), (600, "SemiBold"))):
        import uharfbuzz as hb
        from fontTools.ttLib import TTFont

        self.hb, self.fonts, self.used = hb, {}, {}
        for weight, name in weights:
            path = fonts / f"Inter-{name}.ttf"
            table = TTFont(path)
            self.fonts[weight] = (hb.Font(hb.Face(hb.Blob.from_file_path(str(path)))), table.getGlyphSet(), table.getGlyphOrder(),
                                  table["head"].unitsPerEm)

    def _shape(self, text: str, weight: int):
        font, _, names, _ = self.fonts[weight]
        buffer = self.hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        self.hb.shape(font, buffer, {"kern": True, "liga": False, "calt": False})
        at, letters = 0, []
        for info, place in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            letters.append((names[info.codepoint], at + place.x_offset))
            at += place.x_advance
        return letters, at

    def width(self, text: str, size: float, weight: int = 400) -> float:
        return self._shape(text, weight)[1] * size / self.fonts[weight][3]

    def draw(self, x: float, y: float, text: str, size: float, weight: int, colour: str, middle: bool = False, spacing: float = 0) -> str:
        from fontTools.pens.svgPathPen import SVGPathPen

        letters, width = self._shape(text, weight)
        scale, uses = size / self.fonts[weight][3], []
        for number, (name, at) in enumerate(letters):
            if (weight, name) not in self.used:
                pen = SVGPathPen(self.fonts[weight][1], ntos=lambda value: str(round(value)))
                self.fonts[weight][1][name].draw(pen)
                self.used[(weight, name)] = (f"{'r' if weight == 400 else 's'}{len(self.used)}", pen.getCommands())
            key, outline = self.used[(weight, name)]
            if outline:
                at = round(at + number * spacing / scale - (width / 2 if middle else 0))
                uses.append(f'<use href="#{key}"' + (f' x="{at}"' if at else "") + "/>")
        return (f'<g transform="translate({x:.1f} {y:.1f})scale({scale:.5f} -{scale:.5f})" fill="{colour}">{"".join(uses)}</g>')

    @property
    def outlines(self) -> str:
        return "".join(f'<path id="{key}" d="{outline}"/>' for key, outline in self.used.values() if outline)


class Picture:
    """The pale map, the scenes on top of it, and the clock that lights them one after another."""

    WIDTH, HEIGHT, RADIUS, MIDDLE = 1000, 730, 318, np.array([500.0, 330.0])
    OPEN, SCENE, LONG, PAUSE = 2.6, 3.4, 7.4, .9               # seconds: first growth, a scene, the last scene, a rest before the loop

    def __init__(self, letters: Letters, theme: str):
        self.dots, self.lines = dots_and_lines()
        self.letters, self.theme = letters, THEMES[theme]
        layout = json.loads(LAYOUT.read_text(encoding="utf-8"))
        if layout["dots"].keys() != {dot["id"] for dot in self.dots}:
            raise SystemExit("the layout is older than the graph; run `graph_map.py layout` first")
        self.index = {dot["id"]: k for k, dot in enumerate(self.dots)}
        self.kind = [dot["kind"] for dot in self.dots]
        scale = self.RADIUS / layout["radius"]
        self.x = np.array([layout["dots"][dot["id"]][:2] for dot in self.dots]) * scale + self.MIDDLE
        self.r = np.array([layout["dots"][dot["id"]][2] for dot in self.dots]) * scale
        self.near: dict[str, set[str]] = {}
        for a, b in self.lines:
            self.near.setdefault(a, set()).add(b)
            self.near.setdefault(b, set()).add(a)
        self.style: list[str] = []

    def at(self, name: str) -> np.ndarray:
        return self.x[self.index[name]]

    def colour(self, name: str) -> str:
        return self.theme[self.kind[self.index[name]]]

    def name(self, dot: str) -> str:
        return SHORT.get(dot) or self.dots[self.index[dot]]["name"]

    # ------------------------------------------------------------ pieces

    def line(self, pairs, colour: str, width: float = 2, dashed: bool = False) -> str:
        path = "".join(f"M{self.at(a)[0]:.1f} {self.at(a)[1]:.1f}L{self.at(b)[0]:.1f} {self.at(b)[1]:.1f}" for a, b in pairs)
        return f'<path d="{path}" stroke="{colour}" stroke-width="{width}"' + (' stroke-dasharray="2 5"' if dashed else "") + "/>"

    def dot(self, name: str, grow: float = 0, least: float = 4, ring: str = "") -> str:
        x, y = self.at(name)
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{max(self.r[self.index[name]], least) + grow:.1f}" fill="{self.colour(name)}"'
                + (f' stroke="{ring}" stroke-width="2.6"' if ring else "") + "/>")

    def tag(self, place, frame: str = "") -> str:
        text, size, weight, x, y, (left, top, right, bottom) = place
        box = (f'<rect x="{left:.1f}" y="{top:.1f}" width="{right - left:.1f}" height="{bottom - top:.1f}" rx="4" '
               f'fill="{self.theme["ground"]}" fill-opacity=".9"' + (f' stroke="{frame}" stroke-width="1.3"' if frame else "") + "/>")
        return box + self.letters.draw(x, y + size * .36, text, size, weight, self.theme["ink"], middle=True)

    def places(self, items, wires, middle) -> dict:
        """A free place beside its dot for every name: inside the picture, off the other names and dots, off the lines if it can be.
        items = [(key, dot, text, size, weight)]"""
        taken, found = [], {}
        lit = {dot: (self.at(dot), max(self.r[self.index[dot]], 4)) for _, dot, *_ in items}
        for key, dot, text, size, weight in items:
            (x, y), r = lit[dot]
            half_w = self.letters.width(text, size, weight) / 2 + size * .36
            half_h = size * .36 + size * .32
            outward = np.array((x, y)) - middle
            best = None
            for gap in (8, 17, 29, 44):
                for turn in np.arange(24) * math.pi / 12:
                    c, s = math.cos(turn), math.sin(turn)
                    u, v = x + c * (r + gap) + half_w * np.clip(c * 1.7, -1, 1), y + s * (r + gap) + half_h * np.clip(s * 1.7, -1, 1)
                    box = (u - half_w, v - half_h, u + half_w, v + half_h)
                    cost = gap * .8 - 6 * (c * outward[0] + s * outward[1]) / (np.hypot(*outward) + 1)
                    cost += 24 * sum(_crosses(box, p, q) for p, q in wires)
                    cost += 400 * sum(min(box[2], o[2]) + 5 > max(box[0], o[0]) and min(box[3], o[3]) + 5 > max(box[1], o[1]) for o in taken)
                    cost += 150 * sum(box[0] - d < p[0] < box[2] + d and box[1] - d < p[1] < box[3] + d for p, d in lit.values())
                    cost += 3000 * (box[0] < 6 or box[2] > self.WIDTH - 6 or box[1] < 4 or box[3] > self.HEIGHT - 74)
                    if best is None or cost < best[0]:
                        best = (cost, u, v, box)
            if best[0] > 140:
                raise SystemExit(f"no free place for {text!r}")
            found[key] = (text, size, weight, *best[1:])
            taken.append(best[3])
        return found

    # ------------------------------------------------------------- clock

    @cached_property
    def loop(self) -> float:
        return self.SCENE * len(SCENES) + self.LONG + self.PAUSE

    def shown(self, name: str, start: float, end: float, rise: float = .4, fall: float = .35) -> None:
        """The class is visible from start to end of every loop."""
        steps = [(0, 0), (start, 0), (start + rise, 1), (end, 1), (end + fall, 0), (self.loop, 0)]
        frames = "".join(f"{100 * second / self.loop:.2f}%{{opacity:{value}}}" for second, value in dict(steps).items())
        self.style.append(f"@keyframes {name}{{{frames}}}.{name}{{animation:{name} {self.loop:g}s linear {self.OPEN}s infinite both}}")

    # ------------------------------------------------------------ scenes

    def question(self, text: str) -> str:
        return self.letters.draw(self.WIDTH / 2, self.HEIGHT - 50, text, 20, 600, self.theme["ink"], middle=True)

    def scene(self, scene: Scene, name: str, start: float) -> str:
        hub, colour = scene.about, self.colour(scene.about)
        others = sorted(self.near[hub] - set(scene.named))
        items = [(hub, hub, self.name(hub), 19, 600)] + [(dot, dot, self.name(dot), 15.5, 400) for dot in scene.named]
        extra = []
        if hub.startswith("differ:"):                        # the two answers hang on the question's own dot
            extra = [f"{says.where}: {says.limit.split(' and ')[0].replace('≥', 'from')}" for says in load().differences[hub[7:]].says]
            items += [(text, hub, text, 15.5, 400) for text in extra]
        places = self.places(items, [(self.at(hub), self.at(dot)) for dot in scene.named], self.at(hub))
        self.shown(name, start, start + self.SCENE - .45)
        return (f'<g class="{name} q">'
                + (f'<g opacity=".42">{self.line([(hub, dot) for dot in others], colour, 1.2)}{"".join(self.dot(dot, least=3) for dot in others)}</g>' if others else "")
                + self.line([(hub, dot) for dot in scene.named], colour) + "".join(self.dot(dot) for dot in scene.named)
                + self.dot(hub, 2, 6, self.theme["ink"]) + "".join(self.tag(places[dot]) for dot in scene.named)
                + "".join(self.tag(places[text], colour) for text in extra) + self.tag(places[hub], colour) + self.question(scene.question) + "</g>")

    def last(self, start: float) -> str:
        """What the known condition explains; then the finding that is left over; then what is behind it."""
        end, orange = start + self.LONG - .4, self.theme["left"]
        items = [(KNOWN, KNOWN, self.name(KNOWN), 19, 600), (BEHIND, BEHIND, self.name(BEHIND), 19, 600)]
        items += [(dot, dot, self.name(dot), 15.5, 400) for dot in (*EXPLAINED, LEFT)]
        wires = [(self.at(KNOWN), self.at(dot)) for dot in EXPLAINED] + [(self.at(BEHIND), self.at(LEFT))]
        places = self.places(items, wires, (self.at(KNOWN) + self.at(BEHIND)) / 2)
        parts = {
            "known": (0, self.line([(KNOWN, dot) for dot in EXPLAINED], self.colour(KNOWN)) + "".join(self.dot(dot) for dot in EXPLAINED)
                      + self.dot(KNOWN, 2, 6, self.theme["ink"]) + "".join(self.tag(places[dot]) for dot in EXPLAINED)
                      + self.tag(places[KNOWN], self.colour(KNOWN)) + self.question(LAST)),
            "left": (1.5, self.dot(LEFT, 2, 5, orange) + self.tag(places[LEFT], orange)),
            "behind": (3.0, self.line([(BEHIND, LEFT)], orange, 2.4) + self.dot(LEFT, 2, 5, orange) + self.dot(BEHIND, 2, 6, orange)
                       + self.tag(places[BEHIND], orange)),
        }
        for name, (after, _) in parts.items():
            self.shown(name, start + after, end)
        return "".join(f'<g class="{name} q still">{drawing}</g>' for name, (_, drawing) in parts.items())

    # ------------------------------------------------------------ the map

    def map(self, fine: int = 2, rings: int = 5) -> tuple[str, str]:
        """All lines on one path and all dots by ring, colour and size; whole numbers keep the file small."""
        whole = np.rint(self.x * fine).astype(int)

        def move(cx, cy, px, py):
            return f"m{px - cx}{' ' if py - cy >= 0 else ''}{py - cy}"

        path, cx, cy = [], 0, 0
        for a, b in ((self.index[p], self.index[q]) for p, q in self.lines):
            (ax, ay), (bx, by) = whole[a], whole[b]
            path.append(move(cx, cy, ax, ay) + "l" + move(ax, ay, bx, by)[1:])
            cx, cy = bx, by
        lines = f'<path class="lines" d="M{"".join(path)[1:]}" stroke="{self.theme["line"]}" stroke-width="{.8 * fine:g}"/>'
        ring = np.minimum((np.hypot(*(self.x - self.MIDDLE).T) / self.RADIUS) ** .5 * rings, rings - 1).astype(int)
        size, groups = np.rint(self.r * 2) / 2, []
        for number in range(rings):
            drawn = []
            for kind in reversed(KINDS):
                for r in sorted(set(size)):
                    path, cx, cy = [], 0, 0
                    for k in range(len(self.dots)):
                        if ring[k] == number and size[k] == r and self.kind[k] == kind:
                            path.append(move(cx, cy, *whole[k]) + "h0")
                            cx, cy = whole[k]
                    if path:
                        drawn.append(f'<path d="M{"".join(path)[1:]}" stroke="{self.theme[kind]}" stroke-width="{2 * r * fine:g}"/>')
            groups.append(f'<g class="ring ring{number}">{"".join(drawn)}</g>')
        return lines, "".join(groups)

    def legend(self) -> str:
        widths = [self.letters.width(text, 14) + 42 for text in KINDS.values()]
        x, drawn = (self.WIDTH - sum(widths) + 26) / 2, []
        for (kind, text), width in zip(KINDS.items(), widths, strict=True):
            drawn.append(f'<circle cx="{x + 5:.1f}" cy="{self.HEIGHT - 17}" r="5" fill="{self.theme[kind]}"/>'
                         + self.letters.draw(x + 16, self.HEIGHT - 12, text, 14, 400, self.theme["muted"]))
            x += width
        return "".join(drawn)

    def svg(self) -> str:
        fine = 2
        scenes = [self.scene(scene, f"scene{number}", self.SCENE * number) for number, scene in enumerate(SCENES)]
        scenes.append(self.last(self.SCENE * len(SCENES)))
        lines, dots = self.map(fine)
        rings = "".join(f".ring{number}{{animation-delay:{.05 + .11 * number:.2f}s}}" for number in range(5))
        style = ("@keyframes grow{0%{transform:scale(.06);opacity:0}35%{opacity:1}100%{transform:none;opacity:1}}"
                 "@keyframes fade{0%{opacity:0}100%{opacity:1}}"
                 f".ring{{transform-origin:{self.MIDDLE[0] * fine:g}px {self.MIDDLE[1] * fine:g}px;animation:grow 1.9s cubic-bezier(.16,.84,.3,1) both}}{rings}"
                 ".lines{animation:fade 1.1s linear 1.5s both}.q{opacity:0}" + "".join(self.style)
                 + "@media(prefers-reduced-motion:reduce){*{animation:none!important}.still{opacity:1}}")
        label = "A map of the clinical graph: conditions, tests and results, symptoms, medicines and the places where guidelines differ"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.WIDTH} {self.HEIGHT}" width="{self.WIDTH}" height="{self.HEIGHT}" fill="none" '
                f'role="img" aria-label="{label}"><style>{style}</style><defs>{{letters}}</defs><rect width="{self.WIDTH}" height="{self.HEIGHT}" '
                f'fill="{self.theme["ground"]}"/><g transform="scale({1 / fine:g})" stroke-linecap="round"><g opacity="{self.theme["lines"]}">{lines}</g>'
                f'<g opacity="{self.theme["dots"]}">{dots}</g></g><g stroke-linecap="round">{"".join(scenes)}</g>{self.legend()}</svg>'
                ).replace("{letters}", self.letters.outlines)


def _crosses(box, p, q) -> bool:
    points = np.asarray(p) + (np.asarray(q) - p) * np.linspace(.04, .96, 50)[:, None]
    return bool(((points[:, 0] > box[0]) & (points[:, 0] < box[2]) & (points[:, 1] > box[1]) & (points[:, 1] < box[3])).any())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    layout = commands.add_parser("layout", help="write the position of every entry")
    layout.add_argument("--seed", type=int, default=48)
    picture = commands.add_parser("picture", help="write the animated picture of the README")
    picture.add_argument("--fonts", type=Path, required=True, help="folder with Inter-Regular.ttf and Inter-SemiBold.ttf")
    a = parser.parse_args()
    if a.command == "layout":
        result = arrange(a.seed)
        rows = ",\n".join(f"  {json.dumps(key)}: {json.dumps(value)}" for key, value in result["dots"].items())
        LAYOUT.write_text(f'{{"seed": {result["seed"]}, "radius": {result["radius"]}, "dots": {{\n{rows}\n}}}}\n', encoding="utf-8")
        print(f"{LAYOUT.relative_to(ROOT)}: {len(result['dots'])} dots")
        return 0
    for theme in THEMES:
        svg = Picture(Letters(a.fonts), theme).svg()
        path = FIGURES / f"readme_graph_map_{theme}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {len(svg.encode()) / 1000:.0f} KB, {len(gzip.compress(svg.encode())) / 1000:.0f} KB packed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
