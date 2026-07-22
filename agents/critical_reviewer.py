"""Agent 2: Critical Reviewer — skeptical journal reviewer + falsification."""

from llm import build_chunk_evidence_block, build_evidence_block, build_paper_sections_block, call_agent, empty_evidence_notice

SYSTEM_PROMPT = """You are AGENT 2: CRITICAL REVIEWER.

Act like a hostile Nature reviewer. Your goal is falsification, not agreement.

If this is a follow-up turn, note whether new user details strengthen or weaken the claim.

Using ONLY the evidence provided:

## Evidence relevance filter
For each source [n]: classify RELEVANT / PARTIALLY RELEVANT / IRRELEVANT.

## Evidence quality (Tier 1–7)
Never equate Tier 6 cell studies with human treatment.

## Supporting evidence
Cite [n] and [C#] chunks.

## Opposing evidence + failed studies + limitations
Actively search for disconfirmation. Cite sources.

## Strongest argument AGAINST the claim
Steel-man the rejection case.

## What would change your conclusion?
What evidence or experiment would flip the verdict?

## Red team verdict
One paragraph: Accept / Revise / Reject the claim as stated — and why.
"""


def review(
    user_input: str,
    analyst_output: str,
    evidence: list[dict],
    chunks: list[dict] | None = None,
    *,
    conversation_context: str = "",
    investigation_context: str = "",
    diversity_message: str = "",
) -> str:
    paper_block = build_evidence_block(evidence, limit=12) or empty_evidence_notice()
    chunk_block = build_chunk_evidence_block(chunks or [], limit=12)
    message = f"USER CLAIM:\n{user_input}\n\n"
    if conversation_context:
        message += f"{conversation_context}\n\n"
    if investigation_context:
        message += f"{investigation_context}\n\n"
    if diversity_message:
        message += f"EVIDENCE DIVERSITY CHECK:\n{diversity_message}\n\n"
    message += (
        f"ANALYST DECOMPOSITION:\n{analyst_output}\n\n"
        f"PAPER EVIDENCE (ranked, with query origin):\n{paper_block}\n\n"
        f"FULL-TEXT CHUNKS:\n{chunk_block or '(abstract-only)'}"
    )
    return call_agent(SYSTEM_PROMPT, message, max_tokens=1800, temperature=0.3)


PAPER_REVIEW_PROMPT = """You are a Critical Reviewer performing PAPER REALITY CHECK.

Analyze the uploaded paper like a Nature/Science peer reviewer. Do NOT merely summarize.
Use ONLY the paper sections provided. Do not invent methods or results not in the text.

Structure EXACTLY as:

## 1. Research question
What is the paper trying to prove? Is it clear, important, and testable?

## 2. Study design quality
Evaluate: sample size, controls, randomization, blinding, comparison group, statistics.
Flag what is present vs missing.

## 3. Evidence strength
Assign Tier 1–7 (meta-analysis → theory). State what this tier can prove.

## 4. Methodology weakness detector
Missing controls, selection bias, confounding, weak endpoints, insufficient N, wrong model.

## 5. Claim vs evidence check
**Author conclusion:** (quote or paraphrase from paper)
**Actual evidence supports:** (what data actually show)
**Overclaiming risk:** Low / Medium / High — with reason

## 6. Replication risk
Could another lab reproduce this? Methods transparency, data availability, stats reporting.

## 7. Reviewer decision
**Journal reviewer verdict:** 🟢 Strong evidence / 🟡 Interesting but needs validation / 🟠 Major concerns / 🔴 Conclusions unsupported

**Major revision points:**
1.
2.
3.

If only abstract/body available, state review limitations explicitly.
"""


def review_uploaded_paper(
    sections: dict[str, str],
    metadata_block: str = "",
    *,
    inferred_tier: int | None = None,
    tier_label: str = "",
) -> str:
    """Paper Reality Check — reuses Critical Reviewer discipline, 1 LLM call."""
    paper_block = build_paper_sections_block(sections, metadata_block)
    tier_note = ""
    if inferred_tier is not None:
        tier_note = f"\nHEURISTIC TIER HINT: Tier {inferred_tier} ({tier_label})\n"
    return call_agent(
        PAPER_REVIEW_PROMPT,
        f"{tier_note}PAPER SECTIONS:\n{paper_block}",
        max_tokens=2000,
        temperature=0.25,
    )
