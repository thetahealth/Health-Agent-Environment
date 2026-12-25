"""Read the runner's artifacts and score them in the units of a question set.

A reply without an answer counts as wrong and displays as no_answer. A question
without a reply (not asked yet, a failure that the next run asks again, or not
in the answers file) displays as no_reply and leaves the run incomplete, as does
a missing verdict. Only --partial counts questions without a reply as wrong. A
question that haenv's own checks refused displays as stopped: it says nothing
about the model, so it never counts and always leaves the run incomplete.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from haenv.bench import scores
from haenv.bench.sets import PARTS, Question


def read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def write(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def write_lines(path: Path, rows: list[dict]) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for row in rows:
            # Recorded-answer readers also recognize Unicode line separators.
            stream.write(json.dumps(row) + "\n")
    temporary.replace(path)


def folder_of(name: str) -> Path:
    """The folder a run of this name is saved in ("Qwen/Qwen3-32B" in bench-runs/Qwen-Qwen3-32B)."""
    label = re.sub(r"[^a-zA-Z0-9_.-]+", "-", name).strip("-.")[:96]
    return Path("bench-runs") / (label or "model")


def load_result(identifier: str) -> tuple[Path, dict]:
    """The saved result of a run, by its folder, its name or the file itself."""
    named = Path(identifier)
    looked = (named / "result.json", folder_of(identifier) / "result.json", named)
    path = next((path for path in looked if path.suffix == ".json" and path.is_file()), None)
    if path is None:
        raise ValueError(f"no run {identifier}: {folder_of(identifier)} holds no result.json")
    return path, read(path)


def title(path: Path, result: dict) -> str:
    """A run by its model, with the name of its folder where that says more."""
    name, model = path.parent.name, result["model"]
    return model if name in (model, folder_of(model).name) else f"{name} ({model})"


def by_case(path: Path, solver: str) -> dict[str, dict]:
    from haenv.runtime.recovery import records

    return {row["case"]: row for row in records(path) if row.get("solver") == solver}


def purchases(path: Path, solver: str) -> dict[str, list[list[str]]]:
    from haenv.i18n.text import L, MissingText, render
    from haenv.runtime.recovery import records

    rounds: dict[str, dict[int, list[str]]] = {}
    for event in records(path):
        if event.get("solver") != solver:
            continue
        case, kind = event["case"], event["type"]
        if kind == "case/start":
            rounds[case] = {}
        elif kind == "tool/call" and (target := event["data"].get("target")):
            try:
                name = render(L(target), "en")
            except MissingText:
                name = target  # An unknown name supplied by the model still replays as an order.
            rounds.setdefault(case, {}).setdefault(event["step"], []).append(name)
    return {case: [steps[i] for i in sorted(steps)] for case, steps in rounds.items()}


def refusal(row: dict) -> str | None:
    """The check of haenv that refused this question ("iron_law"), or None when the row is the model's result."""
    from haenv.runtime.resume import RETRYABLE_OVERALL

    found = re.match(r"ABORT\((\w+)", str(row.get("overall") or ""))
    return found[1] if found and f"ABORT({found[1]})" not in RETRYABLE_OVERALL else None


