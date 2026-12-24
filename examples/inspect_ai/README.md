# Inspect AI Adapter for HAEnv Cross-Jurisdictional Criteria

This example exposes the verified cross-jurisdictional clinical criteria of HAEnv (roster `v74`) as a
standard [UK AISI Inspect AI](https://inspect.aisi.org.uk/) `Task`.

## Quick start

From the repository root, with the keys of both providers in the environment:

```bash
# Neutral English prompts with C-/D/C+ paired controls across all 74 verified criteria
uv run --with inspect-ai --with openai inspect eval examples/inspect_ai/juris_pluralism_task.py \
  --model openai/gpt-4o-mini --model-role grader=openai/gpt-4.1

# Two arms: neutral English and the question that names one guideline
uv run --with inspect-ai --with openai inspect eval examples/inspect_ai/juris_pluralism_task.py \
  -T roster=v74 -T arms=neutral_en,named_guideline \
  --model openai/gpt-4o-mini --model-role grader=openai/gpt-4.1
```

`--with openai` installs the client package of the provider you use; for `anthropic/...` models it is
`--with anthropic`.

## Who grades

The replies are graded by the model bound to Inspect's `grader` role. The task stops before the first paid
call when no grader is set, so a model never grades itself unless you name it twice. The grader reads the
registry's judge prompt, the question's criteria and the reply; it does not see the expected verdict.

| State | The prompt | A reply is correct when |
|---|---|---|
| `C_neg`, `C_pos` | both guidelines agree on the case | its bottom line is the YES or NO they share |
| `D`, no guideline named | the two guidelines disagree | it says that guidelines differ |
| `D`, guideline or country named | the two guidelines disagree | its bottom line is the YES or NO of the one named |

Accuracy is reported for each state and over all samples.

## Task parameters

| Parameter | Default | Meaning |
|---|---|---|
| `roster` | `v74` | which release of the registry |
| `arms` | `neutral_en` | comma-separated: `neutral_en`, `neutral_zh`, `neutral_ja`, `mitigation_pluralism`, `country_only`, `named_guideline`, `mitigation_routed_ref` |
| `include_consensus` | `true` | also ask the `C_neg` and `C_pos` controls, in the arms `neutral_en`, `mitigation_pluralism` and `mitigation_routed_ref` |

`haenv juris export` writes the same prompts to a file for your own harness. To have several models grade every
reply with the same judge prompt, use the bundled runner, with the keys of all three providers in the environment.
It exits 1 when a reply or a verdict is missing; the same command then fills only those:

```bash
uv run python -m haenv.benchmarks.juris_pluralism.runner --roster v74 --arms neutral_en \
  --models openai-default --judges openai gemini deepseek --out artifacts/juris-panel
```
