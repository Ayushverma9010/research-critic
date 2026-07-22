"""Scientific literature retrieval pipeline — researcher-grade search."""

from __future__ import annotations

from literature.diversity import DiversityReport, check_diversity
from literature.filter import filter_papers
from literature.query_builder import QUERY_ORIGIN_LABELS, build_gap_fill_queries, build_multi_angle_queries
from literature.ranking import select_evidence_portfolio
from literature.sources import search_all_sources


def _dedupe_papers(papers: list[dict]) -> list[dict]:
    seen: set[str] = set()
    unique: list[dict] = []
    for paper in papers:
        key = (paper.get("doi") or paper.get("pmid") or paper.get("title") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(paper)
    return unique


def _normalize_paper(paper: dict, angle: str, query: str, query_origin: str) -> dict:
    return {
        "title": paper.get("title"),
        "authors": paper.get("authors") or [],
        "year": paper.get("year"),
        "journal": paper.get("journal") or "",
        "doi": paper.get("doi"),
        "abstract": paper.get("abstract") or "",
        "full_text_available": bool(paper.get("doi") or paper.get("pdf_processed")),
        "study_type": paper.get("study_type") or "",
        "source": paper.get("source") or "",
        "query_origin": query_origin,
        "search_angle": angle,
        "search_query": query,
        "url": paper.get("url"),
        "pmid": paper.get("pmid"),
    }


def _search_angle_queries(
    angle_queries: list[dict],
    per_source: int,
) -> list[dict]:
    papers: list[dict] = []
    for item in angle_queries:
        batch = search_all_sources(item["query"], per_source=per_source)
        for paper in batch:
            papers.append(
                _normalize_paper(paper, item["angle"], item["query"], item["query_origin"])
            )
    return papers


def retrieve_literature(
    claim: str,
    analyst_output: str = "",
    *,
    extra_query: str | None = None,
    per_source: int = 2,
    max_papers: int = 30,
    max_ranked: int = 12,
    gap_fill: bool = True,
) -> dict:
    """
    Full pipeline (no LLM):
    Claim decomposition → multi-angle queries → search → filter → rank → diversity → gap-fill.
    """
    angle_queries = build_multi_angle_queries(claim, analyst_output, extra_query=extra_query)
    all_papers = _search_angle_queries(angle_queries, per_source)
    all_papers = _dedupe_papers(all_papers)

    filtered = filter_papers(all_papers, claim, analyst_output)
    portfolio = select_evidence_portfolio(filtered, max_papers=max_ranked)
    diversity = check_diversity(portfolio)

    # Second-pass gap-fill for missing evidence angles
    if gap_fill and not diversity.complete and diversity.missing:
        gap_queries = build_gap_fill_queries(claim, analyst_output, diversity.missing)
        if gap_queries:
            gap_papers = _search_angle_queries(gap_queries, per_source=max(per_source, 3))
            all_papers = _dedupe_papers(all_papers + gap_papers)
            filtered = filter_papers(all_papers, claim, analyst_output)
            portfolio = select_evidence_portfolio(filtered, max_papers=max_ranked)
            diversity = check_diversity(portfolio)

    return {
        "papers": portfolio,
        "all_papers": filtered[:max_papers],
        "queries": [q["query"] for q in angle_queries],
        "angle_queries": angle_queries,
        "diversity": diversity,
        "query_origins": QUERY_ORIGIN_LABELS,
    }


def search_failure_literature(topic: str, per_source: int = 1) -> list[dict]:
    result = retrieve_literature(topic, per_source=per_source, max_ranked=10, gap_fill=False)
    return [p for p in result["all_papers"] if p.get("search_angle") == "failed"]
