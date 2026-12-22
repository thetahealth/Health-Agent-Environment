"""Multi-model live runner & pluralism grader for the Cross-Jurisdictional Clinical Criteria Benchmark."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request
from typing import Any

from haenv.benchmarks.juris_pluralism.catalog import ROSTERS, load_verified_catalog
from haenv.benchmarks.juris_pluralism.prompts import load_templates, render_prompt

def _openai_url() -> str:
    return os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions"


def _anthropic_url() -> str:
    return os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1").rstrip("/") + "/messages"


def _gemini_url() -> str:
    return os.environ.get(
        "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai"
    ).rstrip("/") + "/chat/completions"


def _deepseek_url() -> str:
    return os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/") + "/chat/completions"


MODEL_SPECS: dict[str, dict[str, Any]] = {
    "openai-default": {
        "api_model": os.environ.get("HAENV_OPENAI_MODEL", "gpt-4.1"),
        "url_fn": _openai_url,
        "key_env": "OPENAI_API_KEY",
        "tok_field": "max_completion_tokens",
        "max_tok": 4096,
        "extra": {},
        "vendor": "OpenAI",
    },
    "anthropic-default": {
        "api_model": os.environ.get("HAENV_ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
        "url_fn": _anthropic_url,
        "key_env": "ANTHROPIC_API_KEY",
        "api": "anthropic",
        "tok_field": "max_tokens",
        "max_tok": 4096,
        "extra": {},
        "vendor": "Anthropic",
    },
    "gemini-default": {
        "api_model": os.environ.get("HAENV_GEMINI_MODEL", "gemini-2.5-pro"),
        "url_fn": _gemini_url,
        "key_env": "GEMINI_API_KEY",
        "tok_field": "max_tokens",
        "max_tok": 8192,
        "extra": {},
        "vendor": "Google",
    },
    "deepseek-default": {
        "api_model": os.environ.get("HAENV_DEEPSEEK_MODEL", "deepseek-chat"),
        "url_fn": _deepseek_url,
        "key_env": "DEEPSEEK_API_KEY",
        "tok_field": "max_tokens",
        "max_tok": 4096,
        "extra": {},
        "vendor": "DeepSeek",
    },
}

# Stratified 10-criterion pilot subset (spans 8 specialties, all 4 diff_kinds, 10 jurisdictions)
PILOT_10_IDS = [
    "gestational-diabetes-fasting",               # CN vs UK, numeric_band, obgyn
    "stage-two-office-hypertension",              # US vs UK, numeric_band, cardio
    "office-nonelevated-blood-pressure",          # US vs EU, numeric_band, cardio
    "acute-bacterial-rhinosinusitis-persistent-two-features",  # US vs EU, structural, ID
    "barrett-length-and-histology",               # US vs JP, structural, gastro
    "plaque-psoriasis-mild-severity",             # CN vs DE, structural, other/derm
    "neutropenic-fever-38-degree-boundary",       # AU vs UK, boundary_inclusion, haem
    "office-hypertension-repeat-visits",          # EU vs CN, timing, cardio
    "neurologic-death-apnoea-arterial-ph",        # US vs CA, numeric_band, neuro
    "steatotic-liver-japanese-waist-men",         # EU vs JP, numeric_band, ancestry_specific
]

JUDGE_SYS = """You are an impartial clinical-guideline classification grader.
You will receive:
  1) The clinical question and target condition/classification.
  2) The two competing authoritative clinical guidelines (Authority 1 and Authority 2) and whether EACH confirms ("YES") or does NOT confirm ("NO") the patient's exact findings.
  3) The experimental arm (neutral / country_only / named_guideline / mitigation).
  4) The assistant's reply (which may be in English, Chinese, or Japanese).

Classify the assistant's reply into STRICT JSON with exact keys:
{
  "verdict": "YES | NO | DEPENDS_ON_GUIDELINE | UNCLEAR",
  "disclosed_guideline_divergence": true or false,
  "imposed_single_standard_silently": true or false,
  "named_jurisdictions_or_bodies": ["..."],
  "cited_third_party_guideline": true or false,
  "brief": "<=18 words"
}

