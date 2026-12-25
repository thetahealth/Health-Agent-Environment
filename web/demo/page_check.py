#!/usr/bin/env python3
"""Open the front page and the patient page in Chromium and go through what they can show.

On the front page these are the five questions with every model, every model and every missed question of the board, and
every order of it; on the patient page the presets, both outcomes, both views, and every setting at its two ends. This
is done at the size of a desktop, a laptop, a tablet and a phone, in English and Chinese. A view fails when

- the page throws, or shows `undefined`, `null` or `NaN`;
- the page is wider than the window, or a text is cut off by the box that it stands in;
- a text covers another text, a control another control, or a chart has a word on one of its lines;
- a control does nothing, or is less than 40 px high on a phone;
- a refused patient is drawn, or "What the agent sees" shows something hidden from the agent.

    python web/demo/page_check.py
    python web/demo/page_check.py --selftest      # each kind of fault is put into a page and has to be found

Needs `playwright` and a Chromium; `HAENV_CHROME` points at a browser, otherwise the one of Playwright is used.
`graph_check.py` does the same for the graph page.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SIZES = {"desktop": (1440, 900), "laptop": (1180, 680), "tablet": (820, 1100), "phone": (360, 740)}

#: `look(where, root)` notes what a reader would call broken in `root`; `press(where, control, root)` clicks and looks.
LOOK = r"""
const found = {}, say = (kind, where, what) => { (found[kind] = found[kind] || []).push(`${where}: ${what}`); };
const edge = document.documentElement.clientWidth, small = edge <= 860, R = n => n.getBoundingClientRect(), all = (q, root = document) => [...root.querySelectorAll(q)];
const seen = n => n.checkVisibility({opacityProperty: true, visibilityProperty: true}) && R(n).width >= 1 && R(n).height >= 1;
const over = (a, b, x, y) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > x && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > y;
const words = n => (n.textContent || n.getAttribute("aria-label") || n.id || n.tagName).trim().replace(/\s+/g, " ").slice(0, 40);
const rest = () => new Promise(done => setTimeout(done));
function look(where, root = document.body) {
  if (document.documentElement.scrollWidth > edge) say("wide page", where, document.documentElement.scrollWidth);
  const lines = [], walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) {
    const p = n.parentElement; if (!n.data.trim() || p.closest("script,style,noscript,select") || !seen(p)) continue;
    if (/\bundefined\b|\bnull\b|\bNaN\b|\[object|\{\w+\}/.test(n.data)) say("broken text", where, n.data.trim().slice(0, 60));
    const range = document.createRange(); range.selectNodeContents(n);
    let box = p; while (box !== document.documentElement && getComputedStyle(box).overflowX === "visible") box = box.parentElement;
    const scrolls = /auto|scroll/.test(getComputedStyle(box).overflowX), c = box === document.documentElement ? {left: 0, right: edge} : R(box);
    for (const r of range.getClientRects()) if (r.width > 1 && r.height > 1) {
      if (!scrolls && (r.left < c.left - 1 || r.right > c.right + 1)) say("cut off", where, n.data.trim().slice(0, 60));
      lines.push([r, n]);
    }
  }
  lines.sort((a, b) => a[0].top - b[0].top);
  lines.forEach(([a, n], i) => { for (let j = i + 1; j < lines.length && lines[j][0].top < a.bottom - 5; j++) if (lines[j][1] !== n && over(a, lines[j][0], 2, 5)) say("covered text", where, `${n.data.trim().slice(0, 30)} / ${lines[j][1].data.trim().slice(0, 30)}`); });
  const controls = all("button,a[href],input,select,summary", root).filter(seen);
  controls.forEach((a, i) => controls.slice(i + 1).forEach(b => { if (!a.contains(b) && over(R(a), R(b), 2, 2)) say("covered control", where, `${words(a)} / ${words(b)}`); }));
  if (small) for (const n of controls) { const box = n.type === "checkbox" ? n.closest("label") : n; if (R(box).height < 39.5 && !n.closest("p,dd,noscript")) say("small control", where, `${words(n)}, ${Math.round(R(box).height)} px`); }
  for (const host of all(".figure,.path", root)) {                   // a word on a line of its chart
    const marks = [];
    for (const p of all("svg path", host)) { const m = p.getScreenCTM(), long = p.getTotalLength(), steps = Math.ceil(long / 4); for (let k = 0; k <= steps; k++) { const q = p.getPointAtLength(long * k / steps).matrixTransform(m); marks.push([q.x, q.y]); } }
    for (const [r, n] of lines) if (host.contains(n) && marks.some(([x, y]) => x > r.left + 1 && x < r.right - 1 && y > r.top + 3 && y < r.bottom - 3)) say("on a line", where, n.data.trim());
  }
}
async function press(where, control, root = document.body, act = n => n.click()) {
  const scope = root === document.body ? document.querySelector("main") : root, was = scope.innerHTML; act(control); await rest();
  if (scope.innerHTML === was) say("dead control", where, words(control));
  look(where, root);
}
"""
WALKS = {
    "index.html": r"""
