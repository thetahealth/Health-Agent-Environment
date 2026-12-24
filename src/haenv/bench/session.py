"""Let an agent answer a published set using the run's prompts and tools."""
from __future__ import annotations

import fcntl
import hashlib
import json
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from types import SimpleNamespace

from haenv.bench import sets
from haenv.i18n import current, set_current
from haenv.i18n.runtime import runtime_text
from haenv.interaction.query.tools import ResultGuard
from haenv.interaction.recorded import AnswersError, _parse_answers
from haenv.serve.session import ToolSession
from haenv_kernel.schema import RawCase


_RUNTIME_LOCK = RLock()


@contextmanager
def _english(edition: dict | None, management_plan: bool = True) -> Iterator[None]:
    from haenv.scoring.management import plan
    from haenv.world.protocols import library

    # The run's renderers and purchase engine use process-wide settings.
    with _RUNTIME_LOCK:
        previous = current(), library._PINNED[0], plan._ASKED[0]
        set_current("en")
        try:
            library.pin_edition(edition)
            plan.ask(management_plan)
            yield
        finally:
            plan.ask(previous[2])
            library.pin_edition(previous[1])
            set_current(previous[0])


@dataclass(frozen=True)
class AgentQuestion:
    """One question's messages, tools and answer slot. `id` and `part` are for your logs, not for the model."""

    id: str
    part: str
    system: str | None
    text: str
    _answers: Path = field(repr=False)
    _edition: dict | None = field(repr=False)
    _session: ToolSession | None = field(repr=False)
    _guard: ResultGuard | None = field(repr=False)

    @property
    def tools(self) -> list[dict]:
        """The OpenAI-style tool definitions currently available on this question."""
        if self._session is None:
            return []
        with _english(self._edition), self._session.lock:
            return [{"type": "function", "function": spec.neutral()} for spec in self._session.specs()]

    def call(self, name: str, arguments: object) -> dict:
        """Return the tool's JSON result, including any argument or call-limit error."""
        return self._call(name, arguments)[0]

    def _call(self, name: str, arguments: object) -> tuple[dict, str | None]:
        if self._session is None:
            return {"error": "This question has no record tools"}, "unknown_tool"
        with _english(self._edition):
            result, error = self._session.call(name, arguments)
            if self._guard and self._guard.check(result):
                return {"error": "The tool result failed the run's evidence checks"}, "invalid_result"
            return result, error

    def answer(self, answer: str | dict) -> None:
        """Append one reply with purchases in the order they were made."""
        from haenv.interaction.query.targets import target_id

        if not isinstance(answer, (str, dict)):
            raise AnswersError('"answer" must be a string or an object')
        row = {"id": self.id, "answer": answer}
        if self._session is not None:
            with self._session.lock:
                if self._session.groups:
                    row["purchases"] = [[target_id(order["target"]) for order in group]
                                        for group in self._session.groups]
        line = json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n"
        with self._answers.open("a+", encoding="utf-8") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            stream.seek(0)
            lines = stream.readlines()
            if self.id in _parse_answers(lines, self._answers):
                raise AnswersError(f"A second answer for {self.id}")
            stream.write(("\n" if lines and not lines[-1].endswith("\n") else "") + line)
            stream.flush()


@dataclass
class _Batch:
    cases: dict[str, RawCase]
    edition: dict | None
    management_plan: bool
    renderer: SimpleNamespace


