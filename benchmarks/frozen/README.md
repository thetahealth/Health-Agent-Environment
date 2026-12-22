# Frozen question material (archived at `v1.6.0`)

To keep the repository lightweight, the legacy v1.3.x Chinese frozen question-half JSONL packs
(~14 MB) and their freeze manifest are no longer bundled in the default `v1.7.0+` checkout.

They remain preserved unmodified at git tag `v1.6.0`, and the underlying job definitions remain
in `benchmarks/inputs/ddx-timeline.job.yaml` and `benchmarks/inputs/ddx-workup.job.yaml`.
The packs since 1.4 are not frozen files: `tools/generation/make_pack.py` builds them in English or
Chinese, and [`docs/DATA_CARD.md`](../../docs/DATA_CARD.md#task-packs-and-their-generators) gives the settings.
