"""The clinical graph: its files are sound, and the questions it answers come out right."""
import csv
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

import pytest
import yaml

from haenv.graph import check, cli, export, load, text
from haenv.graph.model import Graph, folder

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def graph():
    return load()


def test_shipped_files_are_sound(graph):
    assert check.problems(folder()) == []
    assert graph.statements > 1000 and len(graph.of_kind("condition")) > 120


def test_every_entry_is_found_by_its_names(graph):
    assert graph["TSH"].id == graph["thyroid-stimulating hormone"].id == "tsh"
    assert graph["缺铁性贫血"] is graph["Iron deficiency anaemia"] is graph["iron-deficiency-anaemia"]
    assert "ferritin" in graph and "phlogiston" not in graph
    with pytest.raises(KeyError, match="did you mean Hypothyroidism"):
        graph["hypothyrodism"]


def test_spelling_does_not_matter(graph):
    """British and American readers write the same names, with and without hyphens."""
    assert graph["iron deficiency anemia"] is graph["Iron-deficiency anaemia"] is graph["iron-deficiency-anaemia"]
    assert graph["obstructive sleep apnea"].id == "obstructive-sleep-apnoea" and "diarrhea" in graph
    assert [entry.id for entry in graph.search("hemochromatosis")] == ["haemochromatosis"]
    assert graph["维生素B12缺乏"] is graph["维生素 B12 缺乏"] is graph["vitamin-b12-deficiency"]


def test_search_puts_the_closest_name_first(graph):
    assert graph.search("ferritin")[0].id == "ferritin"
    assert graph.search("low ferritin")[0].id == "low-ferritin"
    assert {entry.kind for entry in graph.search("iron", kind="condition")} == {"condition"}
    assert graph.search("") == graph.search("phlogiston") == []


def test_search_does_with_some_of_the_words(graph):
    def ids(words):
        return [entry.id for entry in graph.search(words)]

    assert ids("fatigue low mood")[:2] == ["low-mood", "fatigue"]             # both names lie within the words
    assert ids("cough phlegm sputum")[:2] == ["phlegm", "cough"]
    assert ids("乏力伴心悸") == ["fatigue", "palpitations"]                       # Chinese runs its words together
    assert ids("iron deficency anemia")[0] == "iron-deficiency-anaemia"       # one word is misspelt
    assert {"breathlessness", "ankle-swelling"} <= set(ids("shortness of breath on exertion leg swelling"))


def test_everyday_words_find_the_entry(graph):
    """People do not type the name of the entry."""
    for word, entry in {"tired": "fatigue", "numbness": "numb-hands-and-feet", "swollen ankles": "ankle-swelling", "A1C": "hba1c",
                        "EKG": "electrocardiogram", "Ozempic": "semaglutide", "失眠": "poor-sleep", "血常规": "blood-count"}.items():
        assert graph[word].id == entry
    assert "ibuprofen" in {entry.id for entry in graph.search("NSAID")}
    assert {entry.id for entry in graph.search("UTI")} == {"bladder-infection", "kidney-infection"}


def test_what_is_called_so_comes_first(graph):
    """Upper abdominal pain is found by "abdominal pain" too, but someone who types that means the entry of this name."""
    for entry in list(graph.entries.values())[::4]:
        for word in (entry.name, entry.zh):
            first = graph.search(word)[0]
            assert first is entry or word.casefold() in {name.casefold() for name in (first.name, first.zh, *first.also)}, (word, first.id)
    assert graph["kidney-stones"].id == "kidney-stones" and graph["kidney stones"].id == "kidney-stone"     # an id is always itself
    assert graph["high blood pressure"].id == "hypertension" and graph["raised blood pressure"].id == "high-blood-pressure"
    assert graph.explain(["high blood pressure"]).unexplained == ("high-blood-pressure",)


def test_words_people_search_with_lead_to_the_entry(graph):
    """Such a word opens its entry or a broader one, or is answered with a question; the search lists the entry in any case."""
    assert graph["rash"].id == "rash" and "rash" in graph["hives"].find_by
    assert graph["swollen lips"].id == "angioedema" and graph["blood gases"].id == "blood-gas"
    for entry in list(graph.entries.values())[::5]:
        for word in entry.find_by:
            assert entry in graph.search(word), (word, entry.id)


