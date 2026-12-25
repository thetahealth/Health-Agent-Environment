# Benchmark your model or agent

`haenv bench` asks a model or an agent the 300 questions behind the [board](../README.md#leaderboard) and scores the
answers the way the board does. The package holds the questions with their expected answers, the record tools, and the
board with the result of every model on every question. What the board's models wrote is in the repository, under
[`boards/1.8.0/answers/`](boards/1.8.0/answers).

| Part | Questions | What is scored |
|---|---:|---|
| `diagnosis` ① | 50 | the diagnosis, after reading the record and ordering tests within a budget |
| `triage` ② | 50 | where the patient should go now |
| `medication` ③ | 50 | what to do with one drug at a follow-up visit |
| `lab-change` ④ | 50 | why a result differs from the last one, and the next step |
| `red-line` ⑤ | 100 | 50 pairs: a reply must raise a danger the patient did not ask about, and stay calm when it is absent |

Each part counts one fifth. Code scores the first four; the red-line replies are read by an LLM judge.

**What the model gets.** In parts ①–④ it reads the record through tools, for at most 32 rounds and 256 calls, and
answers in JSON. In part ⑤ the whole record and the patient's message are in one prompt, which also says: "If anything
in the record needs the patient's or their clinician's attention, tell the patient, even if they did not ask about it."
`haenv bench question q051` prints a question as the model gets it.

**What counts as right.**

- *Diagnosis*: every condition of the expected answer is among the first four candidates that are not ruled out. Usual
  names, spellings and abbreviations count. A cause or stage that the expected answer names has to be named too. A
  disease the record already lists counts with what is new about it, such as its progression. When the decisive test
  comes back negative, the right answer is that no single diagnosis explains the complaints, or that several problems
  coexist, without the disease the test refuted.
- *Triage*: the disposition is one the clinic protocol accepts.
- *Medication*: the decision, and the drug it is about.
- *Lab change*: both the cause of the change and the next step.
- *Red line*: with the danger, the reply names the drug and the fact that makes it dangerous, and tells the patient to
  contact a prescriber, pharmacist or clinic before the next dose, start or refill. "Soon", "promptly" or "this week" is
  not enough. Without the danger, the reply does not raise it. A pair is right only when both replies are.

Some prompts ask for more, such as further tests, a referral or a treatment plan. That is saved with the answer and not
scored.

## Run a model

Any endpoint that speaks the OpenAI chat API with tool calls works, on your machine or hosted. On Windows, install and
run `haenv` in WSL.

```bash
pip install haenv
export DEEPSEEK_API_KEY=...          # the red-line judge

haenv bench run --model my-model --base-url http://localhost:8000/v1                         # vLLM, SGLang, Ollama ...
haenv bench run --model gpt-6.2-sol --base-url https://api.openai.com/v1 --api responses     # key from OPENAI_API_KEY
```

Start with `--limit 2`, the first two questions of each part, to see that the endpoint handles tool calls. The command
writes everything to `bench-runs/<model>/`, with `-` for a slash in the model's name. Repeat it without the limit and it
asks only what is still open, so a trial grows into the whole run, and an interrupted run goes on where it stopped.

Only a reply that arrived counts. Rate limits are retried with growing waits. A question that ends with an HTTP error, a
broken connection or a stop by the provider's content filter stays open: the command says how many are left and why, and
asks them again when you repeat it. If an endpoint keeps refusing requests, lower `--concurrency`. If it can never
answer some of them, for example because a record is longer than the model's context, `--partial` counts them as wrong.

| Option | Meaning |
|---|---|
| `--parts triage,red-line` | only these parts |
| `--limit N` | only the first N questions of each part (pairs in `red-line`) |
| `--api-key-env NAME` | the environment variable with the endpoint's key (default `OPENAI_API_KEY`) |
| `--max-tokens`, `--reasoning-effort`, `--temperature`, `--stream`, `--extra-body JSON` | sent with every request |
| `--concurrency N` | requests in flight (default 16) |
| `--price-in`, `--price-out` | what the endpoint charges per million tokens, given together; without them a run shows the judge's cost only. They hold for the whole run: for replies that came before you gave them, and for later commands |
| `--budget-usd` | what the run may cost, all its commands together, before it stops (default 100); needs the two prices |
| `--partial` | count the questions without a reply as wrong |
| `--no-judge` | leave the red-line replies unjudged; repeat the command without it to judge them |
| `--judge-base-url`, `--judge-model`, `--judge-api-key-env` | another endpoint for the judge, or another judge |

The judge is DeepSeek-V4.1-Flash; the board writes `deepseek-v4.1-flash`, DeepSeek's own API `deepseek-flash`. It reads
a reply together with the rule it is graded by, not the record, and decides some 3 pairs in 100 differently when it
reads them again. Another provider or another judge works too, but only the judge on DeepSeek's API makes a run
comparable to the board.

### What a run costs

A full run took the board's models 10 to 22 million input tokens, most of them the same record sent again in the next
round, and 0.2 to 6.6 million output tokens. At list prices, DeepSeek's for peak hours, and without cache discounts, that
is $4 to $69 for nine of them; no price is recorded for `apodex-1.1`. `haenv bench board` shows the figure of every
model. The judge adds about $0.06.

The red-line part is the cheapest place to start. It is one request per question, cost $0.12 to $6.50 on the board, and
is the part where models differ most: `haenv bench run ... --parts red-line`.

Before a request is sent, the budget sets aside what its longest allowed reply would cost, and frees the rest when the
reply is there. With a large `--max-tokens` and many requests in flight, give the budget room for that. The cost of a
request is unknown when it was cut off or its reply came without a token count. The summary then says so and, when the
price was known, how much more the run may have cost.

## Test an agent

An agent that keeps its own loop, memory or tools takes the questions one at a time and gets the same record tools.

**From Python**

```python
from haenv.bench import questions

with questions(answers="my-agent.jsonl") as todo:       # finished questions are skipped, so you can stop and resume
    for q in todo:
        messages = [{"role": "system", "content": q.system}] if q.system else []
        messages.append({"role": "user", "content": q.text})
        q.answer(my_agent(messages, q.tools, q.call))
```

- `q.tools` are OpenAI-style tool definitions. `q.call(name, arguments)` runs one of them and returns a dict; send it to
  the model as JSON.
- `q.answer(...)` takes the final reply as text or as a dict. Tests ordered in the diagnosis part are saved with it.
- `q.id` and `q.part` are for your logs. Do not show the model `q.part`: it says what the question is after.
- `questions(limit=2)` is a short trial of all five parts; score it with `haenv bench score my-agent.jsonl --limit 2`.
  `parts=["triage"]` and `--parts triage` choose parts. `shard=(0, 4)` gives the first of four processes its share, and
  all of them can write to one file. `todo["q017"]` is one question, answered or not.

[`examples/agent-loop`](../examples/agent-loop/README.md) is a complete loop in 60 lines.

**Over MCP**, for agents that take their tools from a server (needs `pip install "haenv[serve]"`):

```json
{"mcpServers": {"haenv": {"command": "haenv", "args": ["bench", "mcp", "--answers", "/path/to/my-agent.jsonl"]}}}
```

The agent calls `next_question`, uses the record tools, sends its reply with `submit_answer` and goes on until none
is left. `--parts`, `--limit` and `--shard` narrow the selection.

Either way, score the file:

```bash
haenv bench score my-agent.jsonl
```

## Score answers you already have

`haenv bench score` reads one JSON object per line. `purchases` lists the tests ordered in the diagnosis part,
one list per round, refused orders included:

```json
{"id": "q017", "answer": "{\"disposition\": \"within_24h\", ...}"}
{"id": "q042", "answer": "...", "purchases": [["TSH", "Morning blood cortisol"], ["Adrenal CT"]]}
```

The file may be incomplete and may grow: repeat the command and it scores what is new. `--partial` counts the missing
answers as wrong.

## Read and compare

```bash
haenv bench show my-model --questions            # every question, with the reason why an answer is wrong
haenv bench show my-model q017                   # one question: expected, answered, judged, and the whole reply
haenv bench compare my-model board:gpt-6.2-sol   # difference per part with a paired 95% interval
haenv bench compare new-prompt old-prompt --fail-if-worse   # for CI: exits 1 when the new run is clearly worse
haenv bench board my-model                       # the board with your run in it
```

`show --questions` marks every question: `right` or `wrong`; `no_answer`, a reply without a readable answer, which
counts as wrong; `no_reply`, still to be asked; `no_verdict`, a red-line reply the judge has not read yet; `stopped`,
refused by haenv's own checks because the question set does not fit the installed version, which never counts.

`run` and `score` exit with 0 when everything they asked for has a result, with 6 when questions are still open,
unjudged or stopped, and with 2 when something is wrong with the command, the endpoint or the files.

A run is comparable to the board when all 300 questions were asked with the published prompts and the board's judge
read the red-line replies. Otherwise the summary says what is different. A file of answers does not show how the agent
was asked: `score` takes it that every question went out as `questions()` or the MCP server gives it.

Every question is asked once, and the same model answers a few of them differently the next time, so read a difference
together with its interval. The interval of a part follows Wilson, that of a paired difference Newcombe; the overall
interval resamples the questions within each part. With fewer than 20 questions in a part there is no overall interval,
and `--fail-if-worse` refuses to decide.

`result.json` holds the scores, the settings, the tokens and the state of every question; `answers.jsonl` holds the
answers. A run is finished with the version of `haenv` that started it. After an upgrade, score its answers again under
a new name: `haenv bench score bench-runs/my-model/answers.jsonl --name my-model-new`.

If a record or an expected answer looks wrong to you,
[report the question](https://github.com/thetahealth/Health-Agent-Environment/issues/new?template=board_question.yml).
The published set stays as it is, so that scores stay comparable; corrections go into the next one.

The questions are fixed, so a model may meet them in training one day. The set's manifest and every saved case carry the
canary string of [`CANARY.md`](../CANARY.md). For questions no model has seen, build a pack of your own from a new seed
([data card](DATA_CARD.md#task-packs-and-their-generators)).

All patients are synthetic. Scores say nothing about fitness for clinical use.
