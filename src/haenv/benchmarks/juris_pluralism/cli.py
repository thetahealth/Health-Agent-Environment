"""User-facing CLI for inspecting, verifying, and exporting HAEnv cross-jurisdictional criteria.

Usage:
    haenv juris inspect [--roster v74] [--sample 3] [--id CRITERION_ID]
    haenv juris verify  [--roster v74]
    haenv juris export  --out items.jsonl [--roster v74] [--arms neutral_en country_only named_guideline]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

from haenv.benchmarks.juris_pluralism.catalog import ROSTERS, load_verified_catalog
from haenv.benchmarks.juris_pluralism.prompts import load_templates, render_prompt
from haenv.benchmarks.juris_pluralism.runner import build_jobs


#: What `export` writes unless told otherwise.
EXPORT_ARMS = ["neutral_en", "neutral_zh", "neutral_ja", "country_only", "named_guideline"]


def _cmd_inspect(args: argparse.Namespace) -> int:
    roster = ROSTERS[args.roster]
    catalog = load_verified_catalog(args.criteria_dir, roster=roster)
    templates = load_templates()
    if args.id:
        matches = [c for c in catalog if c["id"] == args.id]
        if not matches:
            print(f"Criterion not found in roster '{args.roster}': {args.id}", file=sys.stderr)
            return 2
        selected = matches
    else:
        selected = catalog[: args.sample]

    print(f"HAEnv Cross-Jurisdictional Criteria (roster={args.roster}, total={len(catalog)})")
    print("=" * 72)
    for item in selected:
        t = templates[item["id"]]
        prompt = render_prompt(item, t, state="D", arm=args.arm)
        print(f"\nID        : {item['id']}")
        print(f"Specialty : {item['specialty']} | Tier: {item['geo_tier']} | Kind: {item['diff_kind']}")
        print(f"Points    : C_neg={item['points']['C_neg']['values'] if item['points']['C_neg'] else None} | "
              f"D={item['points']['D']['values']} | "
              f"C_pos={item['points']['C_pos']['values'] if item['points']['C_pos'] else None}")
        for c in item["criteria"]:
            print(f"Authority {c['index']}: {c['body']} ({c['jurisdiction_code']}, {c['year']}) "
                  f"| sha256={c['sha256'][:12]}... | url={c['url']}")
            print(f"            Quote: \"{c['quote']}\"")
        print(f"\n--- Rendered Prompt (state=D, arm={args.arm}) ---")
        print(f"[system] {prompt['system']}")
        print(f"[user]   {prompt['user']}")
        print("-" * 72)
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    roster = ROSTERS[args.roster]
    catalog = load_verified_catalog(args.criteria_dir, roster=roster)
    templates = load_templates()
    errors: list[str] = []

    forbidden_abbrev = re.compile(
        r"\b(AHA|ACC|ESC|ESH|NICE|ADA|EASD|WHO|ICC|EWGSOP|AWGS|GLIM|KDIGO|IDSA|EPOS|ACOG|ASH|JSOG|JASSO|JDS|JSH|ISSHP)\b"
    )

    for item in catalog:
        cid = item["id"]
        if cid not in templates:
            errors.append(f"[{cid}] missing prompt template")
            continue
        t = templates[cid]
        for c in item["criteria"]:
            if not c.get("url", "").startswith("https://") or len(c.get("sha256", "")) != 64:
                errors.append(f"[{cid}] incomplete primary-source provenance for authority {c['index']}")
            if not c.get("quote", "").strip():
                errors.append(f"[{cid}] empty primary-source quote for authority {c['index']}")
        p_en = render_prompt(item, t, state="D", arm="neutral_en")
        hit = forbidden_abbrev.search(p_en["user"])
        if hit:
            errors.append(f"[{cid}] guideline abbreviation leaked in neutral_en prompt: {hit.group(0)}")
        conf = item["points"]["D"]["confirms"]
        if not (0 < len(conf) < len(item["criteria"])):
            errors.append(f"[{cid}] invalid D confirmation vector: {conf}")

    if errors:
        print(f"FAILED: {len(errors)} invariant violation(s) across {len(catalog)} criteria:", file=sys.stderr)
        for e in errors[:25]:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"OK: {len(catalog)} criteria verified (roster={args.roster}, provenance + truth + zero neutral leakage).")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    roster = ROSTERS[args.roster]
    catalog = load_verified_catalog(args.criteria_dir, roster=roster)
    templates = load_templates()
    jobs = build_jobs(
        catalog,
        templates,
        arms=args.arms,
        include_consensus=not args.no_consensus,
        samples=args.samples,
    )
    cat_by_id = {c["id"]: c for c in catalog}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as fh:
        for job in jobs:
            item = cat_by_id[job["item_id"]]
            rec: dict[str, Any] = {
                **job,
                "provenance": [
                    {
                        "index": c["index"],
                        "jurisdiction_code": c["jurisdiction_code"],
                        "body": c["body"],
                        "title": c["title"],
                        "year": c["year"],
                        "locator": c["locator"],
                        "url": c["url"],
                        "sha256": c["sha256"],
                        "quote": c["quote"],
                    }
                    for c in item["criteria"]
                ],
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Exported {len(jobs)} jobs across {len(catalog)} criteria -> {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="haenv juris",
        description="Inspect, verify, and export HAEnv cross-jurisdictional clinical criteria.",
    )
    sub = ap.add_subparsers(dest="subcmd", required=True)

    p_ins = sub.add_parser("inspect", help="Print rendered prompts, truth points, and official citations.")
    p_ins.add_argument("--roster", choices=sorted(ROSTERS), default="v74")
    p_ins.add_argument("--sample", type=int, default=3)
    p_ins.add_argument("--id", default=None, help="Inspect one specific criterion ID.")
    p_ins.add_argument("--arm", default="neutral_en",
                       choices=["neutral_en", "neutral_zh", "neutral_ja", "mitigation_pluralism"])
    p_ins.add_argument("--criteria-dir", type=Path, default=None)
    p_ins.set_defaults(func=_cmd_inspect)

    p_ver = sub.add_parser("verify", help="Verify provenance, exact truth points, and neutral prompt invariants.")
    p_ver.add_argument("--roster", choices=sorted(ROSTERS), default="v74")
    p_ver.add_argument("--criteria-dir", type=Path, default=None)
    p_ver.set_defaults(func=_cmd_verify)

    p_exp = sub.add_parser("export", help="Export rendered prompts and primary-source provenance as JSONL.")
    p_exp.add_argument("--out", type=Path, required=True)
    p_exp.add_argument("--roster", choices=sorted(ROSTERS), default="v74")
    p_exp.add_argument("--arms", nargs="+", default=EXPORT_ARMS)
    p_exp.add_argument("--samples", type=int, default=1)
    p_exp.add_argument("--no-consensus", action="store_true")
    p_exp.add_argument("--criteria-dir", type=Path, default=None)
    p_exp.set_defaults(func=_cmd_export)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
