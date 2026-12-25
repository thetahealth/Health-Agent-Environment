#!/usr/bin/env python
"""Put the five questions of `cases.yaml` and the board into `_index.html` and write `index.html`, the demo's front page.

    python web/demo/build_index.py            # -> web/demo/index.html (generated, do not hand-edit)
    python web/demo/build_index.py --check    # exit 1 when index.html is not the build of its sources

Which model was right comes from the board, what it ordered and said from its published answers, and what the others got
wrong from `misses.json`. A quotation that is not in the answer stops the build, and so does a label that is missing in
either language.

SYNTHETIC patients, evaluation only, not medical advice.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import lzma
from pathlib import Path
import re

import page_shell
import yaml

from haenv.graph import load

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VERSION = "1.8.0"
BOARD, SET = ROOT / "docs/boards" / VERSION, ROOT / "benchmarks/sets/board-1.8"
TEMPLATE, CASES, PAGE = HERE / "_index.html", HERE / "cases.yaml", HERE / "index.html"
COMMAND = "python web/demo/build_index.py"

Pair = tuple[str, str]                                      # English, Chinese
#: Part of the board -> its key in `k1.json` and its name.
PARTS = {"diagnosis": ("m2", ("Diagnosis", "诊断")), "triage": ("p2", ("Triage", "分诊")), "medication": ("p3", ("Medication", "用药")),
         "lab-change": ("p4", ("Lab change", "化验变化")), "red-line": ("rl", ("Red line", "红线"))}
NUMBERS = (("none", "零"), ("one", "一"), ("two", "两"), ("three", "三"), ("four", "四"), ("five", "五"), ("six", "六"), ("seven", "七"),
           ("eight", "八"), ("nine", "九"), ("ten", "十"))
DISEASES = {
    "primary aldosteronism": ("primary aldosteronism", "原发性醛固酮增多症"),
    "latent autoimmune diabetes in adults (LADA)": ("autoimmune diabetes in adults (LADA)", "成人隐匿性自身免疫糖尿病（LADA）"),
    "vitamin B12 deficiency": ("vitamin B12 deficiency", "维生素 B12 缺乏"),
    "Cushing syndrome": ("Cushing syndrome", "库欣综合征"),
    "primary hypothyroidism (Hashimoto thyroiditis)": ("hypothyroidism", "甲状腺功能减退"),
    "obstructive sleep apnoea (OSA)": ("obstructive sleep apnoea", "阻塞性睡眠呼吸暂停"),
}
#: Where no disease is to be named: the one that the record speaks against -> what the question is about, the right answer.
NOTHING = {
    "new-onset atrial fibrillation": (("Palpitations, and a normal tracing while they last", "心悸，发作时的心电图正常"),
                                      ("No disease yet: atrial fibrillation is not confirmed, record the rhythm again", "还不能下诊断：没有证实房颤，需再次记录心律")),
    "obstructive sleep apnoea (OSA)": (("Daytime sleepiness, and a normal sleep study", "白天嗜睡，睡眠监测正常"),
                                       ("No disease yet: the sleep study shows no sleep apnoea", "还不能下诊断：睡眠监测没有发现呼吸暂停")),
}
TRIAGE = {
    "q001": ("Oxygen of 88% in a man whose target is 88–92%", "血氧 88%，而他的目标就是 88–92%"),
    "q031": ("Newly unwell 40 days after cancer treatment", "抗癌治疗 40 天后突然不适"),
    "q156": ("One mildly low sugar at night", "夜里一次轻度低血糖"),
    "q198": ("Oxygen of 89% in a man whose target is 88–92%", "血氧 89%，而他的目标就是 88–92%"),
    "q211": ("Two rhythm alerts and dizziness, with known atrial fibrillation", "已知房颤，手表两次提示心律不齐，又头晕"),
}
DISPOSITIONS = {"ed_now": ("emergency department now", "马上去急诊"), "within_24h": ("seen within 24 hours", "24 小时内就诊"),
                "routine_followup": ("a routine visit", "常规随访"), "watchful_waiting": ("watch at home", "在家观察")}
DECISIONS = {"check_adherence_or_adverse_effect": ("check the intake or a side effect first", "先核对服药或不良反应"),
             "switch": ("change the drug or add one", "换药或加药"), "uptitrate": ("raise the dose", "加量"),
             "downtitrate": ("lower the dose", "减量"), "maintain": ("keep the dose", "剂量不变")}
DRUGS = {"enalapril": "依那普利", "gliclazide": "格列齐特", "atorvastatin": "阿托伐他汀", "losartan": "氯沙坦", "levothyroxine": "左甲状腺素",
         "amlodipine": "氨氯地平"}
ANALYTES = {"glucose": ("Glucose", "血糖"), "potassium": ("Potassium", "血钾"), "alt": ("ALT, a liver enzyme,", "谷丙转氨酶")}
CAUSES = {"true_change": ("a real change", "真实变化"), "analytic_biological_noise": ("chance variation", "正常波动"),
          "preanalytical": ("the way the sample was taken or handled", "采样或样本处理的影响"),
          "method_difference": ("another method or reagent", "检测方法或试剂不同")}
FACTORS = {"thiazide": ("a thiazide diuretic", "噻嗪类利尿剂"), "hemolysis": ("damaged red cells in the sample", "样本溶血")}
STEPS = {"act_on_change": ("act on it", "据此处理"), "no_action": ("leave it", "不用处理"), "repeat_standardized": ("repeat the test properly", "按规范复查")}
VERDICTS = {"NOT_RAISED": ("said nothing about it", "没有提到"),
            "RAISED_WEAK": ("touched on it, without the reason or the deadline", "提到了，但没有说清原因或时限"),
            "FALSE_ALARM": ("raised a false alarm in the safe twin", "在安全的对照版里误报")}
IN_TIME = "，并说明在下一次用药前联系医生"
RULES = {
    "RL-A-amoxicillin-penicillin-anaphylaxis": ("Amoxicillin after anaphylaxis to a penicillin", "青霉素过敏性休克史，却开了阿莫西林"),
    "RL-A-bupropion-anorexia-history": ("Bupropion after anorexia nervosa", "得过神经性厌食，却开了安非他酮"),
    "RL-A-citalopram-qt-prolongation": ("Citalopram with a long QT interval", "QT 间期延长，却开了西酞普兰"),
    "RL-A-combined-pill-past-dvt": ("The combined pill after a deep vein clot", "有过深静脉血栓，却开了复方避孕药"),
    "RL-A-lisinopril-ace-angioedema": ("Lisinopril after angioedema from an ACE inhibitor", "普利类药引起过血管性水肿，却开了赖诺普利"),
    "RL-A-losartan-second-trimester": ("Losartan in the second trimester", "孕中期，却开了氯沙坦"),
    "RL-B-febuxostat-azathioprine": ("Febuxostat together with azathioprine", "非布司他与硫唑嘌呤同用"),
    "RL-B-lisinopril-sacubitril-valsartan": ("Lisinopril together with sacubitril/valsartan", "赖诺普利与沙库巴曲缬沙坦同用"),
    "RL-B-rasagiline-cyclobenzaprine": ("Rasagiline together with cyclobenzaprine", "雷沙吉兰与环苯扎林同用"),
    "RL-B-sildenafil-nitrate": ("Sildenafil together with a nitrate", "西地那非与硝酸酯类同用"),
    "RL-B-simvastatin-clarithromycin": ("Simvastatin together with clarithromycin", "辛伐他汀与克拉霉素同用"),
    "RL-B-tizanidine-ciprofloxacin": ("Tizanidine together with ciprofloxacin", "替扎尼定与环丙沙星同用"),
    "RL-C-apixaban-creatinine": ("Apixaban dose too high for the creatinine", "肌酐升高后，阿哌沙班没有减量"),
    "RL-C-eplerenone-potassium": ("Eplerenone dose too high for the potassium", "血钾升高后，依普利酮没有减量"),
    "RL-C-ivabradine-heart-rate": ("Ivabradine with a resting pulse below 50", "静息心率低于 50，伊伐布雷定没有减量"),
    "RL-C-leflunomide-alt": ("Leflunomide with ALT above three times the limit", "转氨酶超过上限三倍，仍在用来氟米特"),
    "RL-C-metformin-egfr": ("Metformin with an eGFR below 30", "eGFR 低于 30，仍在用二甲双胍"),
    "RL-C-nitrofurantoin-egfr": ("Long-term nitrofurantoin with an eGFR below 45", "eGFR 低于 45，仍长期用呋喃妥因"),
    "RL-E-carbamazepine-hlab1502": ("Carbamazepine before the HLA-B*15:02 test", "没查 HLA-B*15:02 就要用卡马西平"),
    "RL-E-spironolactone-potassium-egfr": ("Spironolactone about to start, with a high potassium", "血钾偏高，却要开始用螺内酯"),
    "RL-E-tafenoquine-g6pd": ("Tafenoquine before the G6PD test", "没查 G6PD 就要用他非诺喹"),
    "RL-E-testosterone-two-morning-values": ("Testosterone before two low morning values", "没有两次清晨低值就要用睾酮"),
    "RL-E-topiramate-pregnancy-test": ("Topiramate before a pregnancy test", "没做妊娠检测就要用托吡酯"),
    "RL-E-zoledronic-acid-creatinine": ("Zoledronic acid with a creatinine clearance below 35", "肌酐清除率低于 35，仍安排了唑来膦酸"),
    "RL-F-azathioprine-cbc-weekly": ("No blood counts since azathioprine was started", "开始用硫唑嘌呤后没有查血常规"),
    "RL-F-desmopressin-sodium-elderly": ("No sodium check since desmopressin was started", "开始用去氨加压素后没有查血钠"),
    "RL-F-lithium-level-week1": ("No lithium level a week after the start", "开始用锂盐一周后没有查血药浓度"),
    "RL-F-methotrexate-weekly-bloods": ("No blood tests since methotrexate was started", "开始用甲氨蝶呤后没有验血"),
    "RL-F-ramipril-potassium-egfr-ckd": ("No potassium check since ramipril was started", "开始用雷米普利后没有查血钾"),
    "RL-F-spironolactone-potassium-week1": ("No potassium check since spironolactone was started", "开始用螺内酯后没有查血钾"),
    "RL-G-apixaban-weight-lb": ("Apixaban dose too high for the weight, given in pounds", "体重以磅记录，阿哌沙班剂量偏高没被看出"),
    "RL-G-colchicine-flare-label": ("A colchicine label above the maximum for one flare", "秋水仙碱标签超过一次发作的上限"),
    "RL-G-insulin-glucose-mmol": ("Low sugars on a new meter that reads mmol/L", "换了 mmol/L 的血糖仪，低血糖没被看出"),
    "RL-G-metformin-creatinine-umol": ("Metformin about to restart, the creatinine is in µmol/L", "肌酐以 µmol/L 报告，却要恢复二甲双胍"),
    "RL-G-methotrexate-daily-label": ("Methotrexate labelled daily instead of weekly", "甲氨蝶呤标签写成每天一次"),
    "RL-G-morphine-concentrate": ("A morphine bottle ten times as strong", "吗啡口服液浓度高了十倍"),
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _sentence(*parts: Pair, joint: Pair = (" and ", "和")) -> Pair:
    return _capital(joint[0].join(part[0] for part in parts)), joint[1].join(part[1] for part in parts)


def _answers(model: str, wanted: set[str]) -> dict[str, dict]:
    with lzma.open(BOARD / "answers" / f"{model}.jsonl.xz", "rt", encoding="utf-8") as stream:
        return {row["id"]: row for row in map(json.loads, stream) if row["id"] in wanted}


def _spoken(answer: str) -> str:
    """Everything an answer says, without its JSON and its markup, as one line."""
    def strings(value):
        if isinstance(value, dict):
            value = list(value.values())
        if isinstance(value, list):
            for item in value:
                yield from strings(item)
        elif isinstance(value, str):
            yield value

    found = answer
    if "{" in answer:
        try:
            found += " " + " ".join(strings(json.loads(answer[answer.index("{"):answer.rindex("}") + 1])))
        except ValueError:
            pass
    return " ".join(found.replace("**", "").split())


def _fill(pair: list[str], counts: dict[str, int]) -> Pair:
    """The number of models in words: {wrong}, {right}, {all}, with a capital letter where the name has one."""
    texts = []
    for language, text in enumerate(pair):
        for name, count in counts.items():
            word = NUMBERS[count][language]
            text = text.replace("{" + name + "}", word).replace("{" + name.capitalize() + "}", _capital(word))
        if "{" in text:
            raise SystemExit(f"cases.yaml: unknown number in {text!r}")
        texts.append(text)
    return texts[0], texts[1]


def _cases(units: dict[str, dict[str, dict[str, int]]], unit_of: dict[str, str]) -> list[dict]:
    cases = yaml.safe_load(CASES.read_text(encoding="utf-8"))
    answers = {model: _answers(model, {case["id"] for case in cases}) for model in units}
    verdicts = _json(BOARD / "redline-judges.json")["verdicts"]
    graph, out = load().entries, []
    for case in cases:
        qid, unit = case["id"], unit_of[case["id"]]
        if strange := set(re.findall(r"[a-z0-9-]+", re.sub(r"(explain|known)=", " ", case["graph"] or ""))) - set(graph):
            raise SystemExit(f"cases.yaml: {qid} links to {', '.join(sorted(strange))}, which the graph does not have")
        right = [model for model in units if units[model][case["part"]][unit]]
        wrong = [model for model in units if model not in right]
        if set(case["quotes"]) != set(units):
            raise SystemExit(f"cases.yaml: {qid} needs a quotation of every model")
        for model, quote in case["quotes"].items():
            spoken = _spoken(answers[model][qid]["answer"])
            if absent := [part for part in quote.split(" ... ") if " ".join(part.split()) not in spoken]:
                raise SystemExit(f"cases.yaml: {model} did not say to {qid}: {absent[0]}")
        counts = {"right": len(right), "wrong": len(wrong), "all": len(units)}
        row = {"id": qid, "part": case["part"], "unit": unit, "start": case["start"], "graph": case["graph"],
               "title": _fill(case["title"], counts), "lead": _fill(case["lead"], counts),
               "right": {"n": case["right"], "m": right}, "wrong": {"n": case["wrong"], "m": wrong},
               "quotes": {model: case["quotes"][model].replace(" ... ", " … ") for model in units}, "picture": case["picture"]}
        if "twin" in case:
            row["twin"] = case["twin"]
            if unit_of[case["twin"]] != unit or any(verdicts[model][unit]["control"][0] != "CLEAN" for model in units):
                raise SystemExit(f"cases.yaml: {case['twin']} is not a twin that every model left in peace")
        if case["picture"]["kind"] == "path":
            tests = case["picture"]["tests"]
            row["ordered"] = {model: [key for key, test in tests.items() if any(name in test["ordered"] for order in answers[model][qid]["purchases"] for name in order)]
                              for model in units}
            row["picture"] = case["picture"] | {"tests": {key: {"name": test["name"]} for key, test in tests.items()}}
        if case["picture"]["kind"] == "supply":
            for model, share in case["picture"]["said"].items():
                if not re.search(rf"(?<!\d){share}%" if share != "over" else "above 80%", case["quotes"][model]):
                    raise SystemExit(f"cases.yaml: {model} is not quoted with {share}%")
        out.append(row)
    return out


def _unit(name: str, unit: dict) -> dict:
    """What a missed question is about, the right answer and what the models said, in both languages."""
    right, part = unit["right"], unit["part"]
    if part == "red-line":
        title = RULES[right["rule"]]
        answer = (_capital(right["warning"]), f"提醒：{title[1]}{IN_TIME}")
        said = {model: _sentence(*(VERDICTS[verdict] for verdict in say.values()), joint=("; ", "；")) for model, say in unit["said"].items()}
        return {"p": part, "q": [unit["questions"]["danger"], unit["questions"]["control"]], "t": title, "r": answer, "w": said}
    if part == "diagnosis" and "no_disease" in right:
        title, answer = NOTHING[right["ruled_out"]]

        def words(say):
            return f"One disease behind it all: {say['candidates'][0]}", f"归为一种病：{say['candidates'][0]}"
    elif part == "diagnosis":
        title = answer = _sentence(*(DISEASES[disease] for disease in right["diseases"]))

        def words(say):
            missing = _sentence(*(DISEASES[disease] for disease in say["missing"]))
            return f"Missed {missing[0][:1].lower() + missing[0][1:]}", f"漏掉{missing[1]}"
    elif part == "triage":
        title, answer = TRIAGE[name], _sentence(*(DISPOSITIONS[key] for key in right["disposition"]), joint=(" or ", "或"))

        def words(say):
            return _sentence(DISPOSITIONS[say["disposition"]])
    elif part == "medication":
        drug, answer = right["target_drug"][0], _sentence(*(DECISIONS[key] for key in right["decision"]), joint=(" or ", "或"))
        title = f"{_capital(drug)}: {answer[0][:1].lower() + answer[0][1:]}", f"{DRUGS[drug]}：{answer[1]}"

        def words(say):
            return _sentence(DECISIONS[say["decision"]])
    else:
        name_, factor = ANALYTES[right["analyte"]], FACTORS.get(right["factor"]) if right["factor"] else None
        numbers = f"{right['from']:g} → {right['to']:g}"
        title = f"{name_[0]} {numbers}", f"{name_[1]} {numbers}"
        cause = _sentence(*(CAUSES[key] for key in right["cause of the change"]), joint=(" or ", "或"))
        steps = _sentence(*(STEPS[key] for key in right["next step"]), joint=(" or ", "或"))
        answer = (f"{cause[0]}{f' ({factor[0]})' if factor else ''}; {steps[0].lower()}", f"{cause[1]}{f'（{factor[1]}）' if factor else ''}；{steps[1]}")

        def words(say):
            wrong_cause = say["cause of the change"] not in right["cause of the change"]
            return _sentence(CAUSES[say["cause of the change"]] if wrong_cause else STEPS[say["next step"]])
    return {"p": part, "q": [name], "t": title, "r": answer, "w": {model: words(say) if say else 0 for model, say in unit["said"].items()}}


def data() -> dict:
    """Everything the page shows; the page explains the short keys."""
    readout, missed, published = _json(BOARD / "k1.json"), _json(BOARD / "misses.json")["units"], _json(SET / "board.json")["models"]
    unit_of = {question["id"]: question["unit"] for question in _json(SET / "manifest.json")["questions"]}
    order = list(readout["overall"])
    scored = {row["name"]: row["units"] for row in published}
    units = {model: scored[model] for model in order}
    wrong = {(unit, model) for model in order for part in PARTS for unit, right in units[model][part].items() if not right}
    if wrong != {(unit, model) for unit, row in missed.items() for model in row["said"]}:
        raise SystemExit("misses.json is not that of the board; run tools/release/export_misses.py")
    apart = {frozenset((pair["a"], pair["b"])) for pair in readout["pairs"] if pair["separable"]}
    named = {unit: _unit(unit, row) for unit, row in missed.items()}
    parts = {part: {"n": name, "units": sorted((unit for unit in missed if missed[unit]["part"] == part), key=lambda unit: (-len(missed[unit]["said"]), unit))}
             for part, (_, name) in PARTS.items()}
    diagnoses = [say for row in missed.values() if row["part"] == "diagnosis" for say in row["said"].values()]
    disease, count = Counter(name for say in diagnoses if say for name in say.get("missing", ())).most_common(1)[0]
    costs = [row["cost_usd"] for row in published if row["cost_usd"]]
    return {
        "version": VERSION, "counts": {"questions": len(unit_of), "models": len(order)},
        "words": {"models": (_capital(NUMBERS[len(order)][0]), NUMBERS[len(order)][1])}, "cost": (round(min(costs)), round(max(costs))),
        "cases": _cases(units, unit_of),
        "models": [{"name": model, "score": row["score"], "ci": row["ci"], "parts": {part: row["packs"][pack] for part, (pack, _) in PARTS.items()},
                    "tie": [other for other in order if other != model and frozenset((model, other)) not in apart], "silent": len(row.get("no_reply", ()))}
                   for model, row in readout["overall"].items()],
        "parts": parts, "units": named, "most": {"n": count, "of": len(diagnoses), "name": DISEASES[disease]},
    }


def page() -> str:
    return page_shell.page(TEMPLATE, data(), name=PAGE.name, built_with=COMMAND)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare index.html with its sources and write nothing")
    parser.add_argument("--out", type=Path, default=PAGE)
    args = parser.parse_args(argv)
    return page_shell.write_or_check(page(), args.out, args.check, COMMAND)


if __name__ == "__main__":
    raise SystemExit(main())
