"""Retrieval + evidence engine — literature, PDF, vectors, ranking, diversity."""

from knowledge.pipeline import retrieve_evidence_chunks
from literature.engine import retrieve_literature


def run_evidence_engine(
    claim: str,
    analyst_output: str,
    *,
    search_query: str | None = None,
    per_source: int = 2,
    max_papers: int = 30,
    max_ranked: int = 12,
    use_pdf: bool = True,
) -> dict:
    """
    Claim → multi-angle search → filter → rank → diversity → PDF/chunks.
    No additional LLM calls.
    """
    retrieval = retrieve_literature(
        claim,
        analyst_output,
        extra_query=search_query,
        per_source=per_source,
        max_papers=max_papers,
        max_ranked=max_ranked,
    )

    papers = retrieval["papers"]
    diversity = retrieval["diversity"]

    chunks: list[dict] = []
    session_id = ""
    if papers and use_pdf:
        try:
            papers, chunks, session_id = retrieve_evidence_chunks(claim, papers, try_pdf=True)
            for paper in papers:
                if paper.get("pdf_processed"):
                    paper["full_text_available"] = True
        except Exception as exc:
            print(f"[Evidence engine] PDF/vector skipped: {exc}")

    return {
        "queries": retrieval["queries"],
        "angle_queries": retrieval["angle_queries"],
        "papers": papers,
        "all_papers": retrieval["all_papers"],
        "chunks": chunks,
        "session_id": session_id,
        "diversity": diversity,
        "diversity_message": diversity.message,
        "diversity_complete": diversity.complete,
    }
