<!--
Thanks for sending a PR. CONTRIBUTING.md explains the checks below; read it first.
-->

## What this changes

<!-- One or two sentences. What was wrong, and what is different now. -->

## Why

<!-- The failure this fixes, or the gap it fills. If a reading motivated it, paste the
     reading rather than describing it. -->

## Readings

<!-- Paste actual command output, not a summary. "It works" is not a reading. -->

```
$ uv run python tools/testing/verify_selftest.py
$ uv run python tools/testing/leak_probe_selftest.py
```

---

## Checklist

- [ ] Both self-checks above exit 0, and the Quick Start commands in README.md exit 0
- [ ] `python -m compileall -q src/haenv src/haenv_kernel src/verifier_core` passes on **3.10, 3.12 and 3.14**
      (`requires-python = ">=3.10"` — a syntax feature newer than that breaks the promise)
- [ ] If I touched scoring or generation code, I said which behavior changed. Maintainers refresh the
      fingerprint snapshot when they merge (section 3 of `CONTRIBUTING.md`)
- [ ] If I added a check, it comes **with a counter-example**: one input proving it fires,
      one proving it is not firing indiscriminately
- [ ] No absolute paths from my machine, no credentials, no real patient data

## Anything you deliberately did not do

<!-- Known gaps are welcome here and count in your favour. Silent gaps do not. -->
