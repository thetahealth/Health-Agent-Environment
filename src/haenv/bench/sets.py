"""The fixed question set of a published board: what it holds, whether it is intact, and a working copy to run.

A set is a folder with `manifest.json` and one archive per part. A part is one job, or two for the red-line part (the
danger arm and its matched control): a `job.yaml` and the saved batch `haenv run` answers it from. Question ids
(`q001` ...) are in one shuffled order over all parts, so an id tells an agent neither the part nor the arm.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import tarfile
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

DEFAULT = "board-1.8"
#: Parts in the order of the board.
PARTS = ("diagnosis", "triage", "medication", "lab-change", "red-line")


class SetError(ValueError):
    """The set is missing, damaged or was asked for something it does not hold."""


@dataclass(frozen=True)
class Question:
    id: str
    part: str
    #: the job of the part it runs in, and its id there
    job: str
    case: str
    #: what is scored: the question itself, or the pair of a danger question and its control
    unit: str
    #: sha256 (first 16) of the question as it is put to a model; `haenv run` records the full one (`request_prompt_sha256`)
    prompt_sha256: str


class QuestionSet:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        try:
            self.manifest = json.loads((self.path / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise SetError(f"{self.path} is not a question set: {error}") from None
        self.name = self.manifest["name"]
        self.parts = [p for p in PARTS if p in self.manifest["parts"]]

    @cached_property
    def questions(self) -> list[Question]:
        return [Question(**row) for row in self.manifest["questions"]]

    @cached_property
    def by_id(self) -> dict[str, Question]:
        return {q.id: q for q in self.questions}

    def jobs(self, parts=None) -> list[str]:
        """The jobs of the named parts (all by default), in board order."""
        return [job for part in self._chosen(parts) for job in self.manifest["parts"][part]["jobs"]]

    def select(self, parts=None, limit: int | None = None) -> list[Question]:
        """The questions of the named parts (all by default); with `limit`, of the first units of each part."""
        kept = {(part, unit) for part in self._chosen(parts)
                for unit in list(dict.fromkeys(q.unit for q in self.questions if q.part == part))[:limit]}
        return [q for q in self.questions if (q.part, q.unit) in kept]

    def units(self, part: str) -> list[str]:
        return sorted({q.unit for q in self.questions if q.part == part})

    def _chosen(self, parts) -> list[str]:
        unknown = sorted(set(parts or ()) - set(self.parts))
        if unknown:
            raise SetError(f"{self.name} has no part {', '.join(unknown)}; it has {', '.join(self.parts)}")
        return [p for p in self.parts if not parts or p in parts]

    def unpack(self, into: str | Path, parts=None) -> dict[str, Path]:
        """A working copy: `{job: its job.yaml}`. A job that is already there is kept, with its answers."""
        into, out = Path(into), {}
        for part in self._chosen(parts):
            entry = self.manifest["parts"][part]
            jobs = {job: into / job / "job.yaml" for job in entry["jobs"]}
            if not all(p.is_file() for p in jobs.values()):
                archive = self.path / entry["file"]
                data = archive.read_bytes() if archive.is_file() else b""
                if hashlib.sha256(data).hexdigest() != entry["sha256"]:
                    raise SetError(f"{archive} is missing or damaged (its sha256 is not the manifest's)")
                partial = into / f".{part}.partial"
                shutil.rmtree(partial, ignore_errors=True)
                partial.mkdir(parents=True)
                with tarfile.open(archive, "r:xz") as tar:
                    tar.extractall(partial, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
                for job in jobs:
                    if not (into / job).exists():
                        (partial / job).rename(into / job)
                shutil.rmtree(partial)
            out.update(jobs)
        return out


def available() -> list[str]:
    root = _root()
    return sorted(p.parent.name for p in root.glob("*/manifest.json")) if root.is_dir() else []


def load(name: str | Path = DEFAULT) -> QuestionSet:
    """A set by the name of a packaged one, or by the path of a folder."""
    packaged = _root() / str(name)
    if (packaged / "manifest.json").is_file():
        return QuestionSet(packaged)
    if (Path(name) / "manifest.json").is_file():
        return QuestionSet(name)
    raise SetError(f"no question set {name}; packaged sets: {', '.join(available()) or 'none'}")


def _root() -> Path:
    from haenv.locations import data_root
    return data_root() / "benchmarks" / "sets"
