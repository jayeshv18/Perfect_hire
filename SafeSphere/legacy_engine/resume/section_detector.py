"""Resume section detection using the shared preprocessing pipeline."""

from __future__ import annotations

from app.ingestion.preprocess import segment_sections
from app.models.evidence import SourceSection

# resume label -> evidence source section + context weight
LABEL_TO_SECTION: dict[str, SourceSection] = {
    "experience": SourceSection.EXPERIENCE,
    "internship": SourceSection.INTERNSHIP,
    "projects": SourceSection.PROJECT,
    "certifications": SourceSection.CERTIFICATION,
    "coursework": SourceSection.COURSEWORK,
    "skills": SourceSection.SKILLS,
    "header": SourceSection.HEADER,
    "education": SourceSection.EDUCATION,
    "jd_about": SourceSection.OTHER,
}


class SectionDetector:
    def detect(self, text: str) -> list[dict]:
        segments = segment_sections(text)
        out = []
        for s in segments:
            out.append(
                {
                    "label": s["label"],
                    "content": s["content"],
                    "section": LABEL_TO_SECTION.get(s["label"], SourceSection.OTHER),
                }
            )
        return out