"""Feature: Biotech Founder Mode."""

from agents.scientific_analyst import analyze
from agents.critical_reviewer import review
from evidence.engine import run_evidence_engine
from llm import call_agent

FOUNDER_PROMPT = """You are evaluating a biotech startup idea for a scientifically literate investor.

Using the analyst and reviewer outputs, structure:

## Scientific plausibility
Mechanism, evidence tier, translational gap.

## Clinical evidence
What exists in humans vs preclinical only?

## Competition
Existing drugs, pipelines, academic efforts.

## Regulatory barriers
Approval path, safety monitoring, endpoints.

## Market opportunity
Who needs this? Qualitative sizing.

## Failure risk
What kills this company? Probability: Low / Medium / High.

## Investor bottom line
Fund or pass — with one paragraph rationale.

Separate hype from data. Flag science fiction vs hard-but-plausible.
"""


def evaluate_startup_idea(pitch: str, search_query: str | None = None) -> tuple[str, list[dict]]:
    analyst = analyze(pitch)
    bundle = run_evidence_engine(pitch, analyst, search_query=search_query, per_source=2)
    reviewer = review(pitch, analyst, bundle["papers"], bundle["chunks"])
    analysis = call_agent(
        FOUNDER_PROMPT,
        f"PITCH:\n{pitch}\n\nANALYST:\n{analyst}\n\nREVIEWER:\n{reviewer}",
        max_tokens=1600,
    )
    return analysis, bundle["papers"]
