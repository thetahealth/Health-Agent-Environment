#!/usr/bin/env python
"""Put the generator `gen.mjs` and what it needs into `_patient.html` and write `patient.html`, the page that builds a patient.

    python web/demo/build_patient.py            # -> web/demo/patient.html (generated, do not hand-edit)
    python web/demo/build_patient.py --check    # exit 1 when patient.html is not the build of its sources

`gen.mjs` is a port of the package's generator. Its constants and the random numbers of the patients are those of
`data.json`, which `page_data.py` computes with the Python code; `gen_check.mjs` compares the port with it.

SYNTHETIC patients, evaluation only, not medical advice.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import page_shell

HERE = Path(__file__).resolve().parent
TEMPLATE, GENERATOR, DATA, PAGE = HERE / "_patient.html", HERE / "gen.mjs", HERE / "data.json", HERE / "patient.html"
COMMAND = "python web/demo/build_patient.py"
#: Sets of random numbers that the page offers; the presets use the first three.
PATIENTS = 6


def data() -> dict:
    """The part of `data.json` that the generator reads."""
    source = json.loads(DATA.read_text(encoding="utf-8"))
    chosen = list(source["personas"])[:PATIENTS]
    return {"kernel": source["kernel"], "personas": {name: source["personas"][name] for name in chosen},
            "wnoise": {"consts": source["wnoise"]["consts"], "per": {name: source["wnoise"]["per"][name] for name in chosen}}}


def page() -> str:
    generator = GENERATOR.read_text(encoding="utf-8").rstrip("\n")
    if "</script" in generator or any(line.startswith("export ") for line in generator.splitlines()):
        raise SystemExit("gen.mjs goes into a plain <script>: no `export`, no closing tag")
    return page_shell.page(TEMPLATE, data(), name=PAGE.name, built_with=COMMAND, more={"/*__GEN__*/": generator})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare patient.html with its sources and write nothing")
    parser.add_argument("--out", type=Path, default=PAGE)
    args = parser.parse_args(argv)
    return page_shell.write_or_check(page(), args.out, args.check, COMMAND)


if __name__ == "__main__":
    raise SystemExit(main())
