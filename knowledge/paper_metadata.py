"""Extract metadata from uploaded paper text."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class PaperMetadata:
    title: str = ""
    year: str = ""
    doi: str = ""
    journal: str = ""
    section_coverage: list[str] | None = None

    def format_block(self) -> str:
        sections = ", ".join(self.section_coverage or [])
        return (
            f"Title: {self.title or 'Unknown'}\n"
            f"Year: {self.year or 'Unknown'}\n"
            f"DOI: {self.doi or 'n/a'}\n"
            f"Journal: {self.journal or 'n/a'}\n"
            f"Sections extracted: {sections or 'body only'}"
        )


def extract_metadata(full_text: str, title_hint: str = "", sections: dict | None = None) -> PaperMetadata:
    text = full_text[:8000]
    title = title_hint.strip()

    if not title:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for line in lines[:8]:
            if 20 <= len(line) <= 200 and not line.lower().startswith("abstract"):
                title = line
                break

    year_match = re.search(r"\b(19|20)\d{2}\b", text[:3000])
    year = year_match.group(0) if year_match else ""

    doi_match = re.search(r"\b(10\.\d{4,9}/[^\s\])>]+)", text)
    doi = doi_match.group(1).rstrip(".,;") if doi_match else ""

    journal = ""
    journal_match = re.search(
        r"(?i)(?:journal|published in|source)[:\s]+([^\n]{5,80})",
        text[:4000],
    )
    if journal_match:
        journal = journal_match.group(1).strip()

    section_coverage = list(sections.keys()) if sections else []
    section_coverage = [s for s in section_coverage if s != "full_text"]

    return PaperMetadata(
        title=title,
        year=year,
        doi=doi,
        journal=journal,
        section_coverage=section_coverage,
    )
