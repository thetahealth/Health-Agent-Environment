"""Serving a saved payload uses the hospital catalog it was built with."""
import json

from haenv.serve.session import load_question
from haenv.world.protocols import library


def test_load_question_pins_edition_before_building_record_store(tmp_path, monkeypatch):
    recorded = {"difficulty_r2": True, "course_coupling": True}
    monkeypatch.setattr(library, "_PINNED", [dict.fromkeys(recorded, False)])
    (tmp_path / "batch.json").write_text(json.dumps({"language": "en", "protocol_edition": recorded}))
    payload = {"case_id": "opaque", "prediction_context": {"prediction_time_T": 0, "followup_p4": {
        "rules_delivery": "library", "protocol_library": "stored pointer"}}}
    (tmp_path / "payloads.jsonl").write_text(json.dumps({"case_id": "question-1", "sp": payload}) + "\n")
    try:
        session = load_question(tmp_path, "question-1")
        assert library.edition() == recorded
        pinned, error = session.call("get_protocol", {"name": "HP-461CC110"})
        assert not error and pinned["entry"]
        library.pin_edition(dict.fromkeys(recorded, False))
        unpinned = type(session)(session.payload).call("get_protocol", {"name": "HP-461CC110"})[0]
        assert unpinned["entry"] and pinned != unpinned
    finally:
        library.pin_edition(None)
