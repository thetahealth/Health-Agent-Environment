"""Score answers that were collected outside the pipeline.

An agent with its own loop, or another framework, writes one JSON object per question to a JSON Lines file::

    {"id": "PT-1a2b", "answer": "<the final reply>", "purchases": [["cbc", "tsh"], ["ferritin"]]}

`answer` is the reply as the question asks for it: a string, or the JSON object itself. `purchases` is optional and
only read by the diagnosis pack: the items ordered, one list per ordering round, named as on the menu.

`haenv run JOB --answers FILE` puts these through the same row builder and judges as a model's replies. No model is
called. Only the questions with an answer are scored.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

import json
from pathlib import Path

from haenv_kernel.solver import Solver

from haenv.interaction.solve_guard import read_answer


class AnswersError(ValueError):
    """The answers file cannot be scored as it is."""


def load_answers(path: str | Path) -> dict[str, dict]:
    """`{question id: {"answer": text, "purchases": [[name, ...], ...]}}`; raises `AnswersError` with the line."""
    try:
        with Path(path).open(encoding="utf-8") as stream:
            out = _parse_answers(stream, Path(path))
    except (OSError, UnicodeDecodeError) as error:
        raise AnswersError(f"cannot read {path}: {error}") from None
    if not out:
        raise AnswersError(f"{path} has no answers")
    return out


def _parse_answers(lines, path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        where = f"{path}, line {number}"
        try:
            row = json.loads(line)
        except ValueError as error:
            raise AnswersError(f"{where}: not a JSON object ({error})") from None
        if not isinstance(row, dict) or not str(row.get("id") or "").strip():
            raise AnswersError(f'{where}: needs an "id"')
        answer = row.get("answer")
        if isinstance(answer, dict):
            answer = json.dumps(answer, ensure_ascii=False)
        if not isinstance(answer, str):
            raise AnswersError(f'{where}: "answer" must be a string or an object')
        purchases = row.get("purchases") or []
        if not isinstance(purchases, list) or not all(
                isinstance(r, list) and all(isinstance(t, str) for t in r) for r in purchases):
            raise AnswersError(f'{where}: "purchases" must be a list of lists of names, one list per ordering round')
        key = str(row["id"])
        if key in out:
            raise AnswersError(f"{where}: a second answer for {key}")
        out[key] = {"answer": answer, "purchases": [r for r in purchases if r]}
    return out


class RecordedSolver(Solver):
    """Gives back a recorded answer; in the diagnosis pack, first the recorded orders round by round."""

    #: No request is sent, so nothing is metered (`evaluate.run_eval`).
    recorded = True
    backend, model, max_tokens, retries = "offline", "recorded", None, 0

    def __init__(self, name: str, answers: dict[str, dict]):
        self.name, self.answers = name, answers
        self.order_rounds = 1 + max((len(a["purchases"]) for a in answers.values()), default=0)
        self._addresses: dict = {}

    def _orders(self, menu, names, *, first: bool) -> list[dict]:
        from haenv.interaction.query.gated import _order_addresses, order_query
        if first:                                             # the whole menu: later rounds list what is left of it
            self._addresses = _order_addresses(menu or [])
        return [query for name in names if (query := order_query(self._addresses, name))]

    def solve(self, payload):
        from haenv.runtime.solvers import _to_output
        record = self.answers.get(str(getattr(payload, "case_id", "")))
        if record is None:
            from haenv.world.generation.opaque_ids import real_case_id
            record = self.answers.get(real_case_id(getattr(payload, "case_id", ""))) or {"answer": "", "purchases": []}
        gc = getattr(self, "gated_context", None)
        turn = int(gc.get("round") or 1) - 1 if gc else 0
        text = record["answer"]
        # orders that spend the whole budget are still followed by the answer (`run_gated` stops there otherwise)
        self._gq = {"pending": bool(gc) and turn < len(record["purchases"])}
        if self._gq["pending"]:
            text = json.dumps({"queries": self._orders(gc.get("menu"), record["purchases"][turn], first=not turn), "commit": False},
                              ensure_ascii=False)
        try:
            data = read_answer(text, payload) if text.strip() else {}
        except Exception:                                             # noqa: BLE001 -- unparseable is a recorded outcome
            data = {}
        out = _to_output(data if isinstance(data, dict) else {}, payload)
        out._raw_text, out._prompt_mode = text, getattr(self, "prompt_mode", "default")
        return out
