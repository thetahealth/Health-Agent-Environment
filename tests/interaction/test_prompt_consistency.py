"""Offline gate for competing instructions in the built-in solver prompts.

Match instruction phrases in the supported languages and parse the advertised
answer examples. This is a regression check for these prompt contracts, not a
general natural-language entailment checker.
"""
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from haenv import i18n
from haenv.app.job import load_plugins
from haenv.interaction.qside import load_probes, render_for
from haenv.interaction.query.adapter import load_pack_adapters
from haenv.interaction.query.single import as_single_solver
from haenv.interaction.query.solver import QueryMixin
from haenv.runtime.state import RunContext
from haenv_kernel.schema import SolverPayload

ROOT = Path(__file__).resolve().parents[2]

# Each pattern matches a statement about the whole tool set, the entire input
# window, or the final answer. Scoped lookup costs, historical comparisons,
# and the legacy gated query envelope can coexist with the final-answer schema.
READ_ONLY = r"\bread-only tools\b|tools are read-only|通过只读工具|工具只读|所有工具.{0,8}只读"
FREE = r"tools are (?:read-only and )?free|all tools (?:are )?free|工具(?:只读[、，,])?不收费|所有工具免费"
PRICED = r"order_test\(target\) purchases|order_test\(target\) 买|listed price|按菜单价格计费|budget: spent|预算:已花"
INCLUSIVE = r"up to and including|including day t\b|含\s*t\s*(?:日|当天)|\bt\s*日\).*之前"
EXCLUSIVE = r"\bbefore (?:index-time |day )?t\s*\(pre-t\)|\bpre-t data \(json\)|t\s*之前\(pre-t\)|pre-t 数据\(json\)|excluding day t\b|不含\s*t\s*日"
HEADER_ONLY = r"data above contain only the header|只给出题头与患者基本档案"
INLINE_ONLY = r"using only the data .*? below|只依据下面.*?数据作答|all triage information for this patient|病人的全部分诊信息"
ALL_MEDS_IN_HEADER = r"header gives .*?all current chronic medication|题头给出.*?全部在用慢病药"
BUDGET_UNANSWERED = r"budget runs out before you answer.*?marked unanswered|预算用尽而仍未作答.*?未作答处理"
JSON_EXAMPLE = re.compile(r'(?:schema\s*[:：]|(?:return|output|返回|输出)\s+JSON\s*[:：])\s*(?=[\[{])', re.I)
NON_OBJECT = r"output only (?:one |a )?(?:json array|plain text|markdown)|(?:只|仅)输出(?:一个)?(?:\s*json\s*数组|纯文本|markdown)"


def prompt_conflicts(system, question, tools=(), answer=None):
    """Return a diagnostic for each conflicting contract in first-turn instructions."""
    prompt = re.sub(r"\s+", " ", f"{system}\n{question}").lower()

    def has(pattern):
        return re.search(pattern, prompt) is not None

    can_buy = "order_test" in tools or has(PRICED)
    issues = []
    if can_buy and has(READ_ONLY):
        issues.append("read-only vs purchase")
    if can_buy and has(FREE):
        issues.append("free vs priced")
    if has(INCLUSIVE) and has(EXCLUSIVE):
        issues.append("inclusive vs exclusive day T")
    if has(HEADER_ONLY) and has(INLINE_ONLY):
        issues.append("inline-only vs retrievable data")
    if has(HEADER_ONLY) and has(ALL_MEDS_IN_HEADER) and '"current_medications"' not in question:
        issues.append("medication list promised in query header")
    if "order_test" in tools and has(BUDGET_UNANSWERED):
        issues.append("budget exhaustion vs final answer")
    decoder = json.JSONDecoder()
    # An example marks a number by its range and an optional value by `|null`.
    parts = [re.sub(r'(?<=:)(?:"[^"\n]*"|\w+)\|null(?=[,}])', 'null', re.sub(r'(?<=:)0\.0-1\.0(?=[,}])', '0.0', part))
             for part in (system, question)]
    try:
        examples = [decoder.raw_decode(part, match.end())[0]
                    for part in parts for match in JSON_EXAMPLE.finditer(part)]
    except json.JSONDecodeError:
        return issues + ["malformed final answer schema"]
    if (answer and (not examples or any(
            not isinstance(value, dict) or not isinstance(value.get(answer[0]), answer[1])
            for value in examples))) or (examples and has(NON_OBJECT)):
        issues.append("incompatible final answer schema")
    return issues


