"""
Feature 5: Paper Reality Check

Pipeline: PDF → metadata + section extraction → Critical Reviewer (1 LLM call)
No external literature retrieval needed.
"""

from __future__ import annotations

from pathlib import Path

from agents.critical_reviewer import review_uploaded_paper
from knowledge.paper_metadata import extract_metadata
from knowledge.pdf_parser import extract_sections_from_pdf, extract_sections_from_text
from literature.ranking import infer_study_type


def _sections_from_bytes(raw: bytes, filename: str) -> tuple[dict[str, str], str]:
    if filename.lower().endswith(".pdf"):
        try:
            import fitz

            doc = fitz.open(stream=raw, filetype="pdf")
            full_text = "\n".join(page.get_text("text") or "" for page in doc)
            doc.close()
            return extract_sections_from_text(full_text), full_text
        except Exception:
            tmp = Path("_tmp_upload.pdf")
            tmp.write_bytes(raw)
            try:
                sections = extract_sections_from_pdf(tmp)
                full_text = sections.get("full_text", "")
                return sections, full_text
            finally:
                tmp.unlink(missing_ok=True)
    for encoding in ("utf-8", "latin-1"):
        try:
            full_text = raw.decode(encoding)
            return extract_sections_from_text(full_text), full_text
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode uploaded file.")


def analyze_paper(paper_text: str = "", title: str = "", *, raw_bytes: bytes | None = None, filename: str = "") -> dict:
    """
    Analyze an uploaded paper. Returns {review, metadata, tier, sections_found}.
    Uses 1 LLM call via review_uploaded_paper().
    """
    if raw_bytes is not None:
        sections, full_text = _sections_from_bytes(raw_bytes, filename or "upload.pdf")
    else:
        full_text = paper_text
        sections = extract_sections_from_text(paper_text)

    metadata = extract_metadata(full_text, title_hint=title, sections=sections)

    paper_for_tier = {
        "title": metadata.title,
        "abstract": sections.get("abstract") or sections.get("body", "")[:2000],
        "study_type": "",
    }
    tier, tier_label = infer_study_type(paper_for_tier)

    review = review_uploaded_paper(
        sections,
        metadata.format_block(),
        inferred_tier=tier,
        tier_label=tier_label,
    )

    return {
        "review": review,
        "metadata": metadata,
        "tier": tier,
        "tier_label": tier_label,
        "sections_found": [k for k in sections if k != "full_text"],
    }


def analyze_paper_legacy(paper_text: str, title: str = "") -> str:
    """Backward-compatible string return."""
    return analyze_paper(paper_text=paper_text, title=title)["review"]
