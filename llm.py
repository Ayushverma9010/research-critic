"""Shared LLM client and helpers for all agents."""

import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL = "llama-3.3-70b-versatile"


def get_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file to run the mentor."
        )
    return Groq(api_key=api_key)


def call_agent(
    system_prompt: str,
    user_message: str,
    *,
    max_tokens: int = 1500,
    temperature: float = 0.3,
) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )
    return response.choices[0].message.content or ""


def build_evidence_block(evidence: list[dict], *, limit: int = 8) -> str:
    lines = []
    for i, paper in enumerate(evidence[:limit], start=1):
        authors = ", ".join(paper.get("authors") or []) or "Unknown authors"
        abstract = (paper.get("abstract") or "")[:700]
        tier = paper.get("evidence_tier")
        tier_label = f", Tier {tier}" if tier else ""
        origin = paper.get("query_origin", "")
        rank = paper.get("rank_score")
        rank_label = f", rank={rank}" if rank is not None else ""
        fta = "full-text" if paper.get("full_text_available") else "abstract-only"
        lines.append(
            f"[{i}] ({paper.get('source')}, {paper.get('year', 'n.d.')}{tier_label}{rank_label}) "
            f"{paper.get('title')}\n"
            f"Journal: {paper.get('journal') or 'n/a'} | DOI: {paper.get('doi') or 'n/a'} | {fta}\n"
            f"Origin: {origin or paper.get('search_angle', 'unknown')}\n"
            f"Authors: {authors}\n"
            f"Abstract: {abstract}\n"
        )
    return "\n".join(lines)


def build_chunk_evidence_block(chunks: list[dict], *, limit: int = 15) -> str:
    lines = []
    for i, chunk in enumerate(chunks[:limit], start=1):
        meta = chunk.get("metadata") or {}
        title = meta.get("title") or chunk.get("title") or "Unknown paper"
        section = meta.get("section") or chunk.get("section") or "unknown"
        lines.append(
            f"[C{i}] {title} — section: {section} ({meta.get('year', 'n.d.')})\n"
            f"{chunk.get('content', '')[:800]}\n"
        )
    return "\n".join(lines)


def build_paper_sections_block(sections: dict[str, str], metadata_block: str = "") -> str:
    """Build reviewer input from extracted PDF sections (Methods/Results prioritized)."""
    priority = ["methods", "results", "limitations", "discussion", "conclusion", "introduction", "abstract", "body"]
    lines = []
    if metadata_block:
        lines.append(f"METADATA:\n{metadata_block}\n")
    for name in priority:
        content = sections.get(name)
        if not content:
            continue
        lines.append(f"=== {name.upper()} ===\n{content[:4000]}\n")
    if not lines:
        body = sections.get("full_text", "")[:12000]
        lines.append(f"=== FULL TEXT (truncated) ===\n{body}")
    return "\n".join(lines)


def empty_evidence_notice() -> str:
    return (
        "(No relevant papers were found. Evaluate using logical consistency only. "
        "Do not fabricate studies or citations.)"
    )
