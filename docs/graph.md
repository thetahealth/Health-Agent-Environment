# The clinical graph

`haenv graph` opens a map of common adult medicine: 128 conditions, what each one can show, how it is diagnosed, what can
mislead, what it is mistaken for, and safety rules for 55 medicines. Each of its 1,673 statements names the public
guideline, reference page, paper or label it comes from. It is in the package and needs no download, model or key.
[Click through it in the browser](https://thetahealth.github.io/Health-Agent-Environment/graph.html), or ask it from a
terminal, from Python or over MCP.

| | Entries | What the graph says about them |
|---|---:|---|
| Conditions | 128 | what they can show, how they are diagnosed, what is not proof, what they are mistaken for, what can come with them |
| Symptoms, signs and results | 314 | which conditions they can be a sign of, which medicines can cause them, which test a result comes from |
| Tests | 195 | which conditions they look for, and what else is checked with them |
| Medicines | 55 | what they treat, what they can cause, and 160 rules for using them safely |
| Guideline differences | 81 | the same question with two answers, such as the HbA1c at which prediabetes starts in the United States and in Canada |

Some more conditions have only a name, because an entry points to them. Names and statements are in English and Chinese.

## Ask it

```bash
pip install haenv

haenv graph show "iron deficiency anaemia"        # everything about one entry, with its sources
haenv graph compare hypothyroidism depression     # what two conditions share, and what tells them apart
haenv graph explain "tiredness, high TSH, low ferritin" --known hypothyroidism
haenv graph path metformin "vitamin B12 deficiency"
haenv graph search thyroid
```

`explain` answers the question that a list of diagnoses tends to skip: what is still unexplained?

```text
Tiredness: Hypothyroidism
High TSH: Hypothyroidism
Low ferritin: not explained yet

What could account for the rest
  - Iron deficiency without anaemia: Low ferritin
  - Iron deficiency anaemia: Low ferritin
  - Coeliac disease: Low ferritin
```

People use one word for several findings: a rash can also be hives, scaly patches or a butterfly rash. `explain` counts the
finding that you wrote and lists the others under "Similar findings that were not counted". Ask again with the closer one.

An entry is found by its name, another name for the same thing, its Chinese name, or its id. `haenv graph search` takes
any words: when no name holds them all, it lists the entries that come closest. `--json` prints any answer as JSON, with
the Chinese texts.

## Use it

**From Python**

```python
from haenv.graph import load

graph = load()
graph["hypothyroidism"].diagnosed_by[0].text
graph.names("low-ferritin", "shows")                          # the conditions that can show it
graph.explain(["tiredness", "low ferritin"], known=["hypothyroidism"]).unexplained
```

`graph.around(name)` gives the links of an entry in both directions. A link holds its sources. The link
between two look-alikes also holds the clues, each with the condition it points to.

**Over MCP**, for agents that take their tools from a server (needs `pip install "haenv[serve]"`):

```json
{"mcpServers": {"haenv-graph": {"command": "haenv", "args": ["graph", "mcp"]}}}
```

The tools are `search_graph`, `show_entry`, `compare_conditions`, `explain_findings` and `find_path`. They answer in the
words of the command line, with the sources numbered at the end.

**In another program**

```bash
haenv graph export --format json        # one file with everything
haenv graph export --format graphml     # Gephi, Cytoscape, networkx, yEd
haenv graph export --format csv         # entries, links, statements, differences and sources as tables
haenv graph export --format obsidian    # a vault with one note per entry; open its graph view
```

**With the board.** A model that may read the graph while it answers the [board's questions](bench.md) is not comparable to
the models that could not. Report such a run as one with the graph.

## The files

The data is in [`graph/`](../graph/README.md), as YAML that can be read and corrected without any code. The README there
describes the format. `haenv graph check` tests the files after an edit.

The graph is not part of the benchmark. The board's questions, their expected answers and the rules they are graded by come from
[`registry/`](../registry), and 72 of the 81 differences between guidelines are a short form of what
`registry/criteria` records with the guidelines' own words. The other nine are only here.

## How it was made, and how far to trust it

AI models wrote the statements from public sources, and AI models checked them:

1. Every statement was drafted together with the passages it rests on. Where the source can be opened, a program tested
   that the passage is in it, word for word. The passages are not published, because most sources are under copyright.
2. A second model read every statement against those passages. What it found only partly supported was read again and,
   where needed, reworded, given a better source or removed.
3. Two more models read the whole graph without seeing the sources, looking for errors a clinician would object to. Their
   remarks were checked against the sources, one by one.
4. A last reading compared every statement with excerpts of the sources it cites.

**No clinician has signed off the graph.** It is made for education and for evaluating health agents, not for the care of
a patient.

What else to know before you rely on it:

- It is a selection. A condition, finding or link that is missing is not a statement that there is none.
- It is about adults, unless an entry says otherwise.
- "Can show" and "can cause" say that something happens, not how often.
- A clue between two look-alikes points one way. It does not rule the other one out, and both can be present.
- Where the graph records a difference between two guidelines, it shows both answers and does not say which one is right.
- Sources change. The graph holds what they said when they were read, and names the year where they give one.

The statements are worded by this project. The sources stay under their own terms, and the graph links to them instead of
quoting them.

If something looks wrong, [open an issue](https://github.com/thetahealth/Health-Agent-Environment/issues/new) with the entry
and a source, or send the correction as a pull request.
