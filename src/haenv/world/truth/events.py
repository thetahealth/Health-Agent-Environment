"""Case-owned, sourced event and vital effects. SYNTHETIC, evaluation only."""
from __future__ import annotations

import copy

from haenv.world.generation.rng import unit
from haenv.world.truth import plan_of
from haenv.world.truth.registry import effects
from haenv_kernel.latent import event_weight_shift

#: Genuine reports at most this many days apart describe one course of an illness.
COURSE_GAP_DAYS = 2


def _schedule(raw):
    from haenv.world.observations.events_text import symptom_topic
    return [{"day": e["source_timestamp"], "end_day": e.get("end_day", e["source_timestamp"]),
             "evidence_id": e.get("evidence_id"), "symptom": e.get("symptom", ""),
             "topic": symptom_topic(e.get("symptom", "")), "kind": "real_symptom"}
            for e in getattr(raw, "evidence_ledger", ()) or ()
            if e.get("source_type") == "patient_reported_symptom"]


def _episodes(schedule, topics, *, genuine=False, question_day=None):
    """First and last day of every episode reported under `topics`.

    A benign report describes its own day. A genuine one belongs to the patient's present illness,
    which lasts to the last genuine report of the same course and, when that course reaches the
    question day, is still there on it. An explicit `end_day` always holds.
    """
    days = sorted({int(e["day"]) for e in schedule if e.get("kind") == "real_symptom"}
                  | ({int(question_day)} if question_day is not None else set()))

    def last_day(e):
        last = int(e.get("end_day", e["day"]))
        if "end_day" not in e and e.get("kind") == "real_symptom":
            for day in days:
                if last < day <= last + COURSE_GAP_DAYS:
                    last = day
        return last

    return sorted({(int(e["day"]), last_day(e)) for e in schedule if e.get("topic") in topics
                   and (not genuine or e.get("kind") == "real_symptom")})


def _question_day(raw):
    return (getattr(raw, "prediction_context", None) or {}).get("prediction_time_T")


def _source_texts(raw):
    """Evidence id -> the canonical source phrase of a complaint, never the rendered language."""
    from haenv.i18n.identity import source
    return {e.get("evidence_id"): source(e.get("symptom", "")) for e in getattr(raw, "evidence_ledger", ()) or ()}


def fever_days(raw, schedule=None):
    """The symptom schedule's fever days, including the registered URI fever topic."""
    texts = _source_texts(raw)
    schedule = _schedule(raw) if schedule is None else schedule
    # URI is shared by febrile and cough-only complaints: a cough-only episode is no fever.
    rows = [e for e in schedule if e.get("topic") == "low_grade_fever"
            or e.get("topic") == "acute_uri" and any(
                w in str(texts.get(e.get("evidence_id"), e.get("symptom", "")))
                for w in ("发热", "低热", "发烧", "低烧", "高烧"))]
    others = [e for e in schedule if e not in rows]
    return _episodes(rows + [{**e, "topic": None} for e in others], {"low_grade_fever", "acute_uri"},
                     question_day=_question_day(raw))


def _components(raw):
    from haenv.m2.core import components
    return components(((getattr(raw, "adjudication", None) or {}).get("ddx") or {}).get("spec_id", ""))


def hf_episodes(raw, schedule=None):
    """Dyspnoea/oedema episodes only in a case with heart failure."""
    lp = getattr(raw, "latent_premise", None) or {}
    pb = lp.get("patient_basics") or {}
    known = set((getattr(raw, "user_profile", None) or {}).get("known_conditions") or ())
    known.update(pb.get("comorbidities") or ())
    known.add(pb.get("disease"))
    if "HD-UNI-07" not in _components(raw) and "heart_failure" not in known:
        return []
    return _episodes(_schedule(raw) if schedule is None else schedule,
                     {"exertional_limitation", "nocturnal_awakening"}, genuine=True, question_day=_question_day(raw))


def _applied(name):
    """The weight row of a registered event, `{}` when the event or the row is switched off."""
    row = (effects().get("events") or {}).get(name) or {}
    weight = row.get("weight") or {}
    return weight if weight and row.get("applied", True) and weight.get("applied", True) else {}


def _draw(cid, name, bounds, day):
    lo, hi = bounds
    return lo + (hi - lo) * unit(str(cid), f"truth-{name}-weight", day)


