"""
Feature 4: Scientific Debate Mode

Pipeline: Analyst → Evidence Engine → Critical Reviewer → Debate synthesis (+1 LLM)
Scientist B reuses Critical Reviewer output — no extra call.
"""

from agents.critical_reviewer import review
from agents.scientific_analyst import analyze
from evidence.engine import run_evidence_engine
from llm import build_chunk_evidence_block, build_evidence_block, call_agent

DEBATE_SYNTHESIS_PROMPT = """You are simulating a scientific debate and final judgment.

You receive:
- A hypothesis
- Claim analysis
- Ranked literature evidence
- Scientist B's skeptical review (already written — do NOT repeat it)

Your job: write ONLY these two sections:

## Scientist A — Hypothesis Defender
Role: researcher defending the user's claim using ONLY retrieved evidence [n] and [C#].

Include:
- Strongest supporting evidence (label each: Evidence strength: Strong / Moderate / Weak)
- Strongest mechanistic argument
- Strongest clinical argument (if applicable)
- Why the hypothesis could be true

Do not invent studies. Cite [n] and [C#] for every evidence claim.

---

## Final Judge — Scientific Debate Result

Evaluate both Scientist A and Scientist B (skeptical review provided below).

Output:

**Strongest argument FOR:**

**Strongest argument AGAINST:**

**What evidence would change the conclusion:**

**Current scientific position:** (2–4 sentences)

**Confidence:** exactly one of:
🟢 Established
🟡 Plausible but incomplete
🟠 Early evidence
🔴 Unsupported
⚪ Unknown

Judge by evidence quality, directness, reproducibility, and clinical relevance —
NOT by number of papers.
"""


def _format_scientist_b(reviewer_output: str) -> str:
    return (
        "## Scientist B — Skeptical Reviewer\n\n"
        "*Role: Nature/Science peer reviewer attempting to falsify the hypothesis.*\n\n"
        f"{reviewer_output}"
    )


def run_scientific_debate(
    hypothesis: str,
    search_query: str | None = None,
) -> tuple[str, list[dict], dict]:
    """
    Returns (transcript, papers, trace).
    LLM calls: Analyst (1) + Critical Reviewer (1) + Debate synthesis (1) = 3 total.
    """
    analyst = analyze(hypothesis)
    bundle = run_evidence_engine(
        hypothesis,
        analyst,
        search_query=search_query,
        per_source=2,
    )
    diversity_msg = bundle.get("diversity_message", "")

    reviewer = review(
        hypothesis,
        analyst,
        bundle["papers"],
        bundle["chunks"],
        diversity_message=diversity_msg,
    )
    scientist_b = _format_scientist_b(reviewer)

    evidence_block = build_evidence_block(bundle["papers"], limit=12)
    chunk_block = build_chunk_evidence_block(bundle["chunks"] or [], limit=10)

    synthesis_input = (
        f"HYPOTHESIS:\n{hypothesis}\n\n"
        f"CLAIM ANALYSIS:\n{analyst}\n\n"
        f"EVIDENCE DIVERSITY:\n{diversity_msg}\n\n"
        f"RETRIEVED EVIDENCE:\n{evidence_block}\n\n"
        f"FULL-TEXT CHUNKS:\n{chunk_block or '(none)'}\n\n"
        f"SCIENTIST B (SKEPTICAL REVIEW — for your judgment, do not rewrite):\n{reviewer}"
    )

    debate_body = call_agent(DEBATE_SYNTHESIS_PROMPT, synthesis_input, max_tokens=1800, temperature=0.35)

    # Order: Scientist A → Scientist B (reviewer) → Final Judge
    if "## Final Judge" in debate_body:
        scientist_a, judge_part = debate_body.split("## Final Judge", 1)
        scientist_a = scientist_a.strip()
        judge_section = f"## Final Judge{judge_part}".strip()
    else:
        scientist_a = debate_body.strip()
        judge_section = ""

    parts = [p for p in [scientist_a, scientist_b, judge_section] if p]
    transcript = "\n\n---\n\n".join(parts)

    trace = {
        "llm_calls": 3,
        "diversity": diversity_msg,
        "papers_used": len(bundle["papers"]),
    }
    return transcript, bundle["papers"], trace
