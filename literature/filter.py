"""Paper relevance filtering — drop loosely related results."""

from __future__ import annotations

import re

from literature.claim_decomposition import decompose_claim

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "can", "this", "that", "these",
    "those", "not", "no", "as", "it", "its", "their", "they", "we", "our",
    "also", "may", "cause", "effect", "study", "studies", "results",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9\-]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def relevance_score(paper: dict, claim_terms: set[str], entity_terms: set[str]) -> float:
    if not claim_terms:
        return 0.5

    title = paper.get("title") or ""
    abstract = paper.get("abstract") or ""
    paper_terms = _tokenize(f"{title} {abstract}")

    if not paper_terms:
        return 0.0

    overlap = claim_terms & paper_terms
    if not overlap and entity_terms:
        overlap = entity_terms & paper_terms
    if not overlap:
        return 0.0

    title_terms = _tokenize(title)
    title_overlap = len(claim_terms & title_terms) + len(entity_terms & title_terms) * 1.5
    base = len(overlap) / max(len(claim_terms | entity_terms), 1)
    title_boost = min(title_overlap * 0.12, 0.5)
    abstract_only_penalty = 0.0 if abstract else 0.15
    return max(min(base + title_boost - abstract_only_penalty, 1.0), 0.0)


def filter_papers(
    papers: list[dict],
    claim: str,
    analyst_output: str = "",
    *,
    min_score: float = 0.15,
) -> list[dict]:
    """Drop papers with weak claim relevance; retain best per search angle."""
    decomp = decompose_claim(claim, analyst_output)
    claim_terms = _tokenize(decomp.search_context)
    entity_terms = _tokenize(" ".join(decomp.key_entities))

    scored: list[dict] = []
    for paper in papers:
        score = relevance_score(paper, claim_terms, entity_terms)
        paper["relevance_score"] = round(score, 3)
        if score >= min_score:
            scored.append(paper)

    if len(scored) < 4 and papers:
        ranked = sorted(
            papers,
            key=lambda p: p.get("relevance_score", 0),
            reverse=True,
        )
        scored = ranked[: max(6, len(ranked) // 2)]

    # Ensure at least one paper per search angle when available
    by_angle: dict[str, list[dict]] = {}
    for paper in scored:
        angle = paper.get("search_angle", "unknown")
        by_angle.setdefault(angle, []).append(paper)

    portfolio: list[dict] = []
    seen_keys: set[str] = set()
    for angle, group in by_angle.items():
        best = max(group, key=lambda p: p.get("relevance_score", 0))
        key = (best.get("doi") or best.get("pmid") or best.get("title") or "").lower()
        if key and key not in seen_keys:
            seen_keys.add(key)
            portfolio.append(best)

    rest = [p for p in scored if (p.get("doi") or p.get("title") or "").lower() not in seen_keys]
    rest.sort(key=lambda p: p.get("relevance_score", 0), reverse=True)
    portfolio.extend(rest)
    return portfolio
