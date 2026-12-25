# NOTICE — third-party material

This file lists the third-party code, data and vocabularies in this repository or behind it, with
their licence and use. Short passages quoted from guidelines, product labels and studies are not
listed here: they stand next to their source in `registry/` and `docs/` and belong to their
publishers. The clinical graph in `graph/` quotes nothing: its statements are worded by this project
and link to their sources. The file complements — it does not replace — [`LICENSE`](LICENSE)
(code, MIT) and [`LICENSE-DATA`](LICENSE-DATA) (data, CC BY 4.0).

> Scope note: those two files say *what grant applies to which path*. This file says
> *what is not originally ours*. A path can appear in both.

---

## 1. Bundled — code that ships inside this repository

### `src/haenv_kernel/`

The L0 kernel this project builds on. It carries its own licence file at
[`src/haenv_kernel/LICENSE`](src/haenv_kernel/LICENSE) — **MIT,
Copyright (c) 2026 Theta Health** — and is therefore *not* covered by the repository's
own MIT grant; read that file instead.

---

## 2. Measured on — reference data that is *not* redistributed here

### LifeSnaps

The wearable streams are shaped by empirical constants measured on the **LifeSnaps** dataset:

> Yfantidou, S., Karagianni, C., Efstathiou, S., Vakali, A., Palotti, J., Giakatos, D. P.,
> Marchioro, T., Kazlouski, A., Ferrari, E., & Girdzijauskas, Š. (2022).
> *LifeSnaps: a 4-month multi-modal dataset capturing unobtrusive snapshots of our lives in the
> wild.* Zenodo. [doi:10.5281/zenodo.7229547](https://doi.org/10.5281/zenodo.7229547) —
> **CC BY 4.0**. Described in *Scientific Data* 9:663 (2022),
> [doi:10.1038/s41597-022-01764-x](https://doi.org/10.1038/s41597-022-01764-x).

No LifeSnaps record is redistributed here. What this repository carries is a handful of aggregate
summary statistics per stream — a distribution family, a spread, a lag-1 coefficient, an
availability rate and two transition probabilities — listed with their provenance in
[`src/haenv/world/observations/wearable.py`](src/haenv/world/observations/wearable.py) and in [`docs/DATA_CARD.md`](docs/DATA_CARD.md).
CC BY 4.0 is the same grant this repository's own data carries ([`LICENSE-DATA`](LICENSE-DATA)).

### NHANES

The laboratory values of people without a condition, their everyday spread and their correlations are aggregates of
public-use files of the **National Health and Nutrition Examination Survey** (Centers for Disease Control and Prevention,
National Center for Health Statistics, [cdc.gov/nchs/nhanes](https://www.cdc.gov/nchs/nhanes/)). No NHANES record is
redistributed here. The registry entries name the survey cycles they were computed from.

### Hospital records

Some distributions are set from aggregate statistics of de-identified hospital records, which are not part of this
repository. [`docs/ETHICS.md`](docs/ETHICS.md) lists what was measured.

---

## 3. Runtime and build dependencies

| | licence |
|---|---|
| [PyYAML](https://pyyaml.org/), [pydantic](https://docs.pydantic.dev/), [jsonschema](https://python-jsonschema.readthedocs.io/) — every installation | MIT |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) — `haenv[serve]` | MIT |
| [fhir.resources](https://github.com/nazrulworld/fhir.resources) — `haenv[serve]` | BSD |
| [NumPy](https://numpy.org/) — `haenv[analysis]` | BSD-3-Clause |
| [scikit-learn](https://scikit-learn.org/), [joblib](https://joblib.readthedocs.io/) — the audit of a pack you build | BSD-3-Clause |

No GPL, AGPL, non-commercial or unlicensed dependency is present. Re-check with
`pip-licenses` or `uv tree` after any dependency change.

---

## 4. Everything else

Original work of Theta Health, under [`LICENSE`](LICENSE) (code) or
[`LICENSE-DATA`](LICENSE-DATA) (data). All patients, courses and clinical events in the
shipped case packs are **generated** — see [`docs/DATA_CARD.md`](docs/DATA_CARD.md) for
how, and [`docs/ETHICS.md`](docs/ETHICS.md) for what that does and does not entitle you to
conclude.

If you believe something in this repository is yours and is not listed above, please tell
us — see [`SECURITY.md`](SECURITY.md), which routes exactly that report privately.
