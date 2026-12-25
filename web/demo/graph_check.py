#!/usr/bin/env python3
"""Open `graph.html` in Chromium and go through everything it can show.

Every entry, area and guideline question is chosen in turn, at the size of a desktop, a laptop, a tablet and a phone, in
English and Chinese. A view fails when

- the page throws, or the panel shows `undefined`, `null` or `NaN`;
- the page is wider than the window, or something in the panel sticks out of it;
- a name in the map leaves the map, covers another name, or lies under the search field, the legend or a button;
- an entry is linked to something that the picture leaves out, or the panel does not name it;
- a control is less than 40 px high on a phone.

The search and "Explain findings" run in the browser, so their answers are compared with those of `haenv.graph`.

    python web/demo/graph_check.py
    python web/demo/graph_check.py --selftest      # each kind of fault is put into the page and has to be found

Needs `playwright` and a Chromium; `HAENV_CHROME` points at a browser, otherwise the one of Playwright is used.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import sys

from page_check import SIZES

from haenv.graph import load

PAGE = Path(__file__).resolve().parent / "graph.html"

#: Go through all views of the page as it stands and return what is wrong, at most a few examples of each kind.
WALK = r"""
language => {
  document.querySelector(`[data-lang=${language}]`).click();
  const found = {}, say = (kind, where, what) => { (found[kind] = found[kind] || []).push(`${where}: ${what}`); };
  const views = ["", ...Object.keys(E), ...Object.keys(D.groups).map(g => "area=" + g), "differ", ...Object.keys(D.differ).map(d => "differ=" + d), ...ASK.map(a => a[1])];
  const edge = document.documentElement.clientWidth, small = edge <= 860;
  for (const view of views) {
    history.replaceState(null, "", "#" + view); show();
    const where = view || "start", [W, H] = box(), [mx, my] = middle(), boxes = pic.boxes.map(b => [mx + b.x - b.w / 2, my + b.y - b.h / 2, mx + b.x + b.w / 2, my + b.y + b.h / 2, b.lines.join(" ")]);
    for (const b of boxes) if (b[0] < 0 || b[1] < 0 || b[2] > W || b[3] > H) say("outside", where, b[4]);
    boxes.forEach((a, i) => boxes.slice(i + 1).forEach(b => { if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 1 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 1) say("covered", where, `${a[4]} / ${b[4]}`); }));
    for (const n of document.querySelectorAll(".find input, .legend, .zoom button")) {
      const m = svg.getBoundingClientRect(), r = n.getBoundingClientRect(), c = [r.left - m.left, r.top - m.top, r.right - m.left, r.bottom - m.top];
      for (const a of boxes) if (r.width && Math.min(a[2], c[2]) - Math.max(a[0], c[0]) > 1 && Math.min(a[3], c[3]) - Math.max(a[1], c[1]) > 1) say("under a control", where, a[4]);
    }
    const panel = document.getElementById("body"), text = panel.innerText;
    if (/\bundefined\b|\bnull\b|\bNaN\b|\[object/.test(text)) say("broken text", where, text.match(/.{0,30}(undefined|null|NaN|\[object).{0,20}/)[0]);
    if (document.documentElement.scrollWidth > edge) say("wide page", where, document.documentElement.scrollWidth);
    if (panel.scrollWidth > panel.clientWidth + 1) say("sticks out", where, panel.scrollWidth);
    if (small) for (const n of document.querySelectorAll("button:not(.name), input, nav a")) { const r = n.getBoundingClientRect(); if (r.width && r.height < 39.5) { say("small control", where, n.textContent.slice(0, 40) || n.tagName); break; } }
    const id = view.startsWith("differ=") ? "differ:" + view.slice(7) : view;
    if (NEAR[id]) for (const o of NEAR[id]) {
      if (!(o in pic.dots)) say("left out", where, o);
      if (!E[o] || !E[view] || AROUND[view].some(l => (l[0] === o || l[2] === o) && (l[2] === view || !D.follows.includes(l[1])))) if (!text.includes(name(o))) say("not in the panel", where, o);
    }
  }
  return Object.fromEntries(Object.entries(found).map(([kind, rows]) => [kind, [rows.length, rows.slice(0, 4)]]));
}
"""
#: A kind of fault -> the size it is looked for at, and the piece of the page that is changed to cause it.
FAULTS = {
    "outside": ("desktop", "Math.max(a - lo, Math.min(z - hi, v))", "v"),
    "covered": ("desktop", "Math.max(gap, Math.min(54, 270 / (half - 1)))", "8"),
    "under a control": ("desktop", "top = 64", "top = 0"),
    "broken text": ("desktop", "say = pair => pair[L] || pair[0]", "say = pair => String(pair[2])"),
    "wide page": ("desktop", "<main>", '<div style="width:3000px">.</div><main>'),
    "sticks out": ("desktop", "h1{font-size:23px;", "h1{font-size:23px;width:900px;"),
    "left out": ("desktop", ".slice(0, 2 * room)", ".slice(0, 2)"),
    "not in the panel": ("desktop", "for (const relation in D.relations)", "for (const relation in {})"),
    "small control": ("phone", ".back,.chip{min-height:40px}", ""),
}


def _python(graph) -> tuple[dict, dict]:
    """What the package answers: search by every name and word, and what explains the findings of every condition."""
    asked = {word for entry in graph.entries.values() for word in (entry.name, entry.zh, *entry.also, *entry.find_by)}
    asked |= {word[:4] for word in asked} | {"ferritin low", "iron", "statin", "hypo thyroid", "UTI", "b12", "血糖"}
    conditions = graph.of_kind("condition")
    for one, other in zip(conditions, conditions[5:]):      # no name holds all of these words
        asked |= {f"{one.name} {other.name}", f"{one.zh}和{other.zh}", f"the {other.name.split()[-1]} of {one.name.split()[0]}"}
    cases = {}
    for place, entry in enumerate(conditions):
        other = conditions[(place * 7 + 3) % len(conditions)]
        seen = list(dict.fromkeys((*graph.names(entry.id, "shows"), *graph.names(other.id, "shows")[:3])))
        if seen:
            for known in ([], [entry.id], [other.id, "metformin"]):
                answer = graph.explain(seen, known)
                cases["|".join((",".join(seen), ",".join(known)))] = [
                    {finding: list(answer.explained.get(finding, ())) for finding in seen}, list(answer.unexplained),
                    [[key, list(hits)] for key, hits in answer.candidates]]
    return {word: [entry.id for entry in graph.search(word)] for word in sorted(asked)}, cases


#: Searches and explanations of the page that are not those of the package.
SEARCHES = "asked => Object.keys(asked).filter(q => search(q).join() !== asked[q].join())"
EXPLAINS = """cases => Object.keys(cases).filter(key => {
    const [seen, known] = key.split("|").map(s => s ? s.split(",") : []), r = explain(seen, known);
    return JSON.stringify([r.by, r.rest, r.covers]) !== JSON.stringify(cases[key]); })"""


def walk(job: tuple[str, str, str, tuple[str, str] | None, bool]) -> tuple[dict, list[str], int, int]:
    """Go through the page at one size: what is wrong by kind, what differs from the package, how much was compared."""
    from playwright.sync_api import sync_playwright

    path, size, language, fault, compare = job
    source, other, asked, cases = Path(path).read_text(encoding="utf-8"), [], {}, {}
    if fault:
        assert source.count(fault[0]) == 1, (source.count(fault[0]), fault[0])
        source = source.replace(*fault)
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=os.environ.get("HAENV_CHROME"))
        width, height = SIZES[size]
        page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
        page.on("pageerror", lambda error: other.append(str(error)))
        page.set_content(source)
        found = page.evaluate(WALK, language)
        if compare:
            asked, cases = _python(load())
            other += [f"search for {word!r} is not that of the package" for word in page.evaluate(SEARCHES, asked)[:5]]
            other += [f"explaining {key!r} is not that of the package" for key in page.evaluate(EXPLAINS, cases)[:5]]
        browser.close()
    return found, other, len(asked), len(cases)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--page", type=Path, default=PAGE)
    parser.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    args = parser.parse_args(argv)
    path, wrong = str(args.page.resolve()), 0
    if args.selftest:
        jobs = [(path, size, "en", (old, new), False) for size, old, new in FAULTS.values()]
    else:
        jobs = [(path, size, language, None, size == "desktop") for size in SIZES for language in ("en", "zh")]
    with ProcessPoolExecutor(args.jobs) as pool:
        for job, kind, (found, other, asked, cases) in zip(jobs, FAULTS if args.selftest else [""] * len(jobs), pool.map(walk, jobs)):
            if args.selftest:
                print(f"{'found' if kind in found else 'MISSED'}: {kind}")
                wrong += kind not in found
                continue
            for name, (count, rows) in found.items():
                print(f"{job[1]} {job[2]}: {count} × {name}\n    " + "\n    ".join(rows))
            print("\n".join(other) or f"{job[1]} {job[2]}: " + (f"{asked} searches and {cases} explanations agree with the package" if asked else "every view gone through"))
            wrong += len(found) + len(other)
    if not wrong:
        print("every fault was found" if args.selftest else f"every view holds at {len(SIZES)} sizes in two languages")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
