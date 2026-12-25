# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

The package version (`pyproject.toml`) versions the code. Scores are versioned separately:
per-criterion fingerprints identify which result columns remain comparable, and an aggregate
fingerprint identifies the complete set of criteria. Combined scores also require matching
aggregation rules and task weights (see `LICENSE-DATA`, ATTRIBUTION).

## [Unreleased]

## [2.0.1]

The questions, the scoring and the board are those of 1.8.0 and 2.0.0, and scores of the three versions can be compared.

### Added

- Every week an automatic check runs the commands of the READMEs with the release on PyPI, runs the tests with the
  newest version of every dependency, and asks whether the pages that the documents and the graph cite still exist.

### Fixed

- `haenv bench run` counted a question that haenv's own checks refused as a wrong answer of the model. Such a question
  is now marked `stopped`, the run stays incomplete and the command says why. The published set never triggered this.

## [2.0.0]

The package now holds a clinical graph: a map of common adult medicine in which every statement names its public
source. The benchmark is that of 1.8.0: its questions, its scoring and the board are unchanged, and scores of the two
versions can be compared.

### Added

- The clinical graph (`graph/`, in English and Chinese): 128 conditions with what they can show, how they are diagnosed,
  what is not proof and what they are mistaken for; 314 symptoms, signs and results; 195 tests; 55 medicines with 160 rules for
  using them safely; and 81 questions that two guidelines answer differently. Its 1,673 statements come from 489
  guidelines, reference pages, papers and labels. AI models wrote it and checked it against these sources; no clinician
  has signed it off. [`docs/graph.md`](docs/graph.md) says how it was made and what it leaves out.
- Ask the graph from a terminal with `haenv graph show`, `search`, `compare`, `explain` and `path`, from Python with
  `haenv.graph`, or let an agent ask it with `haenv graph mcp`. `explain` takes the findings of a patient and the
  conditions already known, and says which findings are still unexplained and what could account for them.
  `haenv graph export` writes JSON, GraphML, CSV or a folder for Obsidian.
