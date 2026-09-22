"""Text preprocessing that preserves technical information and section context."""

from __future__ import annotations

import re

# Heading patterns for section detection (resumes and JDs).
SECTION_HEADINGS: list[tuple[str, ...]] = [
    # resume sections
    ("experience", "professional experience", "work experience", "employment history", "work history"),
    ("education", "academic background", "educational background", "academics"),
    ("projects", "project experience", "academic projects", "personal projects", "featured projects"),
    ("skills", "technical skills", "core competencies", "technologies", "skill set", "tools & technologies"),
    ("certifications", "certification", "licenses", "licenses & certifications", "certifications and licenses"),
    ("header", "summary", "profile", "objective", "professional summary", "about"),
    ("internship", "internships"),
    ("coursework", "relevant coursework"),
    ("additional", "achievements", "awards", "publications", "interests", "languages"),
    # JD sections
    ("jd_about", "about the role", "about the job", "the role"),
    ("jd_responsibilities", "responsibilities", "what you'll do", "responsibilities and duties", "key responsibilities"),
    ("jd_requirements", "requirements", "what we're looking for", "qualifications", "what we are looking for", "skills and qualifications"),
    ("jd_mandatory", "mandatory requirements", "mandatory", "must have", "hard requirements", "minimum requirements", "required skills", "essential skills"),
    ("jd_certifications", "certifications required", "certification required", "certificate required", "certificates required", "certs required", "licenses required"),
    ("jd_preferred", "preferred", "preferred qualifications", "preferred skills", "preferred requirements", "desired skills"),
    ("jd_nice_to_have", "nice to have", "nice-to-have", "good to have", "bonus points"),
    ("jd_benefits", "benefits", "perks"),
]

SKILL_SECTION_ONLY = ("skills", "certifications", "coursework")


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return re.sub(r"[ \t]+\n", "\n", text).strip()


def strip_artifacts(text: str) -> str:
    text = re.sub(r"\f", "\n", text)
    text = re.sub(r"^.*Page \d+.*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^[-—–*•·]+$", "", text, flags=re.MULTILINE)
    text = re.sub(r"[•·‣◦]+", "; ", text)
    text = re.sub(r"[\u2022\u25aa\u25cf\u25e6\u2043]", "; ", text)
    return text


def normalize_sentence_spacing(text: str) -> str:
    text = re.sub(r"([.:;])\s+", r"\1 ", text)
    text = re.sub(r"([a-z])\s*\.\s*([a-z])", r"\1. \2", text, flags=re.IGNORECASE)
    return text


def split_sentences(text: str) -> list[str]:
    lines = []
    for seg in re.split(r"(?<=[.!?])\s+|(?<=[.!?])\n", text):
        seg = seg.strip()
        if seg:
            lines.append(seg)
    return lines


def detect_heading(line: str) -> str | None:
    """Return the normalized section label a line maps to, if any."""
    stripped = re.sub(r"^[#\-—*•\d\.\)\s:]+", "", line.strip()).strip().lower()
    stripped = re.sub(r"[\s_\-]+", " ", stripped)
    stripped = re.sub(r"[^a-z0-9 ]", "", stripped)
    for entry in SECTION_HEADINGS:
        label = entry[0]
        variants = entry[1:]
        if stripped == label or stripped in variants:
            return label
    return None


def segment_sections(text: str) -> list[dict]:
    """Split text into (label, content) segments using detected headings."""
    segments: list[dict] = []
    current: dict | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            # preserve a single blank separator inside the current segment so
            # downstream block-splitting (roles/projects) keeps working
            if current is not None and current["lines"] and current["lines"][-1] != "":
                current["lines"].append("")
            continue
        heading = detect_heading(line) if _looks_like_heading(line) else None
        if heading is not None:
            current = {"label": heading, "lines": []}
            segments.append(current)
            continue
        if current is None:
            current = {"label": "header", "lines": []}
            segments.append(current)
        current["lines"].append(line)

    return [
        {
            "label": s["label"],
            "content": "\n".join(s["lines"]).strip(),
            "line_count": len(s["lines"]),
        }
        for s in segments
        if s["lines"]
    ]


def _looks_like_heading(line: str) -> bool:
    stripped = line.strip()
    if len(stripped) > 60:
        return False
    if len(stripped) < 2:
        return False
    return True