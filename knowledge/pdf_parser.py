"""PyMuPDF-based scientific section extraction."""

import re
from pathlib import Path

SECTION_PATTERNS = [
    ("abstract", r"\babstract\b"),
    ("introduction", r"\bintroduction\b"),
    ("methods", r"\b(methods|materials and methods|methodology)\b"),
    ("results", r"\bresults\b"),
    ("discussion", r"\bdiscussion\b"),
    ("limitations", r"\blimitations\b"),
    ("conclusion", r"\b(conclusion|conclusions)\b"),
    ("references", r"\breferences\b"),
]


def extract_sections_from_pdf(pdf_path: Path) -> dict[str, str]:
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError("Install pymupdf: pip install pymupdf") from exc

    doc = fitz.open(pdf_path)
    full_text = "\n".join(page.get_text("text") for page in doc)
    doc.close()

    return extract_sections_from_text(full_text)


def extract_sections_from_text(text: str) -> dict[str, str]:
    normalized = re.sub(r"\r\n?", "\n", text)
    lines = normalized.split("\n")

    headings: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or len(stripped) > 80:
            continue
        lower = stripped.lower()
        for section_name, pattern in SECTION_PATTERNS:
            if re.search(pattern, lower):
                headings.append((idx, section_name))
                break

    sections: dict[str, str] = {"full_text": normalized[:50000]}
    if not headings:
        sections["body"] = normalized[:15000]
        return sections

    for i, (start_idx, name) in enumerate(headings):
        end_idx = headings[i + 1][0] if i + 1 < len(headings) else len(lines)
        content = "\n".join(lines[start_idx:end_idx]).strip()
        if content:
            if name in sections:
                sections[name] += "\n" + content
            else:
                sections[name] = content[:12000]

    if "abstract" not in sections:
        abstract_match = re.search(
            r"(?is)\babstract\b[:\s]*(.{100,2500}?)(?=\n\s*(introduction|keywords|1\.|\bbackground\b))",
            normalized,
        )
        if abstract_match:
            sections["abstract"] = abstract_match.group(1).strip()

    return sections