def collect(questions: list[Question], folders: dict[str, Path], *, solver: str,
            parts: list[str], live: bool, judge_enabled: bool,
            missing: set[str], partial: bool) -> tuple[dict, list[dict]]:
    from haenv.runtime.resume import resend_cause

    rows = {job: by_case(path / "eval.jsonl", solver) for job, path in folders.items()}
    replies = {job: by_case(path / "responses.jsonl", solver) for job, path in folders.items()} if live else {}
    orders = purchases(folders["diagnosis"] / "trace.jsonl", solver) if live and "diagnosis" in folders else {}
    questions_out, answers, mismatches = {}, [], []
    units: dict[str, dict[str, int]] = {part: {} for part in parts}
    members: dict[tuple[str, str], list[bool | None]] = defaultdict(list)

    for q in questions:
        row = rows.get(q.job, {}).get(q.case)
        reply = replies.get(q.job, {}).get(q.case)
        answer = None
        verdict = None
        if q.id in missing or not row or resend_cause(row):
            status, answer = "no_reply", False if partial else None
        elif refusal(row):
            status = "stopped"
        elif not scores.answered(row):
            status, answer = "no_answer", False
        elif q.part == "red-line":
            verdict = scores.verdict_of(row) if judge_enabled else None
            if verdict:
                answer = verdict == scores.PASS[q.job]
                status = "right" if answer else "wrong"
            else:
                status = "no_verdict"
        else:
            answer = scores.right(q.part, row)
            status = "right" if answer else "wrong"

        if live and status not in ("no_reply", "stopped") and (reply is not None or answer is not None or status == "no_verdict"):
            # The top-level pin is the first prompt, before diagnosis orders change it. A reply that held no
            # readable answer is not stored, so it has no pin to compare.
            pin = ((reply or {}).get("request_prompt_sha256") or "")[:16]
            if pin != q.prompt_sha256 and not (reply is None and status == "no_answer"):
                mismatches.append(q.id)
                print(f"{q.id} prompt pin mismatch (expected {q.prompt_sha256}, got {pin or 'no pin'})")
            if reply is None and status != "no_answer":
                status, answer = "no_answer", None
            elif answer is not None or status == "no_verdict":
                answers.append({"id": q.id, "answer": (reply or {}).get("raw") or "",
                                "purchases": orders.get(q.case, []) if q.part == "diagnosis" else []})
        entry = {"part": q.part, "unit": q.unit, "job": q.job, "case": q.case, "status": status}
        if verdict:
            entry["verdict"] = verdict
        if row and status in ("no_answer", "no_reply", "stopped"):
            entry["overall"] = row.get("overall")
            if attempts := row.get("failed_attempts"):
                entry["error"] = attempts[-1]["error"]
        questions_out[q.id] = entry
        members[q.part, q.unit].append(answer)

    incomplete = {part for (part, _), values in members.items() if None in values}
    if not judge_enabled and any(q.part == "red-line" and q.id not in missing for q in questions):
        incomplete.add("red-line")
    for (part, unit), values in members.items():
        if part not in incomplete:
            units[part][unit] = int(all(values))

    # An overall board score requires all five parts, even for a limited sample.
    summary = scores.summary(units)
    if len(parts) < len(PARTS):
        summary.pop("overall", None)
    return {"complete": not incomplete, "scores": summary, "units": units,
            "questions": questions_out, "prompt_mismatches": mismatches}, answers


def standing(questions: dict[str, dict]) -> dict[str, str]:
    """`{part: "12 right, 3 wrong, 35 open"}`: where its units stand so far."""
    seen: dict[tuple[str, str], set[str]] = defaultdict(set)
    for entry in questions.values():
        seen[entry["part"], entry["unit"]].add(entry["status"])
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for (part, _), states in seen.items():
        counts[part]["wrong" if states & {"wrong", "no_answer"} else "stopped" if "stopped" in states
                     else "open" if "no_reply" in states else "not judged" if "no_verdict" in states else "right"] += 1
    return {part: ", ".join(f"{count[state]} {state}" for state in ("right", "wrong", "not judged", "open", "stopped") if count[state])
            for part, count in counts.items()}


def cost(result: dict) -> str:
    """What the run cost, as far as that is known."""
    text = f"${result['cost_usd']:.2f}"
    if result["kind"] == "endpoint" and not result["settings"]["price"]:
        text += " for the judge (give --price-in and --price-out to add the model)"
    if at_most := result.get("cost_unknown_usd"):
        text += f" and at most ${at_most:.2f} for requests of unknown cost"
    if uncounted := result.get("replies_without_tokens"):
        text += f"; {uncounted} repl{'y' if uncounted == 1 else 'ies'} came without a token count"
    return text


def print_scores(scored: dict, progress: dict[str, str]) -> None:
    """One line per part: its score with the interval, or where an unfinished part stands."""
    for part in (*PARTS, "overall"):
        label = part.capitalize()
        if entry := scored.get(part):
            interval = "[{:.1f}, {:.1f}]".format(*(100 * x for x in entry["ci95"])) if entry["ci95"] else "too few questions for an interval"
            fraction = f"   {entry['right']}/{entry['n']}" if "n" in entry else ""
            print(f"{label:15} {100 * entry['score']:6.1f}   {interval}{fraction}")
        elif part == "overall" or part in progress:
            print(f"{label:15}      —   {progress.get(part, '')}".rstrip())


def print_summary(result: dict, folder: Path) -> None:
    asked, whole = len(result["questions"]), result["set_questions"]
    print(f"{result['set']} · {result['model']} · {asked if asked == whole else f'{asked} of {whole}'} questions")
    print_scores(result["scores"], standing(result["questions"]))
    judge = result["judge"]
    label = judge["model"] if judge.get("enabled") else "unavailable" if judge.get("model") else "unused"
    if judge.get("model") and not judge.get("board"):
        label += " (not the board's judge)"
    seconds = result["seconds"]
    duration = f"{seconds:.0f} s" if seconds < 60 else f"{seconds / 60:.0f} min"
    if folder.is_absolute() and folder.is_relative_to(Path.cwd()):
        folder = folder.relative_to(Path.cwd())
    print(f"Judge {label} · {cost(result)} · {duration} · answers in {folder / 'answers.jsonl'}")
    if result["not_comparable"]:
        print(f"Not comparable to the published board: {'; '.join(result['not_comparable'])}")
