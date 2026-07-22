"""Full pipeline: papers -> PDF parse -> chunk -> embed -> retrieve."""

from __future__ import annotations

import uuid

from config import MAX_PAPERS_FOR_PDF, TOP_EVIDENCE_CHUNKS
from knowledge.chunker import chunk_paper_sections
from knowledge.pdf_parser import extract_sections_from_pdf, extract_sections_from_text
from knowledge.vector_store import EvidenceVectorStore, fallback_rank_chunks
from literature.pdf_finder import resolve_pdf_path


def _enrich_papers(papers: list[dict], *, try_pdf: bool) -> tuple[list[dict], list[dict]]:
    enriched: list[dict] = []
    all_chunks: list[dict] = []

    for paper in papers[:MAX_PAPERS_FOR_PDF]:
        paper = dict(paper)
        sections: dict[str, str] = {}

        if try_pdf:
            pdf_path = resolve_pdf_path(paper)
            if pdf_path:
                try:
                    sections = extract_sections_from_pdf(pdf_path)
                    paper["pdf_processed"] = True
                    paper["pdf_path"] = str(pdf_path)
                except Exception as exc:
                    print(f"[PDF parse] {exc}")

        if not sections or len(sections) <= 1:
            abstract = paper.get("abstract") or ""
            if abstract:
                sections = extract_sections_from_text(f"Abstract\n{abstract}")
                paper["pdf_processed"] = False

        if sections:
            chunks = chunk_paper_sections(paper, sections)
            all_chunks.extend(chunks)
            paper["chunk_count"] = len(chunks)
            paper["sections_found"] = list(sections.keys())
        enriched.append(paper)

    return enriched, all_chunks


def retrieve_evidence_chunks(
    user_query: str,
    papers: list[dict],
    *,
    session_id: str | None = None,
    try_pdf: bool = True,
) -> tuple[list[dict], list[dict], str]:
    """Return (enriched_papers, top_chunks, session_id)."""
    session_id = session_id or uuid.uuid4().hex[:12]
    enriched, all_chunks = _enrich_papers(papers, try_pdf=try_pdf)

    if not all_chunks:
        return enriched, [], session_id

    try:
        store = EvidenceVectorStore()
        store.clear_session(session_id)
        store.ingest_chunks(all_chunks, session_id)
        chunks = store.query(user_query, session_id)
    except ImportError:
        chunks = fallback_rank_chunks(all_chunks, user_query, TOP_EVIDENCE_CHUNKS)

    return enriched, chunks, session_id
