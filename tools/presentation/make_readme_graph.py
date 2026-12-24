"""Draw the README's knowledge-graph figure with the counts of the registry.

    python tools/presentation/make_readme_graph.py --fonts DIR --chrome PATH     # docs/figures/readme_graph_{light,dark}.png

`counts()` is also what the README table of the three layers is tested against.

SYNTHETIC data, evaluation use only, not medical advice.
"""
from __future__ import annotations

# Direct file execution and imports select the same marked checkout.
import sys as _tool_sys
from pathlib import Path as _ToolPath
for _tool_root in _ToolPath(__file__).resolve().parents:
    if (_tool_root / "pyproject.toml").is_file() and (_tool_root / "tools").is_dir():
        _tool_sys.path.insert(0, str(_tool_root))
        break
else:
    raise FileNotFoundError(f"Cannot locate repository root from {__file__}")
from tools._bootstrap import bootstrap as _tool_bootstrap, repository_root as _repository_root
_tool_bootstrap(__file__)

import argparse
from collections import Counter
from pathlib import Path

from tools.presentation.make_bench_board import render

ROOT = _repository_root(__file__)
FIGURES = {"light": "readme_graph_light.png", "dark": "readme_graph_dark.png"}
WIDTH, HEIGHT = 1000, 446

THEMES = {
    "light": {
        "bg": "#FFFFFF",
        "card": "#FFFFFF",
        "sub": "#F6F8FA",
        "fg": "#1F2328",
        "muted": "#59636E",
        "faint": "#6E7781",
        "border": "#D1D9E0",
        "divider": "#EAEEF2",
        "blue": "#257DE0",
        "blue_btn": "#257DE0",
        "blue_soft": "#EBF4FF",
        "blue_border": "#B6D4FA",
        "orange": "#E8590C",
        "orange_soft": "#FFF2EA",
        "orange_border": "#F9C7A8",
        "green": "#1A7F37",
        "pill_bg": "#F6F8FA",
        "pill_border": "#D0D7DE",
        "chevron": "#8C959F",
    },
    "dark": {
        "bg": "#0D1117",
        "card": "#10151C",
        "sub": "#161D27",
        "fg": "#F0F6FC",
        "muted": "#9DA7B3",
        "faint": "#8B949E",
        "border": "#30363D",
        "divider": "#21262D",
        "blue": "#58A6FF",
        "blue_btn": "#2F81F7",
        "blue_soft": "#12263F",
        "blue_border": "#264F78",
        "orange": "#F0883E",
        "orange_soft": "#2E1A0E",
        "orange_border": "#7A421B",
        "green": "#3FB950",
        "pill_bg": "#161D27",
        "pill_border": "#30363D",
        "chevron": "#6E7681",
    },
}


def counts() -> dict[str, int]:
    """The sizes of the registry's lists, as the figure and the README name them."""
    from haenv.benchmarks.juris_pluralism.catalog import ROSTERS, load_verified_catalog
    from haenv.benchmarks.juris_pluralism.cli import EXPORT_ARMS
    from haenv.benchmarks.juris_pluralism.prompts import load_templates
    from haenv.benchmarks.juris_pluralism.runner import build_jobs
    from haenv.m2.core import workup_menu
    from haenv.resources.regpath import load_registry

    table = lambda name, key: load_registry(f"{name}.yaml")[key]
    criteria = load_verified_catalog(roster=ROSTERS["v74"])
    tasks = build_jobs(criteria, load_templates(), arms=EXPORT_ARMS)
    states = Counter(task["state"] for task in tasks if task["arm"] == "neutral_en")
    checks, rules = load_registry("diagnosis_checks.yaml"), table("redline_rules", "rules")
    return {
        "profiles": len(table("condition_findings", "condition_findings")),
        "findings": len(table("findings", "findings")) + len(table("findings_upstream", "add")),
        "menu": len(workup_menu()),
        "look_alikes": sum(map(len, table("rivals", "rivals").values())),
        "conditions_with_look_alikes": len(table("rivals", "rivals")),
        "masked": len(table("explain_away", "rows")),
        "causal": len(table("causal_clusters", "clusters")),
        "couplings": len(table("comorbid_coupling", "rules")),
        "facts": sum(map(len, checks["conditions"].values())) + sum(map(len, checks["excluded"].values())) + len(checks["other_values"]),
        "sources": len(checks["sources"]),
        "indicators": len(table("indicators", "indicators")),
        "variation": len(table("biological_variation", "analytes")),
        "drugs": len(table("drug_effects", "drugs")),
        "rules": len(rules),
        "families": len({rule["family"] for rule in rules}),
        "criteria": len(criteria),
        "specialty_groups": len({c["specialty"] for c in criteria}),
        "jurisdictions": len({rule["jurisdiction_code"] for c in criteria for rule in c["criteria"]}),
        "tasks": len(tasks), "states": sum(states.values()), **{k: states[k] for k in ("C_neg", "D", "C_pos")},
    }