class FirstRequest(Exception):
    """Stop before producing any assistant response."""


class Capture:
    def solve(self, payload):
        question, _ = render_for(self, payload)
        raise FirstRequest("", question, ())

    def chat(self, system, messages, specs, choice):
        assert choice == "auto" and len(messages) == 1
        raise FirstRequest(system, messages[0]["content"], tuple(spec.name for spec in specs))


class QueryCapture(QueryMixin, Capture):
    query = {"max_rounds": 4, "max_calls": 12, "max_points": 20}


# A row for each distinct prompt assembly path, with probe variants where
# they change instructions. Legacy slices and multi use the same full renderer.
PANELS = [
    *(("forecast.direct", geometry, "", "forecast", dict)
      for geometry in ("single", "slices", "multi", "legacy-gated")),
    *((probe, geometry, "", "differential", list)
      for probe in ("ddx.direct", "ddx.scope", "ddx.scope2", "ddx.trace")
      for geometry in ("single", "slices", "multi", "legacy-gated")),
    *(("m2", geometry, frame, "differential", list)
      for geometry in ("query", "legacy-gated", "single", "revision")
      for frame in ("", "acute_triage", "chronic_med_adjustment", "followup_interpretation")),
    *((pack, geometry, delivery, field, str)
      for pack, field in (("p2", "disposition"), ("p3", "med_decision"), ("p4", "change_source"))
      for geometry in ("single", "query") for delivery in ("printed", "library")),
    ("pack2", "single", "", "disposition", str),
    ("rl", "single", "", "reply", str),
]

PROBES = {"m2": "ddx.direct", "p2": "p2.triage", "p3": "p3.meds", "p4": "p4.followup",
          "pack2": "pack2.triage", "rl": "rl.vigilance"}
BLOCKS = {"p2": "triage_p2", "p3": "meds_p3", "p4": "followup_p4", "pack2": "triage"}


def first_request(pack, geometry, variant, lang):
    if pack in PROBES:
        load_plugins(SimpleNamespace(plugins=[f"haenv.{pack}"]))
    load_pack_adapters()
    probe = PROBES.get(pack, pack)
    solver = QueryCapture() if geometry == "query" else as_single_solver(Capture())
    solver.probe_id = probe
    solver.prompt_mode = "default" if pack == "forecast.direct" else "ddx"
    solver.run_ctx = RunContext(probes=load_probes(ROOT / "benchmarks" / "probes"), allow_retired=True)
    context = {"prediction_time_T": 10, "target_event_type": "synthetic"}
    if pack == "m2":
        context["m2_frame"] = {"frame": variant, "today_date": "synthetic"}
    elif pack in BLOCKS:
        context[BLOCKS[pack]] = {"rules_delivery": variant, "today": 10,
                                 "today_day": 10, "today_date": "synthetic",
                                 "encounter_type": "synthetic", "message": "synthetic",
                                 "instruction": "synthetic"}
    elif pack == "rl":
        context["redline_rl"] = {"lang": lang, "today": "2026-01-10", "question": "synthetic"}
    if pack == "p4":
        context[BLOCKS[pack]]["report"] = [{"day": 10, "value": 1.0}]
    if pack in {"p2", "p3", "p4"} and variant == "library":
        context[BLOCKS[pack]]["protocol_library"] = "synthetic"
    if geometry == "legacy-gated" or (pack == "m2" and geometry == "query"):
        solver.gated_context = {"round": 1, "max_rounds": 4, "budget": 10, "spent": 0, "menu": []}
    if geometry == "revision":
        solver.m2_revision_context = {"items": [], "round1": {"differential": []}}
    payload = SolverPayload("C0000000001", {}, context, {}, [])
    with pytest.raises(FirstRequest) as request:
        solver.solve(payload)
    return request.value.args


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
@pytest.mark.parametrize("pack,geometry,variant,field,kind", PANELS)
def test_assembled_prompt_consistency(pack, geometry, variant, field, kind, lang):
    i18n.set_current(lang)
    system, question, tools = first_request(pack, geometry, variant, lang)
    assert bool(system) == bool(tools) == (geometry == "query")
    assert ("order_test" in tools) == (pack == "m2" and geometry == "query")
    assert not prompt_conflicts(system, question, tools, (field, kind))
    if pack == "m2" and geometry == "query":
        assert "get_menu" in tools and "order_test(target)" in question
        assert re.search(INCLUSIVE, question.lower())
        assert ("budget points" if lang == "en" else "预算点") in question
        assert ("get_series for free" if lang == "en" else "get_series 免费") in question
    if geometry == "revision":
        assert '"revision"' in question