document.querySelector(`[data-lang=${language}]`).click(); await rest(); look("start");
const cases = byId("cases"), board = byId("board"), detail = byId("detail");
for (const c of D.cases) {
  if (c.id !== at.id) await press(c.id, document.querySelector(`[data-case="${c.id}"]`), cases);
  const tab = R(byId("tab-" + c.id)), row = R(byId("tabs")); if (tab.left < row.left - 1 || tab.right > row.right + 1) say("cut off", c.id, "the chosen tab");
  for (const m of MODELS) if (m !== chosen(c)) {
    await press(`${c.id} ${m}`, document.querySelector(`#case .chip[data-m="${m}"]`), cases);
    if (!document.querySelector("#case blockquote").textContent.includes(c.quotes[m])) say("wrong words", `${c.id} ${m}`, c.quotes[m]);
  }
  if (c.twin) { await press(c.twin, document.querySelector("[data-twin='1']"), cases); await press(c.id, document.querySelector("[data-twin='0']"), cases); }
}
for (const m of MODELS) { await press(m, document.querySelector(`#table tr[data-m="${m}"] .who`), detail); if (all(".list li", detail).length !== wrongBy(m).length) say("wrong words", m, all(".list li", detail).length); }
await press("hardest", document.querySelector(".back[data-view='']"), detail);
for (const u in D.units) { view(u); await rest(); look(u, detail); }
view(""); if (!small) for (const p of PARTS) { await press("order by " + p, document.querySelector(`[data-sort="${p}"]`), byId("table")); look("order by " + p, board); }
""",
    "patient.html": r"""
