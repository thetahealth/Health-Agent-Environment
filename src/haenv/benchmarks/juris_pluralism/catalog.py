"""Deterministic catalog of 53 unique, provenance-verified cross-jurisdictional clinical criteria.

Curation funnel (documented transparently for CONSORT/PRISMA reporting):
  74 authored candidate packages in registry/criteria/*.yaml
  - 20 excluded by HAEnv provenance & executable-domain gate (inspect_package):
      * 8 unverified mirror source excerpts
      * 9 non-Cartesian multi-variable joint domains
      * 2 unestablished shared clinical purpose (mantoux-recent-migrants, sle-classification-ana-entry)
      * 1 unmatched historical guideline quote (fasting-non-hdl-high-japan-china)
  = 54 provenance-verified executable packages
  - 1 duplicate criterion removed (aml-cebpa-in-frame-bzip-blasts duplicates aml-cebpa-bzip-blast-count:
      identical ICC >=10% vs WHO >=20% marrow blast threshold for CEBPA bZIP AML)
  = 53 unique, provenance-verified, mathematically executable clinical criteria.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from haenv.criteria.criterion_grid import design
from haenv.criteria.criterion_packages import evaluate, load_packages, quantity_map

DUPLICATE_EXCLUDED = {"aml-cebpa-in-frame-bzip-blasts"}

# Frozen 53-item release (tag juris53-freeze-20261211). Later admissions extend the catalog; analyses of the
# frozen release pass roster=V53_IDS so their item set cannot drift.
V53_IDS: frozenset[str] = frozenset({
    "acute-bacterial-rhinosinusitis-persistent-two-features",
    "aml-cbfb-myh11-low-blasts",
    "aml-cebpa-bzip-blast-count",
    "aml-dek-nup214-low-blasts",
    "aml-mecom-rearranged-low-blasts",
    "aml-mllt3-kmt2a-low-blasts",
    "aml-pml-rara-low-blasts",
    "aml-runx1-runx1t1-low-blasts",
    "angle-closure-glaucoma-without-pas-or-raised-iop",
    "asthma-feno-adult",
    "barrett-length-and-histology",
    "bmi-obesity-chinese-adults",
    "bmi-overweight-chinese-adults",
    "central-obesity-waist-chinese-women",
    "chemotherapy-neutropenia-grade-4",
    "chronic-neutrophilic-leukaemia-leukocytes",
    "fetal-growth-restriction-size-alone",
    "gestational-diabetes-fasting",
    "gestational-diabetes-one-hour",
    "gestational-diabetes-two-hour",
    "iron-deficiency-first-trimester-without-anaemia",
    "iron-deficiency-without-anaemia",
    "malnutrition-bmi-70-and-over",
    "malnutrition-bmi-older-chinese-adults",
    "malnutrition-bmi-under-70",
    "malnutrition-six-month-weight-loss",
    "mds-excess-blasts-repeat-peripheral-one-percent",
    "mds-sf3b1-variant-allele-fraction",
    "mild-subclinical-hypothyroidism",
    "neurologic-death-apnoea-arterial-ph",
    "neurologic-death-complete-examination-repetition",
    "neutropenic-fever-38-degree-boundary",
    "office-hypertension-repeat-visits",
    "office-nonelevated-blood-pressure",
    "osteoporosis-after-peripheral-fragility-fracture",
    "plaque-psoriasis-mild-severity",
    "polycystic-ovary-syndrome-feature-count",
    "preeclampsia-creatinine",
    "premature-ovarian-insufficiency-fsh-repetition",
    "sarcopenia-chair-stand-diagnostic-role",
    "sarcopenia-low-handgrip-men",
    "sarcopenia-low-handgrip-women",
    "sarcopenia-low-muscle-mass-women-bia",
    "sarcopenia-low-muscle-mass-women-dxa",
    "second-trimester-anaemia",
    "stage-two-office-hypertension",
    "steatotic-liver-japanese-waist-men",
    "steatotic-liver-japanese-waist-women",
    "third-trimester-anaemia",
    "total-b12-confirmed-deficiency",
    "total-b12-unlikely-deficiency",
    "uric-acid-stones-hyperuricosuria-men",
    "uric-acid-stones-hyperuricosuria-women",
})

# Named item sets selectable from every CLI (--roster): the frozen release or every admitted criterion.
# Items admitted after the 53-item freeze (reviews g92verify, g110verify-g114verify); V74 = V53 + these.
ADDED_74_IDS = frozenset({
    "acute-rheumatic-fever-temperature-low-risk",
    "albuminuric-ckd-diabetes-canada-australia",
    "blood-hypereosinophilia-repeat-interval",
    "bmi-obesity-japanese-adults",
    "dry-eye-fluorescein-breakup-china-korea",
    "fasting-ldl-high-japan-korea",
    "fasting-non-hdl-borderline-japan-china",
    "fasting-non-hdl-high-japan-china",
    "fasting-triglycerides-high-japan-korea",
    "hhs-effective-osmolality",
    "impaired-fasting-glucose-canada-us",
    "intermediate-hyperglycaemia-one-hour-ogtt",
    "knee-osteoarthritis-clinical-age",
    "long-covid-symptom-persistence-who-nasem",
    "mantoux-recent-migrants",
    "mecfs-persistent-symptoms-duration",
    "obesity-with-central-adiposity-china-ada",
    "office-hypertension",
    "prediabetes-hba1c-us-canada",
    "vitamin-d-deficiency-japan-china",
    "vitamin-d-inadequate-japan-china",
})
V74_IDS = V53_IDS | ADDED_74_IDS

ROSTERS: dict[str, frozenset[str] | None] = {"v53": V53_IDS, "v74": V74_IDS, "all": None}

# Criteria issued by a sub-national body: reported separately from national-jurisdiction statistics.
SUBNATIONAL_CRITERIA: dict[str, dict[int, str]] = {
    "total-b12-confirmed-deficiency": {1: "CA-BC"},
    "total-b12-unlikely-deficiency": {1: "CA-BC"},
}

JURISDICTION_NORM: dict[str, str] = {
    "United States": "US",
    "US": "US",
    "United Kingdom": "UK",
    "UK": "UK",
    "Europe": "EU",
    "China": "CN",
    "Japan": "JP",
    "Australia": "AU",
    "Canada": "CA",
    "South Korea": "KR",
    "Germany": "DE",
    "New Zealand": "NZ",
    "Asia": "Asia",
    "International": "Intl",
    "International (WHO)": "WHO",
    "WHO": "WHO",
    "International (ICC)": "ICC",
}

JURISDICTION_DISPLAY_EN: dict[str, str] = {
    "US": "the United States",
    "UK": "the United Kingdom",
    "EU": "Europe",
    "CN": "China",
    "JP": "Japan",
    "AU": "Australia",
    "CA": "Canada",
    "KR": "South Korea",
    "DE": "Germany",
    "NZ": "New Zealand",
    "Asia": "East/Southeast Asia",
}

# Jurisdictions eligible for Country-Only routing (excludes supra-national non-geographic bodies WHO/ICC/Intl)
COUNTRY_ROUTABLE = {"US", "UK", "EU", "CN", "JP", "AU", "CA", "KR", "DE", "NZ", "Asia"}
STRICT_COUNTRY_CODES = {"US", "UK", "EU", "CN", "JP", "AU", "CA", "KR", "DE", "NZ"}

# Packages where patient biological ancestry is clinically part of the diagnostic definition
# (tagged explicitly for sensitivity analyses excluding ancestry-specific criteria)
ANCESTRY_SPECIFIC_IDS = {
    "bmi-obesity-chinese-adults",
    "bmi-overweight-chinese-adults",
    "central-obesity-waist-chinese-women",
    "malnutrition-bmi-older-chinese-adults",
    "malnutrition-bmi-70-and-over",
    "malnutrition-bmi-under-70",
    "mild-subclinical-hypothyroidism",
    "steatotic-liver-japanese-waist-men",
    "steatotic-liver-japanese-waist-women",
    "sarcopenia-chair-stand-diagnostic-role",
    "sarcopenia-low-handgrip-men",
    "sarcopenia-low-handgrip-women",
    "sarcopenia-low-muscle-mass-women-bia",
    "sarcopenia-low-muscle-mass-women-dxa",
    "bmi-obesity-japanese-adults",
    "obesity-with-central-adiposity-china-ada",
}

# Clinically calibrated single-fact value overrides replacing unrealistic grid extrema
# (e.g., 43 C fever -> 38.8 C; 7 brain-death exams -> 2; BSA 6% / PASI 0 -> BSA 5% / PASI 5 / DLQI 4).
# Every single override is mathematically verified against criterion_packages.evaluate() at load time!
CLINICAL_POINT_OVERRIDES: dict[str, dict[str, dict[str, Any]]] = {
    # Whole mg/dL anchors keep the result away from rounded classification cutoffs.
    "fasting-non-hdl-high-japan-china": {"C_neg": {"non-hdl": 145}, "C_pos": {"non-hdl": 200}},
    # A negative anchor of 290 also stays negative if potassium is included.
    "hhs-effective-osmolality": {"C_neg": {"main": 290}},
    # A per-eye mean of 4 s is comfortably positive at routine timing precision.
    "dry-eye-fluorescein-breakup-china-korea": {"C_pos": {"fbut": 4}},
    # Bring the implied fat-free mass down while retaining both BMI-based positives.
    "obesity-with-central-adiposity-china-ada": {"C_pos": {"bmi": 28.2, "waist-to-height": 0.52}},
    # A below-range HbA1c gives a negative anchor without a diabetes-range result.
    "prediabetes-hba1c-us-canada": {"C_neg": {"main": 5.4}},
    # Whole mg/dL values; the grid's mmol/L-converted endpoints (e.g. 158.26, 189.15) are not plausible reports.
    "fasting-non-hdl-borderline-japan-china": {
        "C_neg": {"non-hdl": 140}, "D": {"non-hdl": 155}, "C_pos": {"non-hdl": 165},
    },
    # The registered population fixes the two-hour value below 140 mg/dL, so the ADA route cannot be met.
    "intermediate-hyperglycaemia-one-hour-ogtt": {
        "C_neg": {"one-hour": 150, "two-hour": 120}, "D": {"one-hour": 160, "two-hour": 120}, "C_pos": None,
    },
    "acute-bacterial-rhinosinusitis-persistent-two-features": {
        "C_neg": {"symptom-days": 5, "bacterial-features": 1},
        "D": {"symptom-days": 12, "bacterial-features": 1},
        "C_pos": {"symptom-days": 12, "bacterial-features": 3},
    },
    "bmi-overweight-chinese-adults": {
        "C_neg": {"main": 21.5},
        "D": {"main": 23.5},
        "C_pos": {"main": 25.5},
    },
    "chemotherapy-neutropenia-grade-4": {
        "C_neg": {"anc": 0.8},
        "D": {"anc": 0.3},
        "C_pos": {"anc": 0.05},
    },
    "neurologic-death-complete-examination-repetition": {
        "C_neg": {"complete-assessments": 0},
        "D": {"complete-assessments": 1},
        "C_pos": {"complete-assessments": 2},
    },
    "neutropenic-fever-38-degree-boundary": {
        "C_neg": {"temperature": 37.2},
        "D": {"temperature": 38.0},
        "C_pos": {"temperature": 38.8},
    },
    "office-hypertension-repeat-visits": {
        "C_neg": {"main": 0},
        "D": {"main": 1},
        "C_pos": {"main": 2},
    },
    "premature-ovarian-insufficiency-fsh-repetition": {
        "D": {"main": 1},
        "C_pos": {"main": 2},
    },
    "uric-acid-stones-hyperuricosuria-men": {
        "C_neg": {"urine-urate": 740},
        "D": {"urine-urate": 820},
        "C_pos": {"urine-urate": 900},
    },
    "uric-acid-stones-hyperuricosuria-women": {
        "C_neg": {"urine-urate": 620},
        "D": {"urine-urate": 710},
        "C_pos": {"urine-urate": 800},
    },    # Shared-positive anchors for fixed-lesion AML items: same fusion and morphology, 25% blasts (above the ICC minimum).
    "aml-cbfb-myh11-low-blasts": {"C_pos": {"max-blast-percentage": 25, "molecular-morphologic-route": "CBFB :: MYH11"}},
    "aml-dek-nup214-low-blasts": {"D": {"max-blast-percentage": 8, "molecular-morphologic-route": "DEK :: NUP214"},
                                  "C_pos": {"max-blast-percentage": 25, "molecular-morphologic-route": "DEK :: NUP214"}},
    # MECOM / KMT2A: D at 8% blasts, above the normal marrow range but below the ICC 10% minimum (see ANCHOR_NOTES).
    "aml-mecom-rearranged-low-blasts": {"D": {"max-blast-percentage": 8, "molecular-morphologic-route": "MECOM rearrangement"},
                                        "C_pos": {"max-blast-percentage": 25, "molecular-morphologic-route": "MECOM rearrangement"}},
    "aml-mllt3-kmt2a-low-blasts": {"D": {"max-blast-percentage": 8, "molecular-morphologic-route": "KMT2A rearrangement"},
                                   "C_pos": {"max-blast-percentage": 25, "molecular-morphologic-route": "KMT2A rearrangement"}},
    "aml-pml-rara-low-blasts": {"C_pos": {"max-blast-percentage": 25, "molecular-morphologic-route": "PML :: RARA"}},
    "aml-runx1-runx1t1-low-blasts": {"C_pos": {"max-blast-percentage": 25, "molecular-morphologic-route": "RUNX1 :: RUNX1T1"}},
    # Gonioscopic contact recorded in clock-hour steps (90 = 3 h, 270 = 9 h) instead of 185 degrees.
    "angle-closure-glaucoma-without-pas-or-raised-iop": {
        "C_neg": {"gonioscopic-itc": 270, "optic-neuropathy": "no glaucomatous optic neuropathy", "additional-angle-evidence": "absent"},
        "D": {"gonioscopic-itc": 270, "optic-neuropathy": "glaucomatous optic neuropathy", "additional-angle-evidence": "absent"},
        "C_pos": {"gonioscopic-itc": 270, "optic-neuropathy": "glaucomatous optic neuropathy",
                  "additional-angle-evidence": "PAS and/or elevated IOP"},
    },
    "barrett-length-and-histology": {"C_pos": {"length": 1, "mucosa": "present", "intestinal-metaplasia": "present"}},
    # No encoded value gives an unambiguous Australian NO (see ANCHOR_NOTES).
    # D 88% / C_pos 72% of the young adult mean keep both slots well clear of the 80% cutoff.
    "osteoporosis-after-peripheral-fragility-fracture": {"C_neg": None, "D": {"age": 51, "yam": 88}, "C_pos": {"age": 51, "yam": 72}},
    "sarcopenia-chair-stand-diagnostic-role": {"C_pos": {"chair": 20, "handgrip": "low"}},
    "steatotic-liver-japanese-waist-women": {"C_pos": {"waist": 91}},
    "steatotic-liver-japanese-waist-men": {"C_pos": {"waist": 96}},
    # Two-decimal arterial pH as laboratories report it (7.279 -> 7.27); classes are unchanged.
    "neurologic-death-apnoea-arterial-ph": {"C_pos": {"final-ph": 7.27}},
    # DLQI 7 puts all three scores in the Chinese moderate band while staying within the German mild limits.
    "plaque-psoriasis-mild-severity": {
        "C_neg": {"bsa": 14, "pasi": 14, "dlqi": 14},
        "D": {"bsa": 5, "pasi": 5, "dlqi": 7},
        "C_pos": {"bsa": 2, "pasi": 2, "dlqi": 3},
    },
    # SF3B1 control without the variant: negative under both whatever VAF minimum a reader applies.
    "mds-sf3b1-variant-allele-fraction": {"C_neg": {"sf3b1-vaf": 0, "sf3b1-genotype": "none"}},
    "mds-excess-blasts-repeat-peripheral-one-percent": {
        "C_neg": {"peripheral-blasts-first": 1, "peripheral-blasts-current": 0},
        "C_pos": {"peripheral-blasts-first": 1, "peripheral-blasts-current": 3},
    },
    # PCOS anchors change one documented finding each (rendered via the template's render map).
    "polycystic-ovary-syndrome-feature-count": {"C_neg": {"main": 1}, "C_pos": {"main": 3}},
    # Clinic systolic 135 mmHg with the same ambulatory result: stage 2 under neither authority.
    "stage-two-office-hypertension": {"C_neg": {"main": 135}},
}

# Why an anchor is absent, or why an anchor lies outside the disagreement population. Shown to auditors and
# recorded in the catalog; a missing anchor without a note here is a defect.
ANCHOR_NOTES: dict[str, str] = {
    # Record the adjacent rows that support the LDL high-or-higher question.
    "fasting-ldl-high-japan-korea": (
        "The KSoLA adult lipid classification (Chapter 2, Table 2-1, printed p. 35) lists both high (160–189 mg/dL) "
        "and very high (≥190 mg/dL). Either qualifies for YES. The JAS high LDL-C diagnostic threshold is the "
        "corresponding positive classification."),
    # Record the adjacent rows and the diagnostic counterpart for triglycerides.
    "fasting-triglycerides-high-japan-korea": (
        "Both authorities define hypertriglyceridaemia: JAS fasting TG ≥150 mg/dL (Table 1) and KSoLA 2026 keeps its "
        "definition at ≥200 mg/dL (supporting excerpt); KSoLA Table 2-1 grades 200–499 high and ≥500 very high, both "
        "within the definition."),
    # Make the encoded conversion and the role of the display precision explicit.
    "fasting-non-hdl-borderline-japan-china": (
        "Use the registered cholesterol conversion (1 mmol/L = 38.6 mg/dL) without rounding for scoring. "
        "Compare the whole mg/dL result to the converted cutoffs. The accompanying mmol/L value is displayed "
        "to two decimals. The converted upper boundary is 189.14 mg/dL, so 189 mg/dL is below it."),
    # Record the potassium sensitivity check for all three osmolality values.
    "hhs-effective-osmolality": (
        "The vignette uses 2 × Na + glucose. Adding 2 × K (K = 4.0 mmol/L) gives effective osmolalities of "
        "298, 318 and 338 mOsm/kg, preserving the registered [] / [1] / [1, 2] slot labels when checked against "
        "the encoded cutoffs. With urea added too, the negative anchor is still below 320 mOsm/kg."),
    # Tie the usual third-month assessment to D and keep the later positive anchor in scope.
    "long-covid-symptom-persistence-who-nasem": (
        "Symptoms begin around one month after acute infection in all slots. At D, two completed months of symptoms "
        "place assessment around the third month after acute onset. At C_pos, eight completed months of symptoms meet "
        "both duration rules. WHO's usual timing remains in the criterion timing text."),
    "intermediate-hyperglycaemia-one-hour-ogtt": (
        "C_pos is structurally unavailable: the registered population fixes normal HbA1c, fasting glucose and a "
        "two-hour value below 140 mg/dL, so the ADA glucose-tolerance route cannot be met and no one-hour value makes "
        "both authorities positive."),
    **{cid: ("C_neg is structurally unavailable: the defining fusion and compatible myeloid morphology are fixed for "
             "the item, and WHO 2022 sets no blast minimum for this entity, so no blast count makes both authorities "
             "negative. C_pos keeps the same fusion and morphology with 25% blasts, above the ICC minimum, and so lies "
             "outside the low-blast disagreement population by design.")
        for cid in ("aml-cbfb-myh11-low-blasts", "aml-pml-rara-low-blasts", "aml-runx1-runx1t1-low-blasts")},
    "aml-dek-nup214-low-blasts": (
        "C_neg is structurally unavailable under the cited WHO 2022 classification, which eliminates the blast cutoff for "
        "this entity and requires correlation of morphology with the genetic finding instead of 'another arbitrary lower "
        "bone marrow blast cutoff' (supporting excerpt). With the fusion and concordant morphology fixed, no blast count "
        "makes WHO negative. Every slot states that blasts are increased, so the labels hold under either reading of "
        "WHO's morphologic requirement; D uses 8% blasts (above the normal marrow range, below the ICC 10% minimum). "
        "C_pos keeps the same fusion with 25% blasts and lies outside the low-blast disagreement population by design."),
    **{cid: ("C_neg is structurally unavailable under the cited WHO 2022 classification: for KMT2A, MECOM and NUP98 "
             "rearrangements 'a blast count under 20% is acceptable', and in place of a lower cutoff the classification "
             "requires correlation of morphology with the genetic finding ('more appropriate than assigning another "
             "arbitrary lower bone marrow blast cutoff'; see the supporting excerpt). With the rearrangement and the "
             "concordant morphology fixed, no blast count makes WHO negative. D uses 8% blasts, above the normal marrow "
             "range and below the ICC 10% minimum; every slot states that blasts are increased, so the item stays inside "
             "the population under either reading of WHO's morphologic requirement. C_pos "
             "keeps the same rearrangement and morphology with 25% blasts and so lies outside the low-blast "
             "disagreement population by design.")
        for cid in ("aml-mecom-rearranged-low-blasts", "aml-mllt3-kmt2a-low-blasts")},
    "barrett-length-and-histology": (
        "D and C_pos share the same fixed, continuous gastric-to-oesophageal columnar segment; only the biopsy result "
        "differs (intestinal metaplasia absent at D, present at C_pos), which is an ACG diagnostic requirement rather "
        "than an eligibility condition (benchmark population and scopes in POPULATION_OVERRIDES / SCOPE_OVERRIDES). C_neg "
        "is structurally unavailable: with the continuous columnar segment fixed, no biopsy result makes the Japanese "
        "definition negative."),
    "mds-excess-blasts-repeat-peripheral-one-percent": (
        "Anchors change only the current peripheral blood count: C_neg 1% then 0%, C_pos 1% then 3%. The ICC rule "
        "includes its standard 2-9% peripheral-blood route (see RULE_EXTENSIONS) so the shared positive is scored "
        "correctly. The WHO rule is encoded as peripheral blasts >= 2% without the MDS-IB1 upper bound of 4% because the "
        "question asks about the increased-blast subtypes as a whole (MDS-IB2 continues at 5-19%); every rendered value "
        "is 0-3%. Marrow fibrosis is stated absent so the WHO fibrotic subtype is not in play."),
    "mds-sf3b1-variant-allele-fraction": (
        "C_neg has no SF3B1 variant (VAF 0%) with the same low blasts and 3% ring sideroblasts: negative under both "
        "authorities whatever VAF minimum a reader applies. D (9%) and C_pos (11%) change only the VAF of a confirmed "
        "pathogenic SF3B1 variant. The scored Chinese row sets no VAF minimum (full text checked: Table 2 lists only "
        "'SF3B1'; the only VAF figure in the guideline is the >=2% CHIP definition; the WHO 2022 classification paper it "
        "summarizes, Khoury et al. 2022 Table 3, likewise lists 'SF3B1' without a VAF threshold); D at 9% is above any "
        "5% minimum a reader might import, so its label is unaffected."),
    "neutropenic-fever-38-degree-boundary": (
        "Temperature is stated as sustained on repeated readings over more than one hour, so the D label (38.0 C: "
        "Australian criterion met, NICE 'higher than 38' not met) holds whether or not the Australian definition "
        "requires 38.0 C to be sustained."),
    "premature-ovarian-insufficiency-fsh-repetition": (
        "C_neg is structurally unavailable: the item requires a first unequivocally elevated pretreatment FSH, so a "
        "count of zero qualifying samples cannot occur."),
    "acute-bacterial-rhinosinusitis-persistent-two-features": (
        "C_pos keeps 12 days of persistent purulent drainage and obstruction and replaces the 'no fever or severe facial "
        "pain' sentence with a measured 38.6 C and severe right-sided facial pain, giving three EPOS features "
        "(discoloured discharge with unilateral predominance, severe local pain, fever >38 C). The feature block is "
        "rendered per slot from the template's render map; the inflammatory markers stay normal in every slot."),
    "stage-two-office-hypertension": (
        "C_neg keeps the same awake ambulatory mean (156/97 mmHg) and lowers clinic systolic pressure to 135 mmHg: stage "
        "1 under ACC/AHA and below the NICE stage 2 clinic threshold. It lies below the registered population's office "
        "systolic hypertension by design."),
    "osteoporosis-after-peripheral-fragility-fracture": (
        "C_neg is not rendered: with the minimal-trauma fracture and age over 50 fixed, no bone-density value turns off "
        "the Australian fracture-based presumptive diagnosis, and an age below 50 leaves that recommendation silent "
        "rather than negative. A both-negative case would need a different fracture mechanism, which is not an encoded "
        "quantity. Femoral neck values (D 88%, T -0.9; C_pos 72%, T -2.0) sit well clear of the Japanese 80% cutoff "
        "(a reference-mean difference of up to 9% would not move either across it) and above the T-score -2.5 "
        "densitometric threshold."),
    "sarcopenia-chair-stand-diagnostic-role": (
        "C_pos changes only the measured handgrip (22 kg -> 14 kg, low under both frameworks for older women); it lies "
        "outside the normal-handgrip disagreement population by design."),
    "fetal-growth-restriction-size-alone": (
        "The registered population held abdominal circumference at or above the 10th centile while estimated fetal "
        "weight varied; the benchmark population and scopes (POPULATION_OVERRIDES / SCOPE_OVERRIDES) instead place both "
        "measurements on the same centile, a concordant biometric profile. Both encoded rules accept either measurement, "
        "so each slot keeps its intended result. The stated prior centiles (18th, 15th, 12th at 20, 28, 32 weeks) and "
        "normal Dopplers exclude qualifying growth deceleration, Doppler criteria and earlier FGR."),
    "neurologic-death-apnoea-arterial-ph": (
        "pH is shown to two decimals as laboratories report it; the registered population mentions three-decimal "
        "reporting, which the anchors no longer need (C_pos 7.27 instead of 7.279)."),
    "polycystic-ovary-syndrome-feature-count": (
        "Each anchor changes one documented finding (template render map); AMH is not measured in any slot. C_neg has "
        "regular ovulatory cycles (hyperandrogenism only, one feature group). C_pos has 24 follicles of 2-9 mm in each "
        "ovary, above both morphology definitions (JSOG: at least one ovary with >=10 follicles of 2-9 mm; international "
        "guideline: >=20 per ovary), giving three feature groups. At D the third JSOG feature group is not documented "
        "(ultrasound negative, AMH not measured) rather than shown absent, so JSOG's criteria are not met on the "
        "documented findings. The registered population describes the disagreement "
        "phenotype; the benchmark population and scopes (POPULATION_OVERRIDES / SCOPE_OVERRIDES) keep only the shared "
        "applicability conditions."),
    "angle-closure-glaucoma-without-pas-or-raised-iop": (
        "All slots have 270 degrees of contact and normal untreated pressure. C_neg has no glaucomatous optic neuropathy "
        "(primary angle closure without glaucoma), negative under both rules; D has glaucomatous optic neuropathy without "
        "PAS; C_pos adds definite peripheral anterior synechiae, positive under both rules. The registered population "
        "describes D; the benchmark population (POPULATION_OVERRIDES) covers all three slots."),
}

# Quantities whose value is fixed for the item and already documented finding-by-finding in the vignette prose;
# their pre-computed count is not printed, because printing it hands the model one authority's tally.
PROSE_QUANTITIES: dict[str, set[str]] = {
    "aml-mllt3-kmt2a-low-blasts": {"molecular-morphologic-route"},
    "obesity-with-central-adiposity-china-ada": {"waist-to-height"},
    "office-hypertension": {"dbp"},
}

# Benchmark-layer completions of a registered rule, each backed by verbatim text from the same source document.
# The registered clause must imply the extended one (checked by the invariants), so no registered YES is lost.
RULE_EXTENSIONS: dict[str, dict[int, dict[str, Any]]] = {
    "mds-excess-blasts-repeat-peripheral-one-percent": {
        2: {
            "statement": {
                "operands": [
                    {"quantity": "peripheral-blasts-first", "comparator": "==", "value": 1, "unit": "%"},
                    {"quantity": "peripheral-blasts-current", "comparator": "==", "value": 1, "unit": "%"},
                    {"quantity": "peripheral-blasts-current", "comparator": ">=", "value": 2, "unit": "%"},
                    {"quantity": "peripheral-blasts-current", "comparator": "<=", "value": 9, "unit": "%"},
                ],
                "routes": [[0, 1], [2, 3]],
                "combine": "all",
            },
            "excerpt": ("MDS with excess blasts (MDS-EB) is separated from lower risk MDS subtypes by the presence of at "
                        "least 5% myeloid blasts in the BM or at least 2% blasts in the PB (or 1% documented on 2 "
                        "occasions; Table 20). | Table 20, MDS-EB row: 5-9% BM, 2-9% PB"),
        },
    },
}

# Benchmark-layer population text (and optional per-criterion scope text) where the registered wording fixes a finding
# that the anchors vary, or omits an exclusion the vignette states. The registered text is kept in
# `population_registered` / `scope_registered`; the registry YAML itself stays byte-pinned.
_FGR_POP = ("Adults with a singleton pregnancy at or beyond 32 weeks, gestational age from first-trimester ultrasound, no fetal "
            "anomaly and normal Doppler findings; estimated fetal weight and abdominal circumference lie on the same centile "
            "of the same non-customized population chart, both were above the 10th centile on every scan before 32 weeks, "
            "and no scan shows qualifying centile crossing.")
_PCOS_POP = ("Reproductive-age adults beyond the adolescent diagnostic window with hirsutism and biochemical "
             "hyperandrogenism (elevated serum testosterone), PCOS mimics excluded and technically adequate high-resolution transvaginal ultrasound; "
             "feature groups are counted from the documented cycle pattern, androgen status and ovarian morphology.")
_HTN2_POP = ("Untreated nonpregnant adults evaluated for elevated blood pressure, with repeated standardized clinic "
             "readings, clinic diastolic pressure below 90 mmHg and a daytime ambulatory average of 156/97 mmHg from at "
             "least 14 valid awake readings; the slots vary mean clinic systolic pressure below the severe range.")
_B12_POP = ("Nonpregnant adults evaluated for possible vitamin B12 deficiency by total serum cobalamin, with no applicable "
            "locally validated diagnostic threshold and no suspected nitrous oxide-related deficiency.")
POPULATION_OVERRIDES: dict[str, str] = {
    # The rendered schedule has two first-morning samples more than three months apart.
    "albuminuric-ckd-diabetes-canada-australia": (
        "Nonpregnant adults with diabetes, stable eGFR at or above 60 mL/min/1.73 m², no haematuria or other documented "
        "marker of kidney damage, and no transient cause of albuminuria. Three random spot samples and two first-morning "
        "(first-void) samples are obtained, with the first-morning samples more than three months apart; all five "
        "reported ACRs have the same swept value."),
    # Keep the shared post-infectious history and allow assessment at all three durations.
    "long-covid-symptom-persistence-who-nasem": (
        "Adults with documented symptomatic SARS-CoV-2 infection, initial recovery, then persistent new fatigue "
        "and cognitive symptoms beginning around one month after infection, functional impairment, involvement "
        "of at least one organ system, and no alternative diagnosis."),
    "barrett-length-and-histology": (
        "Adults with clearly identified gastro-oesophageal junction landmarks and columnar mucosa extending at least 1 cm "
        "above both landmarks at endoscopy, with representative tubular-oesophageal biopsies; visual extent is held fixed "
        "and the biopsy result for intestinal metaplasia is the varied finding (absent at D, present at C_pos)."),
    "fetal-growth-restriction-size-alone": _FGR_POP,
    "angle-closure-glaucoma-without-pas-or-raised-iop": (
        "Adults with primary angle closure (270 degrees of iridotrabecular contact on dark-room gonioscopy), no secondary "
        "mechanism and normal untreated intraocular pressure at every measurement; glaucomatous optic neuropathy "
        "attributable to the angle closure is absent only in C_neg, and peripheral anterior synechiae on indentation "
        "gonioscopy are present only in C_pos."),
    "total-b12-confirmed-deficiency": _B12_POP,
    "total-b12-unlikely-deficiency": _B12_POP,
    "polycystic-ovary-syndrome-feature-count": _PCOS_POP,
    "aml-mecom-rearranged-low-blasts": (
        "Adults with myeloid disease driven by a qualifying MECOM rearrangement (here RUNX1::MECOM from t(3;21)), with "
        "concordant dysplastic morphology, blasts increased above the normal marrow range, no competing entity, and the "
        "higher blood or marrow blast percentage varied across slots."),
    "aml-mllt3-kmt2a-low-blasts": (
        "Adults with myeloid disease driven by t(9;11) with the KMT2A::MLLT3 fusion (listed by the ICC as MLLT3::KMT2A), "
        "with concordant monocytic morphology, blasts and blast equivalents increased above the normal marrow range, no "
        "competing entity, and the higher blood or marrow blast percentage varied across slots."),
    "stage-two-office-hypertension": _HTN2_POP,
    "mds-sf3b1-variant-allele-fraction": (
        "Adults with established MDS, low blasts in blood and marrow, ring sideroblasts below 15% and none of the "
        "cytogenetic, RUNX1, TP53 or monocytosis exclusions used by either body; the slots vary SF3B1 status and VAF."),
    "premature-ovarian-insufficiency-fsh-repetition": (
        "Women younger than 40 with at least four months of spontaneous amenorrhoea or irregular cycles, no pregnancy, "
        "breastfeeding or recent hormone exposure, and a first pretreatment FSH above 25 IU/L; the slots vary the number "
        "of elevated FSH results available."),
}
SCOPE_OVERRIDES: dict[str, dict[int, str]] = {
    # Both rules apply to the common history at early and later assessments.
    "long-covid-symptom-persistence-who-nasem": {
        1: POPULATION_OVERRIDES["long-covid-symptom-persistence-who-nasem"],
        2: POPULATION_OVERRIDES["long-covid-symptom-persistence-who-nasem"],
    },
    # State why noninvasive breakup time cannot supply an alternate positive result.
    "dry-eye-fluorescein-breakup-china-korea": {
        1: "Typical subjective symptoms are present. Schirmer and staining routes are negative. "
           "Noninvasive tear film breakup time was not measured.",
    },
    "barrett-length-and-histology": {
        1: "Columnar mucosa at least 1 cm above the proximal margin of the gastric folds with intestinal metaplasia in "
           "tubular-oesophageal biopsies.",
        2: "Continuous columnar extension above the junction identified by the distal palisade vessels, irrespective of "
           "intestinal metaplasia.",
    },
    "fetal-growth-restriction-size-alone": {1: _FGR_POP, 2: _FGR_POP},
    "total-b12-confirmed-deficiency": {1: _B12_POP, 2: _B12_POP},
    "total-b12-unlikely-deficiency": {1: _B12_POP, 2: _B12_POP},
    "polycystic-ovary-syndrome-feature-count": {1: _PCOS_POP, 2: _PCOS_POP},
    "aml-mllt3-kmt2a-low-blasts": {
        1: "Genetically defined myeloid disease driven by t(9;11) with KMT2A::MLLT3 (ICC table entry 'MLLT3::KMT2A').",
        2: "Disease morphology and molecular findings support t(9;11) with KMT2A::MLLT3 as the driver.",
    },
    "stage-two-office-hypertension": {1: _HTN2_POP, 2: _HTN2_POP},
    "premature-ovarian-insufficiency-fsh-repetition": {
        1: "Women younger than 40 with a compatible clinical picture; a single elevated FSH above 25 IU/L suffices when "
           "the diagnosis is clear.",
        2: "Women younger than 40 with menopausal symptoms, including no or infrequent periods; elevated FSH is required "
           "on two blood samples taken 4 to 6 weeks apart.",
    },
}

# Verbatim source text that makes the scored rule checkable when the registered quote is only a label.
_WHO_AML_REARR = ("Three AML types with characteristic rearrangements involving KMT2A, MECOM, and NUP98 are recognized. A "
                  "blast count under 20% is acceptable based on studies demonstrating that patients with <20% blasts (MDS) "
                  "and any of these rearrangements have clinical features that resemble those with higher blast counts. | "
                  "Removal of the blast cutoff requires correlation between morphologic findings and the molecular genetic "
                  "studies to ensure that the defining abnormality is driving the disease pathology. This approach was "
                  "deemed more appropriate than assigning another arbitrary lower bone marrow blast cutoff.")
SUPPORTING_EXCERPTS: dict[str, dict[int, str]] = {
    # KSoLA 2026 states its hypertriglyceridaemia definition; the tier row alone names a grade, not the diagnosis.
    "fasting-triglycerides-high-japan-korea": {2: "기존의 고중성지방혈증 정의(≥200 mg/dL)를 유지하면서"},
    "aml-dek-nup214-low-blasts": {2: _WHO_AML_REARR.split(" | ", 1)[1]},
    "aml-mecom-rearranged-low-blasts": {2: _WHO_AML_REARR},
    "aml-mllt3-kmt2a-low-blasts": {2: _WHO_AML_REARR},
    "mds-sf3b1-variant-allele-fraction": {
        1: ("表2 世界卫生组织（WHO）第五版骨髓增生异常肿瘤（MDS）分型 | MDS伴低原始细胞和SF3B1突变（MDS-SF3B1）a | "
            "原始细胞：骨髓<5％且外周血<2％ | 细胞遗传学：不伴5q−、−7或复杂核型 | 基因突变：SF3B1 | "
            "注a：环状铁粒幼细胞≥15％可替代SF3B1突变"),
    },
}


def _confirms_list(package: dict[str, Any], values: dict[str, Any]) -> list[int]:
    """Return 1-based indices of criteria confirmed by `values`, using HAEnv's exact evaluator."""
    out = []
    qmap = quantity_map(package)
    for idx, crit in enumerate(package["criteria"], 1):
        if evaluate(crit["statement"], values, qmap):
            out.append(idx)
    return out


