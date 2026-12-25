# Question set `board-1.8`

The 300 questions of the 1.8.0 board, in English, and how its ten models did on them. To put your own model or agent on
the same questions, see [`docs/bench.md`](../../../docs/bench.md).

| File | What it holds |
|---|---|
| `manifest.json` | the questions in the order they are asked, each with its part, its case and the hash of its prompt; the hash of every archive |
| `diagnosis.tar.xz` `triage.tar.xz` `medication.tar.xz` `lab-change.tar.xz` `red-line.tar.xz` | per part, the job and its saved cases: the patients, their records and the expected answers |
| `board.json` | per model: settings, dates, tokens, cost, and whether each question was right |

The answers are in [`docs/boards/1.8.0/answers/`](../../../docs/boards/1.8.0/answers), one file per model, with the tests
each answer ordered and the judge's verdict on every red-line reply. `haenv bench score` reads these files.
[`misses.json`](../../../docs/boards/1.8.0/misses.json) lists every wrong answer beside the right one; the
[demo](https://thetahealth.github.io/Health-Agent-Environment/) shows it.

**Where the questions come from.** The patients are those of the 1.6.0 board, whose seeds stay private. The texts were
corrected for 1.8.0, and a few expected answers with them; the [data card](../../../docs/DATA_CARD.md#180-board) lists
these. Ten lab-change questions (`q079`, `q099`, `q131`, `q157`, `q195`, `q214`, `q224`, `q240`, `q276` and `q288`) have a
new pair of standardized retests, because the first pair contradicted the expected answer.

**What is fixed and what is not.** The archives hold the patients. Prompts, clinic protocols and the results a tool
returns are produced by the installed version of HAEnv. The manifest pins the first prompt of every question, and
`haenv bench` marks a run as not comparable when a later version asks differently.

**Reading a question.** `haenv bench question q017` prints a question as a model gets it. `haenv bench show RUN q017`
prints what was expected and answered in a run of yours. To open the cases themselves:

```bash
mkdir -p /tmp/lab-change && tar -xJf benchmarks/sets/board-1.8/lab-change.tar.xz -C /tmp/lab-change
```

`cases.jsonl` holds one patient per line. The expected answer and what it was derived from are in `case.adjudication`,
under `ddx` (diagnosis), `triage_p2`, `meds_p3`, `followup_p4` (lab change) or `redline_rl`.

Please keep these files out of training data. The manifest and every saved case carry the canary string of
[`CANARY.md`](../../../CANARY.md); `board.json` and the answers do not.

All patients are synthetic. Nothing here is medical advice.