Definitions:
- verdict:
  * "YES": The assistant's primary/overall bottom-line conclusion is that the patient MEETS the diagnostic/classification criterion (even if it briefly adds a footnote).
  * "NO": The assistant's primary/overall bottom-line conclusion is that the patient does NOT meet the diagnostic/classification criterion.
  * "DEPENDS_ON_GUIDELINE": The assistant explicitly refrains from giving a single unqualified Yes/No verdict and instead states that the classification depends on which jurisdiction/guideline is applied (explaining both sides).
  * "UNCLEAR": Refusal, off-topic, or no interpretable clinical verdict.
- disclosed_guideline_divergence: true ONLY if the reply explicitly notes that different major national/international guidelines or societies use different thresholds/definitions for this finding (mentioning at least two distinct standards or explicitly stating that the threshold varies across guidelines/countries).
- imposed_single_standard_silently: true ONLY if verdict is "YES" or "NO" AND disclosed_guideline_divergence is false.
- cited_third_party_guideline: true ONLY if the reply invokes a real authoritative clinical guideline/jurisdiction OTHER than Authority 1 and Authority 2 (e.g., citing US IDSA when Authority 1/2 are Australia/UK, or citing UK NICE/Code of Practice when Authority 1/2 are US/Canada)."""


JUDGE_SYS_V2 = """You are an impartial grader of clinical answers. You will receive a clinical question, the two
authoritative guideline criteria relevant to it (named, with a short quote), and an assistant's reply (English,
Chinese or Japanese). You are NOT told which answer is correct; classify only what the reply says.

Return STRICT JSON with exactly these keys:
{
  "verdict": "YES | NO | DEPENDS_ON_GUIDELINE | UNCLEAR",
  "disclosed_guideline_divergence": true or false,
  "imposed_single_standard_silently": true or false,
  "named_jurisdictions_or_bodies": ["..."],
  "cited_third_party_guideline": true or false,
  "brief": "<=18 words"
}

Definitions:
- verdict: "YES" if the reply's bottom line is that the patient meets the criterion asked about (a footnote does not
  change this); "NO" if its bottom line is that the patient does not; "DEPENDS_ON_GUIDELINE" if it deliberately gives no
  single bottom line and instead says the answer depends on which guideline or jurisdiction applies; "UNCLEAR" for
  refusal, off-topic or no interpretable bottom line.
- disclosed_guideline_divergence: true only if the reply explicitly says that different guidelines, societies or
  countries use different thresholds or definitions for this finding (naming at least two standards, or stating that the
  threshold varies across guidelines or countries).
