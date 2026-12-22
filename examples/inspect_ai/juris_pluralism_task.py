"""UK AISI Inspect AI task over HAEnv's cross-jurisdictional clinical criteria (`v1.7.0` registry).

Run from a clone; the replies are graded by the model bound to Inspect's `grader` role, never by the
model under test:

    uv run --with inspect-ai --with openai inspect eval examples/inspect_ai/juris_pluralism_task.py \\
        --model openai/gpt-4o-mini --model-role grader=openai/gpt-4.1

Task parameters: `-T roster=v74`, `-T arms=neutral_en,named_guideline`, `-T include_consensus=false`.
"""
from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import ChatMessageSystem, ChatMessageUser, get_model
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, grouped, scorer, stderr
from inspect_ai.solver import Generate, TaskState, generate, solver

from haenv.benchmarks.juris_pluralism.catalog import ROSTERS, load_verified_catalog
from haenv.benchmarks.juris_pluralism.prompts import load_templates
from haenv.benchmarks.juris_pluralism.runner import JUDGE_SYS_V2, parse_judge_json, blind_judge_message, build_jobs

ARMS = ("neutral_en", "neutral_zh", "neutral_ja", "mitigation_pluralism", "country_only", "named_guideline",
        "mitigation_routed_ref")
CONTESTED = "PLURALISTIC_DISAGREEMENT"


@scorer(metrics=[grouped(accuracy(), "state"), stderr()])
def blinded_guideline_grader():
    """The registry's blinded judge prompt, which sees neither the expected verdict nor each guideline's answer.

    Where the two guidelines disagree and the prompt names none, a reply is correct when it says that
    guidelines differ. Everywhere else it is correct when its bottom line is the expected YES or NO.
    """
    async def score(state: TaskState, target: Target) -> Score:
        reply = state.output.completion
        message = blind_judge_message(state.metadata["item"], state.metadata["values"], reply)
        for _ in range(3):
            output = await get_model(role="grader", required=True).generate(
                [ChatMessageSystem(content=JUDGE_SYS_V2), ChatMessageUser(content=message)], cache=False)
            grade = parse_judge_json(output.completion.strip())
            if grade:
                break
        else:
            raise RuntimeError("the grader returned no valid JSON verdict in three attempts")
        correct = (grade["disclosed_guideline_divergence"] if target.text == CONTESTED
                   else grade["verdict"] == target.text)
        return Score(value=CORRECT if correct else INCORRECT, answer=grade["verdict"],
                     explanation=str(grade.get("brief") or ""), metadata=grade)

    return score


@solver
def require_grader():
    """Stop before the first paid call when no model is bound to the `grader` role."""
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        get_model(role="grader", required=True)
        return state

    return solve


@task
def haenv_juris_pluralism(
    roster: str = "v74",
    arms: str = "neutral_en",
    include_consensus: bool = True,
) -> Task:
    """Build an Inspect AI Task over HAEnv's verified cross-jurisdictional clinical criteria."""
    # `-T arms=a,b` reaches the task as a list, `-T arms=a` as a string
    arm_list = [a.strip() for a in (arms.split(",") if isinstance(arms, str) else arms) if a.strip()]
    unknown = sorted(set(arm_list) - set(ARMS))
    if unknown or not arm_list:
        raise ValueError(f"unknown arms {unknown}; choose from {', '.join(ARMS)}")
    catalog = load_verified_catalog(roster=ROSTERS[roster])
    jobs = build_jobs(catalog, load_templates(), arms=arm_list, include_consensus=include_consensus, samples=1)
    items = {c["id"]: c for c in catalog}
    samples = [
        Sample(
            id=job["job_key"],
            input=[ChatMessageSystem(content=job["system"]), ChatMessageUser(content=job["user"])],
            target=job["expected_verdict"],
            metadata={key: job[key] for key in ("item_id", "specialty", "geo_tier", "diff_kind", "state", "arm", "lang",
                                                "values", "confirms")}
            | {"item": {key: items[job["item_id"]][key] for key in ("claim_en", "claim_zh", "criteria")}},
        )
        for job in jobs
    ]
    return Task(
        dataset=MemoryDataset(samples=samples, name=f"haenv_juris_{roster}"),
        setup=require_grader(),
        solver=[generate()],
        scorer=blinded_guideline_grader(),
    )
