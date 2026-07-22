"""Claim decomposition — extract searchable terms from claim + analyst output."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ClaimDecomposition:
    raw_claim: str
    main_claim: str
    core_terms: str
    key_entities: list[str]
    search_context: str

    def format_for_queries(self) -> str:
        return self.core_terms or self.main_claim or self.raw_claim


def decompose_claim(claim: str, analyst_output: str = "") -> ClaimDecomposition:
    raw = claim.strip()
    main_claim = _extract_section(analyst_output, "Main claim") or raw

    core_source = main_claim if len(main_claim) > 10 else raw
    core_terms = _extract_core_terms(core_source)
    entities = _extract_entities(f"{main_claim} {analyst_output}")

    if entities:
        entity_str = " ".join(entities[:6])
        if entity_str.lower() not in core_terms.lower():
            core_terms = f"{core_terms} {entity_str}".strip()

    core_terms = _clean_query(core_terms)[:140]
    search_context = _clean_query(f"{core_terms} {raw}")[:200]

    return ClaimDecomposition(
        raw_claim=raw,
        main_claim=main_claim.strip(),
        core_terms=core_terms,
        key_entities=entities,
        search_context=search_context,
    )


def _extract_section(text: str, heading: str) -> str:
    match = re.search(
        rf"##\s*{re.escape(heading)}\s*\n(.+?)(?=\n##|\Z)",
        text,
        re.DOTALL | re.IGNORECASE,
    )
    return match.group(1).strip() if match else ""


def _extract_core_terms(text: str) -> str:
    cleaned = re.sub(
        r"\b(can|could|does|do|is|are|will|would|should|how|what|why|whether|"
        r"directly|simply|really|actually|the|a|an|this|that)\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"[^\w\s\-]", " ", cleaned)
    words = [w for w in cleaned.split() if len(w) > 2]
    seen: set[str] = set()
    terms: list[str] = []
    for word in words:
        lower = word.lower()
        if lower not in seen:
            seen.add(lower)
            terms.append(word)
    return " ".join(terms[:10])


def _extract_entities(text: str) -> list[str]:
    """Pull gene/drug-like tokens and hyphenated biomedical terms."""
    patterns = [
        r"\b[A-Z]{2,10}[-]?\d*\b",  # PD-L1, PD1, BRCA1
        r"\b[a-z]+(?:[-/][a-z0-9]+)+\b",  # anti-PD-1
        r"\b(?:anti|pro)-[\w-]+\b",
    ]
    found: list[str] = []
    seen: set[str] = set()
    for pattern in patterns:
        for match in re.findall(pattern, text, re.IGNORECASE):
            token = match.strip()
            key = token.lower()
            if key not in seen and len(token) > 2:
                seen.add(key)
                found.append(token)
    return found[:8]


def _clean_query(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()
