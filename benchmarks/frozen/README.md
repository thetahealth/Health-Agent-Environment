# Frozen question material (archived at `v1.6.0`)

To keep the repository lightweight, the legacy v1.3.x Chinese frozen question-half JSONL packs
(~14 MB) and their freeze manifest are no longer bundled in the default `v1.7.0+` checkout.

They remain preserved unmodified at git tag `v1.6.0`, and the underlying job definitions remain
in `benchmarks/inputs/ddx-timeline.job.yaml` and `benchmarks/inputs/ddx-workup.job.yaml`.
Active v1.6.0+ benchmark runs generate English/Chinese packs directly from `benchmarks/inputs/`
via `haenv build`.
