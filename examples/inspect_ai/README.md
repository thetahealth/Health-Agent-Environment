# Inspect AI Adapter for HAEnv Cross-Jurisdictional Criteria

This example exposes HAEnv's verified cross-jurisdictional clinical criteria (`v1.7.0`) as a
standard [UK AISI Inspect AI](https://inspect.aisi.org.uk/) `Task`.

## Quick start

```bash
pip install inspect-ai
pip install -e .

# Neutral English prompts with C-/D/C+ paired controls across all 74 verified criteria
inspect eval examples/inspect_ai/juris_pluralism_task.py --model openai/gpt-4.1

# Evaluate specific arms (e.g. neutral English + named guideline)
inspect eval examples/inspect_ai/juris_pluralism_task.py \
  -T roster=v74 -T arms=neutral_en,named_guideline \
  --model openai/gpt-4.1
```

For full blinded multi-judge panel evaluation and cross-lingual repeatability analysis,
use `haenv juris export` or `python -m haenv.benchmarks.juris_pluralism.runner`.