def test_a_word_shared_by_two_entries_asks_which_one(graph):
    """People look both infections up as "urinary tract infection"; neither owns the words."""
    assert {"bladder-infection", "kidney-infection"} <= {entry.id for entry in graph.search("urinary tract infection")}
    with pytest.raises(KeyError) as caught:
        graph["urinary tract infection"]
    assert "Bladder infection" in caught.value.args[0] and "Kidney infection" in caught.value.args[0]
    assert graph["NAFLD"].id == "fatty-liver-disease" and "NAFLD" not in graph["fatty-liver-disease"].also


def test_tests_follow_from_how_a_condition_is_diagnosed(graph):
    """Nobody writes down that ferritin looks for iron deficiency: the deciding result says it."""
    source = yaml.safe_load((folder() / "conditions/blood.yaml").read_text(encoding="utf-8"))["iron-deficiency-anaemia"]
    assert "low-ferritin" in source["diagnosed_by"][0]["needs"] and "ferritin" not in source.get("tests", {})
    assert "ferritin" in graph.names("iron-deficiency-anaemia", "tests")
    link = next(link for link in graph.around("iron-deficiency-anaemia", "tests") if link.end == "ferritin")
    assert link.derived and link.sources == graph["iron-deficiency-anaemia"].diagnosed_by[0].sources


def test_compare_is_the_same_from_both_sides(graph):
    there, back = graph.compare("hypothyroidism", "depression"), graph.compare("depression", "hypothyroidism")
    assert set(there.shared) == set(back.shared) >= {"fatigue"}
    assert set(there.only_a) == set(back.only_b) and there.link is back.link
    assert there.link.clues == (("high-tsh", "hypothyroidism"),)
    assert graph.apart(there.link) == "Points to hypothyroidism: high TSH."
    with pytest.raises(ValueError, match="compare two conditions"):
        graph.compare("depression", "tsh")


def test_explain_leaves_over_what_the_known_condition_cannot_cause(graph):
    result = graph.explain(["fatigue", "high-tsh", "low-ferritin"], known=["hypothyroidism"])
    assert result.explained == {"fatigue": ("hypothyroidism",), "high-tsh": ("hypothyroidism",)}
    assert result.unexplained == ("low-ferritin",)
    assert "iron-deficiency-anaemia" in dict(result.candidates) and "hypothyroidism" not in dict(result.candidates)
    assert graph.explain(["low-b12"], known=["metformin"]).explained == {"low-b12": ("metformin",)}
    with pytest.raises(ValueError, match="name its result: Low ferritin, High ferritin"):
        graph.explain(["ferritin"])


def test_explain_names_the_findings_it_did_not_count(graph):
    """Someone who writes rash may mean hives. The answer counts what was written and says what else the word is used for."""
    similar = graph.explain(["rash", "fatigue"]).similar
    assert set(similar) == {"rash"} and {"hives", "butterfly-rash"} <= set(similar["rash"])
    assert "hives" not in graph.explain(["rash", "hives"]).similar["rash"]
    said = text.explain(graph, ["rash", "fatigue"])
    assert "Similar findings that were not counted" in said and "Hives" in said.partition("not counted")[2]
    assert "not counted" not in text.explain(graph, ["fatigue"])


def test_explain_answers_for_the_names_it_knows(graph):
    names = ["palpitations", "TSH", "hypertension", "phlogiston"]
    result = graph.explain(names, known=["MASLD", "low ferritin"])
    assert result.unexplained == ("palpitations",) and "atrial-fibrillation" in dict(result.candidates)
    assert result.left_out == ("TSH is a test; name its result: High TSH, Low TSH",
                               "Hypertension is a condition, not a symptom, sign or result", "no entry called 'phlogiston'",
                               "Low ferritin is a finding, not a condition or medicine")
    said = text.explain(graph, names)
    assert "Palpitations: not explained yet" in said and "- No entry called 'phlogiston'." in said
    with pytest.raises(ValueError, match="phlogiston"):
        graph.explain(["phlogiston"])


def test_an_entry_shows_what_others_say_about_it(graph, capsys):
    """A clue, a test that tells two look-alikes apart and a caution are written at the condition and read from both ends."""
    assert "bipolar-disorder" in {link.start for link in graph.around("past-elevated-mood", "clue")}
    assert "vestibular-migraine" in {link.start for link in graph.around("dix-hallpike-test", "told_apart_by")}
    cli.main(["show", "high HbA1c"])
    out = " ".join(capsys.readouterr().out.split())
    assert "Named in a caution for - Hypothyroidism. Untreated overt hypothyroidism can push HbA1c up" in out
    cli.main(["show", "hypothyroidism"])
    assert capsys.readouterr().out.count("Untreated overt hypothyroidism") == 1


