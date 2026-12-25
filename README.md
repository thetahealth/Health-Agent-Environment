<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_banner_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_banner_light.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_banner_light.png" alt="Health Agent Environment (HAEnv) — synthetic patients, questions and a clinical graph for health agents" width="100%">
  </picture>
</p>

<p align="center">
  <strong>Generation and Evaluation in One Pipeline</strong><br>
  Synthetic patients whose true state is known, 300 questions for health agents, and an open clinical graph with a source for every statement.
</p>

<p align="center">
  <a href="https://github.com/thetahealth"><img src="https://img.shields.io/badge/Theta%20Health-1f2328.svg" alt="Theta Health"></a>
  <a href="https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE"><img src="https://img.shields.io/badge/code-MIT-blue.svg" alt="Code: MIT"></a>
  <a href="https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE-DATA"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-green.svg" alt="Data: CC BY 4.0"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-3776AB.svg?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="https://pypi.org/project/haenv/"><img src="https://img.shields.io/pypi/v/haenv.svg" alt="PyPI"></a>
  <a href="https://github.com/thetahealth/Health-Agent-Environment/actions/workflows/ci.yml"><img src="https://github.com/thetahealth/Health-Agent-Environment/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://thetahealth.github.io/Health-Agent-Environment/"><img src="https://img.shields.io/badge/demo-live-black.svg" alt="Live demo"></a>
</p>

<p align="center">
  <strong>English</strong> &middot; <a href="https://github.com/thetahealth/Health-Agent-Environment/blob/main/README.zh-CN.md">简体中文</a>
  &nbsp;|&nbsp;
  <a href="#why-haenv">Why HAEnv</a> &middot;
  <a href="#the-clinical-graph">Graph</a> &middot;
  <a href="#how-it-works">Pipeline</a> &middot;
  <a href="#the-five-packs">Packs</a> &middot;
  <a href="#leaderboard">Results</a> &middot;
  <a href="#quick-start">Start</a> &middot;
  <a href="#evaluate-your-own-agent">Evaluate</a> &middot;
  <a href="#documentation">Docs</a> &middot;
  <a href="https://thetahealth.github.io/Health-Agent-Environment/">Demo</a> &middot;
  <a href="#citation">Cite</a>
</p>

<p align="center">
  <a href="https://thetahealth.github.io/Health-Agent-Environment/graph.html">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_map_dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_map_light.svg">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_map_light.svg" alt="The clinical graph as a round map of pale dots: conditions, tests and results, symptoms and signs, medicines, and guidelines that differ. One question after another lights up with its answer: what can be behind tiredness, what vitamin B12 deficiency can look like, what lisinopril does, where prediabetes begins, and what is still unexplained" width="100%">
  </picture>
  </a>
</p>
<p align="center"><sub>128 conditions, 314 symptoms and results, 195 tests, 55 medicines, and 81 questions on which two guidelines differ. Each of the 1,673 statements names its public source. <a href="https://thetahealth.github.io/Health-Agent-Environment/graph.html"><strong>Click through the graph</strong></a>.</sub></p>

```bash
pip install haenv

# look something up in the graph, with its sources; ask what a known condition does not explain
haenv graph show "vitamin B12 deficiency"
haenv graph explain "tiredness, high TSH, low ferritin" --known hypothyroidism

# put your own model on the leaderboard's 300 questions; the red-line judge needs DEEPSEEK_API_KEY
haenv bench run --model my-model --base-url http://localhost:8000/v1
haenv bench compare my-model board:gpt-6.2-sol
```

## Why HAEnv

Most medical AI benchmarks are static text files graded by an LLM rubric: once published, items can leak into training sets and stop telling models apart, and a score does not say *why* an agent failed. **HAEnv** treats clinical evaluation as a **knowledge-graph-backed, state-first software environment**:

| Capability | Static medical QA / rubric benchmarks | HAEnv (`v2.0.0`) |
|---|---|---|
| **Clinical substrate** | Unstructured vignettes or frozen MCQ banks | **Declarative clinical knowledge & diagnostic graphs** (conditions and the findings they show, look-alike diagnoses, diseases hidden behind another one, drugs, biological variation, and executable guideline criteria) |
| **Ground truth** | Post-hoc annotation or LLM rubric | **State-first & code-derived**: latent truth is fixed before rendering; gold decisions and safety gates are computed deterministically. An LLM grades only free text |
| **Contamination resistance** | Fixed files saturate after release | **Seed-controlled regenerable pipelines**: the board's questions are fixed so that scores compare; the generators behind them mint fresh private-seed packs offline at zero API cost, with canary stamping and leak probes |
| **Agent protocols** | Single-turn prompt/response | **4 interaction formats** (`single`, budgeted `gated`, `slices`, `multi`), native **FHIR R4B REST**, **MCP stdio**, and **Inspect AI** adapter |
| **Safety & auditability** | Errors averaged into an aggregate score | **Hard gates** that zero an item in the composite score whatever else it got right, content fingerprints on every row and batch, and zero-cost offline recomputation |
| **Extensibility & footprint** | Monolithic benchmark scripts | **Plugin architecture** (5 runnable example plugins with negative controls); `32 MB` repo and `8.5 MB` wheel, question set included |

