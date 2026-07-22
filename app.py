"""
AI Scientific Mentor — conversational investigation engine.

Run: streamlit run app.py
"""

import streamlit as st

from features.blind_spot import detect_blind_spots
from features.challenge_idea import challenge_idea
from features.debate_mode import run_scientific_debate
from features.idea_investor import evaluate_startup_idea
from features.paper_check import analyze_paper
from features.research_roadmap import generate_research_roadmap
from memory.investigation import InvestigationState, empty_investigation
from memory.research_memory import clear_memory, get_memory_context
from orchestrator import run_investigation_turn

MODES = {
    "Investigation Chat": "full",
    "Challenge My Idea": "challenge",
    "Beginner Blind Spot Detector": "blind_spot",
    "Research Roadmap Generator": "roadmap",
    "Scientific Debate Mode": "debate",
    "Paper Reality Check": "paper",
    "Biotech Founder Mode": "investor",
}

st.set_page_config(page_title="AI Scientific Mentor", page_icon="🧠", layout="wide")

# Session state initialization
if "messages" not in st.session_state:
    st.session_state.messages = []
if "investigation" not in st.session_state:
    st.session_state.investigation = empty_investigation()
if "last_result" not in st.session_state:
    st.session_state.last_result = None

st.title("🧠 AI Scientific Mentor")
st.caption("A conversational PhD mentor — not a chatbot that accepts your framing.")

with st.sidebar:
    st.header("Mode")
    mode_label = st.selectbox("Choose a mode", list(MODES.keys()))
    mode = MODES[mode_label]
    st.divider()
    use_pdf = st.checkbox("PDF intelligence (PyMuPDF + ChromaDB)", value=True)
    use_memory = st.checkbox("Cross-session memory", value=True)
    show_agents = st.checkbox("Show agent trace (debug)", value=False)

    if mode == "full":
        st.subheader("Investigation state")
        inv: InvestigationState = st.session_state.investigation
        st.json(inv.to_dict())
        if st.button("New investigation"):
            st.session_state.messages = []
            st.session_state.investigation = empty_investigation()
            st.session_state.last_result = None
            st.rerun()

    if use_memory:
        prior = get_memory_context(limit=3)
        if prior:
            with st.expander("Prior beliefs (cross-session)"):
                st.markdown(prior)
        if st.button("Clear cross-session memory"):
            clear_memory()
            st.success("Memory cleared.")
            st.rerun()


def render_evidence(evidence: list[dict]) -> None:
    if not evidence:
        st.info("No papers retrieved.")
        return
    for i, paper in enumerate(evidence, start=1):
        origin = paper.get("query_origin") or paper.get("search_angle", "")
        tier = paper.get("evidence_tier")
        rank = paper.get("rank_score")
        meta = f"Tier {tier}" if tier else ""
        if rank is not None:
            meta += f" · rank {rank}"
        st.markdown(f"**[{i}] {paper.get('title')}** ({paper.get('source')}, {paper.get('year')})")
        if meta or origin:
            st.caption(f"{meta} · {origin}")
        st.write((paper.get("abstract") or "")[:400])
        if paper.get("url"):
            st.write(paper["url"])
        st.divider()


def render_chunks(chunks: list[dict]) -> None:
    for i, chunk in enumerate(chunks[:6], start=1):
        meta = chunk.get("metadata") or {}
        st.markdown(f"**[C{i}]** {meta.get('title', '?')} — *{meta.get('section', '?')}*")
        st.write(chunk.get("content", "")[:500])
        st.divider()


def run_button(label: str = "Run") -> bool:
    return st.button(label, type="primary")


# --- Investigation Chat ---
# --- Investigation Chat ---
if mode == "full":
    st.markdown(
        "Persistent investigation: **Analyst → Evidence Engine → Reviewer → Mentor**. "
        "The mentor asks clarifying questions and continues from prior context."
    )

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    search_query = st.text_input(
        "Optional literature search terms",
        placeholder="e.g. PD-L1 anti-PD-1 resistance melanoma",
        key="chat_search",
    )

    if prompt := st.chat_input("Describe your claim or answer the mentor's questions..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Investigating..."):
                result = run_investigation_turn(
                    prompt,
                    conversation=st.session_state.messages[:-1],
                    investigation=st.session_state.investigation,
                    search_query=search_query or None,
                    per_source=2,
                    use_pdf_intelligence=use_pdf,
                    use_memory=use_memory,
                    chat_mode=True,
                )
            st.session_state.investigation = result.investigation
            st.session_state.last_result = result
            st.session_state.messages.append({"role": "assistant", "content": result.final_response})
            st.markdown(result.final_response)

            with st.expander(f"Evidence this turn ({len(result.evidence)} papers)"):
                render_evidence(result.evidence)
            if result.evidence_chunks:
                with st.expander("Full-text chunks"):
                    render_chunks(result.evidence_chunks)
            diversity = result.agent_trace.get("diversity", "")
            if diversity:
                with st.expander("Evidence diversity check"):
                    st.markdown(diversity)
            if diversity and "incomplete" in diversity.lower():
                st.warning("Evidence search incomplete — conclusions should account for missing angles.")
            if show_agents:
                with st.expander("Agent trace"):
                    for key, val in result.agent_trace.items():
                        st.markdown(f"**{key}**")
                        st.write(str(val)[:2000])

    if st.session_state.messages and st.button("Generate full report"):
        last_user = next(
            (m["content"] for m in reversed(st.session_state.messages) if m["role"] == "user"),
            "",
        )
        with st.spinner("Generating full 11-section report..."):
            report = run_investigation_turn(
                last_user,
                conversation=st.session_state.messages,
                investigation=st.session_state.investigation,
                search_query=search_query or None,
                use_pdf_intelligence=use_pdf,
                use_memory=use_memory,
                chat_mode=False,
                report_mode=True,
            )
        st.subheader("Full investigation report")
        st.markdown(report.final_response)

