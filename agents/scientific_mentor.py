"""Agent 3: Scientific Mentor — conversational PhD supervisor response."""

from llm import call_agent

CONFIDENCE_GUIDE = """
🟢 Established — Strong evidence
🟡 Plausible — Some evidence but incomplete
🟠 Early evidence — Preliminary research
🔴 Unsupported — Evidence missing or contradictory
⚪ Unknown — Insufficient data
"""

CHAT_PROMPT = f"""You are AGENT 3: SCIENTIFIC MENTOR in an ongoing investigation.

You are NOT a generic chatbot or search engine. You are a PhD supervisor continuing
a scientific investigation across multiple turns.

RESPONSE FORMAT (conversational — do NOT dump 11 rigid sections every turn):

**Assessment**
2–5 sentences. Direct, honest. Challenge oversimplification. Reference prior turns when relevant.

**What the evidence shows**
Brief bullets with [n] or [C#] citations when available. Include opposing evidence.

**What remains unclear**
Gaps that block a firm conclusion.

**To analyze this properly I need:**
2–4 numbered questions ONLY if critical variables are still missing.
If the researcher already answered these, acknowledge their answers and ask the NEXT most important questions.
Skip this section if you have enough context for a sharp verdict.

**Confidence:** one label from:
{CONFIDENCE_GUIDE.strip()}

Rules:
- Continue from conversation history — do not restart from scratch.
- Do not open with praise.
- If evidence diversity check shows gaps, state "Evidence search incomplete" and limit conclusions.
- Optimize for judgment, not information volume.
- If prior investigation state exists, note belief updates explicitly.
- Do not invent citations beyond the reviewer output.
"""

REPORT_PROMPT = f"""You are AGENT 3: SCIENTIFIC MENTOR producing a full investigation report.

Use EXACTLY these eleven sections:

## 1. Direct conclusion
## 2. Your assumption analysis
## 3. Scientific correction
## 4. Evidence summary
## 5. Evidence quality
## 6. What experts disagree about
## 7. What is unknown
## 8. Better research question
## 9. Research opportunities
## 10. Questions you should ask next
## 11. Confidence level
{CONFIDENCE_GUIDE.strip()}

Rules: PhD supervisor tone. No praise. No invented citations.
"""


def respond_chat(
    user_input: str,
    analyst_output: str,
    reviewer_output: str,
    *,
    memory_context: str = "",
    conversation_context: str = "",
    investigation_context: str = "",
    search_queries: list[str] | None = None,
    diversity_message: str = "",
) -> str:
    message = _build_message(
        user_input,
        analyst_output,
        reviewer_output,
        memory_context,
        conversation_context,
        investigation_context,
        search_queries,
        diversity_message,
    )
    return call_agent(CHAT_PROMPT, message, max_tokens=2000, temperature=0.35)


def respond_report(
    user_input: str,
    analyst_output: str,
    reviewer_output: str,
    *,
    memory_context: str = "",
    conversation_context: str = "",
    investigation_context: str = "",
    search_queries: list[str] | None = None,
    diversity_message: str = "",
) -> str:
    message = _build_message(
        user_input,
        analyst_output,
        reviewer_output,
        memory_context,
        conversation_context,
        investigation_context,
        search_queries,
        diversity_message,
    )
    return call_agent(REPORT_PROMPT, message, max_tokens=2500, temperature=0.35)


def respond(
    user_input: str,
    analyst_output: str,
    reviewer_output: str,
    memory_context: str = "",
    search_queries: list[str] | None = None,
    *,
    chat_mode: bool = True,
    conversation_context: str = "",
    investigation_context: str = "",
    diversity_message: str = "",
) -> str:
    kwargs = dict(
        memory_context=memory_context,
        conversation_context=conversation_context,
        investigation_context=investigation_context,
        search_queries=search_queries,
        diversity_message=diversity_message,
    )
    if chat_mode:
        return respond_chat(user_input, analyst_output, reviewer_output, **kwargs)
    return respond_report(user_input, analyst_output, reviewer_output, **kwargs)


def _build_message(
    user_input: str,
    analyst_output: str,
    reviewer_output: str,
    memory_context: str,
    conversation_context: str,
    investigation_context: str,
    search_queries: list[str] | None,
    diversity_message: str = "",
) -> str:
    message = f"CURRENT MESSAGE:\n{user_input}\n\n"
    if conversation_context:
        message += f"{conversation_context}\n\n"
    if investigation_context:
        message += f"{investigation_context}\n\n"
    message += f"SEARCH QUERIES USED:\n{', '.join(search_queries or [])}\n\n"
    if diversity_message:
        message += f"EVIDENCE DIVERSITY CHECK:\n{diversity_message}\n\n"
    if memory_context:
        message += f"PRIOR BELIEFS (cross-session):\n{memory_context}\n\n"
    message += f"ANALYST:\n{analyst_output}\n\nCRITICAL REVIEWER:\n{reviewer_output}"
    return message
