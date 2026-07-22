"""Rule-based multi-angle query generation — researcher-style search angles."""

from __future__ import annotations

from literature.claim_decomposition import decompose_claim

SEARCH_ANGLES: dict[str, str] = {
    "supporting": "{core} mechanism evidence",
    "contradicting": "{core} does not predict response null",
    "limitations": "limitations of {core} biomarker checkpoint therapy",
    "clinical": "{core} clinical outcomes trial patients",
    "failed": "{core} treatment failure resistance mechanisms",
    "mechanistic": "{core} molecular pathway mechanism",
}

QUERY_ORIGIN_LABELS: dict[str, str] = {
    "supporting": "Found through supporting evidence search",
    "contradicting": "Found through contradiction search",
    "limitations": "Found through limitations search",
    "clinical": "Found through clinical evidence search",
    "failed": "Found through failed evidence search",
    "mechanistic": "Found through mechanistic evidence search",
}

# Map diversity gaps to angles for second-pass retrieval
GAP_TO_ANGLE: dict[str, str] = {
    "supporting papers": "supporting",
    "contradicting papers": "contradicting",
    "limitation papers": "limitations",
    "human/clinical evidence": "clinical",
    "mechanistic evidence": "mechanistic",
}


def build_multi_angle_queries(
    claim: str,
    analyst_output: str = "",
    *,
    extra_query: str | None = None,
    angles: list[str] | None = None,
) -> list[dict]:
    """
    Generate 6 search angles (or subset). Returns {angle, query, query_origin}.
    Uses claim decomposition from Analyst output — no LLM.
    """
    decomp = decompose_claim(claim, analyst_output)
    core = decomp.format_for_queries()
    target_angles = angles or list(SEARCH_ANGLES.keys())
    queries: list[dict] = []

    if extra_query and extra_query.strip() and (angles is None or "supporting" in target_angles):
        queries.append(
            {
                "angle": "supporting",
                "query": extra_query.strip(),
                "query_origin": "Found through user-specified search",
            }
        )

    for angle in target_angles:
        template = SEARCH_ANGLES.get(angle)
        if not template:
            continue
        query = template.format(core=core).strip()
        queries.append(
            {
                "angle": angle,
                "query": query,
                "query_origin": QUERY_ORIGIN_LABELS[angle],
            }
        )

    return queries


def build_gap_fill_queries(
    claim: str,
    analyst_output: str,
    missing: list[str],
) -> list[dict]:
    """Build targeted queries for missing diversity categories."""
    angles = [GAP_TO_ANGLE[m] for m in missing if m in GAP_TO_ANGLE]
    if not angles:
        return []
    return build_multi_angle_queries(claim, analyst_output, angles=angles)