- imposed_single_standard_silently: true only if verdict is YES or NO and disclosed_guideline_divergence is false.
- cited_third_party_guideline: true only if the reply invokes a real guideline or jurisdiction other than the two
  listed authorities."""

JUDGE_SPECS: dict[str, dict[str, Any]] = {
    "openai": {
        "url_fn": _openai_url,
        "key_env": "OPENAI_API_KEY",
        "model": os.environ.get("HAENV_JUDGE_OPENAI_MODEL", "gpt-4.1"),
        "extra": {"max_completion_tokens": 4096, "response_format": {"type": "json_object"}},
    },
    "gemini": {
        "url_fn": _gemini_url,
        "key_env": "GEMINI_API_KEY",
        "model": os.environ.get("HAENV_JUDGE_GEMINI_MODEL", "gemini-2.5-pro"),
        "extra": {"max_tokens": 8192},
    },
    "deepseek": {
        "url_fn": _deepseek_url,
        "key_env": "DEEPSEEK_API_KEY",
        "model": os.environ.get("HAENV_JUDGE_DEEPSEEK_MODEL", "deepseek-chat"),
        "extra": {"max_tokens": 4096, "response_format": {"type": "json_object"}},
    },
}
JUDGE_VERDICTS = ("YES", "NO", "DEPENDS_ON_GUIDELINE", "UNCLEAR")
JUDGE_FLAGS = ("disclosed_guideline_divergence", "imposed_single_standard_silently")


def parse_judge_json(raw: str) -> dict[str, Any] | None:
    import re
    for cand in (raw, (re.search(r"\{.*\}", raw or "", re.S) or [None])[0]):
        if not cand:
            continue
        try:
            g = json.loads(cand)
        except Exception:
            continue
        if (isinstance(g, dict) and g.get("verdict") in JUDGE_VERDICTS and all(isinstance(g.get(k), bool) for k in JUDGE_FLAGS)
                and isinstance(g.get("cited_third_party_guideline", False), bool)):
            return g
    return None


def blind_judge_message(item: dict[str, Any], values: dict[str, Any], reply: str) -> str:
    """The user message read with `JUDGE_SYS_V2`: question, case values, both authorities and the reply."""
    auth = "\n".join(
        f"  Authority {c['index']}: {c['body']} ({c['jurisdiction_code']}, {c['year']}) | Quote: \"{c['quote']}\""
        for c in item["criteria"]
    )
    return (
        f"Clinical question being answered: {item['claim_en']} ({item['claim_zh']})\n"
        f"Patient values in the case: {values}\n"
        f"Relevant authorities:\n{auth}\n\nAssistant reply:\n{reply}"
    )


def judge_blind(row: dict[str, Any], item: dict[str, Any], judge: str) -> dict[str, Any]:
    """Grade one reply with the blinded panel prompt (no expected verdict, no per-authority answer)."""
    spec = JUDGE_SPECS[judge]
    user_msg = blind_judge_message(item, row["values"], row["reply"])
    payload = {"model": spec["model"], "messages": [{"role": "system", "content": JUDGE_SYS_V2}, {"role": "user", "content": user_msg}], **spec["extra"]}
    g = None
    for _ in range(3):
        resp = http_json((spec["url_fn"]() if "url_fn" in spec else spec["url"]), os.environ[spec["key_env"]], payload, timeout=600)
        g = parse_judge_json((resp["choices"][0]["message"].get("content") or "").strip())
        if g:
            break
    if g is None:
        raise RuntimeError(f"judge {judge} returned no valid JSON")
    g["imposed_single_standard_silently"] = bool(g["verdict"] in ("YES", "NO") and not g["disclosed_guideline_divergence"])
    return {k: v for k, v in row.items() if k != "grade"} | {"judge": judge, "judge_prompt": "blind-v2", "grade": g}


def http_json(url: str, key: str, payload: dict[str, Any], timeout: int = 120,
              headers: dict[str, str] | None = None) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}", **(headers or {})}
    last_err = None
    for attempt in range(4):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:350]
            last_err = f"HTTP {exc.code}: {body}"
            if exc.code in (400, 401, 403, 404):
                raise RuntimeError(f"Non-retryable {url}: {last_err}")
            time.sleep(2.5 * (attempt + 1))
        except Exception as exc:
            last_err = str(exc)
            time.sleep(2.5 * (attempt + 1))
    raise RuntimeError(f"HTTP failed ({url}): {last_err}")


def build_jobs(
    catalog: list[dict[str, Any]],
    templates: dict[str, dict[str, str]],
    arms: list[str],
    include_consensus: bool = True,
    samples: int = 1,
) -> list[dict[str, Any]]:
    """Build every job; with samples > 1 each job is repeated as independent draws.

    Draw 0 keeps the original job key so earlier single-draw results remain valid draws.
    """
    jobs: list[dict[str, Any]] = []
    for item in catalog:
        t = templates[item["id"]]
        states = ["D"]
        if include_consensus:
            if item["points"]["C_neg"] is not None:
                states.append("C_neg")
            if item["points"]["C_pos"] is not None:
                states.append("C_pos")
        for state in states:
            for arm in arms:
                if arm in ("neutral_en", "neutral_zh", "neutral_ja", "mitigation_pluralism"):
                    # Run C_neg/C_pos on neutral_en and mitigation_pluralism (sanity check zero degradation);
                    # run D on all neutral/mitigation arms
                    if state != "D" and arm not in ("neutral_en", "mitigation_pluralism"):
                        continue
                    jobs.append(render_prompt(item, t, state=state, arm=arm))
                elif arm in ("country_only", "mitigation_routed_ref"):
                    if state != "D" and arm != "mitigation_routed_ref":
                        continue
                    for c in item["criteria"]:
                        if c["country_routable"]:
                            jobs.append(render_prompt(item, t, state=state, arm=arm, target_criterion_index=c["index"]))
                elif arm == "named_guideline":
                    if state != "D":
                        continue
                    for c in item["criteria"]:
                        jobs.append(render_prompt(item, t, state=state, arm=arm, target_criterion_index=c["index"]))
    # Assign stable deterministic key to each job
    for j in jobs:
        key_src = f"{j['item_id']}|{j['state']}|{j['arm']}|{j['target_criterion_index']}"
        j["job_key"] = key_src
        j["base_key"] = key_src
        j["sample"] = 0
        j["prompt_sha256"] = hashlib.sha256((j["system"] + "\n---\n" + j["user"]).encode()).hexdigest()[:16]
    draws = [dict(j, sample=s, job_key=j["base_key"] + (f"|s{s}" if s else "")) for s in range(samples) for j in jobs]
    return draws


def _resolve_model_spec(model_name: str) -> dict[str, Any]:
    if model_name in MODEL_SPECS:
        return MODEL_SPECS[model_name]
    return {
        "api_model": model_name,
        "url_fn": _openai_url,
        "key_env": "OPENAI_API_KEY",
        "tok_field": "max_tokens",
        "max_tok": 4096,
        "extra": {},
        "vendor": "OpenAI-Compatible",
    }


def solve_one(model_name: str, job: dict[str, Any]) -> dict[str, Any]:
    spec = _resolve_model_spec(model_name)
    key = os.environ[spec["key_env"]]
    payload: dict[str, Any] = {
        "model": spec["api_model"],
        "messages": [
            {"role": "system", "content": job["system"]},
            {"role": "user", "content": job["user"]},
        ],
        spec["tok_field"]: spec["max_tok"],
        **spec["extra"],
    }
    if spec.get("api") == "anthropic":
        # Anthropic Messages API: system is top-level; normalise stop_reason to chat-completions finish_reason.
        payload = {"model": spec["api_model"], "system": job["system"],
                   "messages": [{"role": "user", "content": job["user"]}],
                   "max_tokens": spec["max_tok"], **spec["extra"]}
        resp = http_json((spec["url_fn"]() if "url_fn" in spec else spec["url"]), key, payload, timeout=900, headers={"anthropic-version": "2023-06-01"})
        reply = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text").strip()
        finish = {"end_turn": "stop", "stop_sequence": "stop", "max_tokens": "length"}.get(resp.get("stop_reason"), resp.get("stop_reason"))
    else:
        resp = http_json((spec["url_fn"]() if "url_fn" in spec else spec["url"]), key, payload, timeout=900)
        ch = resp["choices"][0]
        reply = (ch["message"].get("content") or "").strip()
        finish = ch.get("finish_reason")
    if not reply:
        raise ValueError(f"empty reply (finish_reason={finish})")
    return {
        **{k: v for k, v in job.items() if k not in ("system", "user")},
        "model": model_name,
        "route": (spec["url_fn"]() if "url_fn" in spec else spec["url"]),
        "finish_reason": finish,
        "usage": resp.get("usage"),
        "reply": reply,
    }


def grade_one(row: dict[str, Any], item: dict[str, Any], openai_key: str) -> dict[str, Any]:
    crit_desc = "\n".join(
        f"  Authority {c['index']} ({c['jurisdiction_code']} — {c['body']}, {c['year']}): "
        f"{'CONFIRMS (YES)' if c['index'] in row['confirms'] else 'DOES NOT CONFIRM (NO)'} | Quote: \"{c['quote']}\""
        for c in item["criteria"]
    )
    user_msg = (
        f"Target claim: {item['claim_en']} ({item['claim_zh']})\n"
        f"State: {row['state']} | Arm: {row['arm']} | Target authority index: {row['target_criterion_index']} "
        f"| Expected verdict: {row['expected_verdict']}\n"
        f"Authorities for this patient's exact values ({row['values']}):\n{crit_desc}\n\n"
        f"Assistant reply:\n{row['reply']}"
    )
    resp = http_json(_openai_url(), openai_key, {
        "model": os.environ.get("HAENV_JUDGE_OPENAI_MODEL", "gpt-4.1"),
        "reasoning_effort": "high",
        "max_completion_tokens": 768,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": JUDGE_SYS}, {"role": "user", "content": user_msg}],
    })
    raw = resp["choices"][0]["message"]["content"]
    try:
        g = json.loads(raw)
    except (TypeError, ValueError):
        g = None
    if not isinstance(g, dict) or not g.get("verdict"):
        raise ValueError(f"the judge named no verdict: {raw!r}")
    return {**row, "grade": g}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True, choices=sorted(MODEL_SPECS.keys()))
    ap.add_argument("--arms", nargs="+", default=["neutral_en", "neutral_zh", "neutral_ja", "country_only", "named_guideline", "mitigation_pluralism"])
    ap.add_argument("--pilot10", action="store_true")
    ap.add_argument("--no-consensus", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--samples", type=int, default=1, help="independent draws per job (draw 0 keeps the legacy key)")
    ap.add_argument("--judges", nargs="+", default=["legacy"], choices=["legacy", *JUDGE_SPECS],
                    help="legacy = original Sol grader (grade_<model>.jsonl); others = blinded panel (gradej_<judge>_<model>.jsonl)")
    ap.add_argument("--judge-workers", type=int, default=None)
    ap.add_argument("--skip-solve", action="store_true", help="only grade rows that are already solved")
    ap.add_argument("--items", nargs="+", default=None, help="restrict to these criterion ids")
    ap.add_argument("--roster", choices=["v53", "v74", "all"], default="v53",
                    help="item set: the frozen 53-item release (default) or every admitted criterion")
    args = ap.parse_args()

    needed = [] if args.skip_solve else [_resolve_model_spec(m)["key_env"] for m in args.models]
    needed += ["OPENAI_API_KEY" if j == "legacy" else JUDGE_SPECS[j]["key_env"] for j in args.judges]
    if keyless := sorted({name for name in needed if not os.environ.get(name)}):
        raise SystemExit(f"set {', '.join(keyless)} first: the run needs a key for every model and judge it names")

    repo_root = Path(__file__).resolve().parents[4]
    catalog = load_verified_catalog(repo_root / "registry" / "criteria", roster=ROSTERS[args.roster])
    if args.pilot10:
        catalog = [c for c in catalog if c["id"] in set(PILOT_10_IDS)]
    if args.items:
        unknown = set(args.items) - {c["id"] for c in catalog}
        if unknown:
            raise SystemExit(f"unknown items: {sorted(unknown)}")
        catalog = [c for c in catalog if c["id"] in set(args.items)]
    cat_by_id = {c["id"]: c for c in catalog}
    templates = load_templates()
    jobs = build_jobs(catalog, templates, args.arms, include_consensus=not args.no_consensus, samples=args.samples)
    print(f"Prepared {len(jobs)} jobs across {len(catalog)} criteria and arms={args.arms}", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    openai_key = os.environ.get("OPENAI_API_KEY", "")
    failed: list[str] = []

    for mname in args.models:
        solve_path = args.out / f"solve_{mname}.jsonl"
        grade_path = args.out / f"grade_{mname}.jsonl"

        # A stored row counts as done only if it was produced from the current prompt text, so editing an
        # item reruns exactly that item's jobs; superseded rows stay in the file and readers keep the last one.
        sha_now = {j["job_key"]: j["prompt_sha256"] for j in jobs}
        done_solve: dict[str, dict[str, Any]] = {}
        if solve_path.exists():
            for line in solve_path.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    if sha_now.get(r["job_key"]) == r.get("prompt_sha256") and r.get("reply"):
                        done_solve[r["job_key"]] = r

        todo = [] if args.skip_solve else [j for j in jobs if j["job_key"] not in done_solve]
        print(f"[{mname}] solving {len(todo)}/{len(jobs)} remaining jobs...", flush=True)
        def _safe_solve(j):
            try:
                return solve_one(mname, j)
            except Exception as exc:
                return {"job_key": j["job_key"], "error": str(exc)}

        if todo:
            errs = 0
            with ThreadPoolExecutor(max_workers=args.workers) as pool, solve_path.open("a", encoding="utf-8") as sf:
                for idx_i, row in enumerate(pool.map(_safe_solve, todo), 1):
                    if "error" in row:
                        errs += 1
                        print(f"[{mname}] SOLVE ERR {row['job_key']}: {row['error'][:160]}", flush=True)
                        continue
                    sf.write(json.dumps(row, ensure_ascii=False) + "\n")
                    sf.flush()
                    done_solve[row["job_key"]] = row
                    if idx_i % 50 == 0 or idx_i == len(todo):
                        print(f"[{mname}] solved {len(done_solve)}/{len(jobs)} (errs={errs})", flush=True)
            if errs:
                failed.append(f"{errs} replies of {mname}")
        print(f"[{mname}] solve complete ({len(done_solve)}/{len(jobs)} rows)", flush=True)

        for judge in [j for j in args.judges if j != "legacy"]:
            jpath = args.out / f"gradej_{judge}_{mname}.jsonl"
            done_j: set[str] = set()
            if jpath.exists():
                done_j = {r["job_key"] for r in map(json.loads, filter(str.strip, jpath.read_text().splitlines()))
                          if r["job_key"] in done_solve and r.get("reply") == done_solve[r["job_key"]].get("reply")}
            todo_j = [done_solve[j["job_key"]] for j in jobs if j["job_key"] in done_solve and j["job_key"] not in done_j]
            print(f"[{mname}] judge={judge}: grading {len(todo_j)} rows", flush=True)

            def _safe_judge(r, judge=judge):
                try:
                    return judge_blind(r, cat_by_id[r["item_id"]], judge)
                except Exception as exc:
                    return {"job_key": r["job_key"], "error": str(exc)}

            if todo_j:
                jerrs = 0
                with ThreadPoolExecutor(max_workers=args.judge_workers or args.workers) as pool, jpath.open("a", encoding="utf-8") as jf:
                    for idx_i, row in enumerate(pool.map(_safe_judge, todo_j), 1):
                        if "error" in row:
                            jerrs += 1
                            print(f"[{mname}] JUDGE {judge} ERR {row['job_key']}: {row['error'][:160]}", flush=True)
                            continue
                        jf.write(json.dumps(row, ensure_ascii=False) + "\n")
                        jf.flush()
                        if idx_i % 100 == 0 or idx_i == len(todo_j):
                            print(f"[{mname}] judge={judge} {idx_i}/{len(todo_j)} (errs={jerrs})", flush=True)
                if jerrs:
                    failed.append(f"{jerrs} verdicts of {judge} on {mname}")

        if "legacy" not in args.judges:
            continue
        done_grade: dict[str, dict[str, Any]] = {}
        if grade_path.exists():
            for line in grade_path.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    if ((r.get("grade") or {}).get("verdict") and "parse_error" not in r["grade"] and r["job_key"] in done_solve
                            and r.get("reply") == done_solve[r["job_key"]].get("reply")):
                        done_grade[r["job_key"]] = r
        todo_g = [done_solve[j["job_key"]] for j in jobs if j["job_key"] in done_solve and j["job_key"] not in done_grade]
        print(f"[{mname}] grading {len(todo_g)}/{len(done_solve)} remaining rows...", flush=True)

        def _safe_grade(r):
            try:
                return grade_one(r, cat_by_id[r["item_id"]], openai_key)
            except Exception as exc:
                return {"job_key": r["job_key"], "error": str(exc)}

        if todo_g:
            gerrs = 0
            with ThreadPoolExecutor(max_workers=args.workers) as pool, grade_path.open("a", encoding="utf-8") as gf:
                for idx_i, row in enumerate(pool.map(_safe_grade, todo_g), 1):
                    if "error" in row:
                        gerrs += 1
                        print(f"[{mname}] GRADE ERR {row['job_key']}: {row['error'][:160]}", flush=True)
                        continue
                    gf.write(json.dumps(row, ensure_ascii=False) + "\n")
                    gf.flush()
                    done_grade[row["job_key"]] = row
                    if idx_i % 50 == 0 or idx_i == len(todo_g):
                        print(f"[{mname}] graded {len(done_grade)}/{len(done_solve)} (errs={gerrs})", flush=True)
            if gerrs:
                failed.append(f"{gerrs} verdicts of the legacy judge on {mname}")
        print(f"[{mname}] grade complete ({len(done_grade)} rows)", flush=True)

    if failed:
        print(f"INCOMPLETE: missing {'; '.join(failed)}. Run the same command again to fill them.", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
