"""Literature retrieval package."""

from literature.claim_decomposition import decompose_claim
from literature.engine import retrieve_literature, search_failure_literature
from literature.query_builder import build_multi_angle_queries

__all__ = [
    "decompose_claim",
    "retrieve_literature",
    "search_failure_literature",
    "build_multi_angle_queries",
]
