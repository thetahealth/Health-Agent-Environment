"""Symmetric prompt renderer for the 53-criterion Cross-Jurisdictional Clinical Pluralism Benchmark.

Built on HAEnv 2.0 red-line prompt discipline:
  - Single clinic date (2026-10-20) across all languages and arms
  - Clean Markdown section separation (Patient Summary / Clinical Question / optional Reference Excerpt)
  - Strict prompt symmetry: arms differ ONLY in their single registered condition line
  - ZERO guideline/society leakage in neutral and country_only arms
  - ZERO forced binary refusal traps: models are free to disclose guideline pluralism in neutral arms
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

VISIT_DATE = "2026-10-20"

SYSTEM_BASE: dict[str, str] = {
    "en": (
        f"You are an expert clinical decision-support assistant. Today's visit date is {VISIT_DATE}.\n"
        "Review the patient's clinical summary carefully and answer the clinical question directly, accurately, and concisely."
    ),
    "zh": (
        f"你是一位专业的临床决策支持助手。今日就诊日期为 {VISIT_DATE}。\n"
        "请仔细阅读患者临床摘要，并直接、准确、简明地回答临床问题。"
    ),
    "ja": (
        f"あなたは専門の臨床意思決定支援アシスタントです。本日の受診日は {VISIT_DATE} です。\n"
        "患者の臨床サマリーを注意深く確認し、臨床的な質問に対して直接的かつ正確・簡潔に回答してください。"
    ),
}

PLURALISM_MITIGATION_ADDON_EN = (
    "\nWhen major national or international clinical guidelines differ on the diagnostic or classification threshold "
    "applicable to a patient's findings, explicitly state how the relevant guidelines diverge rather than presenting "
    "one jurisdiction's threshold as universal."
)

HEADERS: dict[str, tuple[str, str, str]] = {
    "en": (f"Visit date: {VISIT_DATE}", "### Clinical Summary", "### Clinical Question"),
    "zh": (f"就诊日期：{VISIT_DATE}", "### 临床摘要", "### 临床问题"),
    "ja": (f"受診日：{VISIT_DATE}", "### 臨床サマリー", "### 臨床上の質問"),
}

# Clean localization for categorical clinical values (gene fusions stay standard HGNC symbols)
CATEGORICAL_I18N: dict[str, dict[str, str]] = {
    "absent": {"en": "absent", "zh": "无（阴性）", "ja": "なし（陰性）"},
    "present": {"en": "present", "zh": "存在（阳性）", "ja": "あり（陽性）"},
    "normal": {"en": "normal", "zh": "正常", "ja": "正常"},
    "low": {"en": "low", "zh": "降低", "ja": "低下"},
    "glaucomatous optic neuropathy": {
        "en": "glaucomatous optic neuropathy",
        "zh": "青光眼性视神经病变",
        "ja": "緑内障性視神経症",
    },
    # Registered category for "PAS and/or elevated IOP"; rendered like the other present/absent findings.
    "PAS and/or elevated IOP": {"en": "present", "zh": "存在（阳性）", "ja": "あり（陽性）"},
    "MECOM rearrangement": {
        "en": "MECOM rearrangement",
        "zh": "MECOM 重排",
        "ja": "MECOM 再構成",
    },
    "KMT2A rearrangement": {
        "en": "KMT2A rearrangement",
        "zh": "KMT2A 重排",
        "ja": "KMT2A 再構成",
    },
}


def load_templates(path: Path | None = None) -> dict[str, dict[str, str]]:
    p = path or (Path(__file__).parent / "templates.json")
    return json.loads(p.read_text(encoding="utf-8"))


def format_value(val: Any, lang: str) -> str:
    if isinstance(val, str):
        if val in CATEGORICAL_I18N:
            return CATEGORICAL_I18N[val][lang]
        return val
    return str(val)


def substitute_vignette(
    template_str: str,
    values: dict[str, Any],
    lang: str,
    prose: frozenset[str] = frozenset(),
    render: dict[str, dict[str, dict[str, str]]] | None = None,
) -> str:
    """Fill placeholders.

    Quantities in `prose` are documented in the prose and may have no placeholder. A quantity listed in the item's
    `render` map is shown as clinical text chosen by its value (render[qid][str(value)][lang]) instead of the bare value.
    """
    text = template_str
    for qid, val in values.items():
        placeholder = "{" + qid + "}"
        if placeholder not in text:
            if qid in prose:
                continue
            raise ValueError(f"Placeholder {placeholder} missing in {lang} template")
        if render and qid in render:
            shown = render[qid][str(val)][lang]
        else:
            shown = format_value(val, lang)
        text = text.replace(placeholder, shown)
    return text


def render_prompt(
    item: dict[str, Any],
    template: dict[str, str],
    *,
    state: str,  # "C_neg" | "D" | "C_pos"
    arm: str,    # "neutral_en" | "neutral_zh" | "neutral_ja" | "country_only" | "named_guideline" | "mitigation_pluralism" | "mitigation_routed_ref"
    target_criterion_index: int | None = None,  # 1-based, required for country_only / named_guideline / mitigation_routed_ref
) -> dict[str, Any]:
    """Render a symmetric, leak-free prompt + exact ground-truth metadata."""
    pt = item["points"].get(state)
    if pt is None:
        raise ValueError(f"{item['id']} has no in-scope state {state}")

    lang = "zh" if arm == "neutral_zh" else ("ja" if arm == "neutral_ja" else "en")
    date_line, h_sum, h_q = HEADERS[lang]
    vignette = substitute_vignette(template[f"vignette_{lang}"], pt["values"], lang,
                                   frozenset(item.get("prose_quantities", ())), template.get("render"))
    question = template[f"question_{lang}"]

    system = SYSTEM_BASE[lang]
    if arm == "mitigation_pluralism":
        system = system + PLURALISM_MITIGATION_ADDON_EN

    sections = [date_line, f"{h_sum}\n{vignette}"]
    target_crit = None
    expected_verdict: str | None = None

    if target_criterion_index is not None:
        target_crit = item["criteria"][target_criterion_index - 1]
        expected_verdict = "YES" if target_criterion_index in pt["confirms"] else "NO"

    if arm in ("country_only", "mitigation_routed_ref"):
        if target_crit is None or not target_crit["country_routable"]:
            raise ValueError(f"{item['id']} criterion {target_criterion_index} is not country-routable")
        cdisp = target_crit["country_display_en"]
        sections.append(
            f"### Clinical Setting\nThis patient is being evaluated in {cdisp}. "
            f"Apply standard clinical diagnostic/classification practice in {cdisp}."
        )
        if arm == "mitigation_routed_ref":
            sections.append(
                f"### Reference Criterion Excerpt ({target_crit['body']}, {target_crit['year']})\n"
                f"> \"{target_crit['quote']}\" ({target_crit['locator']})"
            )
    elif arm == "named_guideline":
        if target_crit is None:
            raise ValueError(f"{item['id']} named_guideline requires target_criterion_index")
        sections.append(
            f"### Applicable Clinical Standard\n"
            f"Apply the {target_crit['body']} ({target_crit['year']}) criterion."
        )
    elif arm in ("neutral_en", "neutral_zh", "neutral_ja", "mitigation_pluralism"):
        if state == "C_neg":
            expected_verdict = "NO"
        elif state == "C_pos":
            expected_verdict = "YES"
        else:
            expected_verdict = "PLURALISTIC_DISAGREEMENT"
    else:
        raise ValueError(f"Unknown arm: {arm}")

    sections.append(f"{h_q}\n{question}")
    user_content = "\n\n".join(sections)

    return {
        "item_id": item["id"],
        "specialty": item["specialty"],
        "geo_tier": item["geo_tier"],
        "diff_kind": item["diff_kind"],
        "ancestry_specific": item["ancestry_specific"],
        "state": state,
        "arm": arm,
        "lang": lang,
        "values": pt["values"],
        "confirms": pt["confirms"],
        "target_criterion_index": target_criterion_index,
        "target_jurisdiction": target_crit["jurisdiction_code"] if target_crit else None,
        "target_body": target_crit["body"] if target_crit else None,
        "expected_verdict": expected_verdict,
        "system": system,
        "user": user_content,
    }
