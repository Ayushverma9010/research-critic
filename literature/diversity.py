"""Evidence diversity check before scientific review."""

from __future__ import annotations

from dataclasses import dataclass, field

from literature.ranking import HUMAN_KEYWORDS, infer_study_type


@dataclass
class DiversityReport:
    supporting: bool = False
    contradicting: bool = False
    limitations: bool = False
    human_evidence: bool = False
    mechanistic: bool = False
    complete: bool = False
    missing: list[str] = field(default_factory=list)
    message: str = ""
    checklist: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "supporting": self.supporting,
            "contradicting": self.contradicting,
            "limitations": self.limitations,
            "human_evidence": self.human_evidence,
            "mechanistic": self.mechanistic,
            "complete": self.complete,
            "missing": self.missing,
            "message": self.message,
            "checklist": self.checklist,
        }


def check_diversity(papers: list[dict]) -> DiversityReport:
    report = DiversityReport()

    for paper in papers:
        angle = paper.get("search_angle", "")
        origin = (paper.get("query_origin") or "").lower()
        text = f"{paper.get('title', '')} {paper.get('abstract', '')}"

        if angle == "supporting" or "supporting" in origin:
            report.supporting = True
        if angle == "contradicting" or "contradiction" in origin:
            report.contradicting = True
        if angle == "limitations" or "limitation" in origin:
            report.limitations = True
        if angle == "mechanistic" or "mechanistic" in origin:
            report.mechanistic = True
        if angle in ("clinical", "failed") or "clinical" in origin or "failed" in origin:
            report.human_evidence = True

        tier, _ = infer_study_type(paper)
        if tier <= 4 or HUMAN_KEYWORDS.search(text):
            report.human_evidence = True
        if tier <= 6 and (
            angle == "mechanistic"
            or "mechanism" in text.lower()
            or "pathway" in text.lower()
            or "molecular" in text.lower()
        ):
            report.mechanistic = True

    report.checklist = {
        "Supporting papers": report.supporting,
        "Contradicting papers": report.contradicting,
        "Limitation papers": report.limitations,
        "Human/clinical evidence": report.human_evidence,
        "Mechanistic evidence": report.mechanistic,
    }
    report.missing = [name for name, ok in report.checklist.items() if not ok]
    report.complete = len(report.missing) == 0

    lines = ["**Evidence diversity check:**"]
    for name, ok in report.checklist.items():
        lines.append(f"{'✓' if ok else '✗'} {name}")

    if report.complete:
        lines.append("\nEvidence search covers all required angles.")
        report.message = "\n".join(lines)
    else:
        missing = ", ".join(report.missing)
        lines.append(f"\n**Evidence search incomplete.** Missing: {missing}.")
        lines.append("Conclusions must account for these gaps — do not overclaim.")
        report.message = "\n".join(lines)

    return report