def weight_courses(raw, schedule=None):
    """The weight an illness takes away and the change the patient reports, up to the question day.

    A course is a line through its `points` ([day, kilograms against the course without it]),
    flat before the first and after the last. The first day of the record keeps its weight.
    """
    T = _question_day(raw)
    schedule = _schedule(raw) if schedule is None else schedule
    genuine = [e for e in schedule if e.get("kind") == "real_symptom" and T is not None and int(e["day"]) <= T]
    if weight_protected(raw) or not genuine:
        return []
    out = []
    row = _applied("dehydration")
    readings = [q["value"] for q in (raw.longitudinal_data or {}).get("weight") or () if q["ts"] <= T]
    if row and readings and "HD-UNI-09" in _components(raw):
        first = max(min(int(e["day"]) for e in genuine) - 1, T - row["within_days"])
        lost = readings[-1] * _draw(raw.case_id, "dehydration", row["loss_fraction_range"], first)
        out.append({"event": "dehydration", "points": [[first, 0.0], [T, -lost]], "source": row["source"]})
    row = _applied("reported_weight_change")
    if row:
        from haenv.world.observations.events_text import reported_weight
        texts, courses = _source_texts(raw), []
        for e in genuine:
            change = reported_weight(texts.get(e.get("evidence_id"), e.get("symptom", "")))
            if change is None:
                continue
            # A named amount is complete when it is reported; "I have been gaining weight" goes on.
            end, kg, source = ((T, _draw(raw.case_id, "gain", row["gain_kg_range"], int(e["day"])), row["source"])
                               if change == "gain" else (int(e["day"]), float(change), "SYMPTOM_TEXT"))
            start = max(0, end - row["span_days"])
            courses.append({"event": "reported_weight_change", "source": source,
                            "points": [[start, 0.0], [end, kg * (end - start) / row["span_days"]]]})
        out += sorted(courses, key=lambda c: -abs(c["points"][-1][1]))[:1]      # several reports, one change
    return out


def weight_protected(raw):
    """A weight-label case must keep every forbidden gold signal unchanged."""
    from haenv.world.clinical.drug_effects import FORBIDDEN
    from haenv.resources.registry import GOLD_EVIDENCE
    adj = getattr(raw, "adjudication", None) or {}
    # Diagnosis/triage tasks do not grade the weight outcome. All other packs are protected,
    # even when their driver happens to use a different auxiliary evidence stream.
    diagnosis = bool(adj.get("ddx"))
    driver = adj.get("driver")
    signal = (GOLD_EVIDENCE.get(driver) or {}).get("signal")
    return not diagnosis or signal in FORBIDDEN


def make_plan(cid, *, baseline_temp, fever=(), hf=(), courses=(), medication=None, protect_weight=False):
    """Snapshot the registered parameters and medication timeline, without reading a switch."""
    doc = effects()
    events = doc.get("events") or {}
    out = {"baseline_temp": baseline_temp, "fever": [], "hf": [], "weight_courses": list(courses), "drug_vitals": [],
           "fever_effect": copy.deepcopy(events.get("fever") or {})}
    row = events.get("fever") or {}
    if row.get("body_temp") and row.get("applied", True) and row["body_temp"].get("applied", True):
        for start, end in fever:
            out["fever"].append({"start": start, "end": end, **copy.deepcopy(row)})
    row = events.get("hf_decompensation") or {}
    weight = row.get("weight") or {}
    if weight and row.get("applied", True) and weight.get("applied", True) and not protect_weight:
        lo, hi = weight["gain_kg_range"]
        for start, end in hf:
            out["hf"].append({"start": start, "end": end,
                              "gain_kg": lo + (hi - lo) * unit(str(cid), "truth-hf-weight", start),
                              **copy.deepcopy(weight)})
    wm = medication or {}
    seen = set()
    for med in [wm.get("primary"), *(wm.get("concurrent") or ())]:
        if not med or med.get("drug") in seen:
            continue
        drug = med.get("drug")
        seen.add(drug)
        row = (doc.get("drug_vitals") or {}).get(drug) or {}
        if row and row.get("applied", True):
            out["drug_vitals"].append({"drug": drug, "effects": copy.deepcopy(row),
                                       "dose_timeline": copy.deepcopy(med.get("dose_timeline") or [])})
    return out


