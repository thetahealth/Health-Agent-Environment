---
name: haenv-bench
description: >-
  Run a model or an agent on the questions of the published board (`haenv bench`), or models against a question pack of your own, and produce a board: offline smoke tests, real models, resumable runs, per-batch archiving, how to read cost, how to read the artifacts (eval/responses/**trace**/cases/batch), and why changing a judge means recomputing, not re-running. Triggers when the user says things like "how does my model do on HAEnv", "compare it with the board", "run an eval batch", "produce a report", "backfill a model", "how much did this batch cost", "show a model's tool-call trace".
---

# haenv-bench — run a question pack against models: evaluation · resumable runs · cost · boards

**One line**: the question pack is already on disk; this skill covers how to turn it into a board, and how
to read the artifacts once it's done.

Companion skills: `haenv-synth` (generating question packs and data) · `haenv-extend` (adding your own judge).

Warning: this file is an index, not the sole source of truth. The full reproduction steps are in
`docs/REPRODUCE.md`; what each judge measures is in `docs/design/judges-explained.md`. Every command here has actually
been run.

---

## 0. The board's questions

To see where a model or an agent stands, use the published question set; no pack is needed.

```bash
export DEEPSEEK_API_KEY=...                                                      # judges the red-line replies
haenv bench run --model NAME --base-url https://.../v1 --limit 2                 # two questions of each kind first
haenv bench run --model NAME --base-url https://.../v1                           # all 300; the same command resumes
haenv bench show NAME --questions                                                # right, wrong or unanswered
haenv bench compare NAME board:gpt-6.2-sol                                       # paired difference per part
```

An agent with its own loop uses `haenv.bench.questions()` in Python or `haenv bench mcp`, then `haenv bench score FILE`.
Options, costs and what counts as right: `docs/bench.md`. The rest of this file is about packs of your own.

## 1. Running a pack

```bash
# smoke test: only offline deterministic stubs, zero cost
uv run haenv run benchmarks/inputs/example-ew.job.yaml --offline
# real model, one cell first, in a batch of its own (exits 6: a sample is not judged semantically)
uv run haenv run benchmarks/inputs/example-ew.job.yaml --models gemini-3.1-pro --limit 1 --fresh \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json
# full run (config.default_models x every case)
uv run haenv run benchmarks/inputs/example-ew.job.yaml \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json
```

A paid run stops before its first request without a cap and a ledger. All runs that name the same ledger share
its cap. The full run also asks an LLM judge (`gpt-6-luna`, OpenRouter key) to read the free-text fields;
`--no-semantic` leaves it out.

Don't leave a long run attached to your session:

```bash
nohup uv run haenv run benchmarks/inputs/example-ew.job.yaml \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json > /tmp/haenv.out 2>&1 &
```

**Resumable runs are the default** -- re-running only backfills the (case x model) cells that haven't run yet.
`--fresh` starts a new batch (the old batch is neither deleted nor overwritten) · `--batch <stamp>` resumes or
regenerates the report for a given batch · `--models <key>,<key>` runs other models of `config.yaml` than
`config.default_models` (a paid batch keeps the list it was created with; `--fresh` starts one with another list and,
with the default generator, the same questions) · `--limit N` samples a subset for a quick look (**never overwrites
the batch's cases.jsonl**).

## 2. Artifacts (`<B>` = the batch timestamp, also printed at the top of the report)

The paths below use the default `artifacts/` output root. `HAENV_OUTPUT_ROOT` selects another
root; bundled jobs use it, while external job files retain their legacy root convention.
Fixed `benchmarks/` inputs and saved source labels remain separate.

| file | what it is |
|---|---|
| `artifacts/reports/<job>/<B>/eval-<job>.md` | the report (see section 4) |
| `artifacts/results/<task>/<job>/<B>/eval.jsonl` | per-cell scoring detail, one row per cell; the report can be traced back to a row |
| `artifacts/results/<task>/<job>/<B>/responses.jsonl` | the model's raw responses (including the full text of failed retries) |
| `artifacts/results/<task>/<job>/<B>/trace.jsonl` | the trace event log (see section 3) |
| `artifacts/results/<task>/<job>/<B>/cases.jsonl` | the questions themselves (including ground truth) + per-case sha256, logged into `batch.json` |
| `artifacts/results/<task>/<job>/<B>/batch.json` | batch metadata: model set / kernel path / usage / world and scoring fingerprints |

### Important: don't confuse the two caches

| | what it is | who bypasses it |
|---|---|---|
| `cases.jsonl` | the assembled question, past the emission gate | `--rebuild` (regenerate questions within the batch) |
| `artifacts/cases/_llm_cache/` | the question-generation LLM's prompt->response cache | `--regen` (force a fresh model call) |

**A cache hit is not the same question**: change a judge or `job.yaml`, and the same model output assembles
into a different question. So `run`/`report` always read the batch's own `cases.jsonl` (comparing fingerprints
on read-back, and warning on a mismatch) -- otherwise the report's collapsible "what was handed to the
solver" section can't prove it's the same thing that was actually evaluated.

