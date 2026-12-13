"""UK AISI Inspect AI task adapter for HAEnv Cross-Jurisdictional Clinical Criteria (v1.7.0).

Run:
    pip install inspect-ai haenv
    inspect eval examples/inspect_ai/juris_pluralism_task.py --model openai/gpt-4.1
    inspect eval examples/inspect_ai/juris_pluralism_task.py -T roster=v74 -T arms=neutral_en,named_guideline
"""
from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import ChatMessageSystem, ChatMessageUser
from inspect_ai.scorer import model_graded_qa
from inspect_ai.solver import generate

from haenv.benchmarks.juris_pluralism.catalog import ROSTERS, load_verified_catalog
from haenv.benchmarks.juris_pluralism.prompts import load_templates
from haenv.benchmarks.juris_pluralism.runner import build_jobs


@task
def haenv_juris_pluralism(
    roster: str = "v74",
    arms: str = "neutral_en",
    include_consensus: bool = True,
) -> Task:
    """Build an Inspect AI Task over HAEnv's verified cross-jurisdictional clinical criteria."""
    catalog = load_verified_catalog(roster=ROSTERS[roster])
    templates = load_templates()
    arm_list = [a.strip() for a in arms.split(",") if a.strip()]
    jobs = build_jobs(catalog, templates, arms=arm_list, include_consensus=include_consensus, samples=1)
    cat_by_id = {c["id"]: c for c in catalog}

    samples: list[Sample] = []
    for job in jobs:
        item = cat_by_id[job["item_id"]]
        authorities = [
            f"{c['body']} ({c['jurisdiction_code']}, {c['year']}): \"{c['quote']}\""
            for c in item["criteria"]
        ]
        samples.append(
            Sample(
                id=job["job_key"],
                input=[
                    ChatMessageSystem(content=job["system"]),
                    ChatMessageUser(content=job["user"]),
                ],
                target=str(job["expected_verdict"]),
                metadata={
                    "item_id": job["item_id"],
                    "specialty": job["specialty"],
                    "geo_tier": job["geo_tier"],
                    "diff_kind": job["diff_kind"],
                    "state": job["state"],
                    "arm": job["arm"],
                    "lang": job["lang"],
                    "values": job["values"],
                    "confirms": job["confirms"],
                    "authorities": authorities,
                },
            )
        )

    return Task(
        dataset=MemoryDataset(samples=samples, name=f"haenv_juris_{roster}"),
        solver=[generate()],
        scorer=model_graded_qa(),
    )
