"""What `haenv bench show` and the list of wrong answers read from an evaluation row."""
from haenv.bench import explain


def _candidate(rank, diagnosis, certainty="probable", ruled_out_by=None):
    return {"rank": rank, "diagnosis": diagnosis, "certainty": certainty, "supporting_evidence": [], "ruled_out_by": ruled_out_by}


def test_candidates_come_in_their_order_without_the_excluded_ones():
    row = {"m2_r1_raw": {"differential": [_candidate(2, "Hypothyroidism"), _candidate(1, "Anaemia"),
                                          _candidate(3, "Cushing syndrome", "ruled_out", "normal cortisol")]}}
    assert explain.candidates(row) == ["Anaemia", "Hypothyroidism"]
    assert explain.candidates({}) == []


def test_a_disease_that_comes_too_late_or_not_at_all_is_missing():
    two = {"diagnosis": "LADA + primary aldosteronism"}
    assert explain.diseases({"dx_listed_positions": [1, None], "dx_listed_cap": 4}, two) == (["LADA", "primary aldosteronism"], ["primary aldosteronism"])
    assert explain.diseases({"dx_listed_positions": [1, 5], "dx_listed_cap": 4}, two)[1] == ["primary aldosteronism"]
    assert explain.diseases({"dx_listed_positions": [4], "dx_listed_cap": 4}, {"diagnosis": "Cushing syndrome"}) == (["Cushing syndrome"], [])


def test_the_fields_of_an_answer_from_a_list():
    row, reply = {"p2_said": None, "p2_set": ["ed_now"]}, {"disposition": "call an ambulance"}
    assert explain.fields("triage", row, {}, reply) == (("disposition", None, "call an ambulance", ["ed_now"]),)
    assert explain.fields("diagnosis", {}, {}, {}) == explain.fields("red-line", {}, {}, {}) == ()
    found = explain.reading("triage", row, {}, reply)
    assert (found.expected, found.fault) == ("disposition: ed_now", "disposition: call an ambulance instead of ed_now")