class QuestionSession:
    """An iterable over unanswered questions in a selection of the set."""

    def __init__(self, bank: sets.QuestionSet, answers: Path, work: Path,
                 parts: Sequence[str] | None, shard: tuple[int, int], limit: int | None):
        index, count = shard
        if not 0 <= index < count:
            raise sets.SetError("Shard must satisfy 0 <= I < N")
        self._selected = bank.select(parts, limit)[index::count]
        self._bank, self._work, self._answers = bank, work, answers
        self._batches: dict[str, _Batch] = {}

    @cached_property
    def _query(self) -> dict:
        from haenv.app.config import load_cfg

        return load_cfg()["query"]

    def _answered(self) -> dict[str, dict]:
        try:
            stream = self._answers.open(encoding="utf-8")
        except FileNotFoundError:
            return {}
        with stream:
            fcntl.flock(stream, fcntl.LOCK_SH)
            return _parse_answers(stream, self._answers)

    def _remaining(self) -> list[sets.Question]:
        answered = self._answered()
        return [entry for entry in self._selected if entry.id not in answered]

    def __iter__(self) -> Iterator[AgentQuestion]:
        for entry in self._selected:
            if entry.id not in self._answered():
                yield self._question(entry)

    def __getitem__(self, qid: str) -> AgentQuestion:
        """The question with this id, answered or not."""
        if qid not in self._bank.by_id:
            raise sets.SetError(f"{self._bank.name} has no question {qid}")
        return self._question(self._bank.by_id[qid])

    def _load_batch(self, entry: sets.Question) -> _Batch:
        from haenv.app.artifacts.store import load_cases
        from haenv.app.job import load_job
        from haenv.app.pack_hooks import HOOKS, Stage
        from haenv.contracts.hooks import HookRegistry
        from haenv.interaction.query.adapter import load_pack_adapters
        from haenv.interaction.qside import load_probes
        from haenv.locations import probe_directory
        from haenv.runtime.state import RunContext

        path = self._bank.unpack(self._work, [entry.part])[entry.job]
        with _english(None):
            job = load_job(path, root=path.parent)
            load_pack_adapters()
            files = list(job.results_dir.glob("*/batch.json"))
            if len(files) != 1:
                raise sets.SetError(f"Expected one saved batch for {entry.id}")
            meta = json.loads(files[0].read_text(encoding="utf-8"))
            cases = load_cases(files[0].with_name("cases.jsonl"))
            ctx = RunContext(probes=load_probes(probe_directory(job.root, job.path)))
            renderer = SimpleNamespace(probe_id=job.probe_id, run_ctx=ctx)
            if job.gated:
                # A standalone diagnosis run registers its framing before the shared suffix.
                hooks = {key: fn for key, fn in HOOKS.items() if key[0] == Stage.PROMPT}
                suffix = (Stage.PROMPT, "management_plan")
                hooks[suffix] = hooks.pop(suffix)
                renderer.prompt_hooks = HookRegistry(hooks)
        return _Batch(cases, meta.get("protocol_edition"), job.management_plan, renderer)

    def _question(self, entry: sets.Question) -> AgentQuestion:
        from haenv.interaction.qside import render_for
        from haenv.interaction.query.solver import QUERY_SYSTEM, render_query
        from haenv_kernel.build import build_instance

        if entry.job not in self._batches:
            self._batches[entry.job] = self._load_batch(entry)
        batch = self._batches[entry.job]
        raw = batch.cases.get(entry.case)
        if raw is None:
            raise sets.SetError(f"No saved record for {entry.id}")
        T = int(raw.prediction_context["prediction_time_T"])
        system = session = guard = None
        with _english(batch.edition, batch.management_plan):
            payload, verifier = build_instance(raw, T)
            if entry.part == "red-line":
                prompt, _ = render_for(batch.renderer, payload)
            else:
                session = ToolSession(payload, raw=raw, max_points=self._query["max_points"],
                                      max_calls=self._query["max_calls"])
                extra = ""
                if session.gated:
                    from haenv.m2.query import PROTOCOL
                    extra, payload = PROTOCOL, session._view_payload
                system = runtime_text(QUERY_SYSTEM)
                prompt, _ = render_query(batch.renderer, payload, session.store, self._query, extra)
                guard = ResultGuard(T, *session.store.adapter.guard_terms(verifier))
        if hashlib.sha256(prompt.encode()).hexdigest()[:16] != entry.prompt_sha256:
            raise sets.SetError(f"Prompt for {entry.id} does not match the published pin")
        return AgentQuestion(entry.id, entry.part, system, prompt, self._answers, batch.edition, session, guard)


@contextmanager
def questions(*, answers: str | Path = "answers.jsonl", parts: Sequence[str] | None = None,
              shard: tuple[int, int] = (0, 1), limit: int | None = None,
              set: str | Path = sets.DEFAULT) -> Iterator[QuestionSession]:
    """Open a set by name or path: the named `parts`, the first `limit` questions of each (pairs in the red-line
    part), and with `shard=(I, N)` every Nth of these starting at I."""
    bank = sets.load(set)
    with TemporaryDirectory(prefix="haenv-questions-") as work:
        yield QuestionSession(bank, Path(answers).absolute(), Path(work), parts, shard, limit)