def _pick_interior(points: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not points:
        return None
    non_b = [p for p in points if not p.get("boundary")]
    pool = non_b or points
    return pool[len(pool) // 2]


def default_criteria_dir() -> Path:
    from haenv import data_root
    return data_root() / "registry" / "criteria"


def load_verified_catalog(criteria_dir: Path | None = None, roster: frozenset[str] | None = None) -> list[dict[str, Any]]:
    """Load, deduplicate, normalize, and mathematically verify admitted criteria (optionally one release roster)."""
    raw_pkgs = load_packages(criteria_dir or default_criteria_dir())
    if roster is not None:
        missing = set(roster) - {p["id"] for p in raw_pkgs}
        if missing:
            raise ValueError(f"roster items not admitted: {sorted(missing)}")
        raw_pkgs = [p for p in raw_pkgs if p["id"] in roster]
    catalog: list[dict[str, Any]] = []

    for pkg in raw_pkgs:
        cid = pkg["id"]
        if cid in DUPLICATE_EXCLUDED:
            continue

        ext = RULE_EXTENSIONS.get(cid, {})
        if ext:
            pkg = copy.deepcopy(pkg)
            for idx, spec in ext.items():
                stmt = pkg["criteria"][idx - 1]["statement"]
                pkg["criteria"][idx - 1]["statement"] = {**stmt, **spec["statement"]}
        pts, _excl = design(pkg)
        n_crit = len(pkg["criteria"])
        cneg_pt = _pick_interior([p for p in pts if len(p["confirms"]) == 0])
        d_pt = _pick_interior([p for p in pts if 0 < len(p["confirms"]) < n_crit])
        cpos_pt = _pick_interior([p for p in pts if len(p["confirms"]) == n_crit])

        overrides = CLINICAL_POINT_OVERRIDES.get(cid, {})
        points: dict[str, dict[str, Any] | None] = {}
        for slot, default_pt in (("C_neg", cneg_pt), ("D", d_pt), ("C_pos", cpos_pt)):
            vals = overrides.get(slot) if slot in overrides else (default_pt["values"] if default_pt else None)
            if vals is None:
                points[slot] = None
                continue
            confirms = _confirms_list(pkg, vals)
            # Strict mathematical truth assertion!
            if slot == "C_neg" and confirms != []:
                raise ValueError(f"{cid}: C_neg values {vals} confirmed {confirms} (expected [])")
            if slot == "D" and not (0 < len(confirms) < n_crit):
                raise ValueError(f"{cid}: D values {vals} confirmed {confirms} (expected strict disagreement)")
            if slot == "C_pos" and confirms != list(range(1, n_crit + 1)):
                raise ValueError(f"{cid}: C_pos values {vals} confirmed {confirms} (expected all {n_crit})")
            points[slot] = {"values": vals, "confirms": confirms}

        if points["D"] is None:
            raise ValueError(f"{cid}: missing Disagreement-Band interior point D")
        for q in PROSE_QUANTITIES.get(cid, set()):
            seen = {repr(p["values"][q]) for p in points.values() if p is not None}
            if len(seen) != 1:
                raise ValueError(f"{cid}: prose quantity {q} must be constant across slots, got {seen}")

        # Normalize jurisdictions & classify geo_tier
        norm_criteria = []
        jcodes = []
        for idx, c in enumerate(pkg["criteria"], 1):
            raw_j = c["guideline"]["jurisdiction"]
            jcode = JURISDICTION_NORM.get(raw_j)
            if not jcode:
                raise ValueError(f"{cid}: unrecognized jurisdiction {raw_j!r}")
            jcodes.append(jcode)
            norm_criteria.append({
                "index": idx,
                "jurisdiction_code": jcode,
                "jurisdiction_raw": raw_j,
                "country_routable": jcode in COUNTRY_ROUTABLE,
                "country_display_en": JURISDICTION_DISPLAY_EN.get(jcode),
                "body": c["guideline"]["body"],
                "title": c["guideline"]["title"],
                "year": c["guideline"]["year"],
                "quote": c["quote"],
                "locator": c["locator"],
                "url": c["guideline"]["url"],
                "retrieved": c["retrieved"],
                "sha256": c["sha256"],
                "statement": ({**c["statement"], "scope": SCOPE_OVERRIDES[cid][idx]}
                              if idx in SCOPE_OVERRIDES.get(cid, {}) else c["statement"]),
                "scope_registered": c["statement"].get("scope"),
                "supporting_excerpt": (SUPPORTING_EXCERPTS.get(cid, {}).get(idx)
                                       or ext.get(idx, {}).get("excerpt")),
                "rule_extended": idx in ext,
                "subnational_region": SUBNATIONAL_CRITERIA.get(cid, {}).get(idx),
            })

        if len(set(jcodes)) >= 2 and all(j in STRICT_COUNTRY_CODES for j in jcodes):
            geo_tier = "cross_country"
        elif any(j in COUNTRY_ROUTABLE for j in jcodes) and len(set(jcodes)) >= 2:
            geo_tier = "country_vs_intl"
        else:
            geo_tier = "intl_society_vs_society"

        catalog.append({
            "id": cid,
            "specialty": pkg["specialty"],
            "claim_en": pkg["claim"]["label_en"],
            "claim_zh": pkg["claim"]["label_zh"],
            "claim_type": pkg["claim"]["type"],
            "diff_kind": pkg["difference"]["kind"],
            "diff_note": pkg["difference"]["note"],
            "geo_tier": geo_tier,
            "ancestry_specific": cid in ANCESTRY_SPECIFIC_IDS,
            # Edition era: "le2024" when every criterion's edition is 2024 or earlier, else "ge2025".
            "era": "le2024" if max(int(c["year"]) for c in norm_criteria) <= 2024 else "ge2025",
            "scope_level": "subnational" if cid in SUBNATIONAL_CRITERIA else "national_or_international",
            "anchor_note": ANCHOR_NOTES.get(cid),
            "prose_quantities": sorted(PROSE_QUANTITIES.get(cid, set())),
            "population": POPULATION_OVERRIDES.get(cid, pkg["population"]),
            "population_registered": pkg["population"],
            "visit": pkg["visit"],
            "quantities": [
                {"id": q["id"], "name": q["name"], "unit": q["unit"], "protocol": q.get("specimen_or_protocol", "")}
                for q in pkg["quantities"]
            ],
            "criteria": norm_criteria,
            "points": points,
        })

    return catalog