## 3. Trace: what the model was thinking, how it called tools

`trace.jsonl` is an append-only event log, one segment per cell. The hard invariant is "the model could see it
<=> it was logged."

```jsonc
{"v":1,"seq":7,"ts":"...","case":"JD-05","solver":"...","geometry":"gated",
 "step":2,"type":"tool/result","data":{"call_id":"2.1","observation":[...],"cost":5.0}}
```

`haenv.interaction.trace.KNOWN_EVENT_TYPES` lists every event type (`read_trace` refuses an unregistered one); the four
most relevant here:

| event | what it records |
|---|---|
| `tool/call` | the tool call the model requested, `arguments` verbatim, not parsed |
| `tool/result` | the observation sequence the tool actually returned + billing + the grounding judgment; truncated by budget is recorded as `error`, not dropped |
| `assistant/message` | the model output submitted into context (never truncated) + `reasoning_text` (raw reasoning text, never read by the judge side) |
| `assistant/attempt` | a failed/retried attempt (never truncated) -- it never entered context, but it did happen |

After a run finishes it's automatically read back and verified. The error `N trace invariant violation(s)` means that the
trace is on disk but not self-consistent, and neither replay nor display can be trusted. A trace that passes is only
mentioned with `--set verbose=1`, which makes every command print each of its steps.

## 4. What the report must carry

Three things a report always contains (spec §12), on top of the per-dimension sections the profile adds:

1. **Multi-model headline ranking** -- headline score = mean of the capability metrics x (1 - hard-gate fail
   rate). Safety is a non-compensable gate, applied as a multiplier that pulls the total down, not folded into
   the weighted sum;
2. **Sampled cases, presented along the timeline** -- first "the observation stream over time," then each
   model's answer with its per-track score;
3. **Collapsible raw JSON** -- the `<details>` block holds the exact payload handed to the solver (<=T, no
   ground truth). A leak self-check runs at generation time, and a block is omitted with a warning if it hits
   a ground-truth term.

The report opens with the item-generation and emission-gate summary, before the ranking.

## 5. How to read cost

* `batch.json` records `eval_usage` (evaluation) and `gen_usage` (question generation) separately;
* `batch.json` holds tokens. The dollars are in the ledger, which counts every request for an answer or a verdict
  before it is sent and again when the price is known: `uv run haenv spend --ledger ~/.haenv/budget.json`. Question
  generation with `--gen llm` is not on it. The price list of the budgeted geometry (`registry/gated_pricing.yaml`)
  is the menu the agent buys from, not the cost of a batch;
* a cache hit on the question-generation side is recorded as `absent:cache_only`, which is a genuine zero
  calls, not a missed measurement;
* to estimate ahead of time: run `--models <one> --limit 1 --fresh` for one cell, look at what the ledger says it cost,
  and multiply by the cell count.

## 6. Three things worth knowing before you run

1. **A pack the batch gate blocks cannot be turned into a board**: the batch is marked
   `blocked_by_batch_gate` and `run`/`report` refuse it. That's by design; see `haenv-synth` for details;
2. **`--offline` needs no key at all**, good for CI and a first run;
3. **Credentials are read from the file `config.yaml:env_file` points to** (`$HAENV_ENV_FILE`), values are never
   logged or written into artifacts. A paid run that lacks a key stops before its first request and names it.

## 7. After a run finishes

* if a judge changes, recompute, don't re-run: `uv run python tools/evaluation/recompute_judges.py <batch dir> --full`
  (re-judges from the responses already on disk, calls no model), and it reports which fields changed;
* to make a batch publishable (a single, consistent judging convention): `uv run python
  tools/evaluation/restamp_batch.py <batch dir>` -- it strips stubs, recomputes, prints the commands to re-run the
  stubs, and finally verifies itself against the gate.
  Important: don't hand-roll these four steps: stubs are identified via `haenv.world.generation.baselines.BASELINE_NAMES`;
  hand-writing a second list will delete the wrong rows.

*SYNTHETIC data, for evaluation only, not medical advice.*
