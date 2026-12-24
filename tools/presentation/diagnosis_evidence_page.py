"""diagnosis_evidence_page.py -- write `docs/diagnosis-evidence.md` from `registry/diagnosis_checks.yaml`.

The page lists the medical facts behind the diagnosis questions of board 1.8, where each one was read, and what was
done where a source disagrees or none was found. The registry is the only place to edit.

Usage:  uv run python tools/presentation/diagnosis_evidence_page.py           # rewrite the page
        uv run python tools/presentation/diagnosis_evidence_page.py --check   # exit 1 if it is stale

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
import re
from collections import Counter

_ROOT = _repository_root(__file__)
PAGE = _ROOT / "docs" / "diagnosis-evidence.md"
TABLE = "registry/diagnosis_checks.yaml"
RESULTS = {"supported": "Supported", "contradicted": "Contradicted", "no_source": "No source found"}
OUTCOMES = {"corrected": "Corrected", "design": "Property of the cases", "kept": "Kept", "open": "Open"}


def load() -> dict:
    from haenv.resources.regpath import registry_path
    from haenv.resources.yamlcache import load_yaml
    return load_yaml(registry_path("diagnosis_checks.yaml"))


def rows(doc: dict) -> list[dict]:
    return [f for part in ("conditions", "excluded") for facts in doc[part].values() for f in facts] + list(doc["other_values"])


def asked() -> set[str]:
    """The conditions among the expected answers of the published diagnosis questions."""
    from tempfile import TemporaryDirectory

    from haenv.app.artifacts.store import load_cases
    from haenv.bench import sets
    from haenv.m2.core import components
    with TemporaryDirectory() as work:
        folder = sets.load(sets.DEFAULT).unpack(work, ["diagnosis"])["diagnosis"].parent
        cases = load_cases(next(folder.glob("results/*/*/*/cases.jsonl")))
    return {cid for raw in cases.values() for cid in components(raw.adjudication["ddx"]["spec_id"])}


def _line(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|").replace("*", "\\*").replace("_", "\\_").replace("<", "&lt;")


def _short(citation: str) -> str:
    """Who and when: the first author or the publisher, with the guideline number or the year."""
    who = re.split(r"[.,:(]| et al", citation, maxsplit=1)[0].strip()
    who = re.sub(r"\s+[A-Z]{1,3}$", "", who)                             # the initials after a surname
    number = re.search(r"\b(?:NG|CG|QS)\d+\b", citation)
    year = re.findall(r"\b(?:19|20)\d\d\b", citation)
    return " ".join(x for x in (who, number[0] if number and number[0] not in who else "", year[0] if year and not number else "") if x)


def _table(facts: list[dict], sources: dict) -> list[str]:
    out = ["| Fact | Check | Read in |", "| --- | --- | --- |"]
    for f in facts:
        check = RESULTS[f["result"]]
        if f.get("resolution"):
            check += f". **{OUTCOMES[f['resolution']]}:** {_line(f['action'])}"
        read = "; ".join(f"[{_line(_short(sources[s['source']]['citation']))}]({sources[s['source']]['url']}), {_line(s['locator'])}" for s in f["sources"])
        out.append(f"| {_line(f['fact'])} | {check} | {read} |")
    return out


def page() -> str:
    from haenv.i18n.text import render
    from haenv.world.overlay import condition_registry
    doc, names = load(), condition_registry()
    all_rows, sources = rows(doc), doc["sources"]
    n, done = Counter(f["result"] for f in all_rows), Counter(f["resolution"] for f in all_rows if f.get("resolution"))
    on_board = asked()
    others = [cid for cid in doc["conditions"] if cid not in on_board]
    about_board = len(all_rows) - sum(len(doc["conditions"][cid]) for cid in others)

    def name(cid: str) -> str:
        text = render(names[cid]["diagnosis"], "en")
        return text[:1].upper() + text[1:]
    out = [
        "# Evidence behind the diagnosis questions",
        "",
        "<!-- Generated from registry/diagnosis_checks.yaml by tools/presentation/diagnosis_evidence_page.py; do not edit. -->",
        "",
        f"On {doc['checked_on']} AI models compared {len(all_rows)} medical facts about {len(doc['conditions'])} conditions with {len(sources)} guidelines,",
        "reviews and studies. No clinician has signed off the check.",
        "",
        f"{len(on_board & set(doc['conditions']))} of the conditions are expected answers of the diagnosis questions in",
        f"[board 1.8](../benchmarks/sets/board-1.8), and {about_board} of the facts concern those questions. The other {len(others)} conditions",
        "are not asked there; their headings say so.",
        "",
        f"- **{n['supported']} facts are supported** by the source named beside them.",
        f"- **{n['contradicted']} facts were contradicted** by a source, and for **{n['no_source']}** no source was found.",
        f"- Of these {n['contradicted'] + n['no_source']}, {done['corrected']} were corrected before the question set was frozen, "
        f"{done['design']} are stated as properties of the cases,",
        f"  {done['kept']} were kept for the reason given, and {done['open']} stay open.",
        "",
        "A *deciding* (confirmatory) result confirms the diagnosis or excludes its closest rival. A *supporting* result fits it",
        "and does not decide it. A *screening* result is measured at the first visit and shown there. *Share* is the share of",
        "patients with the condition in whom the result is abnormal.",
        "",
        f"The sources and the quoted passages are in [`{TABLE}`](../{TABLE}).",
        "Synthetic data for evaluation only, not medical advice.",
    ]
    for cid, facts in doc["conditions"].items():
        out += ["", f"## {_line(name(cid))}", "", f"`{cid}`" + (" · not on the board" if cid in others else ""), "",
                *_table(facts, sources)]
    out += ["", "## Questions where the suspected condition is absent", "",
            "Some questions show a negative result of the deciding test. The expected answer is then that the suspected condition is not confirmed."]
    for cid, facts in doc["excluded"].items():
        out += ["", f"### {_line(name(cid))} excluded", "", *_table(facts, sources)]
    out += ["", "## Other abnormal values in the questions", "", *_table(doc["other_values"], sources)]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="compare with the checked-in page and write nothing")
    args = ap.parse_args(argv)
    text = page()
    if args.check:
        if not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != text:
            print(f"{PAGE.relative_to(_ROOT)} is stale; run: uv run python tools/presentation/diagnosis_evidence_page.py")
            return 1
        return 0
    PAGE.write_text(text, encoding="utf-8")
    print(f"wrote {PAGE.relative_to(_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
