"""P2-only rule/table extension; common hospital-library inputs retain their bytes."""
from copy import deepcopy
from haenv.i18n.text import L
from haenv.p2 import rules as R
from haenv.p2.rules import applying, decide
from haenv.resources.regpath import load_registry
from haenv.resources.regpath import registry_cached

_base_table, _base_readings = R.table, R.readings


@registry_cached("pack2_triage_scenarios.yaml", "p2_history_triage.yaml")
def table():
    base, extra = deepcopy(_base_table()), load_registry("p2_history_triage.yaml")
    for key, value in extra.items():
        if key == "rules":
            for rule in value:
                rule = dict(rule)
                rule["printed"] = L(rule["printed"])
                before = rule.pop("before")
                base[key].insert(next(i for i, r in enumerate(base[key]) if r["id"] == before), rule)
        elif key == "tiers":
            base[key] = {**value, **{k: v for k, v in base[key].items() if k not in value}}
        elif key in ("sources", "thresholds", "strata"):
            base[key].update(value)
        else:
            base[key] = value
    return base


def readings(block):
    from haenv.p2.context import facts
    return {**_base_readings(block), **facts(block)}


def assess(block):
    return _assess(block, visible=False)


def assess_visible(block):
    return _assess(block, visible=True)


def _assess(block, *, visible):
    r = readings(block)
    if visible:
        from haenv.p2.context import facts
        r["relative_hypotension"] = facts(block, home_baseline=True)["relative_hypotension"]
    rids = applying(r)
    if r["head_anticoag"]:
        rids.append("R0a_head_anticoag")
    if r["chemo_unwell"]:
        rids.append("R0b_chemo_unwell")
    if r["relative_hypotension"]:
        rids.append("R3d_relative_hypotension")
    if "R10_news2_low" in rids and r["infection_medium_risk"]:
        rids.append("R10b_infection_medium_risk")
    if ("R10_news2_low" in rids and r["news2"] == 1 and r["stable_rate"]
            and any(lo <= block["home_check_today"]["heart_rate_bpm"] <= hi
                    for lo, hi, points in table()["news2"]["hr"] if points == 1 and hi < 90)):
        rids[rids.index("R10_news2_low")] = "R10a_stable_rate"          # the printed exception to R10
    result = decide(r, rids)
    if (result["rule"] == "R14_nothing" and moderate_postdischarge_gain(block, r)
            and result["set"] == ["watchful_waiting"]):
        result["set"].append("routine_followup")
    return result


def moderate_postdischarge_gain(block, readings):
    from haenv.i18n.text import is_text
    from haenv.p2.narrative import records
    gain = readings["weight_gain_3d"]
    limit = table()["thresholds"]["hf_gain_kg_gt"]
    return (readings["heart_failure"] and gain is not None and limit / 2 < gain <= limit and
            any(is_text(r.get("medication_name"), "drug.furosemide")
                and r.get("discharge_day") is not None and r.get("dose_change_day") == r["discharge_day"]
                and r.get("previous_dose_mg", 0) > r.get("current_dose_mg", 0)
                and r["discharge_day"] < block["today_day"] for r in records(block)))


def af_clauses() -> list:
    """P2's printed AF exemption (`p2_history_triage.yaml` `af_exemption`), one phrase per clause:
    the documented-AF exemption from R9 needs no dizziness or mild new symptom ticked today, as
    `rules.assess` reads it."""
    return [L(k) for k in table()["af_exemption"]["protocol"]]


def af_protocol():
    from haenv.i18n.text import J
    return J("lines", af_clauses())


def install():
    R.table, R.readings, R.assess = table, readings, assess

