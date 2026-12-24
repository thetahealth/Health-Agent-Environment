"""M2 in query mode: purchases from the priced menu inside the common tool loop.

M2 runs in the gated geometry: every stream but weight is behind the Gatekeeper, and tests and
streams are bought from a priced menu within a budget (`haenv/interaction/gated.py`). In query mode the same
loop runs (`haenv/interaction/query/gated.py`); this adapter adds the two purchase tools and says what the
question tells the model about them. The menu, the prices, the budget, the refusal past the budget,
billing by the menu's kind and the tool track are the gated geometry's, unchanged.

Decisive evidence (`key_lookups`): the key signals of the case's gold lines (`core.threads_of`, the
keys of the pack's own `m2_key_acquired`), seen when a purchase or a stream read returned the menu
item that carries them (`score._bought`).

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

from haenv.i18n.runtime import runtime_text
from haenv.i18n.text import L

from haenv.interaction.query import fhir
from haenv.interaction.query.adapter import KeyLookup
from haenv.interaction.query.adapter import QueryAdapter
from haenv.interaction.query.adapter import register

PROTOCOL = L("runtime.m2.query_protocol")


#: what the generator keeps on a result for scoring; no report prints it
UNPRINTED = ("finding", "finding_id", "details")
#: a laboratory's flag symbols as one set; any other symbol names the generator's reading and is not printed
FLAGS = {"H": "H", "↑": "H", "L": "L", "↓": "L", "N": "N", "NORMAL": "N", "POSITIVE": "POSITIVE", "NEGATIVE": "NEGATIVE"}


class M2Adapter(QueryAdapter):
    def profile_header(self, profile):
        return {k: v for k, v in profile.items() if k != "known_conditions"}

    def printed(self, row):
        """A result as its report prints it: name, value, unit, reference range, flag and the reporting
        physician's comment. The finding id and the generator's own reading stay in the case."""
        out = {k: v for k, v in row.items() if k not in UNPRINTED and k != "flag"}
        if row.get("flag") in FLAGS:
            out["flag"] = FLAGS[row["flag"]]
        if "name" in out:
            out["name"] = str(runtime_text(out["name"])).lstrip("*")
        details = row.get("details") or {}
        comment = details.get("report") or (details.get("specialist_assessment") or {}).get("interpretation")
        if comment:
            out["comment"] = comment
        if isinstance(out.get("observation"), list):
            out["observation"] = [self.printed(point) for point in out["observation"]]
        return out

    def owns(self, payload) -> bool:
        return False                          # M2 is asked through the gated bridge only

    def key_lookups(self, vp, store):
        import itertools
        from haenv.m2.core import threads_of
        from haenv.m2.evidence import paths_of
        from haenv.m2.score import _bought
        threads = threads_of(((getattr(vp, "adjudication", None) or {}).get("ddx")) or {})
        # A returned row does not name its finding (`printed`), so the store's own rows tell it; without a
        # store the rows come from a transcript recorded before 1.8, which does name it.
        reported = {} if store is None else {
            fhir.stream_id(name): {p.get("finding_id") for p in points} for name, points in store.streams.items()}
        archived = [] if store is None else [(row.get("finding"), row["day"], self.printed(row)["observation"])
            for row in store.section_rows("archived_laboratory_record") if row.get("observation")]
        def seen(k, r):
            where = r.get("_from")
            if k.startswith("archive:"):
                return where == "archived_laboratory_record" and bool(r.get("observation")) and (
                    r.get("finding") == k[8:] or (k[8:], r.get("day"), r["observation"]) in archived)
            return bool(where) and (k == r.get("finding_id") or k in reported.get(where, ()) or k in _bought([where]))
        # DNF -> CNF: profile() evaluates each lookup across all returned rows.
        # A clause can be satisfied by any member; every clause must be seen.
        clauses = set()
        for thread in threads:
            paths = paths_of(thread)
            if paths:
                candidates = {frozenset(p) for p in itertools.product(*paths)}
                clauses.update(p for p in candidates if not any(q < p for q in candidates))
        return [KeyLookup("|".join(sorted(p)), lambda _t, r, p=p: any(seen(k, r) for k in p))
                for p in sorted(clauses, key=lambda p: sorted(p))]

    def read_answer(self, sp) -> dict:
        """The constant differential baseline (`baselines.ConstantDdxSolver`): M2's answer is a diagnosis,
        which no rule reads off the record; the offline reader measures the purchase path, not the answer."""
        from haenv.world.generation.baselines import ConstantDdxSolver
        out = ConstantDdxSolver().solve(sp)
        return {"forecast": out.forecast, "drivers": out.drivers, "action": out.action,
                "data_quality": out.data_quality, "cited_evidence": out.cited_evidence, **(out._raw or {}),
                "differential": [{"rank": 1, "diagnosis": "多囊卵巢综合征"}]}     # `gated_minimal`'s constant

    def blind_answer(self, payload=None) -> dict:
        return self.read_answer(payload)


ADAPTER = register(M2Adapter(
    pack="m2", block="m2_frame", header_keys=("encounter_type", "today_date", "patient_quote"),
    not_patient_data=("text_source", "frame", "scene", "followed_indicator", "encounter_type", "today_date", "patient_quote"),
    fhir_types={"archived_laboratory_record": "DiagnosticReport", "followup_record": "Observation",
                "outpatient_laboratory_record": "Observation", "outpatient_encounter_record": "DocumentReference",
                "current_medications": "MedicationStatement", "medication_record": "MedicationRequest",
                "encounter_record": "DocumentReference", "prior_encounter_narrative": "DocumentReference"},
    sections={
        "outpatient_laboratory_record": ("labs", L("m2.section.labs")),
        "outpatient_encounter_record": ("notes", L("m2.section.notes")),
        "archived_laboratory_record": ("labs", L("m2.section.labs")),
        "followup_record": ("labs", L("m2.section.labs")),
        "prior_encounter_narrative": ("notes", L("m2.section.notes")),
        "encounter_record": ("notes", L("m2.section.notes")),
        "current_medications": ("meds", L("m2.section.med_reconciliation")),
        "medication_record": ("meds", L("m2.section.prescription")),
        "event_history_record": ("notes", L("m2.section.interview")),
        "laboratory_method_record": ("record", L("m2.section.lab_document")),
        "clinic_documents": ("record", L("m2.section.clinic_document")),
    }))