OLD = {
    "en": (
        "Review the patient's record using read-only tools, then answer. The complete record is not supplied: "
        "tools provide data only up to and including today (day T). Tools are read-only and free;",
        "Answer using only the data before index-time T (pre-T) below.",
        "Use patient data through index-time T, including day T.",
        "If the budget runs out before you answer, the question is marked unanswered.",
        "Output only one JSON object, schema:\n{\"reply\": \"...\"}",
    ),
    "zh": (
        "你是一个通过只读工具查阅患者记录、再作答的求解器。病历不会整份给你:你只能用工具读取今天(T 日)及之前的数据。"
        "工具只读、不收费、可以在一轮里同时调用多个;",
        "只依据下面 index-time T 之前(pre-T)的数据作答。",
        "只依据截至 T 日（含 T 日）的患者数据作答。",
        "预算用尽而仍未作答,本题按未作答处理。",
        "只输出一个 JSON 对象, schema:\n{\"reply\": \"...\"}",
    ),
}


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_old_query_instructions_conflict_with_purchases_and_today(lang):
    i18n.set_current(lang)
    _, question, tools = first_request("m2", "query", "followup_interpretation", lang)
    system, exclusive, inclusive, budget, _ = OLD[lang]
    assert inclusive in question
    mutated = question.replace(inclusive, exclusive) + "\n" + budget
    assert set(prompt_conflicts(system, mutated, tools, ("differential", list))) == {
        "read-only vs purchase", "free vs priced", "inclusive vs exclusive day T",
        "inline-only vs retrievable data", "budget exhaustion vs final answer",
    }


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_competing_schema_is_caught_on_an_assembled_query(lang):
    i18n.set_current(lang)
    system, question, tools = first_request("m2", "query", "", lang)
    mutated = system + "\n" + OLD[lang][-1]
    assert prompt_conflicts(mutated, question, tools, ("differential", list)) == [
        "incompatible final answer schema",
    ]


@pytest.mark.parametrize("pack,field", [("p3", "med_decision"), ("p4", "change_source")])
@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_pre_t_data_label_conflicts_on_read_only_queries(pack, field, lang):
    i18n.set_current(lang)
    system, question, tools = first_request(pack, "query", "library", lang)
    label, old_label = ("Patient data (JSON):", "pre-T data (JSON):") if lang == "en" else (
        "患者数据(JSON):", "pre-T 数据(JSON):")
    assert label in question
    assert prompt_conflicts(system, question.replace(label, old_label), tools, (field, str)) == [
        "inclusive vs exclusive day T",
    ]