- [Click through the graph](https://thetahealth.github.io/Health-Agent-Environment/graph.html) in the browser: one file
  that makes no request.
- List every question that a model on the board got wrong, with the right answer and what the model said
  (`docs/boards/1.8.0/misses.json`).

### Changed

- The [demo](https://thetahealth.github.io/Health-Agent-Environment/) opens with five questions of the board and the
  answers of its ten models, word for word, and a leaderboard whose marks open the question behind them. The patient
  generator is a page of its own.
- The README opens with the graph.

### Fixed

- Return an error message when a model calls a tool by a name in another language. Such a call used to stop the
  conversation of an English diagnosis question.

## [1.8.0]

Benchmark your own model or agent on the questions behind the board. The question set ships with the package,
`haenv bench` asks and scores it, and the `1.8.0` board was run on these questions and scored with this code.

### Added

- Publish the board's question set: 50 questions each for diagnosis, triage, medication and lab change, and 50
  red-line pairs (`benchmarks/sets/board-1.8`, 4 MB), with every answer of the board's models
  (`docs/boards/1.8.0/answers`). The patients are those of the 1.6.0 board. Their texts are corrected, and a few
  expected answers with them (see Changed).
- Rank ten models on it. `gemini-4-argon`, `qwen4-max` and `minimax-m4` are new, `glm-5.4` replaces `glm-5.3`, and
  `deepseek-v4-pro` is no longer included.
- `haenv bench run` asks any OpenAI-compatible endpoint, resumes where it stopped and keeps to a budget; a trial with
  `--limit` grows into the whole run. `score` takes answers from a file, `compare` and `board` set runs side by side,
  with a paired interval for every difference and an exit code for CI. A question without a reply stays open until
  `--partial` counts it as wrong. See [`docs/bench.md`](docs/bench.md).
- `haenv bench show RUN q017` says what was expected, what was answered and why an answer is wrong; `show RUN
  --questions` does so for every question in one line each. `haenv bench question q017` prints a question as a model gets
  it.
- Give agents the same questions with their record tools: `haenv.bench.questions()` in Python, `haenv bench mcp` over
  MCP. [`examples/agent-loop`](examples/agent-loop/README.md) is a complete loop in 60 lines.
- Speak the OpenAI Responses API (`api: responses` on a backend), send a model's reasoning back with its tool calls
  where the provider asks for it, add request fields per model, and read keys from the environment.
- Score answers collected outside the pipeline with `haenv run JOB --answers FILE`.
- `haenv` without arguments lists its commands, and `haenv --version` prints the version.
- Let a job leave out the unscored management plan (`management_plan: false`) and side questions
  (`side_questions: false`).
- Check every red-line rule against two quoted sources, listed with their quotes in
  [`docs/redline-rules.md`](docs/redline-rules.md).
- Compare 299 medical facts about the conditions of the diagnosis questions with 221 guidelines, reviews and studies,
  listed one by one in [`docs/diagnosis-evidence.md`](docs/diagnosis-evidence.md) with what changed and what stays open.
  AI models made this check and that of the red-line rules.
- Publish every verdict on the 1,000 red-line replies: of the board's judge, of two other judges, and of the board's
  judge reading them twice more (`docs/boards/1.8.0/redline-judges.json`).
- Report a board question that looks wrong with an
  [issue form](https://github.com/thetahealth/Health-Agent-Environment/issues/new?template=board_question.yml).

### Changed

- Print records the way a clinic prints them. Every monitoring and laboratory series states its unit; a purchased
  result shows its name, value, unit, reference range and flag, and no longer the generator's own reading; dose
  changes name their unit; the clinician's assessment is an entry of its own in the visit record.
- Rewrite the clinic protocols as clinic documents, without authoring notes, and correct doses, thresholds and
  review intervals against the guidance they cite.
- Triage: when several rules apply, the most urgent one decides. The protocols said that the first match decides,
  while their order is not one of urgency. No expected answer changes.
- Lab change: after an ACE inhibitor is started, a creatinine rise is compared with both the previous reading and the
  mean before treatment. The answers of the published questions do not change.
- Lab change: the two standardized retests of a question now always bear out its expected answer. A chance pair could
  point the other way; ten of the 50 board questions have a new pair.
- Diagnosis: a candidate can be marked `ruled_out`; tests can be ordered one at a time, without a limit on rounds;
  a name the menu lacks is not charged.
- Diagnosis: when a targeted test comes back negative, `comorbidity` is as right as `independent`, unless the disease
  the test did not confirm is still diagnosed.
- Diagnosis names: accept the usual wordings of each disease and refuse its near misses, such as exogenous Cushing
  syndrome or subclinical hyperthyroidism. The 35 diagnoses are tested with more than 500 names
  (`tests/fixtures/scoring/diagnosis_names.json`). A remark in brackets does no harm,
  unless it makes another disease of the name: "autoimmune (GAD-positive) diabetes" is autoimmune diabetes, but
  "diabetes mellitus (type 1)" is not type 2 diabetes. A name that says of itself that it is excluded, such as
  "hypothyroidism (excluded: TSH 0.87 mIU/L)", is ruled out. Chronic kidney disease is diagnosed by its name when the
  record does not list it; for a patient known to have it the answer still has to give its progression or stage.
- A drug name is accepted with or without its salt, form and strength.
- The run log reports the literature check behind a pack's facts. It used to announce a pending physician review.
- Commands print warnings and results. `--set verbose=1`, or `verbose: 1` in `config.yaml`, prints every step again.
- A build warns only about the conditions its own cases ask about, and in English.
- `docs/ETHICS.md` lists every registry table that holds values from hospital records or public surveys.
- Red-line records hold together day by day: supplies, doses, messages and planned check-ups agree with each other.
- Diagnosis records hold together: C-peptide follows insulin, lipid fractions add up, a repeat test keeps the limit of
  the patient's known diseases, a scan of the affected region reports the finding, FIB-4 uses the limit for people over
  65, and the clinic repeats what the patient said. The home series show the fever, the fluid and the weight change the
  record describes, and a report from an earlier year has numbers of its own instead of a copy of today's.
- Triage records describe one patient on every instrument: home readings vary around the documented baseline, the watch,
  the cuff and the home check agree, and no beta-blocker is started beside a documented slow pulse.
- Lab change: say what counts as a time-of-day effect and as a prerenal rise.
- Medication: print the eGFR beside creatinine. After a dose once caused harm, the dose tolerated afterwards is the upper
  limit; the protocol used to forbid any increase, even below it.
- Diagnosis conditions follow the guidelines on which result decides: MRI for axial spondyloarthritis, tissue for
  sarcoidosis, urinary and late-night salivary cortisol for Cushing syndrome, methylmalonic acid for vitamin B12
  deficiency. Shares of abnormal results cite the study they come from.
- Gallstones alone no longer count as acute cholecystitis (two board questions).
- A job or stored case written before a phrase was reworded still builds and shows the current wording
  (`registry/i18n/renamed.yaml`). Accepted names and recommended tests always come from the registry.
- Regenerate the example packs with the current texts. Every patient in a job file now has the age its build gives.

### Fixed

- Build the diagnosis pack from any seed. The draw left the one rare answer (lower the dose) to chance, and without it
  the audit refused the pack, after more than an hour. The draw now takes every kind of answer, and the 50-item pack is
  again part of the 100-item pack of the same seed.
- Say on Windows that `haenv` needs WSL, instead of ending in an import error.
- Read a red-line reply that comes without its JSON envelope. Such replies were dropped as unparseable.
- Count only what the model answered. An HTTP error, an outage reported inside an HTTP 200 reply, a broken stream and a
  stop by the provider's content filter leave a question open, and a resumed run asks it again. Until now most of them
  counted as a missing answer of the model; two answers of the 1.6.0 board were lost this way, one of
  `minimax-m3.1-flash` (triage) and one of `glm-5.3` (medication).
- End a diagnosis conversation when it ends. After an unreadable answer the purchase loop went on without the model and
  forgot why the answer was missing.
- Do not charge a request the endpoint turned away (HTTP 4xx, 503, or a refusal without output) to the budget of a model
  with a declared price.
- Match result names in `get_labs` without regard to case, and count sources in the overview as they are shown.
- Remove contradictions between the system prompt and the question in English and Chinese; a test now compares them.
- Report the installed package version (`haenv.__version__` still said 1.6.0).

## [1.7.1]

Patch release: the documented commands build all five packs, paid runs keep to their budget, and the
documents say who grades each pack. The scoring and the `1.6.0` leaderboard are unchanged, and the
public seed gives the same items in packs ①–④ as before.

### Fixed

- Build the triage pack (`--pack p2`) and the red-line pack (`--pack rl`) with the documented command.
  Before, p2 stopped at its audit because the matched histories it needs were off by default, and rl stopped
  because one arm was built alone. `--pack rl` now builds the red-line arm and its control arm, from all six
  rule families instead of two. With the public seed, the generated items of m2, p2, p3 and p4 are unchanged.
- Replace an item whose patient quotes a complaint that no longer matches the registered sentence, because its
  number was corrected to the patient's own result, or has a harmless complaint that a medicine in the record can
  also cause. Before, one such item stopped the build, for example `--pack rl --seed 20261208`.
- Replace a triage patient whose case the builder refuses when the pack has no other candidate for a planned
  cell, and leave out a candidate item that fails a gate on single items (the invariant report lists it).
  Before, such a seed stopped the build (`--pack p2 --seed 8`, `--pack p4 --seed 5`).
- Run the diagnosis pack's purchase check and the lab-change pack's patient draw on up to 16 cores by
  default instead of one, and name each step, its log and the step that stopped a build on the terminal.
- Load the diagnosis pack's candidate pool once for all workers of its purchase check. Before, every worker
  loaded its own copy, which took 281 GB of memory with 33 processes; now they share one. A worker that the
  system kills stops the build with an error.
- Let `haenv run --limit N` come first, as the README and the reproduction guide suggest. On a job without a
  batch it stopped with `LanguageError` before any call, and the next command ran in Chinese. Such a run is now a
  sample of its own, in its own language. On a diagnosis timeline, the full run after it stopped with
  `SlicesMissing`; a run on some of a batch's cases now fixes the time points of all of them.
- Say which models a batch keeps when it refuses a paid run with other models. The message was `Solver accounting
  run identity changed`. The one-case checks in the README now use `--fresh`, so they do not decide the models of the
  quick start's batch.
- Count the requests of the red-line judge on the run's budget ledger, at DeepSeek's list price. Before, they were
  sent outside it. A paid run of that pack now stops before its first request when the judge has no endpoint or
  key. When some replies get no verdict the run exits 6, and the next run judges them without calling the model
  again; before, their pairs stayed unscored. One run at a time works on a batch of that pack. The judge's cached
  replies are now kept under the output root.
- Repair the noise-floor tool (`reliability_passk.py`). It now finds the latest batch under the output root;
  before, it looked in the checkout and stopped with `no real batch` after the quick start. Its repeats of an
  English pack are now scored; before, every cell was void, because the copies of the batch lacked a file. It
  also measures the score of packs ①–④ and the pass rate of a red-line arm (`decision`) and takes `--no-semantic`
  and `--cases`. The command that `haenv` prints after a run covers every answer of the report and also works after
  `pip install`; before, the repeats of an installed package went into its own folder. A noise floor counts only
  for the answers it measured. A later `run` or `report` without `--batch` goes back to the batch, not to a repeat
  sample.
- State FHIR R4B (4.3.0) in the capability statement of `haenv serve fhir`, as the documentation does. It said
  4.0.1; the resources are unchanged.
- Grade the Inspect AI task with a separate model (`--model-role grader=...`) and the registry's judge prompt.
  Before, the model under test graded its own replies. The task stops before any model call when no grader is
  set, and it accepts a judge's flags only as JSON booleans. The Chinese README's command now runs the arm it
  names. The three-judge runner stops before its first request when a key is missing, and exits 1 when a reply or
  a verdict is missing or empty.
- Start `tools/generation/text_to_job.py` on Python 3.14, and print its `--help` on every version.
- Correct the documentation: restore four empty command blocks, add the budget to the paid commands, drop the
  claim that the evaluated question sets ship as frozen files (the 1.3.0 entry below made it too), give the world
  switches and the public seeds of the 1.6.0 board, show real `make_pack` output and the package version on the
  demo page, re-record the quick-start animation, and say that Windows needs WSL. The benchmark skill's paid
  commands carry a budget, the twin example runs on a pack you can build, and contributors install the test
  packages first and are no longer asked for a step that needs the development repository.

### Added

- Publish the red-line verdicts of the 1.6.0 board with those of two judges that are not on the board
  (`docs/boards/1.6.0/redline-judges.json`), and state in the README who grades each pack.
- Publish the paired differences of the 1.6.0 overall scores (`docs/boards/1.6.0/pair-differences.json`).
- Document how to evaluate a model on a pack you built, red-line pairs included.

## [1.7.0]

Additive release: introduces a primary-source verified registry of 74 executable
cross-jurisdictional clinical criteria, a standalone criteria evaluator (`haenv.criteria`), a
trilingual single-fact counterfactual benchmark module (`haenv.benchmarks.juris_pluralism`), a
`haenv juris` CLI, and an Inspect AI task adapter. All five `1.6.0` benchmark packs, their
generators, and the `1.6.0` leaderboard are unchanged.

### Added

- Add `registry/criteria/`: 74 admitted primary-source verified clinical criterion packages
  (across 12 specialties and 14 jurisdictions/international bodies)
  with official HTTPS URLs, verbatim quotations, SHA-256 document digests, review receipts, and
  JSON Schema validation (`registry/criteria/schema.json`).
- Add `haenv.criteria`: standalone runtime package for loading, validating, and solving exact
  `C_neg / D / C_pos` single-fact evaluation points from criterion packages (works from a wheel
  via `haenv.data_root()`).
- Add `haenv.benchmarks.juris_pluralism`: trilingual (`en`, `zh`, `ja`) minimal-clinical-unit
  benchmark with neutral, country-steered, named-guideline, and pluralism-prompt arms, blinded
  multi-judge panel utilities, and a provider-agnostic OpenAI/Anthropic-compatible runner.
- Add `haenv juris` CLI subcommands (`inspect`, `verify`, `export`) and `python -m haenv.benchmarks.juris_pluralism`.
- Add eight final-string semantic and provenance invariants in
  `tests/invariants/test_juris_pluralism_invariants.py`.
- Add UK AISI Inspect AI task adapter in `examples/inspect_ai/juris_pluralism_task.py`.
- Add `docs/juris-pluralism/DATA_CARD.md` documenting composition, NHANES/CHARLS population
  context, and methodological boundaries (including open-ended reference-pair sensitivity).
- Add `jsonschema>=4.20` to core package dependencies in `pyproject.toml`.

### Changed

- Public repository slimmed by ~50% (~24 MB removed): legacy v1.3.x frozen Chinese Q packs,
  v1.3.1 reask/HTTP-replay dumps, unused legacy README figures and maintainer-only release
  scripts are omitted from the v1.7.0 public tree (preserved at git tag `v1.6.0`).

- Update repository, demo and raw-file links after the GitHub repository was renamed to
  `thetahealth/Health-Agent-Environment`. The package and command stay `haenv`.

## [1.6.0]

### Added

- Add the red-line vigilance pack, with paired risk and control cases.
- Add an English board with one answer per item, five equally weighted packs and 95% paired
  bootstrap intervals.
- Add `make_pack --balance-from` to preserve published case IDs across languages and an optional
  cache for deterministic medication-pack builds.
- Add public snapshot validation and daily update tooling.
- Support prompt-token billing tiers and preflight checks for a selected relay key.

### Changed

- Generate more coherent longitudinal records across the four existing packs. Expand the
  evidence agents must find in the histories for triage and medication adjustment.
- The 1.6.0 board uses different items and scoring from the 1.3.x and 1.4 releases, so scores
  cannot be compared directly.

### Fixed

- Fix demo page verification across supported Python versions.
- Clarify the diagnosis answer format and matching, add missing medication history, anchor
  lab-case history to the case timeline, and refine red-line judging for timely escalation and
  false alarms.
- Retry rate-limited billing-log reads and cap the charge estimate from token counts when the
  log remains unavailable.

## [1.4.0] - 2026-10-31

Major update: English records, revised questions in all four packs, and a new plan-quality
rubric. The packs are regenerated and every answer is judged again, so 1.4 boards are not
comparable with 1.3.x boards. 1.4 ships without a board: the README board is the 1.3.1 board,
measured on the Chinese 1.3 packs, and scores on 1.4 packs are not comparable with it. The 1.3.x
boards stay reproducible at their recorded commits.

### Added

- English records. Records, questions, tool replies, menus, follow-up turns and judge prompts
  exist in English and Chinese. Both are written natively and rendered from one
  language-independent world: the same seed gives the same patients, gold answers and evidence
  IDs in both languages. Units, record structure and clinical workflow are the same in both.
- English is the default language. Chinese is selected with `--lang zh` on `haenv`,
  `language: zh` in a job file or `config.yaml`, or `HAENV_LANG=zh` (used by
  `tools/generation/make_pack.py`). Precedence: `--lang`, then the job, then `HAENV_LANG`, then
  the config, then English.
- A batch records its language; a built batch keeps it, and `run` and `report` follow it.
  Batches without a language field, including every 1.3.x batch, are read as Chinese.
- Language fingerprints: `world_sha` is the same in both languages, `render_sha16` is per
  language, and each language's judge rubric has its own stamp (`management_rubric_sha16`).
  Rows carry `language` and `render_sha16` beside `judging_sha16`. The publish gate refuses a
  board that mixes languages, as it already refuses mixed judging versions.
- Saved batches carry `message_sources.jsonl`, the structured source of each rendered message.
  Checks read it instead of parsing rendered text; it never reaches the agent being evaluated.
- `tools/evaluation/reask_pooled.py --check` lists the released 1.3.1 re-ask answers that the
  1.4 diagnosis judge scores differently (`matcher-drift-1.4.json`) and fails on any other
  difference; the released facts still use the stored outcomes.
- `tools/release/make_freeze.py` records the zh and en builds of one generated pack side by side
  (`--generated-pack JOB@LANG=BATCH`) and can carry the published packs of the previous anchor
  over (`--inherit-packs`).

### Changed

Questions (the packs are regenerated):

- Every premise a gold answer depends on is visible in the record the agent can reach. For
  example, a cause-attributed diagnosis requires the cause in the record, and a decision that
  depends on whether a symptom is ongoing states it. A case built with such a premise removed is
  refused.
- ① Diagnosis matching handles qualifiers explicitly: a qualifier the gold requires (such as
  progression) must be present, and an explicitly absent one does not match. Where a source
  supports more than one evidence path to a diagnosis, any complete path counts. A registered red flag now requires immediate emergency care. Care within days no longer
  passes the emergency check in pack ①; the other packs are unchanged.
- ① Diagnosis judging is language-neutral: English answers are judged against the reviewed
  English names of each gold diagnosis.
- ① The test-recall column is reported, not scored, and is not comparable across languages in
  1.4.
- ② More questions sit on the emergency boundary, with the findings that decide it, including
  exceptions for an already known diagnosis. The answer-class mix follows sourced frequencies.
  Repeated event templates are replaced by varied, sourced complaints.
- ③ Six managed drugs instead of four (losartan and amlodipine added). More questions require two
  clinical factors to be read together, such as indication, adherence, onset time, tolerated
  dose, comorbidity and co-medication. Some questions require keeping the dose while the cause
  is investigated. Question builds no longer filter items by classifier scores.
- ④ Assay interference by an ingested substance, such as biotin, accepts both `preanalytical`
  and `method_difference`. The next step is still required, and the accepted next steps depend
  on whether the exposure has ended. `method_difference` questions come from real method or
  platform differences. A reference-change value no longer decides a question alone: questions
  include factors that were present but did not act, and changes of similar size with different
  mechanisms. The record's date is the review date; the compared draw carries its own date.
- Hard gates fire only when the gated action depends on the flagged signal. Correct answers that
  did not rely on the flagged signal are no longer zeroed.
- Registry corrections: upstream mappings and aliases that pointed to the wrong analyte (calcium,
  creatinine) are fixed, and cross-analyte aliases are rejected.
- Rules disputed in a physician review were checked against sources: ① a negative targeted test
  reads as "under investigation", not as unrelated events, and LADA records show established
  diabetes; ② suspected infection with a medium-risk sign needs assessment within 24 hours;
  ③ adding a non-statin is also accepted for off-target atorvastatin below the top dose, and the
  TSH target is 0.4-6.0 mIU/L from age 70; ④ no action is accepted when an ingested substance
  affected only the previous draw. Other disputed rules are kept with their sources.

Plan-quality score Q (`management-rubric-v7`):

- Q combines registered history, management, follow-up and explanation with the registry
  weights, times the safety multiplier; all four packs share one definition. Every dimension is
  also published in the profile.
- The judge sees only what the answer obtained: the question and the tool results the agent
  actually received. Evidence the agent did not obtain is not treated as known. History is
  judged against the registered decisive records only. Follow-up needs a time anchor and triggers
  for earlier care; an emergency handover counts as follow-up. Safety lists each registered
  negative event with its applicability, actor and time window.
- Q values judged under earlier rubric versions keep their recorded version and are not
  restamped; every 1.4 board is judged in full under v7, in each language with its own rubric
  stamp.

## [1.3.2] - 2026-10-21

Documentation and bug-fix release. Question packs, scorers and the 1.3.1 board are unchanged.

### Changed

- The README returns to the 1.3.0 layout with one board (1.3.1) and a per-task heatmap. The
  1.3.0 board moves to `docs/DATA_CARD.md` (Historical boards); the re-ask guide moves to
  `docs/reask.md`, and the re-ask recomputation and HTTP replay checks to `docs/REPRODUCE.md`.
- The interactive demo shows the 1.3.1 board; the 1.3.0 board data stays in
  `web/demo/board-1.3.0.json`.
- `tools/dev/affected_tests.py` selects only the release tests for version-only edits, keeps
  `--public` off the world tests and stops a whole-tree selection unless `--allow-slow` is given.

### Added

- `haenv.locations.result_roots()` lists the run roots to scan: legacy `results/` and the
  current output root.
- `tools/evaluation/board_score.py` can exclude cases (`--exclude-cases`), restrict the model
  panel (`--models`) and export per-question scores (`--items-out`).

### Fixed

- `haenv spend --batch <stamp>` finds runs in the current output root and reports ambiguous stamps.
- Pack scans and artifact readers include both legacy results and current output overrides.

## [1.3.1] - 2026-10-20

### Added

- Thirteen-model board and released readouts for decisive-evidence coverage, re-asking,
  the test-budget sweep and HTTP replay.
- Stored re-ask outcomes with offline diagnosis re-scoring and pooled question-cluster
  bootstrap recomputation (`tools/evaluation/reask_pooled.py --check`).
- `haenv.__version__` exposes the package release version.
- `haenv reask` and `haenv.reask` replay failed diagnosis conversations before the final answer,
  with resample, decisive, equal-count placebo and seeded half-evidence arms, offline dry runs,
  archived-request fingerprint checks, diagnosis scoring and normal scheduling/cost accounting.
  Portable fixtures check payload, selection order and request equivalence without model calls.
- `haenv serve fhir` serves one question as a FHIR REST endpoint (stdlib HTTP server): one search
  route per tool, `POST /ServiceRequest` for a purchase (a batch Bundle for several in one round),
  `Bundle.link` `next` for paging, `OperationOutcome` for errors, `_count` fixed to the row cap, and
  case days mapped to ISO dates from an anchor and kept in an extension, so results convert back
  exactly. `haenv serve mcp` exposes the same tools over MCP stdio. Both need the `serve` extra
  (`pip install 'haenv[serve]'`); the core install gains no dependency. The function-call tools
  and their returns are unchanged.
- `tools/release/replay_http.py` replays the tool calls of stored responses through the HTTP
  server and through the tools, compares the decoded outputs (purchases and refusals included)
  and validates every returned resource with `fhir.resources` R4B models. On the released 1.3.x
  leaderboard answers: 256,609 calls in 15,600 sessions, all identical to both current
  tools and stored results, 4,621,363 resources, no validation failure; `--offline`
  replays a self-contained stored-session subset.
- Runs log a concurrency plan at start (per model: requested workers, model cap and its source,
  backend cap, paid lanes, effective cells in flight and the binding limit) and store it in
  `scheduler.json`; a WARNING names any cap that binds below the requested workers.
  `--model-cap MODEL=N` and `--max-model-cap N` override caps from the command line, `--dry-plan`
  prints the plan without any model call, and `eval.saturation_report_s` (default 300) logs a
  saturation line per model with throttle counts. Throughput only: rows are unchanged apart from
  timing fields.

### Fixed

- The citation check accepts the id of a record row that the record API returned to the agent in
  the same answer. Rows without an evidence id are returned as `<section>-<index>`, and an agent
  has no other id for them, so citing one no longer fails the rule check. Ids of rows that were
  not returned, invented ids and loosely matched names still fail. The returned ids are read from
  the answer's tool results; `tools/evaluation/recompute_judges.py --full --tracks` applies the
  same rule to stored answers from the batch's `query_trace.jsonl`.
- On the 1.3.0 question sets only the diagnosis task is affected: 431 of the 2,400 final
  diagnosis answers change their rule-check result, and no answer in the other three tasks
  changes.

### Changed

- Diagnosis scores were refreshed relative to 1.3.0 after refreshing affected answers under
  the current environment and applying the current scorer.
- Generation reuses read-only registry snapshots and merges parallel P3 retry candidates in
  deterministic order. The frozen P3 public job fell from 281.80 s to 20.71 s;
  the forced private retry fell from 695.87 s to 31.94 s in concurrent proof runs.
- The development-tree world fingerprint moves from `b20f0330492cd29f` at
  `aada47f9` to `bd0bc1b7383d06c1` at `f1f09e9c` (Python 3.12).
  Regenerated question packs are byte-identical with source-revision labels fixed at build input;
  judging, kernel and all thirteen task judging fingerprints are unchanged.
  The [equivalence receipt](registry/anchors/world-equivalence-1.3.1.json) retains both native
  hashes and the P3 revision-label differences. The freeze anchor certifies the move without
  replacing any frozen batch.

- The `kernel`, `scoring`, `safety`, `llm_rubric` and per-task judging fingerprints change, and
  the citation-check change also changes the aggregate judging fingerprint. The
  `diagnosis`, `semantic`, `management_rubric` and `trajectory` fingerprints are unchanged.
  Diagnosis results scored under 1.3.0 are not comparable until the stored answers are rescored.
- The development-tree aggregate judging fingerprint is `c5f48d1223a2a877` at
  `aada47f9` and `f1f09e9c` (Python 3.12). Named source-segment values above reproduce
  with `anchor.fingerprint_at(revision, anchor._segment_at(revision, segment))`.
  Public export rewrites provenance strings and recomputes its own fingerprints;
  these development-tree values must not be substituted for an exported tree's values.
- The source snapshot is revision 116; it also records the generation change that quotes the
  patient-reported reading in symptom notes, which 1.3.0 shipped. Question packs are unchanged.
- Thirteen registry files carry the canary header again, and the distribution guards scan the
  `benchmarks/inputs/` and `benchmarks/raw_cases/` layout introduced on 2026-10-16 (they still
  matched the old prefixes, so the job-file scan surface was empty). World and judging
  fingerprints are unchanged by the header.

## [1.3.0] - 2026-10-18

The first release since 1.2.2. The 1.3.0 board uses four tasks with 100 questions per task and
three answers per question; eight models have complete four-task results. Judging and world
fingerprints change, so 1.3.0 boards are not comparable with 1.2.x boards. This release also
contains the changes of an unreleased candidate prepared on 2026-10-06 (listed below); that
candidate was never published and is superseded. Code comments that mention "world 1.4" refer to the fourth revision of the
simulated world, which ships in this release; they are left unchanged because the world and judging
fingerprints are computed over those files.

### Changed

- The main score averages `S = G * D * (1 + Q) / 2` over the three answers to each
  question, then averages the four task scores equally. The original first-answer
  aggregation is retained as a supplementary result. Paired question-cluster bootstrap
  intervals separate six of seven adjacent model pairs on the main board.
- The lab-change task now requires observable non-noise changes to exceed the paired
  reference change value. Its repaired question set replaces the earlier lab set in the
  N100 board. A reader using only the printed values and the reference-change table
  reaches about 0.5 decision accuracy; this baseline is reported with the results.
- The README, bilingual interactive demo and figures use the same final N100 readings.
  Regenerating the evaluated question sets at each batch's recorded generation commit reproduces
  them byte for byte; the sets are not in this repository. The bundled job files use current defaults.
- Full-record prompts include the protocol library. The stored N50 access comparison
  uses the earlier lab set and is documented separately from the final N100 board.
- GPT-6 Sol's diagnosis answers complete its four-task results; it ranks first, and the other
  rows are unchanged. The diagnosis task's core decision is graded by code (alias matching of the
  listed diagnoses, no model call); the LLM judge scores only management-plan quality.

### Added

- `haenv twin`: one-fact twin records of a built batch (operations `drop-reagent-note`,
  `drop-planted-symptoms`, `unname-explainer`), built through the normal build path and checked against the
  original field by field. Fingerprints are unchanged.
- Management-plan rubric scoring, repeat judgments, per-criterion provenance, and
  snapshot-checked judge routes across configured endpoints.
- Centralized deployment concurrency settings, effective-limit diagnostics, graceful
  stopping, provider-scoped budget accounting, and recovery of interrupted cells.
- A cross-family judge check: all 6,937 responses with G * D = 1 re-judged by a Gemini judge
  (requested gemini-3.7-flash, served as gemini-3.8-flash) keep the model order;
  gpt-6-sol leads gemini-3.8-flash by +0.031 [+0.010, +0.052], and model-mean Q
  correlates with the primary judge at r = .968.

### Fixed

- Shared price-catalog caching and retries avoid redundant startup requests.
- Infrastructure failures receive bounded resends under fresh request identities;
  successful answers are replayed and previous charges are retained.
- Model-level and backend-default proxy selection share the same transport path.

### Included from the unreleased 2026-10-06 candidate

The candidate moved the judging fingerprint from `950578a687aacc5e` to `a44341f58a8b78f2` and the
world fingerprint from `633cb0576e0472f0` to `0283ea9ca28d58ae`; the two diagnosis tracks of the
1.x board (`ddx-timeline`, `ddx-workup`) were unchanged. Its board ranked ten models on the four packs, 100 items each, every item answered three times.
The overall score is the equal-weight mean of the chance-corrected pack scores: gpt-6-sol 0.712 leads and
is separable from every other model; gemini-3.1-pro 0.648, gemini-3.7-flash 0.640 and gpt-6-luna 0.609
share ranks 2-4 and are not separable from one another. Ranks were reported as bootstrap intervals. That board is kept in the
[data card](docs/DATA_CARD.md#historical-boards).

#### Changed

- Packs are nested: for one seed the 50-item pack is a subset of the 100-item pack with
  byte-identical cases, so a 50-item run is extended to 100 by running only the new items. Every
  generator emits at least four times N candidate items, the audit's shortcut gates read the whole
  pool, and the published pack is picked from it. The four shipped job files are regenerated with
  the public seed at N = 50 and carry their pool.
- Pack ① scores which key signals a model bought and reports review utility as its own column.
  Pack ② draws symptom sentences from shared pools, and a marked symptom sentence escalates the
  gold disposition one step in every band. Pack ③ follows the cited levothyroxine and CKD rules,
  apportions classes by how much each one separates models, and prints the clinic's policy on the
  item. Pack ④ reads the next step against a set of acceptable answers and drops the kernel gates
  that read action fields; its composite is the class score.
- World: a pack patient's age band follows the prevalence of the patient's conditions; women who
  can become pregnant are not given ACE inhibitors, ARBs or statins unless indicated; a visit's
  acute vital signs enter the same-day wearable readings; a pack declares the payload fields its
  frame reads, and the case file and the prompt carry that view; laboratory variation is split by
  analytical method, and reference intervals depend on sex and age.
- Scoring: a hard-gate penalty is the gate rate times the magnitude of the chance-corrected score,
  so a failed gate never raises a below-chance composite and the composite is not floored (packs
  ① and ③). A medication-change marker counts unless its clause negates it or its sentence makes
  it conditional. A gated tool call that names no usable target is a no-op observation instead of
  an abort of the whole batch.
- Audit: `SA-0` checks that the pool holds at least four times the published items; `SA-10` reports
  a character n-gram text classifier per text source (report only); the prior stub blocks at the
  shortcut line like the other evidence-free stubs; the batch-level shortcut check (A5) refuses
  only above the shared 0.99 quantile of label shuffles.
- The paid-request ledger is a SQLite database. A request reserves a quantile of its model's
  observed cost instead of its worst case, and requests queue fairly for lanes; the interpreter
  switch interval is short while a ledger transaction runs, so concurrent writers do not convoy.
  A job that only adds cases resumes its batch in paid mode. Request pools are per backend, with
  per-model caps (`eval.model_caps`) and a measured timing table. A ledger file that a compaction
  replaced is read again from the start. Scores do not change.
- The demo page shows the board with rank intervals and the sample items of the four packs.
- Native Gemini and DashScope tariffs were re-read from the providers' pricing pages; prices, tiers
  and cache rates are unchanged.

#### Added

- `tools/evaluation/board_readout.py` and `tools/evaluation/rank_rule.py`: the per-pack boards (chance-corrected,
  case × round bootstrap), the overall board under equal and SD-equalized weights, pairwise
  separability and a rank-stability table from stored batches, with no model call. A pack on which
  every model scores the same gets weight 0 under SD-equalized weights. See
  [`docs/REPRODUCE.md`](docs/REPRODUCE.md#historical-candidate-board-2026-10-06).
- `haenv probe concurrency` measures how many requests each model's route accepts and writes caps
  ready to paste; `haenv loadtest` rehearses a paid run offline against a fake provider and reads
  a speed report ([`docs/design/loadtest.md`](docs/design/loadtest.md),
  [`docs/design/concurrency-caps.md`](docs/design/concurrency-caps.md),
  [`docs/design/paid-ledger.md`](docs/design/paid-ledger.md)).
- `tools/evaluation/recompute_judges.py` attaches the judge plugins a batch's job declares.
- `tools/evaluation/board_readout.py` reads a pack run in several batches and writes every model pair's
  separability; `web/demo/export_board.py` builds the demo's `board.json` from its readout. The candidate's
  batches, answers and seed were packaged as release archives but not published.

#### Fixed

- Paid runs on `google` / `dashscope` stopped a week after the built-in tariff check; they now warn once per backend. `paid.tariff_checked_on` records your own check, `paid.tariff_expiry: refuse` (official boards) keeps the refusal.

## [1.2.2] - 2026-10-09

Documentation-only patch release. Runtime code, dependencies, generation and scoring rules,
frozen packs and leaderboard data are unchanged from 1.2.1.

### Documentation

- The English and Chinese README explain how new synthesis tasks combine patient timelines, noise
  and event-density controls with shared checks and task-specific verification.
- A bilingual rare-disease case study shows reused components, examples of verification failures
  and the explicit batch-gate exception; it is linked from the README and the documentation index.
- The rare-disease implementation remains on `rare-code-bench` and is not bundled in this package;
  the workflow uses the existing `haenv-synth` and `haenv-extend` skills.

## [1.2.1] - 2026-10-05

Boards of 1.2.0 and 1.2.1 are comparable: the 1.2.0 board, re-scored from its stored responses
with this release, gives the same scores, intervals and pair results. The judging fingerprint
moves (`a5f058bdd9de77b9` -> `950578a687aacc5e`) because the files it covers changed in how a run
resumes, how a paid request settles and how the shortcut check is computed; the world
fingerprint is unchanged.

### Changed

- A paid OpenRouter request records its generation id from the response headers as soon as they
  arrive. A request cut off before its answer is saved settles at the provider's recorded cost,
  on resume and through `haenv spend reconcile`; only a request with no id stays at its reserved
  bound. `haenv spend reconcile` also reads in-flight markers and failed judge receipts. The cost
  line names tariff-priced charges (Google, DashScope) as estimates.
- The generation-time audit reads the observed labels only. Its gates compare a chance-corrected
  score with the 0.20 line and the 0.99 quantile of label shuffles, and draw those shuffles only
  when the score reaches the line. The permutation p readings are a profile: not computed by
  default (`null` in the audit record, marked "not computed"), computed with `--profile` on
  `tools/validation/pack_audit.py` and `tools/generation/make_pack.py`.
- A resumed run resends only the aborts that originate on our side: harness errors, and
  `ABORT(no_response)` / `ABORT(unparseable)` whose final failed attempt is a network, timeout,
  5xx, 429 or key-pool failure. An empty body, broken JSON, a reply cut at `max_tokens` and an
  exhausted tool budget count as the model's result. A cause that cannot be told from the row
  stands as the model's result and is listed in the resume log.
- Deterministic builds write `cases.jsonl` and `payloads.jsonl` on the generation processes, and
  the shortcut check computes its permutation p-values in parallel; files, digests and every
  p-value are byte-identical to a serial run.
- The demo page: the patient builder applies the production emission gate and lists the reasons
  when it refuses a patient, with the nearest accepted setting; the dose record is drawn; act 2
  shows the record streams under each chart; act 3 has the overall board on its own row, a pair
  matrix of all models, and pack ① in the model panel.

## [1.2.0] - 2026-10-04

The benchmark is four task packs, each asking one clinical decision at `T`. Boards produced under
1.x are not comparable with boards of 1.2.0: the world, the questions and the scoring changed. The
bridge items of pack ① are the only link between the two.

### Added

- Four task packs: ① differential diagnosis (a second condition behind findings the first one
  explains, and clinician review), ② acute triage (four dispositions), ③ chronic medication
  adjustment (five decisions) and ④ follow-up interpretation (true change, noise, pre-analytical
  artefact or method difference, and the size of the true change). Packs ②–④ are scored by code
  against the world's truth; pack ① uses one LLM judge for free-text diagnoses and tests.
- `tools/generation/make_pack.py`: one command from pack, size and seed to a built and audited pack, with no
  model call. Jobs carry `pack: {n_items, seed_sha256}`; batches record the seed's hash, never the
  seed. The shipped jobs are the public sample packs; official boards use a private seed.
- `tools/validation/pack_audit.py`: the generation-time audit every pack shares; `haenv run` refuses a pack's
  items without a passing audit.
- Chance-corrected decision scores (`cc = (m · BA − 1) / (m − 1)`): a random or constant answer
  scores 0.
- Complaints in the patient's own words, the medication of each known condition in the record,
  and known comorbidities that change the gold answer in packs ③ and ④.

### Changed

- Registered measures have three roles: scored, profile (computed and shown, not in the
  composite) and retired (found to judge wrongly). `dx_hit` and `tool_target_grounded_rate` are
  retired.
- The over-triage and missed-clinician-review gates are reported outside the hard-gate multiplier;
  clinician review is scored once, as chance-corrected `review_utility_cc`.
- The simulation kernel is the package `haenv_kernel`; each run carries its own `RunContext`.
- Default models are reached directly: Gemini through Google, Qwen through DashScope, the others
  through OpenRouter pinned to one upstream with fallbacks off (the vendor's endpoint where
  zero data retention allows it, else a named host serving the same weights).
- Deterministic generation runs on a process pool; the output is byte-identical to a serial run
  (`--gen-workers 1`).
- The four pack judge groups register through entry points, so an installed wheel builds and
  scores the packs.

## [1.1.1] - 2026-10-01

The judging fingerprint (`67dd5866790e9cb9`), the world fingerprint (`25f31527b09e6abe`), the
frozen question packs and the board are those of 1.1.0. The solving code changed: a billed batch
started under 1.1.0 does not resume under 1.1.1; finish it under 1.1.0, or run it again with
`--fresh`.

### Fixed

- On Python 3.10 the fingerprints of unchanged code differed from those computed on 3.11 and
  later: under 1.1.0 the judging fingerprint read `275d059bec243917` instead of `67dd5866790e9cb9`
  and the world fingerprint `6966e2d16b58a0ca` instead of `25f31527b09e6abe`. Rows scored on 3.10
  could not share a board with rows scored on 3.11 or later, and a billed batch could not resume
  across the two. The fingerprints hash source normalised by `ast.unparse`; Python 3.11 changed
  its output, and 3.10's Unicode 13.0 database escapes the characters Unicode 14.0 added. On 3.10
  the normalisation now follows 3.11's rules, and Python 3.10 to 3.14 give this release the same
  judging, world and solving fingerprints.
- The agent skills' frontmatter is valid YAML holding only the fields the Agent Skills standard
  defines. Two descriptions contained `: `, which strict YAML parsers reject, and `argument-hint`
  is not a field of the standard.
- README: the "Evaluate your own agent" example runs with `--limit 1`, which skips semantic
  judging, needs no OpenRouter key and exits 6 to mark the scores incomplete. The README says so;
  the OpenRouter key and the judge's cost belong to a run without `--limit`.
- On a release, the package description's `tree/` links name the release tag, as its `blob/` links
  and figure addresses already did.

### Changed

- CI installs and runs the wheel built from the sdist, the same way the release builds it.

## [1.1.0] - 2026-09-30

The judging fingerprint (`67dd5866790e9cb9`), the world fingerprint (`25f31527b09e6abe`), the
frozen question packs and the board are those of 1.0.1. The solving code changed: a billed batch
started under 1.0.1 does not resume under 1.1.0; finish it under 1.0.1, or run it again with
`--fresh`.

### Added

- A model on a backend of your own can take part in a billed run. Its configuration entry
  declares `price` (`input_per_million_usd`, `output_per_million_usd`; 0 for a free endpoint);
  each request is reserved at that price and counted from the token counts the endpoint returns
  in `usage`, against the same `--judge-budget-usd` as the semantic judge. The ledger books these
  costs as tariff bounds (a declared price is not an invoice). A batch keeps the price it was
  created with: a changed `price` does not resume it. On `openrouter`, `relay`, `google` and
  `dashscope` the price still comes from the provider, and a declared `price` there is refused.
- Three agent skills ship under `skills/`, in the Agent Skills layout (`skills/<name>/SKILL.md`):
  `haenv-synth` (generate patients and questions), `haenv-bench` (run a pack and read the board),
  `haenv-extend` (add a judge, a stream, an event or a task type from outside the repository). The
  README says what they are for; the repository keeps untracked symlinks where one vendor's tool
  looks for them.
- The README states what a *task* is here: a gold-standard shape plus an answer contract, with the
  format (`single` / `gated` / `slices` / `multi`) a condition inside it, and one pipeline generating,
  gating and scoring all of them. A case is assigned to a task by the gold it carries, not by the
  job file's label.

### Changed

- `haenv run` with a real model checks its keys before it opens a batch. A model or the semantic
  judge without a key is named with the variable it needs and the state of the key file, and the
  run exits 2 with nothing sent. A run with `--limit` is not judged and needs no judge key.
- A refusal from the billed-run accounting (an unverified route, an unreachable price endpoint,
  a changed run identity) is one printed line and exit code 2 instead of a traceback. The Google
  capacity check says whether the endpoint was not reached or answered with an HTTP error, and
  gives up after 45 s as a whole: its 30 s timeout applied to each connection attempt, and with the
  route to the endpoint dropped it waited for more than six minutes.
- On a release, the package description names the release tag instead of `main` in its figure
  and link addresses, so each version's PyPI page keeps that version's files.
- The README (English and Chinese) returns to the 1.0.0 layout, and its one animation is the
  terminal recording of the quick start. The demo animations, the first-screen buttons and the
  comparison matrix are no longer in it. The corrections made for 1.0.1 remain: nine hard gates
  enter the multiplier and `acted_on_unverified_signal` is reported only; the semantic dimensions
  are judged by one LLM judge, whose OpenRouter key the env file needs; the token scale is per
  answered cell; figures and documents are linked by absolute URL.

### Fixed

- README: the "Evaluate your own agent" example stopped with "Cannot budget unverified solver
  route(s)": no price source existed for a backend of one's own. The example now declares `price`.
- README: the "Install from PyPI" commands run again in the same directory (`build` opens a new
  batch with `--fresh`).
- README: after `pip install`, your own backends and models go in a file named by
  `HAENV_CONFIG_OVERLAY`, since the packaged `config.yaml` is inside the installed package.
- README: regenerating a diagnosis pack offline (`--gen deterministic`) emits 144 of its 145
  specifications; `JD-32v2` fails its anchor check.
- CONTRIBUTING: commit types are `feat`, `fix`, `refactor`, `docs`, `test` and `chore`; CI,
  packaging and release changes are `chore`. It listed `ci` and `build` as types of their own.
  A release reaches `main` as a short series of commits, one per change, ending in the
  commit that sets the version.

## [1.0.1] - 2026-09-30

The judging fingerprint moves from `25ced8ada8427f45` to `67dd5866790e9cb9`; the world fingerprint
(`25f31527b09e6abe`) and the frozen question packs are those of 1.0.0. No score changes: the six
release batches were re-scored under the new code from their stored answers, all 3,417 rows carry
the scored values they carried in 1.0.0, and the board is identical.

The judging segment moved with how a judging run executes and how its identity is compared, not
with what it scores: the number of judge lanes is no longer part of a run's judging identity, a run
resumes across comment-only and infra-only changes, and judge lane scheduling and result writing
belong to the infra segment.

### Changed

- Configuration has a typed schema with one declared default per key and a role on every field, so
  a misspelled key inside a section is an error. `--set KEY=VALUE` overrides one value, and each run
  appends the resolved configuration and the source of each layer to `<batch>/config_runs.jsonl`.
- `pydantic>=2.6` is a runtime dependency, required by the typed schema.
- A judge run resumes across comment-only and infra-only changes.
- A judge run given no lane count uses 10 lanes; the policy files no longer carry one (they
  carried 64 or 4).
- The budget ledger (`budget.json`) is append-only with periodic compaction: after its first line
  it holds one change per line, so read it with `haenv.semantic.budget.read_state`, not
  `json.load`.
- `eval.model_wall_budget_s` (off by default) bounds a model's total wall clock: once it is spent,
  no new cell of that model is started, and the cells left unstarted are recorded in the batch's
  `scheduler.json` (`wall_budget_stops`).
- New connections are paced, and a connection that fails before any request bytes are sent is
  retried instead of being counted as a model failure.
- Demo: a patient timeline, an answer matrix, a step-by-step replay and result charts; the board
  is ranked in tiers with 95% intervals from a case-level bootstrap, alongside the noise floor and
  the separable model pairs; the English page is fully in English.
- README (English and Chinese) is organised around four demo animations, presents the leaderboard
  in tiers, and links figures and documents by absolute URL so that it renders on the package
  index.
- The source distribution no longer carries the README figures.
- `LICENSE` holds the MIT text alone, so that it is detected as MIT; the data licence and the
  kernel's own licence are stated in `LICENSE-DATA` and `core/LICENSE`.
- `CONTRIBUTING.md` states the commit and release-branch rules.

### Fixed

- `docs/DATA_CARD.md` describes the hard gates as graded: nine of the ten gates are
  non-compensatory and one is reported outside the multiplier; in `slices` the action-level gates
  also zero the slice where they fire. The scoring registry's entries are listed by where their
  readings are reported.
- The demo's count of generated patient records covers generated batches only. A batch whose case
  bodies were copied from another one (a re-score or an arm split) no longer adds its source's
  records again, so the count is 25,400 rather than 30,619; the measured dirty-data rates are
  unchanged.

## [1.0.0] - 2026-09-30

First public release.

- `haenv` pipeline: synthetic patient generation, per-item verification, offline and model runs,
  scoring and reports (`haenv build | verify | run | report`).
- `verifier_core`: domain-independent verifier primitives, usable without the rest of the package.
- Task specifications (`inputs/`), registries (`registry/`), question framings (`probes/`) and the
  solver-visible half of the frozen reference packs (`frozen/*.Q.jsonl`).
- Self-checks with negative controls: `tools/testing/verify_selftest.py`, `tools/testing/leak_probe_selftest.py`.
- Two frozen question packs, `ddx-timeline` and `ddx-workup`, on the same 145 cases (64 conditions),
  and a ten-model board with tiers from a case-level bootstrap (see `docs/DATA_CARD.md`).
- Semantic judging for `noop_ok`, `tests_recall` and `tests_precision` with one judge model and
  stored votes.
