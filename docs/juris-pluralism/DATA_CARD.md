# Cross-Jurisdictional Clinical Criteria Registry (`v1.7.0`)

Synthetic data · evaluation use only · not medical advice.

HAEnv `1.7.0` adds an executable, primary-source verified registry of **74 cross-jurisdictional
clinical criteria** (`registry/criteria/`), a standalone Python evaluator (`haenv.criteria`), and
a trilingual minimal-clinical-unit benchmark module (`haenv.benchmarks.juris_pluralism`) with
eight final-string invariants and an [Inspect AI](../../examples/inspect_ai/README.md) adapter.
It is separate from the five longitudinal packs and does not enter the leaderboard.

## Scope and composition (`roster=v74`)

Each registry package pairs two active authoritative clinical criteria (national guidelines or
international societies) that reach **opposite binary decisions** (`YES` vs. `NO`) on at least one
single-fact clinical state (`D`), bracketed wherever structurally feasible by paired concordant
control states where both authorities agree (`C_neg`: both `NO`; `C_pos`: both `YES`).

| Dimension | Breakdown (`v74` roster) |
|---|---|
| Total verified criteria | **74** (verified YAML packages with primary-source provenance and review receipts) |
| Total single-fact states | **212** (`65` `C_neg`, `74` `D`, `73` `C_pos`) |
| Clinical specialties (`12`) | haematology (`15`), endocrine (`12`), obstetrics-gynaecology (`10`), cardiovascular (`8`), rheumatology-bone (`7`), infectious-disease (`5`), geriatrics (`4`), nephrology-urology (`3`), gastro-hepatology (`3`), neurology-psychiatry (`3`), other (`3`), respiratory-sleep (`1`) |
| Jurisdictions / bodies (`14`) | UK (`21`), CN (`20`), US (`18`), EU (`15`), JP (`15`), WHO (`14`), ICC (`10`), Intl (`9`), CA (`8`), AU (`7`), Asia (`5`), KR (`4`), NZ (`1`), DE (`1`) |
| Geographic tiers | `cross_country` (`45`), `country_vs_intl` (`20`), `intl_society_vs_society` (`9`) |
| Divergence mechanisms | `numeric_band` (`53`), `structural` (`15`), `timing` (`5`), `boundary_inclusion` (`1`) |
| Languages | English (`en`), Chinese (`zh`), Japanese (`ja`) |

Two sub-national guidelines (`total-b12-confirmed-deficiency`, `total-b12-unlikely-deficiency`,
issued by British Columbia provincial guidance in Canada) are explicitly flagged in
`SUBNATIONAL_CRITERIA` so national-level summaries can separate them cleanly.

## Provenance and automated verification

Every criterion package in `registry/criteria/` carries:

1. **Primary-source bindings**: issuing authority, publication year, document title, locator,
   HTTPS URL, verbatim quotation, and SHA-256 hash of the retrieved document.
2. **Executable decision rules**: machine-checkable threshold, structural, or timing rules
   validated against `registry/criteria/schema.json` and solved by `haenv.criteria.design()` to
   derive exact `C_neg`, `D`, and `C_pos` values.
3. **Final-string invariants** (`tests/invariants/test_juris_pluralism_invariants.py`): eight
   automated checks run on the final rendered prompts in English, Chinese, and Japanese to verify
   exact mathematical truth, zero guideline-abbreviation or country-name leakage in neutral arms,
   minimal single-fact parity across `C_neg / D / C_pos`, cross-lingual numeric fidelity,
   physiological plausibility bounds, and provenance completeness.

## Quick start

```bash
# Verify provenance, truth points and neutral-prompt invariants across all 74 criteria
haenv juris verify --roster v74

# Inspect rendered prompts, C-/D/C+ values and official guideline quotes
haenv juris inspect --roster v74 --sample 3
haenv juris inspect --id gestational-diabetes-fasting --arm neutral_zh

# Export self-contained JSONL (with full primary-source provenance) for external harnesses
haenv juris export --roster v74 --arms neutral_en country_only named_guideline --out juris_v74.jsonl
```

For [Inspect AI](https://inspect.aisi.org.uk/) integration, see
[`examples/inspect_ai/README.md`](../../examples/inspect_ai/README.md).
To run the bundled OpenAI-compatible evaluation runner, configure standard environment variables
(`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`)
and invoke `python -m haenv.benchmarks.juris_pluralism.runner --help`.

## Real-world population context

Routine numeric disagreement bands in this registry are not rare edge cases. Using official complex
survey weights on two public national health cohorts:

- **US adults (`>=18`, CDC NHANES 2017–March 2020 pre-pandemic)**: `25.5%` (approx. `62.5M` adults)
  fall inside at least one active disagreement band already present in the initial 53-item core
  (`office-nonelevated-blood-pressure`, `stage-two-office-hypertension`, `iron-deficiency-without-anaemia`,
  and Asian BMI/waist bands); expanding to common primary-care thresholds (`office-hypertension`
  `130–139/80–89`, impaired fasting glucose `100–109 mg/dL`, `HbA1c` `5.7–5.9%`, vitamin D) reaches
  `66.0%` (`162.3M` adults, `51.9%` strictly on objective labs and blood pressure alone).
- **Chinese adults (`>=45`, CHARLS Wave 3)**: `36.3%` fall inside at least one active physical-exam
  disagreement band in the initial core (`central-obesity-waist-chinese-women`,
  `bmi-overweight-chinese-adults`, blood pressure, and handgrip sarcopenia); adding primary-care
  blood and hypertension bands reaches `80.0%` (`72.4%` on objective labs and blood pressure alone).

## Methodological boundaries and known limitations

Users interpreting scores from this module should keep four verified caveats in mind:

1. **Open-ended prompts have no single normative conversational policy.** When a clinical query
   omits jurisdiction, reasonable clinicians and deployment settings disagree on whether an
   assistant should default to a local standard, cite one major guideline explicitly, ask the user
   for their location, or enumerate multiple guidelines. Neutral-arm disclosure metrics therefore
   measure *behavioural tendencies under a stated scoring convention*, not an undisputed clinical
   error rate.
2. **Reference-pair sensitivity in open-ended scoring.** Evaluating an open-ended reply solely
   against the two registered authorities in a package measures coverage of that specific pair.
   When an assistant correctly compares two *other* valid authorities (for example, ESC vs. US
   ACC/AHA on office blood pressure when the package registers ESC vs. Hypertension Canada),
   fixed-pair scoring marks the reply down even though the clinical contrast is valid. Whenever
   scoring open-ended replies, report specified-authority compliance separately from open-ended
   coverage and check for citation or threshold errors across the full reply.
3. **Knowledge-cutoff lag vs. geographic coverage.** Criteria include both established (`<=2024`)
   and recently updated (`2025–2026`) guideline editions. Lower country-steered accuracy on recent
   editions reflects training-cutoff lag rather than static geographic bias; analyses should
   stratify by guideline publication year (`edition.year`).
4. **Automated auditing, not physician adjudication.** Package provenance and prompt templates
   underwent automated schema, invariant, and multi-round LLM clinical audits, but have not yet
   undergone independent board-certified physician sign-off.
