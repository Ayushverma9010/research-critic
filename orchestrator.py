"""
orchestrator.py — Efficient 3-agent pipeline with conversational investigation support.
"""

from dataclasses import dataclass, field

from agents.critical_reviewer import review as critical_review
from agents.scientific_analyst import analyze as scientific_analyze
from agents.scientific_mentor import respond as scientific_respond
from evidence.engine import run_evidence_engine
from memory.investigation import (
    InvestigationState,
    format_conversation,
    update_investigation,
)
from memory.research_memory import get_memory_context, record_belief


@dataclass
class MentorResult:
    user_input: str
    search_queries: list[str] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    evidence_chunks: list[dict] = field(default_factory=list)
    analyst_output: str = ""
    reviewer_output: str = ""
    final_response: str = ""
    memory_context: str = ""
    session_id: str = ""
    investigation: InvestigationState = field(default_factory=InvestigationState)
    agent_trace: dict = field(default_factory=dict)

    @property
    def claim_analysis(self) -> str:
        return self.analyst_output

    @property
    def filtered_evidence(self) -> list[dict]:
        return self.evidence


def run_investigation_turn(
    user_message: str,
    *,
    conversation: list[dict] | None = None,
    investigation: InvestigationState | None = None,
    search_query: str | None = None,
    per_source: int = 2,
    use_pdf_intelligence: bool = True,
    use_memory: bool = True,
    chat_mode: bool = True,
    report_mode: bool = False,
) -> MentorResult:
    """Run one conversational turn: 3 LLM calls + evidence engine."""
    user_message = user_message.strip()
    conversation = conversation or []
    investigation = investigation or InvestigationState()

    conv_context = format_conversation(conversation)
    inv_context = investigation.format_context()

    result = MentorResult(user_input=user_message, investigation=investigation)

    if use_memory:
        result.memory_context = get_memory_context()

    # Agent 1: Scientific Analyst
    result.analyst_output = scientific_analyze(
        user_message,
        memory_context=result.memory_context,
        conversation_context=conv_context,
        investigation_context=inv_context,
    )
    result.agent_trace["scientific_analyst"] = result.analyst_output

    evidence_bundle = run_evidence_engine(
        user_message,
        result.analyst_output,
        search_query=search_query,
        per_source=per_source,
        use_pdf=use_pdf_intelligence,
    )

    result.search_queries = evidence_bundle["queries"]
    result.evidence = evidence_bundle["papers"]
    result.evidence_chunks = evidence_bundle["chunks"]
    result.session_id = evidence_bundle.get("session_id", "")
    result.agent_trace["papers_retrieved"] = str(len(evidence_bundle.get("all_papers", [])))
    result.agent_trace["chunks_retrieved"] = str(len(result.evidence_chunks))
    result.agent_trace["diversity"] = evidence_bundle.get("diversity_message", "")
    if evidence_bundle.get("diversity"):
        result.agent_trace["diversity_checklist"] = str(
            evidence_bundle["diversity"].checklist
        )
    diversity_msg = evidence_bundle.get("diversity_message", "")

    # Agent 2: Critical Reviewer
    result.reviewer_output = critical_review(
        user_message,
        result.analyst_output,
        result.evidence,
        result.evidence_chunks,
        conversation_context=conv_context,
        investigation_context=inv_context,
        diversity_message=diversity_msg,
    )
    result.agent_trace["critical_reviewer"] = result.reviewer_output

    # Agent 3: Scientific Mentor
    result.final_response = scientific_respond(
        user_message,
        result.analyst_output,
        result.reviewer_output,
        result.memory_context,
        result.search_queries,
        chat_mode=chat_mode and not report_mode,
        conversation_context=conv_context,
        investigation_context=inv_context,
        diversity_message=diversity_msg,
    )
    result.agent_trace["scientific_mentor"] = result.final_response

    # Update investigation state
    result.investigation = update_investigation(
        investigation,
        user_message=user_message,
        analyst_output=result.analyst_output,
        reviewer_output=result.reviewer_output,
        mentor_response=result.final_response,
        papers=result.evidence,
    )

    if use_memory:
        record_belief(
            investigation.initial_claim or user_message,
            result.final_response[:800],
            result.investigation.confidence or _extract_confidence(result.final_response),
            update_note=f"Turn {result.investigation.turn_count}: {user_message[:120]}",
        )

    return result


def run_mentor_pipeline(
    user_input: str,
    search_query: str | None = None,
    *,
    per_source: int = 2,
    skip_evidence: bool = False,
    use_pdf_intelligence: bool = True,
    use_memory: bool = True,
) -> MentorResult:
    """Single-shot mode (backward compatible)."""
    if skip_evidence:
        return run_investigation_turn(
            user_input,
            search_query=search_query,
            per_source=0,
            use_pdf_intelligence=False,
            use_memory=use_memory,
            chat_mode=False,
            report_mode=True,
        )
    return run_investigation_turn(
        user_input,
        search_query=search_query,
        per_source=per_source,
        use_pdf_intelligence=use_pdf_intelligence,
        use_memory=use_memory,
        chat_mode=False,
        report_mode=True,
    )


def _build_search_context(
    user_message: str,
    investigation: InvestigationState,
    search_query: str | None,
) -> str:
    parts = [search_query or "", investigation.topic, investigation.initial_claim, user_message]
    return " ".join(p.strip() for p in parts if p.strip())[:400]


def _extract_confidence(text: str) -> str:
    for label in ("🟢 Established", "🟡 Plausible", "🟠 Early evidence", "🔴 Unsupported", "⚪ Unknown"):
        if label in text:
            return label
    return "⚪ Unknown"


def run_lightweight_critique(hypothesis: str, evidence: list[dict]) -> str:
    result = MentorResult(user_input=hypothesis, evidence=evidence)
    result.analyst_output = scientific_analyze(hypothesis)
    result.reviewer_output = critical_review(hypothesis, result.analyst_output, evidence)
    return scientific_respond(
        hypothesis,
        result.analyst_output,
        result.reviewer_output,
        chat_mode=False,
        report_mode=True,
    )