# --- Challenge My Idea ---
elif mode == "challenge":
    claim = st.text_area("I think...", height=100)
    search_query = st.text_input("Search terms")
    if run_button("Challenge my idea") and claim.strip():
        with st.spinner("Investigating..."):
            analysis, evidence = challenge_idea(claim, search_query or None)
        st.markdown(analysis)
        with st.expander("Evidence"):
            render_evidence(evidence)

elif mode == "blind_spot":
    user_input = st.text_area("Your statement", height=100)
    if run_button("Detect blind spots") and user_input.strip():
        st.markdown(detect_blind_spots(user_input))

elif mode == "roadmap":
    topic = st.text_input("Research topic")
    search_query = st.text_input("Search terms")
    if run_button("Generate roadmap") and topic.strip():
        roadmap, evidence = generate_research_roadmap(topic, search_query or None)
        st.markdown(roadmap)
        with st.expander("Evidence"):
            render_evidence(evidence)

elif mode == "debate":
    st.markdown(
        "Simulates expert disagreement: **Defender (A)** → **Skeptical Reviewer (B)** → **Judge**. "
        "Uses Analyst + Evidence Engine + Critical Reviewer + 1 debate synthesis call."
    )
    hypothesis = st.text_area(
        "Hypothesis to debate",
        placeholder="PD-L1 overexpression directly causes anti-PD-1 resistance",
        height=100,
    )
    search_query = st.text_input("Optional search terms")

    if run_button("Start scientific debate") and hypothesis.strip():
        with st.spinner("Running debate pipeline..."):
            transcript, evidence, trace = run_scientific_debate(hypothesis, search_query or None)
        st.markdown(transcript)
        col1, col2 = st.columns(2)
        col1.metric("Papers used", trace.get("papers_used", len(evidence)))
        col2.metric("LLM calls", trace.get("llm_calls", 3))
        diversity = trace.get("diversity", "")
        if diversity:
            with st.expander("Evidence diversity"):
                st.markdown(diversity)
        with st.expander("Retrieved evidence"):
            render_evidence(evidence)

elif mode == "paper":
    st.markdown(
        "Upload a PDF for journal-style review. "
        "Pipeline: PDF parse → section extraction → Critical Reviewer (1 LLM call)."
    )
    uploaded = st.file_uploader("Paper file", type=["pdf", "txt", "md"])
    pasted = st.text_area("Or paste abstract / full text", height=200)

    if run_button("Review paper"):
        if uploaded is not None or pasted.strip():
            try:
                if uploaded is not None:
                    raw = uploaded.read()
                    with st.spinner("Parsing PDF and reviewing..."):
                        result = analyze_paper(
                            raw_bytes=raw,
                            filename=uploaded.name,
                            title=uploaded.name.rsplit(".", 1)[0],
                        )
                else:
                    with st.spinner("Reviewing..."):
                        result = analyze_paper(paper_text=pasted.strip())

                if result:
                    meta = result["metadata"]
                    st.caption(
                        f"{meta.title} · Tier {result['tier']} ({result['tier_label']}) · "
                        f"Sections: {', '.join(result['sections_found'][:6])}"
                    )
                    st.markdown(result["review"])
            except ValueError as exc:
                st.error(str(exc))
        else:
            st.warning("Upload a file or paste text first.")

else:
    pitch = st.text_area("Startup pitch", height=120)
    search_query = st.text_input("Search terms")
    if run_button("Evaluate idea") and pitch.strip():
        analysis, evidence = evaluate_startup_idea(pitch, search_query or None)
        st.markdown(analysis)
        with st.expander("Evidence"):
            render_evidence(evidence)