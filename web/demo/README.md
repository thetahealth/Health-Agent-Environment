# The demo pages

Three pages, published at <https://thetahealth.github.io/Health-Agent-Environment/>. Each is one file that needs no
network; open it from disk or from any host.

| Page | What it shows | Built by | From |
|---|---|---|---|
| `index.html` | One question of every part of the board, with what each of the ten models did and said; the leaderboard, with every wrong answer behind it | `build_index.py` | `_index.html`, `cases.yaml`, the questions, `docs/boards/1.8.0/` |
| `graph.html` | The [clinical graph](../../docs/graph.md): look up an entry, explain findings, compare guidelines | `build_graph.py` | `_graph.html`, `graph/`, `graph_layout.json` |
| `patient.html` | A patient whose illness you set, and the record that grows from it | `build_patient.py` | `_patient.html`, `gen.mjs`, `data.json` |

The pages are **generated: edit the sources and build again.** They share their colours, header and switches
(`_site.css`, `_site.js`, `_site_header.html`, `_site_footer.html`), which `page_shell.py` puts into each template.

```sh
python web/demo/build_index.py      # each takes --check: exit 1 when the page is not the build of its sources
python web/demo/build_graph.py
python web/demo/build_patient.py
```

The address holds the view, so a view can be linked: `index.html#q219` opens a question, `index.html#gemini-4-argon` what
a model got wrong, `graph.html#vitamin-b12-deficiency` an entry,
`graph.html#explain=fatigue,low-ferritin&known=hypothyroidism` a set of findings.

## Checks

```sh
python web/demo/page_check.py                 # opens index.html and patient.html in Chromium
python web/demo/graph_check.py                # the same for graph.html
python web/demo/page_data.py --check          # data.json is what the Python generator computes now
node web/demo/gen_check.mjs                   # gen.mjs reproduces it point by point
```

The first two need `playwright` and a Chromium (`HAENV_CHROME` names another browser). They go through every view at the
size of a desktop, a laptop, a tablet and a phone, in English and Chinese, and fail on an error, a broken or covered text,
something that sticks out, a control that does nothing or is hard to tap. With `--selftest` they put each kind of fault into
a page and fail unless it is found. `.github/workflows/pages.yml` runs all of this before the pages are published.

## The front page

`cases.yaml` holds the five questions: title, introduction, picture, and one passage of every model's answer. Who was right
comes from the board, and so do the numbers of models, which the texts write as `{right}`, `{wrong}` and `{all}`. The build
stops when a passage is not in the published answer word for word, when a text is missing in one language, or when a link
leads to nothing in the graph. `tests/release/test_front_page.py` looks up the facts of the records.

The wrong answers come from `docs/boards/1.8.0/misses.json`, written by `tools/release/export_misses.py`.

## The patient page

`gen.mjs` is a port of the Python generator for weight and diabetes; the table at its top names the function that each
part mirrors. `page_data.py` writes what the port needs into `data.json`: the constants, every random number that belongs
to a patient, so that the port draws none of its own, and golden vectors, which are what the Python code computes for 27
sets of settings and `gen_check.mjs` compares the port with. A patient that the generator would refuse is not drawn; the
page names the reason and looks for the nearest setting that works.

## The other files

| File | What it is |
|---|---|
| `graph_layout.json` | The place of every entry in the map, written by `tools/presentation/graph_map.py layout`; run it again when an entry comes or goes |
| `board.json`, `board-1.3.0.json`, `export_board.py` | The archived 1.3 boards behind the tables of the [data card](../../docs/DATA_CARD.md#historical-boards) |

SYNTHETIC patients, evaluation use only, not medical advice.