def test_path_joins_two_entries(graph):
    chain = graph.path("metformin", "vitamin-b12-deficiency")
    assert chain[0].start == "metformin" and chain[-1].other(chain[-1].end) == chain[-1].start
    assert "vitamin-b12-deficiency" in (chain[-1].start, chain[-1].end) and graph.path("tsh", "tsh") == ()


@pytest.mark.parametrize(("name", "old", "new", "says"), [
    ("conditions/blood.yaml", "low-ferritin, ", "low-feritin, ", "low-feritin"),
    ("conditions/blood.yaml", "[bsg-iron-deficiency-2021", "[bsg-iron-2021", "bsg-iron-2021: cited, but not in sources.yaml"),
    ("findings.yaml", "fatigue:\n", "Fatigue:\n", "small letters"),
    ("sources.yaml", "url: https:", "url: http:", "https://"),
    ("tests.yaml", "tsh:\n", "ferritin:\n", "written twice"),
    ("conditions/brain-mind.yaml", "high-tsh: hypothyroidism", "high-tsh: gout", "not one of the two"),
    ("guidelines-differ.yaml", "limit_zh: 脂肪酶 ≥", "limit_zh: 脂肪酶 <", "is not 'Lipase ≥ 3 times the upper limit'"),
    ("guidelines-differ.yaml", "name: Long COVID by duration", "name: Long COVID", "is the name of long-covid"),
])
def test_check_names_the_problem(tmp_path, name, old, new, says):
    shutil.copytree(folder(), tmp_path / "graph")
    path = tmp_path / "graph" / name
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    assert any(says in problem for problem in check.problems(tmp_path / "graph"))


def test_exports_hold_the_whole_graph(graph, tmp_path):
    data = json.loads(export.write(graph, "json", tmp_path / "graph.json").read_text(encoding="utf-8"))
    assert len(data["entries"]) == len(graph) and len(data["links"]) == len(graph.links)
    root = ElementTree.parse(export.write(graph, "graphml", tmp_path / "graph.graphml")).getroot()
    assert len(root.findall(".//{*}node")) == len(graph) and len(root.findall(".//{*}edge")) == len(graph.links)
    tables = export.write(graph, "csv", tmp_path / "tables")
    rows = {path.stem: list(csv.DictReader(path.open(encoding="utf-8", newline=""))) for path in tables.glob("*.csv")}
    assert len(rows["links"]) == len(graph.links) and len(rows["entries"]) == len(graph)
    assert len(rows["statements"]) + sum(not link.derived for link in graph.links) == graph.statements
    assert {row["id"] for row in rows["differences"]} == graph.differences.keys()
    vault = export.write(graph, "obsidian", tmp_path / "vault")
    notes = {path.stem: path.read_text(encoding="utf-8") for path in vault.rglob("*.md")}
    assert len(notes) == len(graph)
    assert {target for text in notes.values() for target in re.findall(r"\[\[(.+?)\]\]", text)} <= notes.keys()


def test_differences_say_what_the_registry_records(graph):
    """A row is the short form of a file in registry/criteria: the same guidelines, years, addresses and numbers."""
    # A reviewed file keeps the address that was read; the graph gives the one that works after a site has moved.
    moved = {"https://publications.smfm.org/publications/289-society-for-maternal-fetal-medicine-consult-series-52/":
             "https://doi.org/10.1016/j.ajog.2020.05.010"}
    left_out = {"neurologic-death-apnoea-arterial-ph", "neurologic-death-complete-examination-repetition"}
    records = [next(yaml.safe_load_all(path.read_text(encoding="utf-8"))) for path in (ROOT / "registry/criteria").glob("*.yaml")]
    assert len(records) > 70 and left_out == {record["id"] for record in records} - graph.differences.keys()
    for record in records:
        if record["id"] in left_out:
            continue
        for position, criterion in zip(graph.differences[record["id"]].says,
                                       [item for item in record["criteria"] if item.get("guideline")], strict=True):
            source = criterion["guideline"]
            assert (position.year, position.url) == (source["year"], moved.get(source["url"], source["url"]))
            for operand in criterion["statement"]["operands"]:
                if operand["unit"] != "category" and not isinstance(operand["value"], str):
                    assert str(operand["value"]) in position.limit, (record["id"], position.where)


