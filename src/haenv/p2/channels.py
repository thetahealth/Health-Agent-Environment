"""One patient on every instrument.

The renderer takes the home check, the cuff log, the watch and the overnight sensor from the saved patient
(`p2.patient`), from a documented baseline or from the tier's premise. This step makes these channels agree with one
another and with the record, and gives readings that were simulated from a single usual value the variation of repeated
measurements. It works on the finished block, so a stored patient and a newly built one are treated alike. No scored
vital sign leaves its NEWS2 band; the caller assesses the block again and refuses a change of rule.
SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

from statistics import NormalDist, median

from haenv.world.history.history_dependency import uniform

#: Day-to-day spread (SD) of the watch's resting pulse and of the lowest overnight saturation about the patient's level.
PULSE_SD, NIGHT_SD = 1.6, 1.0
#: A pulse counted at home lies this far above the resting rate the watch reports for the same day (bpm).
ABOVE_REST = (0, 20)
#: The lowest overnight saturation of a patient with a documented target lies within this distance of its lower end (%).
NIGHT_RANGE = 3
BP = (("systolic_bp", "systolic_mmHg"), ("diastolic_bp", "diastolic_mmHg"))


def spread(n: int, *key) -> list[float]:
    """n standard normal values with middle 0: the quantiles (i + 1/2) / n, in an order drawn from `key`."""
    order = sorted(range(n), key=lambda i: uniform("p2-spread", *key, i))
    return [NormalDist().inv_cdf((i + 0.5) / n) for i in order]


def agree(block: dict, cid: str, plan: dict) -> dict:
    """The block with channels that fit one patient; the rule that decides stays the same."""
    from haenv.p2 import rules as R
    from haenv.p2.narrative import records
    saved = (plan.get("patient_truth") or {}).get("vitals") or {}
    context = (R.table()["tiers"].get(plan.get("tier")) or {}).get("context")
    rows, log = records(block), block["home_bp_log"]
    before, morning = _decision(block), dict(log[-2])
    cuff(block, cid, saved, premise=context == "pressure")
    pulse(block, cid, saved, rows)
    nights(block, cid, rows)
    if _decision(block) != before:                # the number of raised readings today belongs to the tier
        log[-2].update(morning)
    return block


def _decision(block):
    from haenv.p2 import rules as R
    a = R.assess(block)
    return a["rule"], a["set"]


def cuff(block: dict, cid: str, saved: dict, *, premise: bool) -> None:
    """Blood pressure varies from one reading to the next. `premise`: the tier wrote the whole log (the usual pressure,
    then the fall). The reading of a day the world recorded is the evening one; today's evening reading is the home check."""
    from haenv.p2.patient import value
    from haenv.resources.regpath import load_registry
    cv = load_registry("physio_streams.yaml")["clinical_measurement"]["cv"]
    recorded = {int(d) for d in (saved.get("points") or {}).get("systolic_bp") or ()}

    def simulated(r):
        usual = [value(saved, s, r["day"]) for s, _ in BP] if saved else [None]
        return None not in usual and [round(v) for v in usual] == [r[f] for _, f in BP]

    log = block["home_bp_log"]
    rows = [r for r in log[:-1] if premise or simulated(r) and not (r["day"] in recorded and r["time"] == "20:00")]
    both, own = spread(len(rows), cid, "cuff"), spread(len(rows), cid, "cuff-diastolic")
    for r, a, b in zip(rows, both, own):
        s = round(r["systolic_mmHg"] * (1 + cv["systolic_bp"] * a))
        d = round(r["diastolic_mmHg"] * (1 + cv["diastolic_bp"] * (0.6 * a + 0.8 * b)))
        r.update(systolic_mmHg=s, diastolic_mmHg=min(d, s - 20))


def pulse(block: dict, cid: str, saved: dict, rows: list[dict]) -> None:
    """The watch varies from day to day and follows an assessed resting rate; today's two pulses fit together."""
    from haenv.p2 import rules as R
    T, check = int(block["today_day"]), block["home_check_today"]
    days = [r for r in block["wearable_daily"] if r["resting_hr_bpm"] is not None]
    if not days:
        return
    if (saved.get("centres") or {}).get("resting_hr") is not None:
        recorded = {int(d) for d in (saved.get("points") or {}).get("resting_hr") or ()}
        flat = [r for r in days if r["day"] not in recorded]
        for r, z in zip(flat, spread(len(flat), cid, "watch")):
            r["resting_hr_bpm"] += round(PULSE_SD * z)
    for row in rows:
        if row.get("baseline_assessed") is True and isinstance(row.get("baseline_rate_bpm"), list):
            _within([r for r in days if r["day"] < T], "resting_hr_bpm", *row["baseline_rate_bpm"])
    lo, hi, _ = next(b for b in R.table()["news2"]["hr"] if b[2] == 0)
    rest = days[-1]["resting_hr_bpm"]
    if lo <= check["heart_rate_bpm"] <= hi and not ABOVE_REST[0] <= check["heart_rate_bpm"] - rest <= ABOVE_REST[1]:
        check["heart_rate_bpm"] = min(hi, max(lo, rest + int(9 * uniform("p2-home-pulse", cid))))
    if days[-1]["day"] == T and rest > check["heart_rate_bpm"]:
        days[-1]["resting_hr_bpm"] = int(check["heart_rate_bpm"]) - int(4 * uniform("p2-watch-today", cid))


def nights(block: dict, cid: str, rows: list[dict]) -> None:
    """Nights of a patient with a documented saturation target lie about its lower end, and the last night is not above
    what the patient measures today. A single low reading (a loose strap) stays as it is."""
    from haenv.p2.history import scale2
    T, today = int(block["today_day"]), block["home_check_today"]["spo2_pct"]
    low = [r for r in block["wearable_daily"] if r["night_spo2_min_pct"] is not None]
    target = next((r["target_spo2"] for r in rows if scale2([r])), None)
    if low and target:
        usual = median(r["night_spo2_min_pct"] for r in low)
        own = [r for r in low if r["night_spo2_min_pct"] > usual - 5]
        for r, z in zip(own, spread(len(own), cid, "night")):
            r["night_spo2_min_pct"] = min(target[0] + NIGHT_RANGE, max(target[0] - NIGHT_RANGE, round(target[0] + NIGHT_SD * z)))
    if low and low[-1]["day"] == T and low[-1]["night_spo2_min_pct"] > today:
        low[-1]["night_spo2_min_pct"] = int(today) - int(3 * uniform("p2-last-night", cid))


def usual_pulse(block: dict) -> int | None:
    """The middle of an assessed resting rate on the record, or None."""
    from haenv.p2.narrative import records
    ranges = [r["baseline_rate_bpm"] for r in records(block)
              if r.get("baseline_assessed") is True and isinstance(r.get("baseline_rate_bpm"), list)]
    return round(sum(ranges[0]) / 2) if ranges else None


def _within(rows: list[dict], field: str, lo: float, hi: float) -> None:
    """Readings that leave [lo, hi] are moved as a whole to its middle; their day-to-day differences stay."""
    if not rows or all(lo <= r[field] <= hi for r in rows):
        return
    shift = (lo + hi) / 2 - median(r[field] for r in rows)
    for r in rows:
        r[field] = int(min(hi, max(lo, round(r[field] + shift))))
