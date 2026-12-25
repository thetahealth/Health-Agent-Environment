# The graph files

One entry per condition, symptom, sign, result, test and medicine, and one source or more for every statement.
[`docs/graph.md`](../docs/graph.md) says what the graph is for, how to use it and how far to trust it.

| File | Entries |
|---|---|
| `conditions/<area>.yaml` | conditions, in twelve areas; `named-only.yaml` holds conditions that others point to and that have only a name so far |
| `findings.yaml` | symptoms, signs, history and results |
| `tests.yaml` | tests, and what each is done on |
| `medicines.yaml` | medicines |
| `sources.yaml` | the sources: title, publisher, year, address |
| `guidelines-differ.yaml` | questions that two current guidelines answer differently |

## An entry

```yaml
subclinical-hypothyroidism:                 # id: the key other entries use
  name: Subclinical hypothyroidism
  zh: 亚临床甲状腺功能减退
  shows:                                    # what the condition can show: a finding, and the sources that say so
    high-tsh: [eta-subclinical-hypothyroidism-2013 § Figure 1]
  tests:                                    # tests that look for the condition
    free-t4: [eta-subclinical-hypothyroidism-2013 § Figure 1]
  diagnosed_by:                             # how it is diagnosed, in words; `needs` links the words to findings and tests
  - text: Raised TSH with a normal free T4, still there when the panel is repeated.
    zh: TSH 升高而游离 T4 正常，复查后仍然如此。
    needs: [high-tsh]
    source: [eta-subclinical-hypothyroidism-2013 § Figure 1]
  not_proof:                                # what can mislead; `about` names the findings and tests concerned
  - text: A single raised TSH during recovery from an illness can return to normal without treatment.
    zh: 疾病恢复期单次 TSH 升高，可以不经治疗自行恢复正常。
    about: [high-tsh]
    source: [eta-subclinical-hypothyroidism-2013 § Investigation of Raised Serum TSH, p. 217]
```

A source is written as `id § place`; the place can be left out.

A link can carry a few words, such as the limit within which it holds:

```yaml
    calcium: {text: when eGFR is below 30, zh: eGFR 低于 30 时, source: [nice-ng203 § 1.12.2]}
```

| Field | In | Meaning |
|---|---|---|
| `also` | all | other names of the same thing |
| `includes` | all | narrower things the entry covers |
| `find_by` | all | broader, older or related words that people look it up by |
| `shows` | conditions | symptoms, signs and results the condition can show |
| `tests` | conditions | tests that look for the condition. The tests behind the findings in `needs` are not repeated here |
| `also_check` | conditions | tests done in the work-up to find a cause, a consequence or another illness |
| `looks_like` | conditions | a condition it is mistaken for. `clues` name the one that a finding points to; `tests` help to tell them apart |
| `goes_with` | conditions | conditions that can come together with it |
| `guidelines_differ` | conditions | rows of `guidelines-differ.yaml` about it |
| `from` | findings | the tests a result comes from |
| `treats`, `can_cause` | medicines | conditions and symptoms it treats, conditions and findings it can cause |
| `rules` | medicines | rules for using it safely |

Links are written once and read in both directions: `haenv graph show low-ferritin` lists the conditions that can show it.

## Correct or add something

1. Edit the YAML. Write the statement in your own words, short and complete, in English and Chinese. Do not copy sentences
   from a source: most guidelines are under copyright.
2. Name a public source that says exactly this, with the place in it, and add it to `sources.yaml` if it is new. Prefer a
   current guideline, a public reference page or a label that anyone can open.
3. Run `haenv graph check`. It finds ids that do not exist, statements without a source, sources nobody uses, names that
   mean two entries, and links in the wrong direction.

The statements are licensed like the other data of this repository ([`LICENSE-DATA`](../LICENSE-DATA)). The sources stay
under their own terms.

Education and evaluation only, not medical advice.
