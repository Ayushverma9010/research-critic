"""
retriever.py — backward-compatible wrapper around the literature engine.
"""

from literature.engine import retrieve_literature
from literature.sources import search_all_sources

CONTACT_EMAIL = "captayushverma@gmail.com"


def get_evidence(query: str, per_source: int = 4) -> list[dict]:
    return search_all_sources(query, per_source=per_source)


def get_balanced_evidence(query: str, per_source: int = 2) -> list[dict]:
    result = retrieve_literature(query, per_source=per_source, max_ranked=12)
    return result["papers"]
