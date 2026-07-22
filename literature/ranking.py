"""Evidence ranking by relevance, tier, recency, and directness."""

from __future__ import annotations

import re
from datetime import datetime

TIER_PATTERNS: list[tuple[int, str, str]] = [
    (1, r"meta-analysis|systematic review|meta analysis|cochrane", "meta-analysis"),
    (2, r"randomized controlled|randomised|rct|clinical trial|phase iii|phase ii", "RCT"),
    (3, r"cohort|observational|prospective study|retrospective study|epidemiolog|registry", "observational"),
    (4, r"case series|pilot study|case report|small sample|n\s*=\s*\d{1,2}\b", "small human study"),
    (5, r"mouse|mice|rat|rats|murine|animal model|in vivo(?!.*cell)|xenograft", "animal"),
    (6, r"in vitro|cell line|cell culture|hepatocyte|fibroblast|organoid", "cell study"),
    (7, r"hypothesis|theoretical|perspective|commentary|review(?!.*systematic)", "theory/review"),
]

HUMAN_KEYWORDS = re.compile(
    r"\b(patient|patients|human|clinical trial|cohort|survival|overall survival|"
    r"progression.free|endpoint|phase [i123]|randomized|immunotherapy response)\b",
    re.IGNORECASE,
)

ANGLE_PRIORITY = ["clinical", "supporting", "contradicting", "limitations", "failed", "mechanistic"]


def infer_study_type(paper: dict) -> tuple[int, str]:
    text = " ".join(
        filter(
            None,
            [paper.get("title"), paper.get("abstract"), paper.get("study_type"), paper.get("journal")],
        )
    ).lower()

    for tier, pattern, label in TIER_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return tier, label
    return 7, "unknown"


def _recency_score(year) -> float:
    try:
        y = int(str(year)[:4])
    except (TypeError, ValueError):
        return 0.3
    age = max(datetime.now().year - y, 0)
    if age <= 2:
        return 1.0
    if age <= 5:
        return 0.85
    if age <= 10:
        return 0.65
    return 0.4


def _directness_score(paper: dict) -> float:
    angle = paper.get("search_angle", "")
    rel = paper.get("relevance_score", 0.5)
    angle_boost = {
        "clinical": 0.95,
        "supporting": 0.88,
        "contradicting": 0.85,
        "mechanistic": 0.82,
        "limitations": 0.78,
        "failed": 0.8,
    }.get(angle, 0.6)
    return min(rel * 0.5 + angle_boost * 0.5, 1.0)


def rank_score(paper: dict) -> float:
    tier, _ = infer_study_type(paper)
    evidence_strength = (8 - tier) / 7
    relevance = paper.get("relevance_score", 0.5)
    recency = _recency_score(paper.get("year"))
    directness = _directness_score(paper)
    return relevance * 0.35 + evidence_strength * 0.30 + recency * 0.15 + directness * 0.20


def rank_papers(papers: list[dict]) -> list[dict]:
    for paper in papers:
        tier, label = infer_study_type(paper)
        paper["evidence_tier"] = tier
        paper["study_type"] = paper.get("study_type") or label
        paper["rank_score"] = round(rank_score(paper), 3)
    return sorted(papers, key=lambda p: p.get("rank_score", 0), reverse=True)


def select_evidence_portfolio(papers: list[dict], max_papers: int = 12) -> list[dict]:
    """
    Build decision-quality evidence set: top papers per search angle, then fill by rank.
    Ensures supporting AND contradicting AND other angles are represented when available.
    """
    if not papers:
        return []

    ranked = rank_papers(list(papers))
    by_angle: dict[str, list[dict]] = {}
    for paper in ranked:
        angle = paper.get("search_angle", "unknown")
        by_angle.setdefault(angle, []).append(paper)

    selected: list[dict] = []
    seen: set[str] = set()

    def _key(p: dict) -> str:
        return (p.get("doi") or p.get("pmid") or p.get("title") or "").strip().lower()

    # Two best per priority angle
    for angle in ANGLE_PRIORITY:
        for paper in by_angle.get(angle, [])[:2]:
            k = _key(paper)
            if k and k not in seen:
                seen.add(k)
                selected.append(paper)

    # Fill remaining slots with highest rank regardless of angle
    for paper in ranked:
        if len(selected) >= max_papers:
            break
        k = _key(paper)
        if k and k not in seen:
            seen.add(k)
            selected.append(paper)

    selected.sort(key=lambda p: p.get("rank_score", 0), reverse=True)
    return selected[:max_papers]
