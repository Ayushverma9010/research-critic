"""Rule-based query generation — replaces LLM query generator (no extra calls)."""

from literature.query_builder import build_multi_angle_queries


def generate_research_queries(
    user_input: str,
    claim_analysis: str = "",
    assumption_analysis: str = "",
) -> list[str]:
    combined = f"{claim_analysis}\n{assumption_analysis}".strip()
    items = build_multi_angle_queries(user_input, combined)
    return [item["query"] for item in items]