def html(n: dict[str, int], theme: str) -> str:
    t = THEMES[theme]
    return f"""<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  .canvas {{
    background: {t['bg']};
    color: {t['fg']};
    font-family: Inter, sans-serif;
    width: 1000px;
    height: 446px;
    padding: 14px 16px 10px 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
  }}
  .top-grid {{
    display: flex;
    align-items: stretch;
    gap: 10px;
    height: 366px;
  }}
  .col-left {{
    width: 536px;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }}
  .col-mid {{
    width: 196px;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }}
  .col-right {{
    width: 212px;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }}
  .chevron-col {{
    width: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: {t['chevron']};
  }}
  .card {{
    background: {t['card']};
    border: 1.25px solid {t['border']};
    border-radius: 12px;
    padding: 10px 12px;
    display: flex;
    flex-direction: column;
  }}
  .card-hd {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    padding-bottom: 6px;
    border-bottom: 1px solid {t['divider']};
    margin-bottom: 7px;
  }}
  .card-title-wrap {{
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .num-badge {{
    width: 18px;
    height: 18px;
    border-radius: 999px;
    border: 1.3px solid {t['fg']};
    font-size: 10px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    line-height: 1;
    flex-shrink: 0;
  }}
  .num-badge.blue {{
    border-color: {t['blue']};
    color: {t['blue']};
  }}
  .num-badge.orange {{
    border-color: {t['orange']};
    color: {t['orange']};
  }}
  .card-title {{
    font-size: 10.8px;
    font-weight: 700;
    letter-spacing: 0.055em;
    text-transform: uppercase;
    color: {t['fg']};
  }}
  .meta-pill {{
    font-size: 9.3px;
    font-weight: 600;
    color: {t['muted']};
    background: {t['pill_bg']};
    border: 1px solid {t['pill_border']};
    border-radius: 999px;
    padding: 1.5px 7px;
    white-space: nowrap;
  }}
  .meta-pill.blue {{
    color: {t['blue']};
    background: {t['blue_soft']};
    border-color: {t['blue_border']};
  }}
  .meta-pill.orange {{
    color: {t['orange']};
    background: {t['orange_soft']};
    border-color: {t['orange_border']};
  }}
  .mono {{
    font-family: "Noto Sans Mono", "DejaVu Sans Mono", monospace;
  }}
  .sub-note {{
    font-size: 9.7px;
    color: {t['muted']};
    line-height: 1.4;
  }}
  .chip-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 4px;
  }}
  .chip {{
    font-size: 9.4px;
    font-weight: 500;
    padding: 2px 7px;
    border-radius: 999px;
    border: 1px solid {t['pill_border']};
    background: {t['pill_bg']};
    color: {t['fg']};
    white-space: nowrap;
  }}
  .chip.blue-fill {{
    background: {t['blue_btn']};
    border-color: {t['blue_btn']};
    color: #FFFFFF;
    font-weight: 600;
  }}
  .chip.blue-soft {{
    background: {t['blue_soft']};
    border-color: {t['blue_border']};
    color: {t['blue']};
    font-weight: 600;
  }}
  .chip.orange-soft {{
    background: {t['orange_soft']};
    border-color: {t['orange_border']};
    color: {t['orange']};
    font-weight: 600;
  }}
  .check-list {{
    display: flex;
    flex-direction: column;
    gap: 5.5px;
    font-size: 10px;
    color: {t['fg']};
  }}
  .check-item {{
    display: flex;
    align-items: center;
    gap: 6px;
    line-height: 1.25;
  }}
  .chk {{
    color: {t['green']};
    font-weight: 700;
    font-size: 11px;
    width: 11px;
    text-align: center;
    flex-shrink: 0;
  }}
  .score-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 10.2px;
    padding: 2.5px 0;
  }}
  .tag-sm {{
    font-size: 8.6px;
    color: {t['muted']};
    border: 1px solid {t['pill_border']};
    background: {t['pill_bg']};
    border-radius: 4px;
    padding: 1px 5px;
  }}
  .total {{
    margin-top: 8px;
    padding-top: 7px;
    border-top: 1px solid {t['divider']};
    font-size: 10.8px;
    font-weight: 600;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .stat-strip {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    margin-top: 5px;
    font-size: 9.4px;
    color: {t['muted']};
  }}
  .stat-strip b {{
    color: {t['fg']};
    font-weight: 700;
  }}
  .bottom-rail {{
    height: 46px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .rail-pill {{
    position: relative;
    z-index: 2;
    background: {t['card']};
    border: 1.5px solid {t['orange']};
    border-radius: 999px;
    padding: 5px 16px;
    font-size: 10.6px;
    font-weight: 600;
    color: {t['fg']};
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }}
  .rail-svg {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 1;
    pointer-events: none;
  }}
</style>
<div class="canvas">
  <div class="top-grid">

    <!-- LEFT COLUMN: 3-Layer Clinical Knowledge & Diagnostic Graph -->
    <div class="col-left">

      <!-- Layer 1: Diagnostic Knowledge Graph -->
      <div class="card" style="height: 140px;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="num-badge blue">1</span>
            <span class="card-title">Diagnostic Knowledge Graph</span>
          </div>
          <span class="meta-pill">{n['profiles']} condition profiles · {n['findings']} findings &amp; tests</span>
        </div>
        <svg width="510" height="72" viewBox="0 0 510 72" style="display:block;">
          <defs>
            <marker id="arr-b" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">
              <path d="M0,1 L7,4 L0,7 Z" fill="{t['blue']}"/>
            </marker>
            <marker id="arr-o" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">
              <path d="M0,1 L7,4 L0,7 Z" fill="{t['orange']}"/>
            </marker>
            <marker id="arr-m" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">
              <path d="M0,1 L7,4 L0,7 Z" fill="{t['chevron']}"/>
            </marker>
          </defs>
          <rect x="2" y="4" width="122" height="24" rx="6" fill="{t['blue_soft']}" stroke="{t['blue']}" stroke-width="1.2"/>
          <text x="63" y="19.5" text-anchor="middle" font-size="9.4" font-weight="600" fill="{t['blue']}">Visible Disease</text>

          <line x1="124" y1="16" x2="176" y2="16" stroke="{t['blue']}" stroke-width="1.2" marker-end="url(#arr-b)"/>
          <text x="150" y="11" text-anchor="middle" font-size="8" fill="{t['muted']}">shows</text>

          <rect x="180" y="4" width="126" height="24" rx="6" fill="{t['sub']}" stroke="{t['border']}" stroke-width="1.2"/>
          <text x="243" y="19.5" text-anchor="middle" font-size="9.4" font-weight="600" fill="{t['fg']}">Clinical Finding</text>

          <line x1="306" y1="16" x2="366" y2="16" stroke="{t['blue']}" stroke-width="1.2" marker-end="url(#arr-b)"/>
          <text x="336" y="11" text-anchor="middle" font-size="8" fill="{t['muted']}">order test</text>

          <rect x="370" y="4" width="138" height="24" rx="6" fill="{t['sub']}" stroke="{t['border']}" stroke-width="1.2"/>
          <text x="439" y="19.5" text-anchor="middle" font-size="9.4" font-weight="600" fill="{t['fg']}">Test Menu ({n['menu']})</text>

          <rect x="2" y="44" width="122" height="24" rx="6" fill="{t['sub']}" stroke="{t['border']}" stroke-width="1.2"/>
          <text x="63" y="59.5" text-anchor="middle" font-size="9.4" font-weight="600" fill="{t['muted']}">Look-Alikes ({n['look_alikes']})</text>

          <line x1="63" y1="44" x2="63" y2="30" stroke="{t['chevron']}" stroke-width="1.1" stroke-dasharray="3,2" marker-end="url(#arr-m)"/>
          <text x="70" y="40" font-size="7.8" fill="{t['muted']}">tell apart</text>

          <rect x="180" y="44" width="148" height="24" rx="6" fill="{t['orange_soft']}" stroke="{t['orange']}" stroke-width="1.2"/>
          <text x="254" y="59.5" text-anchor="middle" font-size="9.4" font-weight="600" fill="{t['orange']}">Hidden 2nd Disease</text>

          <line x1="243" y1="44" x2="243" y2="30" stroke="{t['orange']}" stroke-width="1.2" stroke-dasharray="3,2" marker-end="url(#arr-o)"/>
          <text x="250" y="40" font-size="7.8" font-weight="600" fill="{t['orange']}">explained away ({n['masked']})</text>

          <rect x="344" y="44" width="164" height="24" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
          <text x="426" y="59.5" text-anchor="middle" font-size="8.6" fill="{t['muted']}">{n['causal']} causal clusters · {n['couplings']} couplings</text>
        </svg>
        <div class="stat-strip">
          <span><span class="mono">registry/</span> declarative YAML graph</span>
          <span><b>{n['facts']}</b> facts checked against <b>{n['sources']}</b> sources</span>
        </div>
      </div>

      <!-- Layer 2: Physiology, Labs & Pharmacology World -->
      <div class="card" style="height: 98px;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="num-badge blue">2</span>
            <span class="card-title">Physiology, Labs &amp; Pharmacology</span>
          </div>
          <span class="meta-pill">{n['indicators']} indicators · {n['rules']} red-line rules</span>
        </div>
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px;">
          <div style="flex:1;">
            <div class="chip-row" style="margin-top:0;">
              <span class="chip"><b>{n['variation']}</b> analytes with biological variation</span>
              <span class="chip"><b>{n['drugs']}</b> drug-response ladders</span>
              <span class="chip orange-soft"><b>{n['families']}</b> red-line families</span>
              <span class="chip">preanalytical &amp; method artifacts</span>
            </div>
          </div>
          <svg width="118" height="44" viewBox="0 0 118 44" style="flex-shrink:0;">
            <rect x="0" y="0" width="118" height="44" rx="7" fill="{t['sub']}" stroke="{t['divider']}" stroke-width="1"/>
            <polyline points="8,14 28,17 48,15 68,21 88,24 102,22" fill="none" stroke="{t['orange']}" stroke-width="1.3" stroke-dasharray="3,2"/>
            <polyline points="8,31 18,28 28,33 38,29 48,31 58,27 68,30 78,28 88,32 98,29 102,30" fill="none" stroke="{t['blue']}" stroke-width="1.4"/>
            <circle cx="28" cy="17" r="2.2" fill="{t['bg']}" stroke="{t['orange']}" stroke-width="1.3"/>
            <circle cx="68" cy="21" r="2.2" fill="{t['bg']}" stroke="{t['orange']}" stroke-width="1.3"/>
            <line x1="103" y1="5" x2="103" y2="39" stroke="{t['fg']}" stroke-width="1.3"/>
            <text x="108" y="13" font-size="8.5" font-weight="700" fill="{t['fg']}">T</text>
          </svg>
        </div>
      </div>

      <!-- Layer 3: Executable Cross-Jurisdictional Criteria Graph -->
      <div class="card" style="height: 110px;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="num-badge orange">3</span>
            <span class="card-title">Executable Criteria Graph</span>
          </div>
          <span class="meta-pill orange">{n['criteria']} criteria · {n['jurisdictions']} jurisdictions</span>
        </div>
        <svg width="510" height="42" viewBox="0 0 510 42" style="display:block;">
          <rect x="2" y="16" width="152" height="22" rx="6" fill="{t['sub']}" stroke="{t['border']}" stroke-width="1"/>
          <rect x="158" y="14" width="194" height="26" rx="6" fill="{t['orange_soft']}" stroke="{t['orange']}" stroke-width="1.3"/>
          <rect x="356" y="16" width="152" height="22" rx="6" fill="{t['blue_soft']}" stroke="{t['blue']}" stroke-width="1"/>
          <text x="78" y="30.5" text-anchor="middle" font-size="8.8" font-weight="600" fill="{t['muted']}">C_neg · both NO ({n['C_neg']})</text>
          <text x="255" y="30.5" text-anchor="middle" font-size="9" font-weight="700" fill="{t['orange']}">D · Guides disagree ({n['D']})</text>
          <text x="432" y="30.5" text-anchor="middle" font-size="8.8" font-weight="600" fill="{t['blue']}">C_pos · both YES ({n['C_pos']})</text>
          <text x="158" y="10" text-anchor="middle" font-size="7.8" fill="{t['muted']}">Threshold A</text>
          <text x="352" y="10" text-anchor="middle" font-size="7.8" fill="{t['muted']}">Threshold B</text>
        </svg>
        <div class="stat-strip" style="margin-top:3px;">
          <span><span class="mono">registry/criteria/</span> · <b>{n['states']}</b> single-fact states</span>
          <span><span style="color:{t['green']};font-weight:700;">✓</span> Official HTTPS · quote · SHA-256</span>
        </div>
      </div>

    </div>

    <!-- CHEVRON 1 -->
    <div class="chevron-col">
      <svg width="10" height="22" viewBox="0 0 10 22"><path d="M2,3 L8,11 L2,19" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
    </div>

    <!-- MIDDLE COLUMN: State-First Synthesis & 3-Tier Verification -->
    <div class="col-mid">
      <div class="card" style="flex: 1.04;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="card-title">State-First Engine</span>
          </div>
        </div>
        <div class="sub-note" style="margin-bottom:8px;">
          Fixes latent truth first, then renders dated records &amp; single-fact counterfactuals from a seed.
        </div>
        <div class="chip-row">
          <span class="chip blue-soft">Seed-reproducible</span>
          <span class="chip">$0 offline build</span>
          <span class="chip">5 longitudinal packs</span>
          <span class="chip orange-soft">{n['tasks']} criteria tasks</span>
        </div>
      </div>

      <div class="card" style="flex: 1;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="card-title">Release Gates</span>
          </div>
        </div>
        <div class="check-list">
          <div class="check-item"><span class="chk">✓</span><span>Job premise check</span></div>
          <div class="check-item"><span class="chk">✓</span><span>Per-item invariants</span></div>
          <div class="check-item"><span class="chk">✓</span><span>Prompt leak probe</span></div>
          <div class="check-item"><span class="chk">✓</span><span>Pack footprint audit</span></div>
          <div class="check-item"><span class="chk">✓</span><span>SHA-256 provenance</span></div>
        </div>
      </div>
    </div>

    <!-- CHEVRON 2 -->
    <div class="chevron-col">
      <svg width="10" height="22" viewBox="0 0 10 22"><path d="M2,3 L8,11 L2,19" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
    </div>

    <!-- RIGHT COLUMN: Agent Protocols & Code-Verified Scoring -->
    <div class="col-right">
      <div class="card" style="flex: 1.04;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="card-title">Agent Surfaces</span>
          </div>
        </div>
        <div class="sub-note" style="margin-bottom:4px;">4 interaction formats</div>
        <div class="chip-row" style="margin-bottom:10px;">
          <span class="chip mono">single</span>
          <span class="chip mono">gated</span>
          <span class="chip mono">slices</span>
          <span class="chip mono">multi</span>
        </div>
        <div class="sub-note" style="margin-bottom:4px;">Native protocols</div>
        <div class="chip-row">
          <span class="chip blue-fill">FHIR R4B</span>
          <span class="chip blue-fill">MCP</span>
          <span class="chip blue-soft">Inspect AI</span>
          <span class="chip">OpenAI API</span>
        </div>
      </div>

      <div class="card" style="flex: 1;">
        <div class="card-hd">
          <div class="card-title-wrap">
            <span class="card-title">Verifiable Scoring</span>
          </div>
        </div>
        <div class="score-row">
          <span>Decisions</span>
          <span class="tag-sm">code</span>
        </div>
        <div class="score-row">
          <span>Hard safety gates</span>
          <span class="tag-sm">code</span>
        </div>
        <div class="score-row">
          <span>Red-line replies</span>
          <span class="tag-sm">LLM judge</span>
        </div>
        <div class="total">
          <span>Share correct</span>
          <span class="meta-pill" style="font-size:8.2px;padding:1px 6px;">95% CI</span>
        </div>
      </div>
    </div>

  </div>

  <!-- BOTTOM ORANGE DASHED AUDIT CONNECTOR -->
  <div class="bottom-rail">
    <svg class="rail-svg" viewBox="0 0 968 46" preserveAspectRatio="none">
      <path d="M 110,0 L 110,17 Q 110,24 117,24 L 855,24 Q 862,24 862,17 L 862,4"
            fill="none" stroke="{t['orange']}" stroke-width="1.6" stroke-dasharray="3.5,3.5"/>
      <path d="M 857,10 L 862,3 L 867,10" fill="none" stroke="{t['orange']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    <div class="rail-pill">
      <svg width="11" height="13" viewBox="0 0 11 13" style="flex-shrink:0;">
        <rect x="1.2" y="5.5" width="8.6" height="6.5" rx="1.6" fill="{t['orange']}"/>
        <path d="M3,5.5 V3.8 A2.5,2.5 0 0 1 8,3.8 V5.5" fill="none" stroke="{t['orange']}" stroke-width="1.5"/>
      </svg>
      <span>Declarative YAML graphs &amp; SHA-256 receipts derive deterministic gold &amp; fingerprinted audit trails</span>
    </div>
  </div>
</div>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", type=Path, required=True)
    ap.add_argument("--chrome", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "docs/figures")
    a = ap.parse_args(argv)
    numbers = counts()
    for theme, name in FIGURES.items():
        print(render(html(numbers, theme), WIDTH, HEIGHT, a.out / name, a.fonts, a.chrome))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