def prepare(raw, schedule, *, baseline_temp):
    """Store event truth after the complaint schedule has been finalized (generation only)."""
    lp = raw.latent_premise
    plan = lp.setdefault("truth", {"version": 1, "observables": {}, "constraints": {}})
    event_plan = make_plan(raw.case_id, baseline_temp=baseline_temp,
                          fever=fever_days(raw, schedule), hf=hf_episodes(raw, schedule),
                          courses=weight_courses(raw, schedule), medication=lp.get("world_medication"), protect_weight=weight_protected(raw))
    plan["events"] = event_plan
    # The p2 renderer receives this existing plan object, rather than the raw case. Keep its
    # event reference here as well so it can use the same saved parameters without a global cache.
    from haenv.contracts.external_gold import SLOT
    p2 = (((lp.get("meta") or {}).get(SLOT) or {}).get("p2"))
    if isinstance(p2, dict):
        p2["event_truth"] = event_plan
    return event_plan


def event_plan_of(raw):
    return (plan_of(raw) or {}).get("events")


def stream_range(plan, sig, day, hard_range, tol):
    """Union the ordinary range with its sourced event shift and existing noise envelope.

    Saved plans exist only for coupled cases. Queries never consult configuration or
    today's effect registry; inactive or unsourced rows cannot extend a bound.
    """
    lo, hi = hard_range
    if not plan or sig not in ("body_temp", "resting_hr"):
        return lo, hi
    fever = [e for e in plan.get("fever", ()) if e.get("applied", True)
             and e["start"] <= day <= e["end"]
             and (e.get("body_temp") or {}).get("source")
             and e["body_temp"].get("applied", True)]
    if sig == "resting_hr":
        fever = [e for e in fever if (e.get(sig) or {}).get("source")
                 and e[sig].get("applied", True)]
    if not fever:
        return lo, hi
    delta = increment({**plan, "fever": fever}, sig, day)
    if not delta:
        return lo, hi
    return min(lo, lo + delta - tol), max(hi, hi + delta + tol)


def increment(plan, sig, day):
    """Truth increment on a day; overlapping reports describe one event, not additive fever."""
    if not plan:
        return 0.0
    active = [e for e in plan["fever"] if e["start"] <= day <= e["end"]
              and e.get("applied", True) and e["body_temp"].get("applied", True)]
    if active and sig in ("body_temp", "resting_hr"):
        e = max(active, key=lambda e: e["body_temp"]["level_c"])
        delta = e["body_temp"]["level_c"] - plan["baseline_temp"]
        hr = e.get("resting_hr") or {}
        return delta if sig == "body_temp" else delta * hr.get("per_degree_c", 0) if hr.get("applied", True) else 0.0
    return event_weight_shift(plan, day) if sig == "weight" else 0.0


def drug_vitals(plan, sig, day):
    """A dose step on its own date; no HR kinetics is available in the verified label."""
    from haenv.world.clinical.med_course import dose_at
    total = 0.0
    for med in (plan or {}).get("drug_vitals", ()):
        row = med["effects"].get(sig) or {}
        if not row.get("applied", True):
            continue
        table = row.get("drug_effect_bpm_by_dose_mg") or {}
        dose = dose_at(med["dose_timeline"], day)
        # Only the verified doses have an effect; do not extrapolate a dose response.
        total += float(next((v for k, v in table.items() if float(k) == dose), 0))
    return total


def apply_streams(raw):
    """Add event truth before the existing measurement-noise layer, preserving timestamps."""
    plan = event_plan_of(raw)
    if not plan:
        return
    for sig in ("body_temp", "resting_hr", "weight"):
        for point in (raw.longitudinal_data or {}).get(sig) or ():
            point["value"] += increment(plan, sig, point["ts"]) + drug_vitals(plan, sig, point["ts"])


def replaced_kernel(topic, indicator):
    """Registered replacements plus the temperature target itself, which replaces its old kernel."""
    row = (effects().get("events") or {}).get("fever") or {}
    if not row or not row.get("applied", True):
        return False
    if not (row.get(indicator) or {}).get("applied", True):
        return False
    return ([topic, indicator] in row.get("replaces_kernels", ())
            or topic in ("low_grade_fever", "acute_uri") and indicator == "body_temp")
