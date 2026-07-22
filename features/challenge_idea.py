"""Feature 1: Challenge My Idea."""

from agents.scientific_analyst import analyze
from agents.critical_reviewer import review
from evidence.engine import run_evidence_engine
from llm import call_agent

CHALLENGE_PROMPT = """You are running CHALLENGE MY IDEA mode.

Using the analyst decomposition and critical review below, output EXACTLY:

## Evidence supporting
Bullet points with [n] citations.

## Evidence against
Bullet points with [n] citations.

## Unknown
What is not yet established?

## Decisive experiment
One study that would settle this: design, controls, endpoint, success criteria.

No cheerleading. No false balance if evidence is one-sided.
"""


def challenge_idea(claim: str, search_query: str | None = None) -> tuple[str, list[dict]]:
    analyst = analyze(claim)
    bundle = run_evidence_engine(claim, analyst, search_query=search_query, per_source=2)
    reviewer = review(claim, analyst, bundle["papers"], bundle["chunks"])
    analysis = call_agent(
        CHALLENGE_PROMPT,
        f"CLAIM:\n{claim}\n\nANALYST:\n{analyst}\n\nREVIEWER:\n{reviewer}",
        max_tokens=1400,
    )
    return analysis, bundle["papers"]