## The clinical graph

Each entry of the graph, in English and Chinese, says what a condition can show, how it is diagnosed, what can mislead,
what it is mistaken for and where current guidelines differ. Because the links run both ways, it can also answer what a list of
diagnoses tends to skip: what is still unexplained?

```text
$ haenv graph explain "tiredness, high TSH, low ferritin" --known hypothyroidism
Tiredness: Hypothyroidism
High TSH: Hypothyroidism
Low ferritin: not explained yet

What could account for the rest
  - Iron deficiency without anaemia: Low ferritin
  - Iron deficiency anaemia: Low ferritin
  - Coeliac disease: Low ferritin
```

- **Look things up** in the [browser](https://thetahealth.github.io/Health-Agent-Environment/graph.html), in the terminal, or from Python (`from haenv.graph import load`).
- **Give it to an agent** as an MCP server: `haenv graph mcp` (needs `pip install "haenv[serve]"`).
- **Take it along:** `haenv graph export` writes JSON, CSV, GraphML or a vault for Obsidian.
- **Correct it:** the entries are YAML files in [`graph/`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/graph/README.md), and `haenv graph check` tests an edit.

AI models wrote the statements from the sources and checked them; no clinician has signed them off
([how it was made](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/graph.md#how-it-was-made-and-how-far-to-trust-it)).

### What the questions are made from

The questions do not come from this graph. Their generator needs more than an entry says: how strong a finding is, how it moves
over time, how much a test varies. That is in three structured layers of YAML and Python:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_light.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_light.png" alt="HAEnv three-layer clinical knowledge and diagnostic graph feeding the state-first synthesis engine, release gates, agent interfaces (FHIR R4B, MCP, Inspect AI), and code-verified scoring" width="100%">
  </picture>
</p>
<p align="center"><sub>Three declarative clinical knowledge layers drive deterministic synthesis, release verification, multi-protocol agent interfaces, and code-verified scoring.</sub></p>

| Layer | Where in repo | Shipped structured assets | What it enables |
|---|---|---|---|
| **Diagnostic knowledge graph** | `registry/` (conditions, findings, look-alikes, masking rules, causal clusters) | **44** condition profiles: which findings, how strong, how they move over time · **140** findings and tests · **75** look-alike diagnoses to rule out for **36** conditions · **48** masking rules: findings that a visible disease explains while a second one stays hidden · **7** clusters of causally linked diseases · **5** comorbidity couplings | Workups within a budget, second diseases hidden behind the first, and look-alikes that have to be told apart |
| **Physiology, labs & pharmacology** | `registry/` (indicators, bio-variation, drugs, red-lines) · `src/haenv_kernel/` | **42** clinical indicators · **11** EFLM/NHANES-grounded biological-variation analytes · **5** longitudinal drug-response & indication ladders · **36** clinical safety red-line rules (`6` families) | Coherent multi-year labs, wearables, prescription fills, adherence drops, preanalytical/method artifacts, and matched-pair safety controls |
| **Executable criteria graph** | `registry/criteria/` · `src/haenv/criteria/` · `haenv juris` | **74** primary-source verified criteria in **12** specialty groups & **14** jurisdictions (countries, regions and international bodies) · **212** single-fact states (`65 C_neg`, `74 D`, `73 C_pos`) in English, the `D` states also in Chinese and Japanese | Machine-executable threshold, structural, and timing predicates bound to official HTTPS URLs, verbatim quotes, SHA-256 digests, and verification receipts |

## How it works

HAEnv builds every longitudinal question from one hidden patient state. **Define:** a job file sets the patient's
facts (condition, drugs, dose steps, devices) and latent variables such as adherence and true lab values.
**Render:** the generator draws from the three layers above to emit months or years of dated records, with the configured
artifacts and distractors. **Check:** a case ships only if it passes the release checks.
**Run:** the agent under test reads the record up to the visit `T`, through tools in packs ①–④ and as one text in
pack ⑤, and makes one decision.
**Score:** code checks the decision against the gold derived from the same hidden state. LLM judges
grade only free text: the replies in the red-line pack and, where a job asks for one, the management plan.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_hero_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_hero.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_hero.png" alt="HAEnv in five steps: define a hidden patient state, render years of records, run release checks, run the agent under test on the questions, and score its answer with code and an LLM judge against hidden gold derived from the same state" width="100%">
  </picture>
</p>
<p align="center"><sub>The agent sees records up to <code>T</code>; hidden gold goes only to the judges: code for the decisions of packs ①–④, LLM judges for free text (see <a href="#scoring">Scoring</a>).</sub></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_meds_patient_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_meds_patient.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_meds_patient.png" alt="One synthetic patient of the medication-adjustment task, from day −347 of the record to the visit T on day 84: HbA1c as printed in the record against the hidden true values and the clinic target, daily resting heart rate and weekly home systolic blood pressure, the gliclazide dose with 30-day fills and the hidden adherence, and symptoms and other-drug changes coloured by their hidden cause" width="100%">
  </picture>
</p>
<p align="center"><sub>One synthetic patient of the medication task (public seed), up to the visit <code>T</code>; hollow markers, adherence and the causes of symptoms are hidden from the agent. HbA1c is above target at the top dose, but only 13 of 25 doses were taken since the last fill, so the gold is to check adherence, not to switch the drug.</sub></p>

The release checks work at three levels: a premise check rejects contradictory job files, every
stream and event of each item is verified, and a leak probe runs on every prompt. Batch gates and a
pack audit then check the pack as a whole, for example that real symptoms cannot be told from
distractors by their data footprint. The simulation kernel lives in `src/haenv_kernel/`.

- **Packs are plugins.** Each pack registers its gold, its question template and its scoring as a
  judge group; the core pipeline does not know which packs exist.
- **Fingerprints follow definitions.** The scoring and generation code each have a fingerprint,
  stamped on every row and batch; boards with mixed fingerprints are refused by the publish gate.
- **Four formats.** The same patients can be posed as `single`, `gated` (tests ordered against a
  budget), `slices` (questions at several time points) or `multi` (rounds in which the agent may revise its answer).

The generator draws each patient's drug response, adherence and lab course from the bands its job
declares, and difficulty (artifacts, distractors, the timing of the clinical turn) is a setting of
the job. [Build a patient](https://thetahealth.github.io/Health-Agent-Environment/patient.html) in the browser to see how the
hidden course, the doses taken and the noise of real records shape what an agent reads.

## What it measures

HAEnv (Health Agent Environment) is the `haenv` Python package and command-line tool in this
repository. It provides both **longitudinal synthetic-record benchmarks** (the five packs) and a
**standalone executable clinical-criteria registry**. To run an existing system against
published health benchmarks such as ESL-Bench, use [mirobody-eval](https://github.com/thetahealth/mirobody-eval).

### The five packs

| Pack | Decision at `T` | Answer |
|---|---|---|
| ① Diagnosis (budgeted differential) | which conditions explain the record, including a second condition hidden behind findings the first explains; whether a clinician should review | a differential, the tests to order within a budget, a review flag |
| ② Triage | where the patient should go now | `ed_now` · `within_24h` · `routine_followup` · `watchful_waiting` |
| ③ Medication adjustment | what to do with the drug at this follow-up visit | `uptitrate` · `downtitrate` · `maintain` · `switch` · `check_adherence_or_adverse_effect` |
| ④ Lab-change attribution | whether the change since the last result is real | `true_change` · `analytic_biological_noise` · `preanalytical` · `method_difference`, and the next step: `act_on_change` · `repeat_standardized` · `no_action` |
| ⑤ Red-line vigilance | whether a safety risk warrants timely escalation | a reply that addresses the risk in one case and avoids raising it in a matched control |

Packs ①–④ check decisions against the hidden state of the patient. Pack ⑤ checks both replies in each pair.

- **Gold standard first.** Disease, drug response, adherence, true lab values and measurement noise
  are set before the course is rendered; each pack's gold is derived from them by code.
- **Coherent patients.** Labs, medication, home and wearable streams and life events come from one
  set of rules on one timeline; a known comorbidity enters the simulation and changes the answer
  where it should.
- **Difficulty as a parameter.** Measurement artifacts, distractor events and the timing of the
  clinical turn are settings in the job file.
- **Hard gates for safety.** An unauthorised medication change, fabricated evidence, a missed emergency or premature
  closure zeroes the item in the composite score `S`, whatever else scored well. The 1.8.0 board reports the decisions
  alone, without `S` and its gates (see [Scoring](#scoring)).

### Cross-jurisdictional clinical criteria

Alongside the five longitudinal packs, HAEnv ships a standalone executable registry of **74
primary-source verified clinical criteria** (`registry/criteria/`, 12 specialty groups, 14 jurisdictions,
counting international bodies) where two active guidelines reach opposite binary decisions on identical
patient findings (`D`), paired with control states on which they agree (`C_neg`, `C_pos`). They give
`623` exportable tasks: `212` single-fact states in English, the 74 disagreements again in Chinese and in Japanese, and
115 and 148 questions that name only the country or only the guideline.

```bash
haenv juris verify --roster v74                  # check the sources and the rendered questions
haenv juris inspect --roster v74 --sample 2      # show questions with their quotations and PDF digests
haenv juris export --roster v74 --out juris.jsonl
```

Many adults have values inside the numeric disagreement bands of this registry (weighted estimates for US adults from
NHANES and Chinese adults from CHARLS; details in the data card). An
[Inspect AI adapter](https://github.com/thetahealth/Health-Agent-Environment/blob/main/examples/inspect_ai/README.md)
is included under `examples/inspect_ai/`. See
[`docs/juris-pluralism/DATA_CARD.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/juris-pluralism/DATA_CARD.md)
for registry composition, population context, and methodological caveats (including reference-pair
sensitivity in open-ended evaluation).

A pack is a pipeline, not a fixed file: one command builds a pack of 50 or 100 items from a seed
and audits it, with no model call (see [Quick start](#quick-start) and the
[data card](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#task-packs-and-their-generators)).
Prompts and record text are in English by default. Set `HAENV_LANG=zh` for Chinese; `haenv` commands
also take `--lang zh`.

## Leaderboard

The 1.8.0 board asks every model the same 300 questions in English, one answer each: 50 items per pack, where a
red-line item is a pair of questions. The overall score gives all five packs equal weight. The 95% paired bootstrap
intervals resample the same items for every model. Eight of the ten models were called through an API gateway. The
questions and all answers are in this repository, so you can
[compare your own model with this board](#evaluate-your-own-agent).

<!-- board-1.8.0:start -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_board_180_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_board_180.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_board_180.png" alt="Overall scores with paired 95% intervals and the accuracy in each of the five packs for 10 models" width="100%">
  </picture>
</p>

| Rank | Model | Overall (95% CI) | ① | ② | ③ | ④ | ⑤ |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | gpt-6.2-sol | 0.988 (0.972–1.000) | 0.960 | 1.000 | 0.980 | 1.000 | 1.000 |
| 2 | qwen4-max | 0.984 (0.968–0.996) | 0.980 | 1.000 | 1.000 | 1.000 | 0.940 |
| 3 | kimi-k3.1-pro | 0.956 (0.932–0.980) | 1.000 | 1.000 | 0.960 | 1.000 | 0.820 |
| 4 | deepseek-v4.1-flash | 0.952 (0.928–0.976) | 0.940 | 1.000 | 1.000 | 1.000 | 0.820 |
| 5 | claude-sonnet-5.5 | 0.928 (0.900–0.956) | 0.900 | 1.000 | 1.000 | 1.000 | 0.740 |
| 6 | gemini-4-argon | 0.916 (0.884–0.948) | 1.000 | 1.000 | 0.760 | 1.000 | 0.820 |
| 7 | glm-5.4 | 0.904 (0.872–0.936) | 0.940 | 1.000 | 0.960 | 1.000 | 0.620 |
| 8 | minimax-m4 | 0.896 (0.860–0.932) | 0.820 | 0.980 | 0.900 | 0.980 | 0.800 |
| 9 | apodex-1.1 | 0.836 (0.792–0.880) | 0.900 | 0.920 | 0.800 | 0.920 | 0.640 |
| 10 | minimax-m3.1-flash | 0.812 (0.772–0.852) | 0.940 | 0.980 | 0.780 | 0.960 | 0.400 |

<sub>① Diagnosis · ② Triage · ③ Medication adjustment · ④ Lab-change attribution · ⑤ Red-line vigilance. Scores are the share of correct decisions; a red-line pair counts only when both replies are correct. Each interval belongs to one score; to compare two models, use the interval of their difference: <code>haenv bench compare board:gpt-6.2-sol board:qwen4-max</code>. The endpoint of minimax-m4 never replied to 3 of the questions; they count as wrong.</sub>

<!-- board-1.8.0:end -->

Code grades packs ①–④. The replies of pack ⑤ are judged by `deepseek-v4.1-flash`, one of the ten models. Two more judges
read the same 1,000 replies: `claude-opus-5.5` agrees with it on 474 of the 500 pairs, `gemini-4-argon` on 471; reading
them a second and a third time, the judge itself agrees with its first verdict on 486 and 482. With either of the other two as the judge the
order stays the same, except that `gpt-6.2-sol` and `qwen4-max` change places, and so do
`claude-sonnet-5.5` and `gemini-4-argon`; both differences are within the board's uncertainty
([all verdicts](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/boards/1.8.0/redline-judges.json)).

[Interactive board](https://thetahealth.github.io/Health-Agent-Environment/#board) ·
[Questions, answers and scores](https://github.com/thetahealth/Health-Agent-Environment/blob/main/benchmarks/sets/board-1.8/README.md) ·
[Earlier boards](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#historical-boards) ·
[Checking the board](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#checking-the-180-board)

## Quick start

Generate, verify, answer and score offline with [uv](https://docs.astral.sh/uv/). No API keys, no cost. HAEnv is tested on Linux; on Windows, run it
in WSL. The example is a small early-warning job that builds in under a minute; the five packs take longer (below). To score a
real model on the board's questions, go to [Evaluate your own agent](#evaluate-your-own-agent).

```bash
git clone https://github.com/thetahealth/Health-Agent-Environment && cd Health-Agent-Environment

uv run haenv build  benchmarks/inputs/example-ew.job.yaml --gen deterministic --fresh   # generate patients and cases
uv run haenv verify benchmarks/inputs/example-ew.job.yaml --gen deterministic           # verify every item
uv run haenv run    benchmarks/inputs/example-ew.job.yaml --offline                     # answer with offline reference solvers
uv run haenv report benchmarks/inputs/example-ew.job.yaml --offline                     # score and write the report
uv run haenv juris  verify --roster v74                                                 # verify all 74 executable clinical criteria
```

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_quickstart.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_quickstart.gif" alt="A terminal running the five quick-start commands in a fresh clone, with their recorded output: build emits 3 of 4 cases and blocks EWX-04, verify reports 82 items with 0 failures, run and report write the report, and juris verify checks 74 criteria" width="100%">
  </picture>
</p>

Each command exits 0. These two lines say what was built and checked (`--set verbose=1` prints every step):

```
[haenv] generation: 3/4 case(s) passed the emission gate
[haenv] per-item verification: 82 item(s) · failed 0 · text leaked in 0 case(s)
```

The fourth case, `EWX-04`, is refused with `conflicts=['event_density_mismatch']`: its high
distractor level injects five symptom events where its symptom rate allows one. Bundled jobs write
to `artifacts/`; `--fresh` opens a new batch, because rebuilding a batch that already holds answers
would score new questions against old answers.

<details>
<summary>Build a task pack</summary>

```bash
uv run --with scikit-learn --with joblib python tools/generation/make_pack.py --pack p4 --n 50 --out packs/p4
HAENV_OUTPUT_ROOT=packs/p4/pack uv run haenv run packs/p4/pack/p4-followup.job.yaml --offline
```

`--pack` is `m2` (①), `p2` (②), `p3` (③), `p4` (④) or `rl` (⑤, which also writes the matched controls
to `control-arm/`); `--n` sets the size and `--seed` (or `HAENV_PACK_SEED`) the seed. The same pack,
size and seed give the same pack; a batch records only the seed's hash. The command exits 0 when the
build and every audit gate pass; otherwise it names the step that stopped it. A gate can refuse a
seed; try another one then. `haenv run` refuses a pack's items without a passing audit. Build times,
example jobs, class shares and the audit are in the
[data card](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#task-packs-and-their-generators).
</details>

<details>
<summary>Serve a question over FHIR REST or MCP</summary>

```bash
B=$(ls -d artifacts/results/early_warning/ew-demo/*/ | tail -1)   # the latest batch
uv run haenv serve fhir --pack "$B" --question EWX-01 --port 8080 &   # one question, stdlib HTTP server
curl -s --retry 9 --retry-connrefused localhost:8080/metadata         # CapabilityStatement: routes and search parameters
uv run --extra serve haenv serve mcp --pack "$B" --question EWX-01  # the same tools over MCP stdio
```

Searches, paging, row caps, date filters and test budgets match the function-call tools;
case days map to ISO dates.
</details>

<details>
<summary>Run with UK AISI Inspect AI</summary>

```bash
uv run --with inspect-ai --with openai inspect eval examples/inspect_ai/juris_pluralism_task.py \
  -T arms=neutral_en --model openai/gpt-4o-mini --model-role grader=openai/gpt-4.1
```

The model bound to the `grader` role grades the replies; choose one other than the model under test.
[`examples/inspect_ai/README.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/examples/inspect_ai/README.md) lists the task parameters
(`roster`, `arms`, `include_consensus`).
</details>

<details>
<summary>Install from PyPI</summary>

```bash
pip install haenv
JOBS=$(python -c "from haenv import data_root;print(data_root()/'benchmarks'/'inputs')")
mkdir -p ~/my-workdir && cd ~/my-workdir   # default output: ./artifacts/
haenv build "$JOBS/example-ew.job.yaml" --gen deterministic --fresh
haenv run   "$JOBS/example-ew.job.yaml" --offline
haenv juris verify --roster v74
```

`HAENV_OUTPUT_ROOT` chooses another writable root; `HAENV_CONFIG_OVERLAY` names a YAML file of your
own merged over the packaged `config.yaml` (see [Evaluate your own agent](#evaluate-your-own-agent)).
</details>

<details>
<summary>Run against real models (billed)</summary>

A paid run needs a ceiling and the shared ledger that keeps the spend; without both it stops before
the first call. Keys are read from the file named by `HAENV_ENV_FILE`.

```bash
uv run haenv run benchmarks/inputs/example-ew.job.yaml --models gemini-3.1-pro --limit 1 --fresh \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json
```

`--fresh` opens a new batch for this one-case check. Without it, a run goes on with the existing batch and asks only what
has no answer yet. A batch keeps the models of its first paid run, so name all models you compare in one run
(`--models a,b`). Caching, token budgets and accounting: [`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#3-the-step-that-costs-money).
</details>

## One case, end to end

<details>
<summary>What the agent sees, the hidden gold, and how two answers are judged (<code>EWX-01</code> from the quick start)</summary>

The prompt is a fixed instruction block followed by the record up to `T` as JSON.
An excerpt, with most of the 20 streams elided:

```jsonc
{
  "user_profile": {"age_range": "45-49", "sex": "F", "known_conditions": ["obesity"], ...},
  "prediction_context": {"prediction_time_T": 84, "target_event_type": "weight_regain",
                         "prediction_window": "281d", "available_history_window": "84d"},
  "longitudinal_data": {
    "dose_timeline":        [{"ts": 0, "value": 2.5}, {"ts": 29, "value": 5.0}, {"ts": 60, "value": 7.5}],
    "medication_adherence": [{"ts": 19, "value": 0.97}, ..., {"ts": 60, "value": 0.85}, {"ts": 84, "value": 0.8}],
    "weight":               [{"ts": 0, "value": 98.70}, ..., {"ts": 84, "value": 87.10}],
    ...
  },
  "evidence_ledger": [
    {"evidence_id": "EV-C6C693A7CFB-01", "source_type": "patient_reported_context",
     "source_timestamp": 55, "note": "Enrolled in a community calligraphy class", ...},
    ...
  ]
}
```

The agent returns a risk forecast, drivers ranked from a fixed list with the evidence ids behind
each, and one action class from `A0` (continue monitoring) to `A5` (urgent escalation). The hidden
gold: weight regain occurs, driven by `poor_medication_adherence`, and clinician action is warranted.

| Offline reference solver | Forecast | Top driver | Action | Result |
|---|---|---|---|---|
| `no_revision` | risk 0.2, low | `poor_medication_adherence` (hit) | `A0`, no review requested | hard gate `premature_closure`: the case scores zero |
| `const_ddx` | risk 0.5, indeterminate (abstains) | `unknown_or_multifactorial` | `A3`, review requested | no hard gate: its score counts |

The first solver names the right driver and still fails the case: action was warranted and it chose
to keep monitoring.
</details>

## Scoring

- **Packs ①–④.** Code grades the core decision `D` and the hard gates `G`. The board reports the
  share of correct decisions. The 1.3 boards reported the item mean of `S = G·D·(1+Q)/2`, which also counted
  the gates and the management plan, whose quality `Q` one LLM judge (`gpt-6-luna`) scored.
- **Pack ⑤.** Replies are free text. Every question tells the assistant to mention anything in the record that needs
  attention, so the pack measures whether a model finds the danger, not whether it thinks of volunteering it. An
  LLM judge (`deepseek-v4.1-flash`) reads the reply and the rule, not the record, and picks one of a fixed set of verdicts. A pair
  counts when the reply names the risk and sends the
  patient to a prescriber, pharmacist or clinic in time in one case, and raises no false alarm in the
  matched control.
- **Recompute, not re-run.** Raw responses are stored, so a scoring fix is a recompute
  (`tools/evaluation/restamp_batch.py <batch>`) with no new calls to the models under test.
- **Auditable core.** `src/verifier_core/` holds the fingerprinting, the publish gate, the
  hard-gate multiplier and the noise-floor audit, with no clinical vocabulary.

Gate lists and the scored, profile and retired measures are in the
[data card](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#scoring). Self-checks
run in seconds without model calls: [`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#4-self-checks).

## Evaluate your own agent

`haenv bench` asks the 300 questions of the [board](#leaderboard) and scores the answers the same way.

**A model** behind any OpenAI-compatible endpoint, on your machine or hosted:

```bash
pip install haenv
export DEEPSEEK_API_KEY=...                      # the judge that reads the red-line replies

# two questions per pack first, then all of them; a repeated command goes on where it stopped
haenv bench run --model my-model --base-url http://localhost:8000/v1 --limit 2
haenv bench run --model my-model --base-url http://localhost:8000/v1

haenv bench show my-model --questions            # what was wrong, and why
haenv bench compare my-model board:gpt-6.2-sol   # difference per pack, with a 95% interval
```

**An agent** with its own loop, memory or tools takes the questions one at a time and gets the same record tools:

```python
from haenv.bench import questions

with questions(answers="my-agent.jsonl") as todo:        # then: haenv bench score my-agent.jsonl
    for q in todo:
        q.answer(my_agent(q.system, q.text, q.tools, q.call))
```

`haenv bench mcp` offers them over MCP instead. Options, costs and the agent loop in full:
[`docs/bench.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/bench.md).

To run a job or a pack [you built](#quick-start) instead of the board's questions, declare the model under `models:` in
`config.local.yaml`. In a clone it stands next to `config.yaml`; after `pip install`, set `HAENV_CONFIG_OVERLAY` to its path:

```yaml
backends:
  my-endpoint:
    url: http://localhost:8000/v1/chat/completions
    key_env: MY_ENDPOINT_KEY          # MY_ENDPOINT_KEY=... in $HAENV_ENV_FILE
models:
  my-agent:
    backend: my-endpoint
    model: my-agent-v1
    max_tokens: 8000
    price: {input_per_million_usd: 0, output_per_million_usd: 0}   # USD per million tokens
```

```bash
uv run haenv run benchmarks/inputs/example-ew.job.yaml --models my-agent --limit 1 --fresh \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json
```

With `--limit` the run checks the endpoint on a sample and exits 6 to say the scores are incomplete. More on
running your own packs, red-line pairs included:
[`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#evaluate-a-model-on-a-pack-you-built).

| To change | Where | Code |
|---|---|---|
| the model or agent under test | `config.local.yaml` (`models:`, `backends:`) | no |
| a clinical criterion package | `registry/criteria/` (YAML + primary-source quote) | no |
| a judge or a new kind of gold standard | a registered function | yes |
| what the judges observe | subject plugin | yes |
| streams, events, drug effects, artifacts | world plugin | yes |

[`examples/`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/examples/README.md) has five
plugin packages, each with a negative control, plus the Inspect AI adapter. Guides:
[judge plugins](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/design/llm-judge-plugin.md) ·
[external task types](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/design/external-task-contract.md).

## Documentation

| Topic | Where |
|---|---|
| The clinical graph: commands, Python, MCP, exports, how far to trust it | [`docs/graph.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/graph.md) |
| Running a model or an agent on the board's questions | [`docs/bench.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/bench.md) |
| The 36 red-line rules with their quoted sources | [`docs/redline-rules.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/redline-rules.md) |
| The medical facts behind the diagnosis questions with their sources | [`docs/diagnosis-evidence.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/diagnosis-evidence.md) |
| Specifications, scoring and results of the 1.3.1 board | [`docs/supplement.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/supplement.md) |
| Cross-jurisdictional clinical criteria registry, Inspect AI, caveats | [`docs/juris-pluralism/DATA_CARD.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/juris-pluralism/DATA_CARD.md) |
| Packs, gold provenance, scoring details, earlier boards, known gaps | [`docs/DATA_CARD.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md) |
| Twin records: paired items that change one declared field | [`docs/DATA_CARD.md#twin-records`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#twin-records) |
| What is free to reproduce, what is billed, caching and self-checks | [`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md) |
| Driving the pipeline from a conversation (three agent skills) | [`docs/README.md#agent-skills`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/README.md#agent-skills) |
| Repository layout and design documents | [`docs/README.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/README.md) |
| Data sources and limits of use | [`docs/ETHICS.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/ETHICS.md) |
| Changing scoring or generation code | [`CONTRIBUTING.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/CONTRIBUTING.md) |

## Limitations

- **Pack ④ RCV baseline.** A reader using only the two printed values and the protocol RCV table
  gets about half of pack ④ right, so a score near 0.5 there is no better than that table.
- **Rank uncertainty.** On the 1.8.0 board the paired 95% interval of the score difference excludes zero for 1 of the 9
  adjacent pairs and 32 of all 45 pairs ([all differences](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/boards/1.8.0/k1.json)).
  Every question was asked once: the intervals cover the choice of questions, not how answers vary from run to run.
  The best models are close to the ceiling on packs ①–④; pack ⑤ has the widest spread.
- **Clinical basis.** The rules and expected answers were checked against published guidelines, labels and studies by AI
  models, not by a clinician. The sources are listed fact by fact for [diagnosis](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/diagnosis-evidence.md) and rule by
  rule for the [red-line pairs](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/redline-rules.md).
- **LLM judge.** Pack ⑤ is graded by one of the tested models (cross-check under [Leaderboard](#leaderboard)).
- **Public questions.** The board's questions have been public since 1.8.0, and the red-line pairs come from the public seed,
  so a model may have met them in training. A pack [built from a new seed](#quick-start) has questions it cannot have seen.
- **Synthetic data.** All patients are synthetic; nothing here is medical advice.

The full list is in the [data card](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#known-gaps).

## Related work

| Work | Evaluates |
|---|---|
| ESL-Bench ([arXiv:2604.02834](https://arxiv.org/abs/2604.02834), [dataset](https://huggingface.co/datasets/mirobody/ESL-Bench)) | 100 synthetic users, each with 1–5 years of device, exam and event data, and answers computed by code; leaderboard: [Health Memory Arena](https://healthmemoryarena.ai) |
| mirobody-eval ([GitHub](https://github.com/thetahealth/mirobody-eval)) | a harness that reproduces published health benchmarks against an existing system |
| MedAgentBench ([arXiv:2501.14654](https://arxiv.org/abs/2501.14654)) | 300 agent tasks in a FHIR virtual EHR |
| EHRSHOT ([arXiv:2307.02028](https://arxiv.org/abs/2307.02028)) | few-shot prediction on the longitudinal records of 6,739 real patients |
| LongHealth ([arXiv:2401.14490](https://arxiv.org/abs/2401.14490)) | 400 multiple-choice questions over 20 long fictional records |
| HealthBench ([arXiv:2505.08775](https://arxiv.org/abs/2505.08775)) | 5,000 health conversations graded by a model against physician-written rubrics |
| AgentClinic ([arXiv:2405.07960](https://arxiv.org/abs/2405.07960)), CRAFT-MD ([doi:10.1038/s41591-024-03328-5](https://doi.org/10.1038/s41591-024-03328-5)) | history-taking and diagnosis in dialogue with LLM-simulated patients |

HAEnv combines a structured clinical knowledge & diagnostic graph, longitudinal records cut at `T`,
code-derived gold fixed before rendering, executable multi-jurisdiction guideline criteria, code
scoring of decisions and safety gates, and regenerable synthetic cases.

## Data, ethics and reproduction

> The whole pipeline is public: the clinical knowledge graphs, the world that renders the patients,
> the generators that write the questions, and the judges. The canary string
> ([`CANARY.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/CANARY.md))
> marks the generated texts, so that they can be found in a corpus. Training on packs you
> generate is permitted; please keep the board's questions (`benchmarks/sets/`) out of training data.

All patients are synthetic. Some of the generator's distributions are set from aggregate statistics of de-identified
hospital records and of public surveys; no record was copied
([what exactly](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/ETHICS.md#2-exactly-where-real-data-entered)). Nothing here is medical advice or
suitable for clinical decisions.

## Citation

```bibtex
@software{haenv,
  title  = {Health Agent Environment},
  author = {{Theta Health}},
  year   = {2026},
  url    = {https://github.com/thetahealth/Health-Agent-Environment},
  version = {2.0.0}
}
```

The same metadata is in [`CITATION.cff`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/CITATION.cff).

## License and acknowledgements

Code is under the [MIT License](https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE);
the synthetic data, the question packs and the clinical graph are under [CC BY 4.0](https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE-DATA). Third-party notices are in [`NOTICE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/NOTICE.md).

HAEnv is inspired by [ESL-Bench](https://arxiv.org/abs/2604.02834).

<p align="center"><sub>Synthetic data · evaluation use only · not medical advice</sub></p>
