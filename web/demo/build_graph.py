#!/usr/bin/env python
"""Put the clinical graph into `_graph.html` and write `graph.html`, one file that needs no network.

    python web/demo/build_graph.py            # -> web/demo/graph.html (generated, do not hand-edit)
    python web/demo/build_graph.py --check    # exit 1 when graph.html is not the build of its sources

The entries, links, statements and sources are those of `graph/`; the positions are those of `graph_layout.json`
(`tools/presentation/graph_map.py layout`), which also draws the picture of the README.

Education and evaluation only, not medical advice.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

import page_shell

from haenv.graph import load
from haenv.graph.model import FOLLOWS, RELATIONS, SYMMETRIC, Graph, Link

HERE = Path(__file__).resolve().parent
TEMPLATE, LAYOUT, PAGE = HERE / "_graph.html", HERE / "graph_layout.json", HERE / "graph.html"
COMMAND = "python web/demo/build_graph.py"

#: How a relation reads from its start and from its end, as a heading in Chinese.
RELATIONS_ZH = {
    "shows": ("可能的表现", "可能提示"),
    "diagnosed_by": ("诊断依据", "用于诊断"),
    "tests": ("用什么检查", "用来查找"),
    "also_check": ("还要检查", "在这些病中也要查"),
    "looks_like": ("容易混淆的病", "容易混淆的病"),
    "clue": ("区别要点", "更支持"),
    "told_apart_by": ("用什么区分", "有助于区分"),
    "not_proof": ("相关提醒", "相关提醒"),
    "goes_with": ("可以同时存在", "可以同时存在"),
    "comes_from": ("来自哪项检查", "可得到的结果"),
    "treats": ("用于治疗", "治疗药物"),
    "can_cause": ("可能引起", "可能由这些药引起"),
    "rule": ("用药规则", "相关用药规则"),
}
#: Areas of conditions, kinds of findings, what a test is done on, classes of medicines.
GROUPS = {
    "blood": ("Blood", "血液"), "brain-mind": ("Brain and mind", "脑与心理"), "eyes": ("Eyes", "眼"),
    "gut-liver": ("Gut and liver", "消化与肝"), "heart": ("Heart and circulation", "心血管"), "hormones": ("Hormones", "内分泌"),
    "immune-joints": ("Immune system and joints", "免疫与关节"), "infection": ("Infection", "感染"), "kidney": ("Kidney", "肾"),
    "lungs-sleep": ("Lungs and sleep", "呼吸与睡眠"), "metabolism": ("Metabolism", "代谢"), "womens-health": ("Women's health", "妇女健康"),
    "symptom": ("Symptom", "症状"), "sign": ("Sign", "体征"), "history": ("History", "病史"), "result": ("Test result", "检查结果"),
}
TEST_ON = {
    "blood": "血液", "imaging": "影像", "urine": "尿液", "saliva": "唾液", "blood or urine": "血液或尿液", "fluid": "体液",
    "examination": "体格检查", "readings outside the clinic": "诊室外测量", "tracing": "描记", "tissue": "组织",
    "blood or bone marrow": "血液或骨髓", "score": "评分", "worked out from age and blood tests": "由年龄和血液检查算出", "stool": "粪便",
    "endoscopy": "内镜", "breath": "呼吸", "swab": "拭子", "home": "居家", "sputum": "痰", "sputum or tissue": "痰或组织",
}
CLASSES = {
    "biguanide": "双胍类", "long-acting insulin": "长效胰岛素", "GLP-1 receptor agonist": "GLP-1 受体激动剂",
    "GIP and GLP-1 receptor agonist": "GIP 和 GLP-1 受体激动剂", "sulfonylurea": "磺脲类", "DPP-4 inhibitor": "DPP-4 抑制剂",
    "SGLT2 inhibitor": "SGLT2 抑制剂", "thyroid hormone": "甲状腺激素", "glucocorticoid": "糖皮质激素", "androgen": "雄激素",
    "vasopressin analogue": "加压素类似物", "ACE inhibitor": "血管紧张素转换酶抑制剂（ACEI）", "angiotensin receptor blocker": "血管紧张素受体阻滞剂（ARB）",
    "neprilysin inhibitor and angiotensin receptor blocker": "脑啡肽酶抑制剂与血管紧张素受体阻滞剂", "calcium channel blocker": "钙通道阻滞剂",
    "thiazide diuretic": "噻嗪类利尿剂", "mineralocorticoid receptor antagonist": "盐皮质激素受体拮抗剂", "heart-rate lowering": "减慢心率的药",
    "anticoagulant": "抗凝药", "antiarrhythmic": "抗心律失常药", "PDE5 inhibitor": "PDE5 抑制剂", "nitrate": "硝酸酯类", "statin": "他汀类",
    "macrolide antibiotic": "大环内酯类抗生素", "fluoroquinolone antibiotic": "氟喹诺酮类抗菌药", "urinary antibiotic": "尿路抗菌药",
    "antibiotic": "抗菌药", "penicillin": "青霉素类", "antimalarial": "抗疟药", "proton pump inhibitor": "质子泵抑制剂", "gout medicine": "痛风用药",
    "xanthine oxidase inhibitor": "黄嘌呤氧化酶抑制剂", "immunosuppressant": "免疫抑制剂", "antimetabolite": "抗代谢药", "bisphosphonate": "双膦酸盐",
    "anticonvulsant": "抗癫痫药", "mood stabiliser": "心境稳定剂", "SSRI antidepressant": "SSRI 类抗抑郁药", "antidepressant": "抗抑郁药",
    "opioid": "阿片类", "muscle relaxant": "肌肉松弛药", "MAO-B inhibitor": "MAO-B 抑制剂", "oestrogen and progestin": "雌激素和孕激素",
    "NSAID": "非甾体抗炎药", "supplement": "补充剂",
}
PLACES = {
    "International": "国际", "United States": "美国", "United Kingdom": "英国", "China": "中国", "Europe": "欧洲", "Japan": "日本",
    "Australia": "澳大利亚", "Canada": "加拿大", "Asia": "亚洲", "South Korea": "韩国", "New Zealand": "新西兰", "Germany": "德国",
}


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _group(kind: str, group: str) -> tuple[str, str] | None:
    """A group in both languages; a group without a label stops the build."""
    if not group:
        return None
    if kind == "test":
        return _capital(group), TEST_ON[group]
    return (_capital(group), CLASSES[group]) if kind == "medicine" else GROUPS[group]


def _apart_zh(graph: Graph, link: Link) -> str:
    """How two conditions that are mistaken for each other are told apart, in Chinese (`Graph.apart` in English)."""
    def named(ids) -> str:
        return "、".join(graph.entries[key].zh for key in ids)

    points: dict[str, list[str]] = {}
    for finding, condition in link.clues:
        points.setdefault(condition, []).append(finding)
    parts = [f"支持{graph.entries[condition].zh}：{named(found)}" for condition, found in points.items()]
    if link.tests:
        parts.append(f"有助于区分：{named(link.tests)}")
    return (f"{'；'.join(parts)}。" if parts else "") + link.zh


def data() -> dict:
    """Everything the page shows; the page explains the short keys."""
    graph, layout = load(), json.loads(LAYOUT.read_text(encoding="utf-8"))
    dots, number = layout["dots"], {key: place for place, key in enumerate(graph.sources)}
    if missing := {*graph.entries, *(f"differ:{key}" for key in graph.differences)} ^ dots.keys():
        raise SystemExit(f"graph_layout.json does not fit the graph; run tools/presentation/graph_map.py layout ({', '.join(sorted(missing)[:5])})")

    def refs(citations) -> list[int]:
        return list(dict.fromkeys(number[citation.source] for citation in citations))

    entries = {}
    for key, entry in graph.entries.items():
        row = {"k": entry.kind, "n": (entry.name, entry.zh), "p": dots[key]}
        for short, value in (("g", _group(entry.kind, entry.group)), ("a", entry.also), ("i", entry.includes), ("f", entry.find_by),
                             ("w", entry.guidelines_differ), ("stub", not entry.described)):
            if value:
                row[short] = value
        said = {field: [((row_.text, row_.zh), refs(row_.sources)) for row_ in rows]
                for field in ("diagnosed_by", "not_proof", "rules") if (rows := getattr(entry, field))}
        entries[key] = row | ({"s": said} if said else {}) | ({"r": 1} if entry.group == "result" else {})
    links = []
    for link in graph.links:
        words = (graph.apart(link), _apart_zh(graph, link)) if link.relation == "looks_like" else (link.text, link.zh)
        links.append((link.start, link.relation, link.end, refs(link.sources), words if words[0] else 0))
    kinds = Counter(entry.kind for entry in graph.entries.values() if entry.described)
    areas = {area: {"n": GROUPS[area], "ids": [entry.id for entry in graph.of_kind("condition") if entry.group == area]}
             for area in dict.fromkeys(entry.group for entry in graph.of_kind("condition") if entry.group)}
    areas["medicines"] = {"n": ("Medicines", "药物"), "ids": [entry.id for entry in graph.of_kind("medicine")]}
    return {
        "counts": {**kinds, "statements": graph.statements, "sources": len(graph.sources), "differences": len(graph.differences)},
        "radius": layout["radius"], "entries": entries, "links": links, "groups": areas,
        "relations": {name: ((_capital(forward), RELATIONS_ZH[name][0]), (_capital(back), RELATIONS_ZH[name][1]))
                      for name, (forward, back) in RELATIONS.items()},
        "symmetric": sorted(SYMMETRIC), "follows": sorted(FOLLOWS), "places": {place: (place, zh) for place, zh in PLACES.items()},
        "differ": {key: {"n": (row.name, row.zh), "p": dots[f"differ:{key}"], "t": (row.text, row.text_zh) if row.text else 0,
                         "says": [{"body": says.body, "where": says.where, "year": says.year, "limit": (says.limit, says.limit_zh),
                                   "url": says.url} for says in row.says]}
                   for key, row in graph.differences.items()},
        "sources": [(source.title, source.publisher, source.year or "", source.url) for source in graph.sources.values()],
    }


def page() -> str:
    return page_shell.page(TEMPLATE, data(), name=PAGE.name, built_with=COMMAND)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare graph.html with its sources and write nothing")
    parser.add_argument("--out", type=Path, default=PAGE)
    args = parser.parse_args(argv)
    return page_shell.write_or_check(page(), args.out, args.check, COMMAND)


if __name__ == "__main__":
    raise SystemExit(main())
