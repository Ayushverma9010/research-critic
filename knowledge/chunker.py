"""Chunk scientific paper sections for vector storage."""

from config import CHUNK_OVERLAP, CHUNK_SIZE, MAX_CHUNKS_PER_PAPER


def chunk_text(text: str, section: str, paper_id: str) -> list[dict]:
    text = text.strip()
    if not text:
        return []

    chunks: list[dict] = []
    start = 0
    index = 0
    while start < len(text) and index < MAX_CHUNKS_PER_PAPER:
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            break_at = text.rfind(". ", start, end)
            if break_at > start + CHUNK_SIZE // 2:
                end = break_at + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(
                {
                    "id": f"{paper_id}_{section}_{index}",
                    "content": piece,
                    "section": section,
                    "paper_id": paper_id,
                }
            )
            index += 1
        start = max(end - CHUNK_OVERLAP, end)
    return chunks


def chunk_paper_sections(paper: dict, sections: dict[str, str]) -> list[dict]:
    paper_id = paper.get("doi") or paper.get("pmid") or paper.get("title", "paper")
    paper_id = str(paper_id).replace("/", "_")[:80]

    all_chunks: list[dict] = []
    priority = [
        "methods", "results", "limitations", "discussion",
        "conclusion", "introduction", "abstract", "body",
    ]
    seen_sections = set()
    for section_name in priority:
        if section_name in sections and section_name not in seen_sections:
            seen_sections.add(section_name)
            for chunk in chunk_text(sections[section_name], section_name, paper_id):
                chunk["metadata"] = {
                    "title": paper.get("title"),
                    "authors": ", ".join(paper.get("authors") or [])[:200],
                    "year": str(paper.get("year") or ""),
                    "journal": paper.get("journal") or "",
                    "doi": paper.get("doi") or "",
                    "study_type": paper.get("study_type") or "",
                    "section": section_name,
                    "paper_id": paper_id,
                    "source": paper.get("source") or "",
                }
                all_chunks.append(chunk)
    return all_chunks
