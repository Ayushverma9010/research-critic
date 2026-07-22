"""Scientific investigation memory — session state for conversational mentor."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class InvestigationState:
    topic: str = ""
    initial_claim: str = ""
    claim_type: str = ""
    assumptions: list[str] = field(default_factory=list)
    evidence_for: list[str] = field(default_factory=list)
    evidence_against: list[str] = field(default_factory=list)
    papers_used: list[dict] = field(default_factory=list)
    knowledge_gaps: list[str] = field(default_factory=list)
    confidence: str = ""
    next_questions: list[str] = field(default_factory=list)
    turn_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> InvestigationState:
        if not data:
            return cls()
        return cls(
            topic=data.get("topic", ""),
            initial_claim=data.get("initial_claim", ""),
            claim_type=data.get("claim_type", ""),
            assumptions=list(data.get("assumptions") or []),
            evidence_for=list(data.get("evidence_for") or []),
            evidence_against=list(data.get("evidence_against") or []),
            papers_used=list(data.get("papers_used") or []),
            knowledge_gaps=list(data.get("knowledge_gaps") or []),
            confidence=data.get("confidence", ""),
            next_questions=list(data.get("next_questions") or []),
            turn_count=int(data.get("turn_count") or 0),
        )

    def format_context(self) -> str:
        if self.turn_count == 0:
            return ""
        lines = [
            "## Active investigation state",
            f"- Topic: {self.topic or '(not set)'}",
            f"- Initial claim: {self.initial_claim or '(not set)'}",
            f"- Claim type: {self.claim_type or '(not set)'}",
            f"- Confidence: {self.confidence or '(not set)'}",
        ]
        if self.assumptions:
            lines.append("- Assumptions tracked:")
            lines.extend(f"  • {a}" for a in self.assumptions[-6:])
        if self.evidence_for:
            lines.append("- Evidence for:")
            lines.extend(f"  • {e}" for e in self.evidence_for[-4:])
        if self.evidence_against:
            lines.append("- Evidence against:")
            lines.extend(f"  • {e}" for e in self.evidence_against[-4:])
        if self.knowledge_gaps:
            lines.append("- Knowledge gaps:")
            lines.extend(f"  • {g}" for g in self.knowledge_gaps[-4:])
        if self.next_questions:
            lines.append("- Open questions from prior turn:")
            lines.extend(f"  • {q}" for q in self.next_questions[-4:])
        return "\n".join(lines)

    def merge_papers(self, papers: list[dict]) -> None:
        seen = {
            (p.get("doi") or p.get("pmid") or p.get("title") or "").strip().lower()
            for p in self.papers_used
        }
        for paper in papers:
            key = (paper.get("doi") or paper.get("pmid") or paper.get("title") or "").strip().lower()
            if key and key not in seen:
                seen.add(key)
                self.papers_used.append(
                    {
                        "title": paper.get("title"),
                        "year": paper.get("year"),
                        "source": paper.get("source"),
                        "doi": paper.get("doi"),
                        "url": paper.get("url"),
                    }
                )


def format_conversation(messages: list[dict]) -> str:
    if not messages:
        return ""
    lines = ["## Conversation so far"]
    for msg in messages[-12:]:
        role = msg.get("role", "user")
        label = "Researcher" if role == "user" else "Mentor"
        lines.append(f"**{label}:** {msg.get('content', '')[:1200]}")
    return "\n\n".join(lines)


def _extract_bullets(text: str, section_pattern: str, limit: int = 5) -> list[str]:
    match = re.search(section_pattern, text, re.IGNORECASE | re.DOTALL)
    if not match:
        return []
    block = match.group(1)
    bullets = re.findall(r"^[\-*•]\s+(.+)$", block, re.MULTILINE)
    numbered = re.findall(r"^\d+[\.)]\s+(.+)$", block, re.MULTILINE)
    items = [b.strip() for b in bullets + numbered if b.strip()]
    return items[:limit]


def _extract_confidence(text: str) -> str:
    for label in ("🟢 Established", "🟡 Plausible", "🟠 Early evidence", "🔴 Unsupported", "⚪ Unknown"):
        if label in text:
            return label
    if "🟢" in text:
        return "🟢 Established"
    if "🟡" in text:
        return "🟡 Plausible"
    if "🟠" in text:
        return "🟠 Early evidence"
    if "🔴" in text:
        return "🔴 Unsupported"
    if "⚪" in text:
        return "⚪ Unknown"
    return ""


def update_investigation(
    state: InvestigationState,
    *,
    user_message: str,
    analyst_output: str,
    reviewer_output: str,
    mentor_response: str,
    papers: list[dict],
) -> InvestigationState:
    """Merge pipeline outputs into investigation state."""
    state.turn_count += 1

    if not state.initial_claim:
        state.initial_claim = user_message.strip()

    if not state.topic:
        topic_match = re.search(r"## Main claim\s*\n(.+?)(?=\n##|\Z)", analyst_output, re.DOTALL | re.IGNORECASE)
        state.topic = (topic_match.group(1).strip() if topic_match else user_message)[:200]

    claim_type_match = re.search(
        r"(mechanism|clinical|causal|correlational|hypothesis|prediction|experiment)",
        analyst_output,
        re.IGNORECASE,
    )
    if claim_type_match and not state.claim_type:
        state.claim_type = claim_type_match.group(1).lower()

    new_assumptions = _extract_bullets(analyst_output, r"## Hidden assumptions\s*\n(.*?)(?=\n##|\Z)")
    for item in new_assumptions:
        if item not in state.assumptions:
            state.assumptions.append(item)

    for item in _extract_bullets(reviewer_output, r"## Supporting evidence\s*\n(.*?)(?=\n##|\Z)"):
        if item not in state.evidence_for:
            state.evidence_for.append(item[:300])

    for item in _extract_bullets(
        reviewer_output, r"## Opposing evidence.*?\n(.*?)(?=\n##|\Z)"
    ):
        if item not in state.evidence_against:
            state.evidence_against.append(item[:300])

    gaps = _extract_bullets(analyst_output, r"## Missing variables\s*\n(.*?)(?=\n##|\Z)")
    gaps += _extract_bullets(reviewer_output, r"## What would change.*?\n(.*?)(?=\n##|\Z)")
    for item in gaps:
        if item not in state.knowledge_gaps:
            state.knowledge_gaps.append(item[:200])

    questions = _extract_bullets(
        mentor_response,
        r"(?:\*\*To analyze this properly I need:\*\*|## Questions you should ask next)\s*\n(.*?)(?=\n\*\*|\n##|\Z)",
    )
    if not questions:
        questions = _extract_bullets(mentor_response, r"I need:\s*\n(.*?)(?=\n\*\*|\Z)")
    if questions:
        state.next_questions = questions[:6]

    confidence = _extract_confidence(mentor_response)
    if confidence:
        state.confidence = confidence

    state.merge_papers(papers)
    return state


def empty_investigation() -> InvestigationState:
    return InvestigationState()
