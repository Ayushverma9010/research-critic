"""Feature: Research Roadmap Generator."""

from agents.scientific_analyst import analyze
from evidence.engine import run_evidence_engine
from llm import build_evidence_block, call_agent, empty_evidence_notice

SYSTEM_PROMPT = """You are the RESEARCH ROADMAP GENERATOR.

Build a structured roadmap:

## Basic concepts
Core vocabulary (5–8 bullets).

## Important papers
Key themes. Cite [n] from evidence when available.

## Current debates
Active disagreements in the field.

## Open problems
High-impact unsolved questions.

## Possible experiments
2–3 starter projects for a student or early researcher.

## Required skills
Methods, math, programming, lab techniques, domain knowledge.
"""


def generate_research_roadmap(topic: str, search_query: str | None = None) -> tuple[str, list[dict]]:
    analyst = analyze(f"I want to study {topic}")
    bundle = run_evidence_engine(topic, analyst, search_query=search_query, per_source=2)
    evidence_block = build_evidence_block(bundle["papers"], limit=10) or empty_evidence_notice()
    message = f"TOPIC:\n{topic}\n\nEVIDENCE:\n{evidence_block}"
    return call_agent(SYSTEM_PROMPT, message, max_tokens=1800), bundle["papers"]