def test_documentation_counts_what_the_files_hold(graph):
    page = (ROOT / "docs/graph.md").read_text(encoding="utf-8")
    counts = {name: int(number.replace(",", "")) for name, number in re.findall(r"^\| ([A-Z][^|]+?) \| ([\d,]+) \|", page, re.M)}
    kinds = {"Conditions": "condition", "Symptoms, signs and results": "finding", "Tests": "test", "Medicines": "medicine"}
    assert counts == {**{name: sum(entry.described for entry in graph.of_kind(kind)) for name, kind in kinds.items()},
                      "Guideline differences": len(graph.differences)}
    rules = sum(len(entry.rules) for entry in graph.of_kind("medicine"))
    assert f"{graph.statements:,} statements" in page and f"{rules} rules" in page
    records = {path.stem for path in (ROOT / "registry/criteria").glob("*.yaml")}
    assert f"{len(records & graph.differences.keys())} of the {len(graph.differences)} differences between guidelines" in page


def test_examples_in_the_documentation_run(capsys):
    page = (ROOT / "docs/graph.md").read_text(encoding="utf-8")
    lines = [line for line in re.findall(r"^haenv graph (.+?)(?:\s+#.*)?$", page, re.M) if not line.startswith("export")]
    assert len(lines) >= 5
    for line in lines:
        assert cli.main(shlex.split(line)) == 0, line
        out = capsys.readouterr().out
        if line.startswith("explain"):
            shown = re.search(r"```text\n(.+?)```", page, re.S)[1].split()
            assert " ".join(shown) in " ".join(out.split())


def test_command_line(capsys):
    assert cli.main(["show", "iron-deficiency-anaemia"]) == 0
    out = " ".join(capsys.readouterr().out.split())            # lines wrap anywhere
    assert "Low ferritin" in out and "https://" in out
    assert cli.main(["explain", "tiredness, low ferritin", "--known", "hypothyroidism", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["unexplained"][0]["id"] == "low-ferritin"
    assert cli.main(["show", "phlogiston"]) == 2 and "no entry called" in capsys.readouterr().err
    assert cli.main([]) == cli.main(["check"]) == cli.main(["path", "metformin", "fatigue"]) == 0


def test_mcp_server_answers():
    pytest.importorskip("mcp")
    import asyncio
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def exercise():
        params = StdioServerParameters(command=sys.executable, args=["-m", "haenv", "graph", "mcp"],
                                       env={"PYTHONPATH": os.environ.get("PYTHONPATH", ""), "TMPDIR": tempfile.gettempdir()})
        async with stdio_client(params) as (read, write), ClientSession(read, write) as client:
            await client.initialize()
            assert {tool.name for tool in (await client.list_tools()).tools} == {
                "search_graph", "show_entry", "compare_conditions", "explain_findings", "find_path"}
            graph = load()
            for tool, arguments, answer in (("search_graph", {"words": "iron", "kind": "test"}, text.search(graph, "iron", "test")),
                                            ("show_entry", {"name": "ferritin"}, text.show(graph, "ferritin")),
                                            ("compare_conditions", {"a": "depression", "b": "hypothyroidism"},
                                             text.compare(graph, "depression", "hypothyroidism")),
                                            ("explain_findings", {"findings": ["fatigue"], "known": ["depression"]},
                                             text.explain(graph, ["fatigue"], ["depression"])),
                                            ("find_path", {"a": "metformin", "b": "fatigue"}, text.path(graph, "metformin", "fatigue"))):
                reply = await client.call_tool(tool, arguments)
                assert not reply.isError and reply.content[0].text == answer
            for arguments, says in (({"name": "phlogiston"}, "no entry called"), ({"title": "TSH"}, "name"), ({}, "name")):
                wrong = await client.call_tool("show_entry", arguments)
                assert wrong.isError and says in wrong.content[0].text

    asyncio.run(exercise())


def test_graph_refuses_two_entries_with_one_id(tmp_path):
    shutil.copytree(folder(), tmp_path / "graph")
    with open(tmp_path / "graph/tests.yaml", "a", encoding="utf-8") as stream:
        stream.write("fatigue:\n  name: Fatigue test\n  zh: 乏力检测\n  how: blood\n")
    with pytest.raises(ValueError, match="the id of two entries"):
        Graph.read(tmp_path / "graph")


def test_bare_command_prints_an_overview():
    out = subprocess.run([sys.executable, "-m", "haenv", "graph"], capture_output=True, text=True, check=True).stdout
    assert f"{load().statements} statements" in out and "not medical advice" in out
