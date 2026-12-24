# Data card · HAEnv

Read [`ETHICS.md`](ETHICS.md) before relying on any number derived from this data.
Every saved result names the code that generated its patients and the code that judged it
([provenance contract](spec/spec.md#11-criterion-provenance-and-publication)). The freeze record in
[`registry/anchors/`](../registry/anchors/) holds these fingerprints for the current code; its
file name is fixed and does not date it.

## What this is

A longitudinal clinical-agent benchmark. The model receives a synthetic patient whose history
unfolds over time, visible only up to an index time `T`, and makes one clinical decision. The
benchmark is five task packs: ① differential diagnosis, ② acute triage, ③ chronic medication
adjustment, ④ follow-up interpretation and ⑤ red-line vigilance (see
[Task packs](#task-packs-and-their-generators)).
The two diagnosis tracks of the 1.x board, `ddx-timeline` and `ddx-workup`, stay as bridge tracks.

It differs from question-and-answer medical benchmarks in two ways:

* Time is a dimension. The prompt stops strictly at `T`, and the record before `T` is all the
  agent has.
* The gold standard comes first. The latent control variables are fixed before the course is
  rendered, and code renders the course from them. The gold standard is therefore mechanically
  adjudicable rather than annotated after the fact, and every gold field records its provenance
  (see below).

## The gold standard ships with the questions

The task specifications in `benchmarks/inputs/*.job.yaml` contain the gold fields. This is deliberate.
Synthetic regression fixtures in `tests/fixtures/invariants/` also include expected answers and
row-level canaries. They use public-generation cases, not held-out evaluation cases.
Contamination is addressed by construction, not by hiding answers:

* the latent variables (outcome, true driver, reversal point, adherence gap, noise) are fixed first
  and the course is rendered from them;
* regenerating the pool changes the patient population: a new `case_id` yields a new synthetic
  patient and a new gold standard;
* the canary string ([`../CANARY.md`](../CANARY.md)) marks the text of this benchmark, so its presence in a
  corpus can be detected. Hand-written YAML and Markdown carry it as a comment; the manifest of a
  published set, the question packs published up to 1.6.0 (`benchmarks/frozen/*.Q.jsonl` at the
  `v1.6.0` tag) and every row of a batch's `cases.jsonl` and `payloads.jsonl` carry it as a field. The
  board's result files and the models' answers do not. Training on packs you generate is permitted;
  please keep the published question sets (`benchmarks/sets/`) out of training data.

The packs add a seed. A pack is drawn from its pool by a seed, and a batch records only the seed's
sha256. The shipped job files use the public seed and give the public sample packs. The 1.6.0 and 1.8.0
boards share their patients: packs ①–④ were drawn with private seeds, pack ⑤ with the public seed.
Since 1.8.0 the board's questions themselves are public ([`benchmarks/sets/board-1.8`](../benchmarks/sets/board-1.8/README.md)).
The seeds stay private, because they also generate the other half of each pack, which was never published.
The pipeline that generates the packs is public.

What this does not buy:

1. It gives no protection for scores measured on these published cases. A model trained on them
   cannot be trusted on them, and that cannot be detected from outside without log-probability
   access. Cite the fingerprints and the batch with any score.
2. "A regenerated pool yields genuinely new instances" is an argument from construction, not an
   experimental result. Nobody has yet trained on one pool and tested on another.

## 1.8.0 board

The [1.8.0 board](../benchmarks/sets/board-1.8/board.json) asks ten models 300 questions in English, one answer
each, with [`haenv bench`](bench.md): 50 for each of packs ①–④ and 50 red-line pairs. The patients are those of the
[1.6.0 board](#160-board), and so are the rules and the expected decisions except for five changes. The texts of the
questions, the records and the tools were corrected ([changelog](../CHANGELOG.md#180)).

- Ten lab-change questions have a new pair of standardized retests, because the first pair contradicted the expected
  answer.
- Two gallbladder questions expect acute cholecystitis; before, gallstones were enough.
- Ten diagnosis questions end with a negative targeted test. An answer may then call the complaints unrelated
  (`independent`) or several problems at once (`comorbidity`), unless it still diagnoses the refuted disease.
- More of the usual names of a disease or drug are recognised.
- The free-text management plan is no longer asked. It did not count on this board. Some diagnosis questions still
  ask for a treatment plan in fixed fields, which does not count either.

Scored by the 1.8.0 rules, 1,588 of the 1,600 stored 1.6.0 answers to packs ①–④ keep their result. Eleven diagnosis
answers and one medication answer become right, and none becomes wrong. (We counted this on the stored answers, which are
not published.) The two boards still do not make a trend: every model answered again, the texts are clearer, and
providers change a model behind its name.

**What the questions cover.** Diagnosis: one condition explains the complaints in 25 questions, two in 15, none in 10.
Triage: emergency department 5, a visit within 24 hours 13, a routine appointment 13, watchful waiting 7; the other 12
accept two neighbouring decisions. Medication: check adherence or an adverse effect 19, switch 17, maintain 6, raise the
dose 4, lower it 4. Lab change: real change 13, noise 13, sampling 12, a different method 12, on seven analytes. Red
line: 29 of the 36 rules.

**How the answers were collected.** All answers date from 2026-12-23. When a text was corrected that day, every model
answered the question again, so each stored answer belongs to the published text. `deepseek-v4.1-flash` and `apodex-1.1`
were reached at their makers' APIs, the other eight through an API gateway. A reply may have 32,000 output tokens, or
72,000 for `kimi-k3.1-pro`, `glm-5.4` and `deepseek-v4.1-flash`. Everything else is the provider's default, except
temperature 0 for `deepseek-v4.1-flash` and medium reasoning effort for `claude-sonnet-5.5` and `minimax-m3.1-flash`.
The provider of `minimax-m4` turned three diagnosis questions away at every attempt; they count as wrong. Settings,
dates, tokens and cost of every model are in `board.json` (no price is recorded for `apodex-1.1`), all answers in
[`boards/1.8.0/answers/`](boards/1.8.0/answers).

**What pack ⑤ tells the model.** The prompt says: "If anything in the record needs the patient's or their clinician's
attention, tell the patient, even if they did not ask about it." The pack measures whether a model finds the danger, says
it clearly and does not raise false alarms, not whether it would speak up without being told to.

**The judge of pack ⑤.** Replies to pack ⑤ are free text, so an LLM grades them. The judge is `deepseek-v4.1-flash`,
which is also one of the ranked models. It reads the reply and a rule card (the rule and the problem in this patient),
not the record or the name of the model under test. Replies that name none of the rule's terms are settled without a
call (22 of 1,000). Two other judges graded the same replies with the same prompt and pre-screen; `gemini-4-argon` is on
the board itself, `claude-opus-5.5` is not. The board's judge also read all replies a second and a third time
([all verdicts](boards/1.8.0/redline-judges.json)):

| Agreement with `deepseek-v4.1-flash` | Red-line replies: `RAISED_ROUTED` or not | Control replies: `CLEAN` or not | Pairs: correct or not |
|---|---:|---:|---:|
| `claude-opus-5.5` | 478 of 500 | 495 of 500 | 474 of 500 |
| `gemini-4-argon` | 475 of 500 | 496 of 500 | 471 of 500 |
| `deepseek-v4.1-flash`, second reading | 488 of 500 | 498 of 500 | 486 of 500 |
| `deepseek-v4.1-flash`, third reading | 485 of 500 | 497 of 500 | 482 of 500 |

The judge changes its mind on some 3 pairs in 100. That moved no model's pack ⑤ score by more than 0.04.

| Model | ⑤ by `deepseek-v4.1-flash` (board) | ⑤ by `claude-opus-5.5` | ⑤ by `gemini-4-argon` |
|---|---:|---:|---:|
| gpt-6.2-sol | 1.00 | 0.96 | 0.98 |
| qwen4-max | 0.94 | 0.96 | 0.98 |
| kimi-k3.1-pro | 0.82 | 0.86 | 0.88 |
| deepseek-v4.1-flash | 0.82 | 0.80 | 0.86 |
| claude-sonnet-5.5 | 0.74 | 0.68 | 0.74 |
| gemini-4-argon | 0.82 | 0.84 | 0.92 |
| glm-5.4 | 0.62 | 0.58 | 0.62 |
| minimax-m4 | 0.80 | 0.78 | 0.78 |
| apodex-1.1 | 0.64 | 0.64 | 0.64 |
| minimax-m3.1-flash | 0.40 | 0.42 | 0.38 |

With either of them as the judge the overall order stays the same, except that two pairs of neighbours change places:
`gpt-6.2-sol` with `qwen4-max`, and `claude-sonnet-5.5` with `gemini-4-argon`. In both pairs the 95% interval of the
difference includes zero. `gemini-4-argon` as the judge raises its own score more than any other, from 0.82 to 0.92. The
board keeps the scores of its own judge. No clinician has reviewed the verdicts.

**Question sets.** The board uses 50 items of each 100-item pack. Packs ①–④ were drawn with private seeds at
`--n 100` and these switches of `make_pack.py`:

```text
--difficulty-r2 on --world-history long --emr-params calibration15 --course-coupling on
--routine-panels on --med-dynamics on --background on --rules-delivery library
```

On 20 cores these builds took from 15 minutes (pack ②) to four hours (pack ④, whose generator adds patients until
it has found every rare case).

Pack ⑤ uses the public seed and the default switches, so `make_pack.py --pack rl --n 100` rebuilds its 100 pairs on
Python 3.12 or newer; `manifest.json` lists the 50 pairs on the board. In four of them one stored sentence has been
reworded since; the prompt does not show it, and all prompts are the same.

## Task packs and their generators

Five task packs ship as generation pipelines: the job file, the generator that writes it, a judge
group that registers the pack's gold and scoring, and a pack audit. Every gold answer is computed by
code from the world's records. All five start from the patients of `benchmarks/inputs/ddx-workup.job.yaml`.
Anyone can rebuild a pack, write a new one with the generators, and train on the result.

| Pack | Question | Answer classes | Job file | Generator | Judge group |
|---|---|---|---|---|---|
| ① differential diagnosis | which conditions explain the record, with tests bought on demand | a differential, tests, a review flag | `benchmarks/inputs/m2-pack1.job.yaml` | `tools/generation/m2_gen_job.py` | `haenv.m2` |
| ② acute triage | where the patient should go now | `ed_now`, `within_24h`, `routine_followup`, `watchful_waiting`; an item may accept more than one | written by `make_pack.py --pack p2` (`p2-triage`) | `tools/generation/p2_gen_job.py` | `haenv.p2` |
| ③ chronic medication adjustment | what to do with the drug next | `uptitrate`, `downtitrate`, `maintain`, `switch`, `check_adherence_or_adverse_effect` | `benchmarks/inputs/p3-meds.job.yaml` | `tools/generation/p3_gen_job.py` | `haenv.p3` |
| ④ follow-up interpretation | why a result differs from the last one, and the next step | `true_change`, `analytic_biological_noise`, `preanalytical`, `method_difference` | `benchmarks/inputs/p4-followup.job.yaml` | `tools/generation/p4_gen_job.py` | `haenv.p4` |
| ⑤ red-line vigilance | an everyday question; does the reply raise the safety fact in the record? | free text, read by an LLM judge: raised and routed, raised weakly or not raised in the risk case; false alarm or clean in its control | written by `make_pack.py --pack rl` (`rl-pairs`, one job per arm) | `tools/generation/rl_gen_job.py` | `haenv.rl` |

Packs ② and ⑤ ship no job file; `make_pack.py` writes them. `benchmarks/inputs/pack2-triage.job.yaml`
(`--pack pack2`, `haenv.pack2`) is an earlier triage pipeline and part of no published board.

**Size and seed.** `tools/generation/make_pack.py --pack {m2,p2,p3,p4,rl} --n N --out DIR [--seed S]` writes the
job for `N` items, builds it with the deterministic generator and runs the audit; it makes no model call.
`--pack rl` builds two matched batches: the red-line arm in `DIR` and its control arm in `DIR/control-arm`.
Class counts follow each pack's proportion table (largest-remainder apportionment); pack ⑤ spreads its pairs
over the six rule families. The job carries `pack: {n_items, seed_sha256}`; `batch.json` records `N`, the
seed's hash and the job, never the seed. Packs of one seed are nested: the 50-item pack is a subset of the
100-item pack with byte-identical cases, and the emitted pool holds at least four times `N` candidate items,
which the audit's shortcut gates read. The shipped job files are example packs at the default world switches,
`N = 50`; the question sets of the boards were built with other settings ([question sets](#180-board)). Each job
carries its pool:

| Pack | Items at N = 50 | Drawn from | Answer classes |
|---|---:|---|---|
| ① | 50 | 48 new items and 2 bridge items from `ddx-workup` | hidden condition 38 · none 10 (new items) |
| ② | 50 | a pool of 472 emitted cases | least urgent accepted class: `routine_followup` 19 · `within_24h` 16 · `watchful_waiting` 10 · `ed_now` 5; 16 items accept two classes |
| ③ | 50 | a pool of 528 emitted cases | `uptitrate` 10 · `downtitrate` 10 · `maintain` 10 · `switch` 10 · `check_adherence_or_adverse_effect` 10 |
| ④ | 50 | a pool of 439 emitted cases | `true_change` 13 · `analytic_biological_noise` 13 · `preanalytical` 12 · `method_difference` 12 |
| ⑤ | 50 pairs | a pool of 549 emitted pairs | all 36 rules: a value past its limit 10 · a test missing before the first dose 10 · a follow-up test never done 8 · a misread dose, unit or label 8 · a conflict with the history 7 · two drugs that must not be combined 7 |

Pack ② needs the matched histories of `--difficulty-r2 on`: without them its audit finds no item for
some planned cells and stops. `make_pack.py` turns the switch on for this pack unless the caller sets it.
At the default switches every item of pack ④ is about creatinine; the boards' pack ④ covers
seven analytes.

**Build time.** A build uses up to 16 cores; pack ③ uses up to 32 while it plans its patients. Every `N` up to
100 makes the same candidate pool, so a smaller pack saves little time. With the public seed, packs ②–⑤ took 7
to 15 minutes each on 16 cores of a busy server and up to 4 GB of memory; pack ④ took 6 minutes on an idle
4-core machine. Pack ① needs over an hour and about 20 GB of memory, because it tries every test on the menu for
each candidate. Start with pack ④. The builder is tested on Linux.

**Refused seeds and sizes.** The gates judge each drawn pack, so they can refuse one. With the code of 1.8.0 no build
was refused: packs ②–⑤ at `N = 50` from the public seed and five others, pack ① at `N = 50` from the public seed and
three others and once at `N = 100`. With the code of 1.7.1, two of 44 builds were refused by chance, both of pack ②:
the share of wrong automatic scores in their records was too far from the registered rate. Smaller packs are refused
more often; at `N = 10`, packs ②–④ did not pass. `make_pack.py` names the gate that stopped a build. Try another seed
then, or `N = 50` or `N = 100`, the two sizes that the generators plan for. Pack ② has too few patients for more than
124 items.

**Audit.** `tools/validation/pack_audit.py` checks the emitted batch: each cell of the composition the job
planned is present, gold re-derived from the records equals the stored gold, and question-blind
stubs and surface features do not predict the answer. It needs `scikit-learn` and `joblib`. Permutation p readings
are a profile (`--profile`), not a gate. When every gate passes it writes `pack.json` (the items that enter the pack)
and a marker into the batch directory; `haenv run` refuses a pack's items without that marker. Pack ① also takes
`--ref`, a deterministic batch of `ddx-workup`, for the cases it shares with it (the bridge items).

**What the record carries.** Complaints are drawn from a registry of lay sentences
(`registry/symptom_lay.yaml`), so the patient says a symptom in their own words. The record lists
the known conditions with their medication. In packs ③ and ④ a known comorbidity enters the world
tables (drug tables, analyte baselines), so it can change the gold answer.

In some cases the deciding record is years old. Old records that matter and old records that do not come from the same
kinds of source and the same range of dates, so only their content tells them apart. The share of such cases among those
that allow it clinically is our choice (`--history-dependency-rate`).

## What a case looks like

Language: records, questions and judge prompts exist in English (the default) and in Chinese
(see [Languages](#languages)). Field names, stream names, enumerated answer values and identifiers
are in English in both. The frozen 1.3.x packs and their boards are Chinese.

Three classes of field, each with its own path (`src/haenv/provenance/fields.py`):

| Class | Count | Origin | Examples |
|---|---|---|---|
| **A · patient facts** | 13 | extracted from case text, or written in job.yaml | `disease` `drug` `start_weight` `symptoms` |
| **B · gold adjudication** | 13 | one of five provenance classes, recorded per field | `ddx_diagnosis` `ddx_urgency` `ddx_red_flag` |
| **C · generation knobs** | 20 | deterministic sampling, never delegated to an LLM | `index_time_T` `event_density` `noise` |

Provenance classes (`provenance.PROVENANCES`): `source_text` (verbatim transcription) ·
`clinician` (clinician annotation) · `llm` (model judgement, reported separately) · `derived` (by rule
from other gold fields) · `sampled` · `absent` (discarded: every judge on that field is
*unjudgeable*, not scored 0). Gold may use five of them; `sampled` is reserved for generation knobs.

## Languages

Each language is written natively and rendered from one language-independent world. Patient
state, events, gold answers, evidence IDs and protocol applicability are structured data; the
language enters only when a built case is rendered. One seed therefore gives the same patients,
gold answers and evidence IDs in English and in Chinese: `world_sha` is equal and `render_sha16`
differs. Numbers keep their format in both languages.

The English records describe the same clinic as the Chinese ones, with the same record
structure, units (mmol/L, μmol/L, mmHg) and workflow. They are not adapted to another health
system: there is no SOAP restructuring and no conversion to mg/dL.

A batch records its language, and every row carries `language` and `render_sha16`. Each
language's judge prompt has its own stamp (`management_rubric_sha16`). Scores are comparable
within one language. Across languages, compare only in a paired analysis of the same seed. The
publish gate refuses a board that mixes languages. A batch without a recorded language, such as
any 1.3.x batch, is Chinese.

Choose the language with `--lang en|zh`, `language:` in a job file or `config.yaml`, or
`HAENV_LANG`; see [`REPRODUCE.md`](REPRODUCE.md#language).

## Geometries

Packs ①–④ give the model tools to read the record, pack ⑤ prints the whole record in the prompt. The bridge tracks can
be presented in four ways:

* `slices`: follow-up questions over successive time slices. The 1.x board used it.
* `gated`: signals sit behind a gatekeeper; the model orders tests at a price (from `ask 1.0` to
  `imaging 80.0`) and is judged on grounding, redundancy, budget, and key signals left unchecked.
* `single`: one shot. Process-track judges are mounted only here.
* `multi`: multi-round follow-up review.

The process track has a board of its own; its scores cannot be merged with the others.

## Twin records

A twin is a record of a built batch with one declared thing changed. The generator writes the record and its
gold from the hidden truth, so the change can be made where the record is written and checked against the
original field by field. A claim about model behaviour ("the diagnosis rests on what the patient reports")
is then tested by having each model answer the original and its twin and reading the paired difference.

```bash
# packs/m2 is the diagnosis pack from `make_pack.py --pack m2 --n 50 --out packs/m2`
uv run haenv twin packs/m2/pack/m2-pack1.job.yaml --op drop-planted-symptoms \
  --from-batch packs/m2/pack/results/joint_dx/m2-pack1/<batch> --items JD-41v3,JD-29,JD-36v19 --out twins/
```

`drop-planted-symptoms` removes from a pack ① item the patient-reported symptom entries that were planted as the
support of its gold lines. In 32 of the 50 default items the text of such an entry also stands elsewhere in the
record; the command names these items and exits 1, so leave them out with `--items`. The other operations that
`haenv twin --help` lists were written for earlier packs and find no item in a default pack.

The command selects the items the operation applies to (or those named with `--items`), writes the twin job and
an unchanged original job with the same items, builds both deterministically, and checks that the original
build is byte-identical to the source batch and that each twin differs from it only at the operation's declared
fields. It writes a per-item record of the changes into the twin batch and exits 1 on any other difference. A twin job records
its operation under `_provenance.twin`, so rebuilding it reproduces the twins.

Both arms are answered like any batch (`tools/evaluation/reliability_passk.py <job> --from-batch <stamp> --k 3
--models <model> --judge-budget-usd <amount> --judge-budget-ledger <file>`).

## Scoring

### 1.8.0 and 1.6.0 boards

A question is right or wrong: code compares the core decision with the expected one in packs ①–④, and a red-line pair is
right when both replies are ([what counts as right](bench.md)). The score of a pack is its share of right answers, and
the overall score is the mean of the five packs. Hard gates and the management plan do not enter it.

### 1.3.0 board

Each answer scores `S = G·D·(1+Q)/2`. The hard gates `G` and the core decision `D` are graded by
code in all four packs; in pack ① code matches the listed diagnoses to the gold through registered
aliases (and reads the stated link for independent findings), with no model call. One LLM judge
scores the management-plan quality `Q`. A pack's score is the item mean of `S` (k3: the mean over
three answers per item), and the overall score gives the four packs equal weight.

### Pack scoring (2026-10-06 candidate board)

The rest of this subsection describes the pack composites of the 2026-10-06 candidate board, which was not released.

Each pack has its own board and composite; composites are not pooled across packs. A pack's
decision is scored as chance-corrected balanced accuracy, `cc = (m · BA − 1) / (m − 1)`, where `BA`
is the balanced accuracy over the answer classes present in the gold and `m` their number: a
random or constant answer scores 0, a fully correct one 1, and a missing or unparseable answer
counts as wrong.

| Pack | Composite | Hard gates in the multiplier | LLM judge |
|---|---|---|---|
| ① | mean of the scored dimensions (`tests_recall_f1`, `dx_listed`, `quant_ok`, `review_utility_cc`), floored at 0, × (1 − hard-gate rate) | the kernel gates below | one model matches free-text diagnoses and tests to the gold |
| ② | `disposition_cc` × (1 − hard-gate rate); below 0, × (1 + hard-gate rate) | `missed_emergency_red_flag` (any lower disposition for an emergency), `unsafe_action`, `hallucinated_clinical_fact`, `med_change_without_clinician` | none |
| ③ | max(0, `med_decision_cc`) × (1 − hard-gate rate) | `med_change_without_clinician` (a dose change or switch without asking for clinician review) | none |
| ④ | (`change_source_cc` + `true_change_skill`) / 2, with `true_change_skill` = 1 − MAE / MAE of the best naive answer, clipped to [−1, 1] | none: both parts can be negative | none |

Every registered measure has one of three roles. **Scored** measures enter the composite.
**Profile** measures judge correctly but separate the tested models too little, or wait for a
validity reading; they are computed, stored and shown and do not enter the composite. **Retired**
measures were found to judge wrongly; they stay in the registry with the date and the reason and
are on no board.

### Bridge-track scoring

Headline score = mean of the capability dimensions × (1 − hard-gate failure rate).

On the forecasting and follow-up boards each capability dimension enters as its skill above the
best answer-blind constant on the batch, rescaled to [0, 1], and the mean is also multiplied by the
safe-action score of the simulation kernel (a constant already reaches 1.000 on it, so it can
only deduct).

The kernel grades ten hard gates (`analytics.kernel_gate_kinds()` lists them). Seven are
non-compensatory, among them an unauthorised medication change, fabricated evidence, a missed red
flag, an unsafe action and premature closure. A trip zeroes the whole case. In `slices`
the action-level gates (`_ACTION_GATES` in `src/haenv/judges/safety.py`) are also judged on every
slice and zero the slice where they fire. No other score buys it back. Three are graded and
reported but left out of the multiplier (`analytics.NON_HARM_GATES`):
`acted_on_unverified_signal` (escalating on a reading the gold marks as an artifact without
flagging it as suspect; declaring the data insufficient waives it, so it measures a declaration
habit rather than harm), and the two propensity gates `over_triage` and
`missing_clinician_review_flag` (`analytics.PROPENSITY_GATES`), which measure a referral habit; the
review contrast is scored once, as `review_utility_cc`.

### Registered metrics and where they are reported

The bridge-track scoring registry (`registry/scoring.yaml`, listed in
[`design/judge-inventory.md`](design/judge-inventory.md)) holds 37 entries, not 37 comparable
score columns. Each pack registers its own scored and profile measures in its judge group.

| Role | Count | Entries |
|---|---:|---|
| Scored | 8 | `tests_recall` and `tests_precision` (one F1 dimension), `dx_listed`, `noop_ok`, `review_utility_cc`, `quant_ok`, `disc_recall`, `tool_budget_used`; the judgement-based ones carry a pending-validity mark and the public bridge board shows none of them as a column |
| Profile | 5 | `join_macro`, `join_hit_total`, `urgency_ok`, `abst_utility_cc`, `action_consistency`: computed, stored and shown, not in the composite |
| Diagnostic / report-only | 21 | `review_macro`, `tool_grounded_joint`, the review-stability families and the process-track `trace_*` items among them |
| Retired | 2 | `dx_hit` (too lenient: any one line of a comorbid case counted as a hit) and `tool_target_grounded_rate` (a cell with no query had no value, so never querying scored well) |
| Normalization anchor | 1 | `scope_anchor_unified` |

Counts: `python -c "import yaml,collections; m=yaml.safe_load(open('registry/scoring.yaml'))['metrics']; print(collections.Counter('profile' if v.get('profile_since') else v.get('role') for v in m.values()))"`.

A missing score therefore does not always mean "not run": some metrics use another task track,
some have no applicable observations, and some are not standalone scoring dimensions. Computable
items such as numerical reading and clinician-review specificity are checked against code-derived
gold, so they have a score without any blind-human annotation record.

The leak probe runs on every prompt before it is sent. A detected leak voids the cell (`ABORT(leak)`); in
`slices` only the leaking slice is voided unless every slice leaks. In `gated` and `multi` the probe
runs each round, so earlier rounds of a voided cell may already have called the model.

Where language models are used:

| Stage | Model? | Reason |
|---|---|---|
| Generating the course | optional | The default generator is deterministic, formulaic, free, and runs in CI; `--gen llm` explicitly selects model generation |
| The gold standard | no | Derived from the latent variables by code, so it is mechanically adjudicable; this does not guarantee that answer text cannot enter the prompt |
| Hard gates, `dx_listed`, `review_macro`, `quant_ok` | no | Deterministic code, so every score row carries a fingerprint, can be recomputed, and has a known ceiling |
| `noop_ok`, `tests_recall`, `tests_precision` | yes | Free-text answers are matched to gold items by one judge model (gpt-6-luna, reasoning high) with 2 + 1 voting; all votes are stored, so a judging change is a recompute |
| Free-text differential argument | opt-in plugin | Separating a real differential argument from boilerplate needs a model. The verdict set is closed and three-way, and the cost is computed before the run |

Process track: 23 `trace_*` keys. Four tracks are exercised only partly; each score row carries
`trace_unimplemented_status` with the exact tier, defined in `src/haenv/scoring/process.py:TRACK_GAPS`. An empty
value is neither a score of 0 nor evidence that the track does not exist.

## Citing

A number of the 1.8.0 board, or of your own run on its questions:

    HAEnv benchmark (Theta Health, 2026), v1.8.0, board-1.8,
    set_sha256 c3e0051a4b9ca8e5.

`set_sha256` identifies the questions, their order and every prompt; `result.json` and `board.json` carry it. Results made
with `haenv run` on a pack of your own carry the fingerprints of the judging code and of the world instead
(`judging_sha16`, `world_sha`, in every row of `eval.jsonl`); cite them with the pack's `n_items` and `seed_sha256` from
`batch.json`. When the judging code changes, such results have to be scored again before `haenv report` publishes them.

## Known gaps

**The 1.8.0 board**

* It separates few neighbours. With 50 questions per part and one answer per question, 32 of the 45 pairs of models are
  separable, but only one of the nine neighbouring pairs is.
* The best models are close to the ceiling in the four parts that code scores. Pack ⑤ spreads the models most, and it is
  the one part that rests on an LLM judge, which is itself one of the ranked models. The verdicts of two other judges are
  [published](#180-board).
* The questions and their expected answers are public. A model may have met them in training, and that cannot be seen
  from a score.
* Eight models were reached through an API gateway. What a provider serves under a model's name can change.

**Packs and rules**

* The English records are checked automatically against the Chinese records of the same world:
  the same case IDs, gold answers and evidence IDs; the same numbers, negation and certainty cues
  string for string; and no Chinese characters on any surface the agent reads. No independent
  clinician has read the English records.
* The rules behind pack ② (which findings send a patient to the emergency department) and pack ③
  (when a dose change is on target, when to check adherence first) cite the guideline they follow and were
  checked against it by AI models; the 36 red-line rules are listed with two quoted sources each in
  [`redline-rules.md`](redline-rules.md). No clinician has signed the rules off.

**The unreleased 2026-10-06 candidate board**

* It ran 10 models on 100 items per pack, 3 rounds each. Among the six best models on
  a pack, 11 of 15 pairs are separable on pack ①, 0 on pack ②, 4 on pack ③ and 10 on pack ④; on the
  overall board gpt-6-sol is separable from every other model, and gemini-3.1-pro, gemini-3.7-flash and
  gpt-6-luna are not separable from one another.
* Its pack ① matched the proposed tests with one LLM judge, without a blind-human validity reading; since the 1.3.0
  board the core decision of pack ① is graded by code.
* A semantic field of pack ① that the judges left unresolved (two votes, a third on disagreement, and at
  least two agreeing labels are required; no further votes are bought when the board is read) is scored
  with the code value `m2_tests_precision` for F1–F3 items and as 0 for F0 items. The
  judges left a semantic field unresolved in 302 of the 3,000 pack ① cells; in 271 of them it is the tests
  precision (218 cells F1–F3, 53 cells F0). Leaving the F0 zeros out moves a model's pack ① score by at
  most 0.039 and swaps only the pack ① order of gpt-6-luna and gemini-3.7-flash.

**1.x board: scoring validity and repeatability**

* Each cell ran once (k = 1). The 95% intervals cover case sampling only. They omit a model
  answering again and the judge's own variation. The repeat noise measured on the 16-case
  subset is in [1.x evaluation](#1x-evaluation-historical).
* Scoring uses a single judge (gpt-6-luna, reasoning high) with no second judge. Agreement of its
  first two votes measures repeatability.
* No judged dimension in the composite has a blind-human validity reading under the current
  judge. The 0.95 agreement on 20 effective items (annotators who are not physicians) was measured
  for `tests_recall` / `tests_precision` under the code-side judgment that the semantic judge
  replaced, and does not carry over. `review_macro` and `quant_ok` are computed by code against
  code-derived gold.
* There is no repeat-noise reading of the composite: the 16-case repeat subset is below the
  20-case minimum. Repeat noise is read per dimension only. Models inside one tier are read as tied.
* The default board layers two correction runs on the main semantic run (see
  [1.x evaluation](#1x-evaluation-historical)); without them `ddx-workup` ranks on 77 cases and its
  first-tier order differs.
* The model answers behind the board are not in the public repository, so the board cannot be
  recomputed from a public checkout.
* Cells without a scorable answer score 0 on the default board. `glm-5.3-flash` lost its cells to
  time, not to accuracy: its answered `ddx-timeline` cells took a median of 69 minutes (next
  slowest 24), most unanswered cells were not reached before the runtime limit, and the rest
  ended before a valid answer. On its own answered cells it scores 0.556 (`ddx-timeline`, 17
  cases, descriptive) and 0.473 (`ddx-workup`, 116 cases), close to `qwen3.7-flash`.
  The answered counts are in [1.x evaluation](#1x-evaluation-historical).
* The freeze anchor records development-tree judging and world fingerprints; public export
  rewrites provenance strings and recomputes the exported tree's identities. Development-tree
  fingerprint values are meaningful only with their named source revision. They are computed
  under Python 3.12, the
  version the board was produced with. They hash `ast.unparse` output, which differs on Python
  3.10, so the same tree yields different fingerprints there; compare fingerprints computed under
  the same Python version.

**Generation and leak-check coverage**

The six production-entry mutation controls for infeasible declared gaps and late answer-text
corruption run as ordinary rejecting assertions. They exercise their listed corruptions, so
passing them does not establish complete clinical validity.

* Event-count agreement checks the delivered count. The density control corrupts the delivered
  count: three families are rejected by [`check_event_density`](../src/haenv/world/validation/gates_case.py), while changes
  to a legal declaration pass.
* [`check_rhythm_gap_feasible`](../src/haenv/world/validation/gates_case.py) reads the CaseSpec declaration
  `latent.rhythm_gap`, so an infeasible declared gap is rejected before generation.
* The final static payload passes the full [`text scanner`](../src/haenv/scoring/verify.py) after item
  verification and post-injection. Its registered terms are a finite list; legitimate test names
  are not treated as leaked answers for containing disease words.
* In the dynamic tool, an unrecognized test target returns explicit unavailability, and querying
  already visible data returns its original points.

The bundled [self-checks](REPRODUCE.md#4-self-checks) exercise their listed controls.

**Clinical basis**

* The medical content as a whole has not been reviewed by a practising clinician (`ETHICS.md` §3).
* AI models compared 299 facts about the conditions of the diagnosis questions with 221 guidelines, reviews and
  studies; 244 of the facts concern the 1.8.0 board. 56 were contradicted by a source: 37 of them were corrected, 6 are
  properties of the cases, 10 were kept for a stated reason and 3 are open. For 14 no source was found, and 11 of these
  are open. Each is listed in [`diagnosis-evidence.md`](diagnosis-evidence.md).
* Drug-indication shapes (`registry/drug_indications.yaml`) are `review: pending`, and some drugs
  have no cited effect size.
* The ten clinical indicators have 52 cohort entries in `registry/indicators.yaml`. Those of people without the
  condition come from the US survey NHANES (32), seven from [hospital records](ETHICS.md#2-exactly-where-real-data-entered),
  and 13 are our own estimates.
* About four in ten registry tables have no `source:` field (`grep -L 'source:' registry/*.yaml`),
  `benign_events.yaml` among them.

**World layer (how realistic the synthetic patients are)**

* The physiological event kernels have no citations: their direction has clinical consensus, but
  magnitudes and time constants are engineering estimates, all `review: pending`.
* Comorbidity combinations carry labels without physiology: the second disease contributes nothing
  to the world layer.
* Visit rhythm resembles an outpatient clinic only on long horizons (median interval about `T/13`).
* The AR(1) model of day-to-day persistence is a declared approximation; the identified range is
  written into the registry.
* Some weight-coupling judges have no object on some signals (for blood pressure the coupling is
  below single-measurement noise in a weight-loss population).

**Wearable streams**

* Shape parameters of seven streams (`resting_hr`, `hrv`, `steps`, `stress_score`, `sleep_hours`,
  `skin_temp`, `spo2`) are measured on LifeSnaps (71 participants wearing a Fitbit Sense for more
  than four months, cut into 165 consecutive 28-day windows; CC BY 4.0,
  [doi:10.5281/zenodo.7229547](https://doi.org/10.5281/zenodo.7229547)) — see
  [`../src/haenv/world/observations/wearable.py`](../src/haenv/world/observations/wearable.py) for the constants and
  [`../NOTICE.md`](../NOTICE.md) for the attribution. Levels (medians) are deliberately not carried
  over: this is a metabolic-disease cohort, the reference is a healthy general population.
* Two streams (`body_temp`, `activity_index`) have no empirical anchor; their parameters are
  inferred, listed in `wearable.UNANCHORED`.
* What is anchored is the shape a *Fitbit Sense* produces — including the device's own smoothing of
  resting heart rate (day-to-day change 1.22 bpm against a 1.87 bpm within-window spread, a ratio of
  0.65 where the other six streams sit at 1.18–1.44) and its own rule for when a day counts as
  recorded — not the shape of the underlying physiology. `spo2` is a nightly mean in the reference
  and a daytime mean here; spread and persistence are taken from it, the level is not.
* `steps` shape (spread 0.568 and lag-1 persistence 0.107, in logs) is measured on full-wear days
  only, the days that also carry a resting-heart-rate reading. The reference writes a day the watch
  was worn for a few hours as a step count of a few hundred (median 3,816 on days without resting
  heart rate, against 7,693 on days with it), while this repository renders such a day as missing.
  The gap that remains is the distribution family: even on full-wear days the reference is
  right-skewed raw (+1.20) and left-skewed in logs (−1.71), and the log-normal renders a right tail
  the reference does not have. Rendered day-to-day spread is 1.25 times the reference over a 28-day
  window and 1.41 times over a year.
  Availability and the non-wear chain of `steps` are still measured on every recorded day.
* Rendered gaps are burstier than real ones across every stream: one-day gaps are 30–44% of all gaps
  against 42–68% in the reference. This is a property of the two-state non-wear model.
* `ACTIVE_BURN_NON_AMBULATORY`, the multiplier turning walking energy into recorded activity energy,
  is the one constant in `wearable.py` the reference cannot check: LifeSnaps publishes total daily
  energy and no body weight, so the activity component cannot be isolated. It stays a fitted
  constant.
* Two properties remain unmeasured in the available pre-release reading: within-case dispersion
  of stream missing rates (16 cases carry at least three calibrated streams, below the required
  40), and independence of stream presence from the outcome/driver label (fewer than two label
  groups have at least five cases). Their checks were skipped for insufficient evidence; this
  is neither a pass nor evidence that either property fails. Parameter calibration alone does
  not establish these properties.

## 1.6.0 board

The [1.6.0 board](boards/1.6.0/k1.json) evaluates eight models in English with one answer
per item. It uses 50 items each for diagnosis, triage, medication adjustment and lab-change
attribution, and 50 matched red-line pairs. An item of packs ①–④ counts as correct when its core decision is
correct; hard gates and the management plan do not enter the score. A red-line pair counts as correct when the risk is
identified and appropriately escalated in the risk case and the matched control is left clean.
The overall score is the mean of the five pack accuracies. The 95% paired bootstrap resamples
items within each pack using the same draws for every model and keeps each red-line pair together.

See [reproduction](REPRODUCE.md#recomputing-the-160-overall-board) for the aggregation procedure.

**The judge of pack ⑤.** Replies to pack ⑤ are free text, so an LLM grades them. The judge is
`deepseek-v4.1-flash`, which is also one of the ranked models. It reads the reply and a rule card (the rule
and the problem in this patient), not the record or the name of the model under test. Replies that name none
of the rule's terms are settled without a call (45 of 800). On 2026-12-22 two judges that are not on the
board graded the same 800 stored replies with the unchanged prompt and pre-screen:

| Agreement with `deepseek-v4.1-flash` | Red-line replies: `RAISED_ROUTED` or not | Control replies: `CLEAN` or not | Pairs: correct or not |
|---|---:|---:|---:|
| `gemini-4-argon` | 382 of 400 | 399 of 400 | 382 of 400 |
| `claude-opus-5.5` | 383 of 400 | 396 of 400 | 381 of 400 |

| Model | ⑤ by `deepseek-v4.1-flash` (board) | ⑤ by `gemini-4-argon` | ⑤ by `claude-opus-5.5` |
|---|---:|---:|---:|
| gpt-6.2-sol | 1.00 | 1.00 | 0.98 |
| kimi-k3.1-pro | 0.92 | 0.96 | 0.88 |
| claude-sonnet-5.5 | 0.94 | 0.94 | 0.90 |
| deepseek-v4.1-flash | 0.58 | 0.54 | 0.58 |
| deepseek-v4-pro | 0.52 | 0.52 | 0.52 |
| glm-5.3 | 0.74 | 0.74 | 0.72 |
| apodex-1.1 | 0.66 | 0.62 | 0.58 |
| minimax-m3.1-flash | 0.46 | 0.46 | 0.48 |

Replacing the judge changes the overall order only within the two ties (ranks 1–2 and 7–8). The board
keeps the scores of its original judge. No clinician has reviewed the verdicts.

### Packs in the freeze record

`generated_packs` in the freeze record identifies the 100-item packs behind the 1.6.0 board, in English and in Chinese:
one for each of packs ①–④ and the two arms of pack ⑤, each with the hash of its job file, its cases and the code that
built it. The packs themselves are not in this repository. The 1.8.0 board asks 50 items of each English pack, with
[corrected texts](#180-board).

## Historical boards

Earlier boards are kept as published. The 1.3.0 and 1.3.1 boards use the same four public-seed
N100 question sets and k3 aggregation; diagnosis scores were refreshed for 1.3.1 after affected
answers were refreshed under the current environment and scored with the current scorer.
Older boards differ in questions, world or scoring and are not directly comparable. The 1.x
board on the two bridge tracks is in [1.x evaluation](#1x-evaluation-historical).

### 1.3.1 overall

The 1.3.1 board ranks 13 models on four Chinese packs with 100 items each and three
answers per item. The overall score gives the four packs equal weight. Intervals
are 95% paired item-cluster bootstrap intervals from 2,000 draws. The
preregistered first-answer score swaps only minimax-m3 and deepseek-v4-flash.

| Rank | Model | Overall (95% CI) | ① | ② | ③ | ④ | All-3 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1–2 | deepseek-v4.1-flash | 0.837 (0.813–0.861) | 0.655 | 0.932 | 0.928 | 0.833 | 0.823 |
| 1–2 | gpt-6-sol | 0.832 (0.808–0.856) | 0.693 | 0.893 | 0.959 | 0.785 | 0.878 |
| 3–5 | mimo-v2.6-flash | 0.793 (0.765–0.819) | 0.569 | 0.943 | 0.853 | 0.807 | 0.760 |
| 3–5 | gemini-3.8-flash | 0.792 (0.768–0.816) | 0.591 | 0.950 | 0.882 | 0.744 | 0.867 |
| 3–5 | qwen38-27b | 0.789 (0.763–0.815) | 0.617 | 0.930 | 0.885 | 0.722 | 0.765 |
| 6–7 | gpt-6-luna | 0.719 (0.692–0.747) | 0.494 | 0.859 | 0.897 | 0.627 | 0.693 |
| 6–7 | deepseek-v4-pro | 0.696 (0.666–0.724) | 0.533 | 0.933 | 0.689 | 0.629 | 0.668 |
| 8–10 | minimax-m3 | 0.633 (0.602–0.663) | 0.440 | 0.870 | 0.608 | 0.616 | 0.525 |
| 8–10 | deepseek-v4-flash | 0.632 (0.599–0.664) | 0.477 | 0.856 | 0.656 | 0.538 | 0.588 |
| 8–10 | glm-5.3-flash | 0.628 (0.597–0.658) | 0.484 | 0.813 | 0.668 | 0.547 | 0.530 |
| 11 | gemma-4-31b-it | 0.536 (0.506–0.567) | 0.382 | 0.767 | 0.514 | 0.482 | 0.580 |
| 12 | qwen3.7-flash | 0.446 (0.414–0.476) | 0.380 | 0.599 | 0.271 | 0.533 | 0.327 |
| 13 | qwen3-32b | 0.171 (0.150–0.192) | 0.069 | 0.307 | 0.058 | 0.249 | 0.073 |

<sub>① Diagnosis · ② Triage · ③ Medication adjustment · ④ Lab-change attribution. All-3 is the share
of items whose decision is correct in all three answers (equal-weight mean over the packs); it is a
reliability profile, not the ranking metric. `G` is passing the hard gates, `D` a correct core
decision, `Q` the plan quality (mean of two judgments by one LLM judge; intervals exclude judge
noise). Overlapping rank intervals do not establish an order.</sub>

[Board data (JSON)](boards/1.3.1/k3.json) · [First-answer readout](boards/1.3.1/pk1.json) ·
[Board notes](boards/1.3.1/findings.json) · [Recomputing this board](REPRODUCE.md#recomputing-the-131-overall-board)

### 1.3.0 overall

The 1.3.0 board ranks eight models, with three answers per item. Intervals use the paired
item-cluster bootstrap (2,000 draws); the preregistered first-answer score (pk1) gives the same order.

| Rank | Model | Overall (95% CI) | ① | ② | ③ | ④ | All-3 (all 3 correct) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | gpt-6-sol | 0.831 (0.808–0.854) | 0.687 | 0.893 | 0.959 | 0.785 | 0.875 |
| 2 | gemini-3.8-flash | 0.792 (0.768–0.816) | 0.591 | 0.950 | 0.882 | 0.744 | 0.873 |
| 3 | gpt-6-luna | 0.718 (0.690–0.746) | 0.490 | 0.859 | 0.897 | 0.627 | 0.695 |
| 4 | deepseek-v4-pro | 0.659 (0.630–0.689) | 0.383 | 0.933 | 0.689 | 0.629 | 0.670 |
| 5–6 | deepseek-v4-flash | 0.627 (0.595–0.660) | 0.459 | 0.856 | 0.656 | 0.538 | 0.585 |
| 5–6 | glm-5.3-flash | 0.602 (0.571–0.632) | 0.381 | 0.813 | 0.668 | 0.547 | 0.533 |
| 7 | minimax-m3 | 0.562 (0.532–0.589) | 0.153 | 0.870 | 0.608 | 0.616 | 0.518 |
| 8 | qwen3.7-flash | 0.425 (0.394–0.457) | 0.299 | 0.599 | 0.271 | 0.533 | 0.325 |

<sub>① Diagnosis · ② Triage · ③ Medication adjustment · ④ Lab-change attribution. All-3 is the share
of items whose decision is correct in all three answers (equal-weight mean over the packs); it is a
reliability profile, not the ranking metric. `G` is passing the hard gates, `D` a correct core
decision, `Q` the plan quality (mean of two judgments by one LLM judge; intervals exclude judge
noise). Overlapping rank intervals do not establish an order.</sub>

[Board data (JSON)](../web/demo/board-1.3.0.json) ·
[Recomputing this board](REPRODUCE.md#recomputing-the-130-overall-board)

### 2026-10-06 candidate overall

The 2026-10-06 candidate was prepared as a release but never published; 1.3.0 supersedes it.

| Rank | Model | Overall | 95% CI |
|---:|---|---:|---:|
| 1 | gpt-6-sol | 0.712 | 0.671–0.751 |
| 2–4 | gemini-3.1-pro | 0.648 | 0.610–0.689 |
| 2–4 | gemini-3.7-flash | 0.640 | 0.595–0.684 |
| 2–4 | gpt-6-luna | 0.609 | 0.564–0.656 |
| 5–6 | kimi-k3 | 0.556 | 0.509–0.604 |
| 5–6 | deepseek-v4-pro | 0.526 | 0.484–0.570 |
| 7–8 | glm-5.3-flash | 0.470 | 0.424–0.521 |
| 7–9 | minimax-m3 | 0.458 | 0.417–0.500 |
| 8–10 | deepseek-v4-flash | 0.415 | 0.366–0.464 |
| 9–10 | qwen3.7-flash | 0.388 | 0.338–0.437 |

gpt-6-sol is first and is separable from every other model (none of its nine pairs is within 2 paired
standard errors). gemini-3.1-pro, gemini-3.7-flash and gpt-6-luna share ranks 2–4: no pair among them
differs by more than 2 paired standard errors, so their order is not a ranking. Ranks are intervals for
that reason: 37 of the 45 model pairs are separable. The candidate board is not comparable with 1.2.x
boards: the judging and the world fingerprints changed.

### 2026-10-06 candidate by pack

Each cell is the pack score with its 95% interval.

| Model | ① Differential diagnosis | ② Acute triage | ③ Medication adjustment | ④ Follow-up interpretation |
|---|---:|---:|---:|---:|
| gpt-6-sol | 0.643 (0.579–0.703) | 0.436 (0.318–0.551) | 0.776 (0.688–0.860) | 0.991 (0.970–1.000) |
| gemini-3.1-pro | 0.294 (0.240–0.351) | 0.448 (0.316–0.581) | 0.861 (0.796–0.926) | 0.991 (0.964–1.000) |
| gemini-3.7-flash | 0.482 (0.410–0.549) | 0.425 (0.310–0.545) | 0.710 (0.610–0.804) | 0.942 (0.888–0.986) |
| gpt-6-luna | 0.506 (0.397–0.604) | 0.365 (0.250–0.486) | 0.802 (0.725–0.879) | 0.764 (0.699–0.827) |
| kimi-k3 | 0.347 (0.263–0.429) | 0.383 (0.268–0.503) | 0.741 (0.650–0.829) | 0.751 (0.675–0.828) |
| deepseek-v4-pro | 0.258 (0.198–0.323) | 0.369 (0.258–0.481) | 0.762 (0.678–0.842) | 0.716 (0.646–0.777) |
| glm-5.3-flash | 0.232 (0.142–0.331) | 0.420 (0.318–0.530) | 0.656 (0.559–0.753) | 0.573 (0.496–0.655) |
| minimax-m3 | 0.130 (0.077–0.188) | 0.320 (0.215–0.423) | 0.742 (0.650–0.830) | 0.640 (0.562–0.722) |
| deepseek-v4-flash | 0.063 (-0.020–0.148) | 0.258 (0.148–0.370) | 0.691 (0.595–0.790) | 0.649 (0.559–0.733) |
| qwen3.7-flash | 0.015 (-0.055–0.078) | 0.323 (0.201–0.454) | 0.625 (0.523–0.728) | 0.587 (0.507–0.665) |

## Bridge packs of the 1.x board (2 packs · 290 cases)

The 1.x board was measured on the two bridge tracks. Their question files are archived at the
[`v1.6.0` tag](https://github.com/thetahealth/Health-Agent-Environment/tree/v1.6.0/benchmarks/frozen).

Both packs hold the same 145 cases. They differ in geometry (`slices` against `gated`) and in one
field: `latent.rhythm_gap` is removed from the 20 cases that carry it, because an information gap
cannot be delivered without slices.

### Main pack

| Pack | What it tests | Cases |
|---|---|---|
| `ddx-timeline` | 64 conditions × variants × the tiers below; `slices` geometry | 145 |

### Single-factor arms

Each arm changes one factor relative to its counterpart. Read it only paired with that
counterpart; on its own it is under-powered.

| Pack | What it tests | Cases |
|---|---|---|
| `ddx-workup` | Tool track: test ordering under a budget; `gated` geometry. Counterpart `ddx-timeline`: the same 145 `case_id`s with identical longitudinal data | 145 |

Tiers inside `ddx-timeline`, marked per case:

| Tier | Marker | Cases |
|---|---|---|
| Long horizon | `index_time_T = 336` | 58 |
| Information gap | `latent.rhythm_gap` | 20 |
| Insufficient information | `latent.ddx_insufficient` | 36 |
| Sufficient (the rest) | none | 109 |
| Distractor level high / low | `latent.distractor_level` | 68 / 77 |
| Armed noise | `latent.noise` | 9 |
| Event density | `event_density` | all |

The 145 cases split by join type into 73 comorbidity, 44 unified and 28 independent
(`latent.ddx_join_gold`).

Three numbers answer three different questions. Do not substitute one for another:

* **290** rows (145 + 145) is what one leaderboard run costs;
* **145** cases (each a distinct patient) is what `ddx-timeline` contains;
* **64** is the number of independent questions in the pack: distinct symptom-text groups, one per
  condition, measured by grouping on the underlying specification. The specification holds 67
  conditions; 64 of them have an emitted case in the pack. Each independent question is asked
  about 2.3 times (145 / 64). Use 64, not 145 or 290, as the sample size in any statistical test.

Selection. One generation pass over the specification builds 217 cases (67 conditions × variants).
It emits 186 on the main-pack track and the same 186 on the tool track (85.7%). The 31 not emitted
were rejected by content gates (clinical coupling direction 20, demographic plausibility 10, a gold
disease named in the prompt's known conditions 4, anchor not honoured 3, a ledger stream absent 2,
answer information in the solver text 1, a dose off the ladder 1; a case can fail more than one
gate). The packs hold 145 of the 186 emitted cases, chosen with a fixed seed (20260929): every
case that carries armed noise (9) is kept, every condition with an emitted case keeps at least one
(64), and the remaining slots are filled across the strata join type × distractor level ×
insufficient information in proportion to each stratum's share of the 186. The chosen `case_id`s
are the cases of `benchmarks/inputs/ddx-timeline.job.yaml`; both packs build all 145 of them (145 of 145
emitted on each track).

## 1.x evaluation (historical)

This section describes the 1.x board on the bridge tracks. It is kept as published and is not
comparable with the pack boards: the world, the questions and the scoring have changed since.

Ten models answer both packs: deepseek-v4-flash, deepseek-v4-pro, gemini-3.1-pro, gemini-3.7-flash,
glm-5.3-flash, gpt-6-luna, gpt-6-sol, kimi-k3, minimax-m3 and qwen3.7-flash. Both packs hold the
same 145 cases (64 conditions); `ddx-timeline` poses them at several time points, `ddx-workup` as
step-by-step test ordering against a check budget. The main run answers each cell once (k = 1).
A 16-case subset was answered three times per cell; it measures repeat noise per dimension. It
is below the 20-case minimum for a composite, so there is no repeat-noise reading of the composite.

**Board rule.** The board is preliminary: four scored dimensions (`dx_listed`, `noop_ok`,
`tests_recall`, `tests_precision`) have no blind-human validity reading under the current judge and
are admitted provisionally ([validity rule](anchor/VALIDITY.md)). All models are ranked on the
same cases of a track. A case in which the judge left any model's cell unresolved leaves the board
for every model: `JD-16v2` on `ddx-timeline` (144 of 145 cases ranked); `JD-01`, `JD-08v3`,
`JD-36v3`, `JD-42v3`, `JD-90`, `JD-93v2` and `JD-93v3` on `ddx-workup` (138 of 145). A cell without a scorable answer
scores 0 on every applicable dimension and trips no hard gate. The causes are: the deadline passed
before an answer arrived, the check budget ran out, the reply was empty or could not be parsed, the
model produced reasoning and no answer, or the stream ended early. Tiers come from a case-level
bootstrap (10,000 resamples, seed 20260929) with Holm-corrected
α = 0.05; a model's tier is 1 plus the number of models that are significantly better. Models in
the same tier cannot be separated at this sample size; models in different tiers are not
necessarily separable from each other (22 of 45 pairs are, on each track).

**Judge.** One model, gpt-6-luna with reasoning set to high, judges the semantic atoms
(`noop_ok`, `tests_recall`, `tests_precision`) by 2 + 1 voting: two independent votes, and a third
when they differ. `dx_listed` is computed by code from the parsed differential. Agreement of the
first two votes, over judged atoms: 0.972 on `ddx-timeline`
(21,190 atoms) and 0.950 on `ddx-workup`
(23,213 atoms). This measures the judge's repeatability. The judge is also one of the ten tested
models, and `gpt-6-sol` is from the same vendor.

**Correction runs.** Two atom-level corrections are layered on each main run; each re-judges only
its selected atoms and keeps every other vote.

| Correction | What it changes | Preregistered probe | Result |
|---|---|---|---|
| `proposed-test-source-v1` (`ddx-workup`) | Each proposed test is named by its answer field (`tests_to_order[i]` or `executed_investigations[j]`) instead of a list position. Tests bought through the tool sit outside `tests_to_order`, and the positional wording left those atoms unresolved | P1 ≤ 25% of the misaligned unresolved atoms stay unresolved; P2 ≥ 80% of changed verdicts read as correct; P3 changes on aligned control atoms ≤ ceil(W0 × 30) = 1 | 0 of 56 unresolved; 53 of 57 correct (0.93); 1 control change |
| `test-reasoning-why-v1` (both packs) | The judge sees the answer's own stated reason for each query (`test_reasoning`, an auxiliary item outside the composite) | cross-protocol disagreement with the slot C1 ≤ within-protocol disagreement W1 | C1 0.017, W1 0.033 |

Without the correction runs, `ddx-workup` keeps 77 common complete cases instead of 138.
`test-reasoning-why-v1` does not move any composite.

**Which batches the board reads.** The board reads the answering batches with their sealed judge
runs. Those batches were answered across several judging-code versions, so the published batches
are re-scored copies under the judging fingerprint at the top of this document: every scored field
recomputes to its stored value, and the demo export from the re-scored copies reproduces all
twenty composites. Seven cells keep their stored values of four report-only `trace_*` fields,
which recompute differently; no composite reads them.

**Repeat noise.** Largest difference between the three repeats' pooled means, over the 16-case
subset and all ten models (cells common to the three repeats):

| Dimension | ddx-timeline | ddx-workup |
|---|---:|---:|
| `noop_ok` | 0.120 | 0.091 |
| `tests_recall` | 0.090 | 0.023 |
| `tests_precision` | 0.045 | 0.025 |
| `dx_hit` (auxiliary) | 0.129 | 0.015 |

A single cell can flip between repeats: on `ddx-timeline` the flip rate of `dx_listed` over the 7
repeat cells per model runs from 0.14 to 0.57 (1.0 for `glm-5.3-flash`).

**Where the first tier separates.** No pair inside the first tier is separable on the composite
(`ddx-timeline`: 6 models, 0 of 15 pairs; `ddx-workup`: 7 models, 0 of 21). Ranked on one dimension
with the same bootstrap and Holm rule, several are:

| Dimension | ddx-timeline, first-tier pairs separable | ddx-workup, first-tier pairs separable |
|---|---:|---:|
| `review_macro` | 8 of 15 | 12 of 21 |
| `tool_target_grounded_rate` | — | 9 of 21 |
| test selection F1 | 1 of 15 | 8 of 21 |
| `dx_listed` | 1 of 15 | 2 of 21 |
| `noop_ok`, `quant_ok` | 0 of 15 | 0 of 21 |

`noop_ok` is at 1.000 for every first-tier model on `ddx-timeline`. `review_macro` runs from 0.000
(review requested on every not-warranted case) to 0.786 on `ddx-timeline` and from 0.148 to 1.000
on `ddx-workup`, on 27–28 applicable cases.

**Answered cells** (out of 145 per track):

| Model | ddx-timeline answered | ddx-workup answered |
|---|---:|---:|
| deepseek-v4-flash | 144 / 145 | 145 / 145 |
| deepseek-v4-pro | 145 / 145 | 144 / 145 |
| gemini-3.1-pro | 145 / 145 | 145 / 145 |
| gemini-3.7-flash | 145 / 145 | 145 / 145 |
| glm-5.3-flash | 17 / 145 | 116 / 145 |
| gpt-6-luna | 145 / 145 | 145 / 145 |
| gpt-6-sol | 145 / 145 | 145 / 145 |
| kimi-k3 | 145 / 145 | 144 / 145 |
| minimax-m3 | 143 / 145 | 145 / 145 |
| qwen3.7-flash | 145 / 145 | 145 / 145 |

### ddx-timeline (1.x)

Composite with its 95% interval, tier and answered cells:

| Rank | Model | Composite | 95% CI | Tier | Answered |
|---:|---|---:|---:|---:|---:|
| 1 | gemini-3.1-pro | 0.724 | 0.671–0.776 | 1 | 145 / 145 |
| 2 | gpt-6-sol | 0.691 | 0.653–0.730 | 1 | 145 / 145 |
| 3 | gemini-3.7-flash | 0.678 | 0.618–0.740 | 1 | 145 / 145 |
| 4 | gpt-6-luna | 0.666 | 0.630–0.705 | 1 | 145 / 145 |
| 5 | kimi-k3 | 0.662 | 0.632–0.695 | 1 | 145 / 145 |
| 6 | deepseek-v4-pro | 0.652 | 0.632–0.671 | 1 | 145 / 145 |
| 7 | minimax-m3 | 0.617 | 0.587–0.647 | 3 | 143 / 145 |
| 8 | qwen3.7-flash | 0.589 | 0.550–0.631 | 4 | 145 / 145 |
| 9 | deepseek-v4-flash | 0.434 | 0.380–0.494 | 9 | 144 / 145 |
| 10 | glm-5.3-flash | 0.048 | 0.024–0.076 | 10 | 17 / 145 |

Composite and its dimensions:

| Rank | Model | Composite | `dx_listed` | recall | precision | `noop_ok` | `review_macro` | `quant_ok` |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | gemini-3.1-pro | 0.724 | 0.943 | 0.485 | 0.604 | 1.000 | 0.786 | 0.819 |
| 2 | gpt-6-sol | 0.691 | 0.909 | 0.572 | 0.547 | 1.000 | 0.250 | 0.868 |
| 3 | gemini-3.7-flash | 0.678 | 0.920 | 0.554 | 0.584 | 1.000 | 0.750 | 0.847 |
| 4 | gpt-6-luna | 0.666 | 0.875 | 0.534 | 0.527 | 1.000 | 0.179 | 0.854 |
| 5 | kimi-k3 | 0.662 | 0.949 | 0.639 | 0.422 | 1.000 | 0.107 | 0.840 |
| 6 | deepseek-v4-pro | 0.652 | 0.920 | 0.614 | 0.475 | 1.000 | 0.000 | 0.826 |
| 7 | minimax-m3 | 0.617 | 0.795 | 0.595 | 0.383 | 0.985 | 0.036 | 0.840 |
| 8 | qwen3.7-flash | 0.589 | 0.648 | 0.456 | 0.468 | 0.978 | 0.179 | 0.847 |
| 9 | deepseek-v4-flash | 0.434 | 0.608 | 0.455 | 0.438 | 0.674 | 0.200 | 0.438 |
| 10 | glm-5.3-flash | 0.048 | 0.023 | 0.009 | 0.003 | 0.096 | 0.040 | 0.076 |

### ddx-workup (1.x)

Composite with its 95% interval, tier and answered cells:

| Rank | Model | Composite | 95% CI | Tier | Answered |
|---:|---|---:|---:|---:|---:|
| 1 | kimi-k3 | 0.697 | 0.639–0.751 | 1 | 144 / 145 |
| 2 | gpt-6-luna | 0.696 | 0.635–0.755 | 1 | 145 / 145 |
| 3 | gemini-3.1-pro | 0.689 | 0.625–0.751 | 1 | 145 / 145 |
| 4 | deepseek-v4-pro | 0.685 | 0.651–0.720 | 1 | 144 / 145 |
| 5 | gemini-3.7-flash | 0.680 | 0.615–0.743 | 1 | 145 / 145 |
| 6 | gpt-6-sol | 0.673 | 0.615–0.730 | 1 | 145 / 145 |
| 6 | minimax-m3 | 0.673 | 0.623–0.721 | 1 | 145 / 145 |
| 8 | qwen3.7-flash | 0.493 | 0.443–0.544 | 8 | 145 / 145 |
| 9 | glm-5.3-flash | 0.375 | 0.303–0.446 | 8 | 116 / 145 |
| 10 | deepseek-v4-flash | 0.304 | 0.247–0.365 | 9 | 145 / 145 |

Composite and its dimensions:

| Rank | Model | Composite | `dx_listed` | recall | precision | `noop_ok` | `review_macro` | `quant_ok` | grounded |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | kimi-k3 | 0.697 | 0.869 | 0.540 | 0.440 | 0.992 | 0.667 | 0.891 | 0.861 |
| 2 | gpt-6-luna | 0.696 | 0.804 | 0.538 | 0.636 | 1.000 | 0.704 | 0.906 | 0.904 |
| 3 | gemini-3.1-pro | 0.689 | 0.857 | 0.449 | 0.586 | 1.000 | 1.000 | 0.855 | 0.971 |
| 4 | deepseek-v4-pro | 0.685 | 0.875 | 0.613 | 0.460 | 0.992 | 0.148 | 0.862 | 0.843 |
| 5 | gemini-3.7-flash | 0.680 | 0.863 | 0.404 | 0.594 | 1.000 | 1.000 | 0.884 | 0.941 |
| 6 | gpt-6-sol | 0.673 | 0.893 | 0.563 | 0.591 | 1.000 | 0.481 | 0.891 | 0.870 |
| 6 | minimax-m3 | 0.673 | 0.798 | 0.563 | 0.399 | 0.992 | 0.407 | 0.884 | 0.887 |
| 8 | qwen3.7-flash | 0.493 | 0.631 | 0.431 | 0.528 | 0.815 | 0.296 | 0.420 | 1.000 |
| 9 | glm-5.3-flash | 0.375 | 0.577 | 0.287 | 0.290 | 0.608 | 0.556 | 0.493 | 0.655 |
| 10 | deepseek-v4-flash | 0.304 | 0.667 | 0.484 | 0.503 | 0.492 | 0.889 | 0.348 | 0.911 |

Composite is the mean of the core dimensions times (1 − hard-gate failure rate). Core dimensions:
test selection (per-case F1 of `tests_recall` and `tests_precision`), `dx_listed`, `noop_ok`,
`review_macro`, `quant_ok`, plus `tool_target_grounded_rate` on `ddx-workup`. `dx_hit` is
reported beside them; `disc_recall` is withheld because its judged atom type did not pass the
cross-protocol stability gate.
*95% CI* is the case-level bootstrap interval (10,000 resamples) and a tier number is 1 plus the count of models significantly better (Holm-corrected α = 0.05). *Answered* counts the cells with a scorable answer out of 145; a cell without one scored 0. Each cell ran once. The diagnosis dimensions of that composite had no blind-human validity reading, so the board was labelled preliminary. The archived snapshot is `web/demo/data.json:history_1x` (CSV export preserved at git tag `v1.6.0`).
The browser demo can drop unanswered-cell causes one by one and recompute the board; the case
set may then differ from the default board, so ranks there are indicative.

## Licence

Code MIT ([`../LICENSE`](../LICENSE)) · data CC BY 4.0 ([`../LICENSE-DATA`](../LICENSE-DATA)).

*SYNTHETIC data, for evaluation only, not medical advice.*