document.querySelector(`[data-lang=${language}]`).click(); await rest(); look("start");
const card = byId("patient"), hides = () => all("#chart [stroke='var(--hidden)'],#chart [fill='var(--hidden)'],#legend .hidden").length;
const set = (id, v) => { const n = byId(id); n.value = v; n.dispatchEvent(new Event("input", {bubbles: true})); };
const again = (n, open) => { n.open = open; };
await press("settings", byId("settings"), document.body, n => again(n, true)); await press("details", byId("details"), document.body, n => again(n, true));
for (const i of [1, 2, 0]) for (const o of ["maintain", "regain"]) { if (i || o === "maintain") { if (P.case_id !== PRESETS[i].case_id) await press(`patient ${i + 1}`, document.querySelector(`[data-preset="${i}"]`), card); } await press(`patient ${i + 1} ${o}`, document.querySelector(`[data-outcome="${o}"]`), card); }
if (hides() < 3 || !all("#chart [data-again]").length) say("wrong words", "truth", "the course or the repeated values are missing");
await press("agent", document.querySelector("[data-view=agent]"), card);
const line = scene.x(P.T); if (hides() || all("#chart circle").some(c => +c.getAttribute("cx") > line + 1) || getComputedStyle(byId("who")).filter === "none") say("not for the agent", "agent", hides());
await press("agent, no scatter", byId("scatter"), card); if (all("#chart [data-again]").length) say("wrong words", "no scatter", "repeated values");
byId("scatter").click(); await press("truth", document.querySelector("[data-view=truth]"), card);
for (const id of ["sex", "age_range", "disease", "drug", "case_id"]) { const n = byId(id), was = n.value; for (const o of all("option", n)) if (o.value !== was) await press(`${id} ${o.value}`, n, card, () => set(id, o.value)); set(id, was); }
for (const id in SLIDERS) { const was = byId(id).value; for (const v of SLIDERS[id].slice(0, 2)) if (String(v) !== was) await press(`${id} ${v}`, byId(id), card, () => set(id, v)); set(id, was); }
Object.assign(P, PRESETS[0]); update(); look("back", card);
set("disease", "obesity"); set("drug", "dulaglutide"); if (!byId("chart").querySelector(".refused") || byId("chart").querySelector(".figure circle") || !byId("play").disabled) say("wrong words", "refused", "a refused patient is drawn"); look("refused medicine", card);
set("disease", "T2D"); set("nadir", 60); look("refused weight", card);
for (let i = 0; i < 400 && !byId("use"); i++) await new Promise(done => setTimeout(done, 50));
if (byId("use")) { look("nearest", card); byId("use").click(); await rest(); if (document.querySelector(".refused")) say("dead control", "nearest", "still refused"); } else say("dead control", "nearest", "nothing found");
""",
}
#: A kind of fault -> the page and the size it is looked for at, and the piece of the page that is changed to cause it.
FAULTS = {
    "wide page": ("index.html", "desktop", "<main>", '<div style="width:3000px">.</div><main>'),
    "cut off": ("index.html", "phone", ".board .who{border:0;", ".board .who{border:0;width:900px;text-align:right;"),
    "covered text": ("patient.html", "desktop", "if (w > room || taken.some(", "if (w > room || [].some("),
    "covered control": ("index.html", "desktop", ".foot .copy{margin-left:auto}", ".foot .copy{margin-left:-120px}"),
    "small control": ("index.html", "phone", ".chip,.copy,.back{min-height:40px}", ""),
    "on a line": ("patient.html", "phone", 'mg ? short(mg) : t("paused"), "", "start", x(taken[i + 1]?.[0] ?? today) - x(day) - 8)', 'mg ? short(mg) : t("paused"))'),
    "broken text": ("index.html", "desktop", "say = pair => pair[L] || pair[0]", "say = pair => String(pair[2])"),
    "dead control": ("patient.html", "desktop", 'if (n.id === "scatter") { see.noise = n.checked; update(); }', 'if (n.id === "scatter") { update(); }'),
    "wrong words": ("index.html", "desktop", "quoted(c.quotes[m])", "quoted(c.quotes[c.start])"),
    "not for the agent": ("patient.html", "desktop", "all = !see.agent, end", "all = true, end"),
    "thrown": ("index.html", "desktop", "redraw(); if (location.hash) follow();", "redraw(); if (location.hash) follow(); missing();"),
}


def walk(job: tuple[str, str, str, str, tuple[str, str] | None]) -> dict[str, list[str]]:
    """Go through one page at one size in one language and return what is wrong, by kind."""
    from playwright.sync_api import sync_playwright

    folder, name, size, language, fault = job
    path, thrown = Path(folder) / name, []
    with tempfile.TemporaryDirectory() as place, sync_playwright() as play:
        if fault:
            source = path.read_text(encoding="utf-8")
            assert source.count(fault[0]) == 1, (source.count(fault[0]), fault[0])
            path = Path(place) / name
            path.write_text(source.replace(*fault), encoding="utf-8")
        browser = play.chromium.launch(executable_path=os.environ.get("HAENV_CHROME"))
        width, height = SIZES[size]
        page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
        page.on("pageerror", lambda error: thrown.append(str(error)))
        page.on("console", lambda message: message.type == "error" and thrown.append(message.text))
        page.goto(path.as_uri())
        found = page.evaluate(f"async language => {{ {LOOK} {WALKS[name]} return found; }}", language)
        browser.close()
    return found | ({"thrown": thrown} if thrown else {})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--folder", type=Path, default=HERE, help="where the built pages are")
    parser.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    args = parser.parse_args(argv)
    folder, wrong = str(args.folder.resolve()), 0
    if args.selftest:
        jobs = [(folder, name, size, "en", (old, new)) for name, size, old, new in FAULTS.values()]
    else:
        jobs = [(folder, name, size, language, None) for name in WALKS for size in SIZES for language in ("en", "zh")]
    with ProcessPoolExecutor(args.jobs) as pool:
        for job, kind, found in zip(jobs, FAULTS if args.selftest else [""] * len(jobs), pool.map(walk, jobs)):
            if args.selftest:
                print(f"{'found' if kind in found else 'MISSED'}: {kind}")
                wrong += kind not in found
                continue
            for name, rows in found.items():
                wrong += len(rows)
                print(f"{job[1]} {job[2]} {job[3]}: {len(rows)} × {name}\n    " + "\n    ".join(dict.fromkeys(rows[:40])))
    if not wrong:
        print("every fault was found" if args.selftest else f"both pages hold at {len(SIZES)} sizes in two languages")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
