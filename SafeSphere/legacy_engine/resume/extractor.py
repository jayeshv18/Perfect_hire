"""Hybrid resume information extraction (regex + heuristics + optional NER/LLM)."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.ingestion.preprocess import split_sentences
from app.models.candidate import (
    CandidateProfile,
    CertificationEntry,
    Contact,
    EducationEntry,
    ExperienceEntry,
    ProjectEntry,
)
from app.security.prompt_safety import detect_injection
from app.skills.normalizer import SkillNormalizer

_PHONE = re.compile(r"(?<!\d)(\+?\d[\d\s().-]{7,15}\d)(?!\d)")
_YEAR = re.compile(r"\b(19\d{2}|20\d{2})\b")
_MONTH_YEAR = re.compile(
    r"\b(?:([A-Za-z]{3,9})[\s.,-]*)?(19\d{2}|20\d{2})\b"
)
_DATE_RANGE = re.compile(
    r"(?P<start>\b(?:[A-Za-z]{3,9}\s*)?\s*(?:19\d{2}|20\d{2})\b)"
    r"\s*(?:-|–|—|to|until)\s*"
    r"(?P<end>\b(?:[A-Za-z]{3,9}\s*)?\s*(?:19\d{2}|20\d{2}|present|current|now)\b)",
    re.IGNORECASE,
)

_DEGREE_KEYWORDS = [
    "b.sc", "b.s.", "b.tech", "bs", "bachelor", "bca", "be/", "b.e.",
    "m.sc", "m.s.", "m.tech", "ms", "master", "mca", "mba", "m.e.",
    "ph.d", "phd", "doctorate", "diploma", "associate",
]
_DEGREE_PATTERN = re.compile(
    r"\b(ph\.?d\.?|doctorate|master[’' ]s|m\.?s\.?|m\.?tech|m\.?sc\.?|mca|mba|"
    r"bachelor[’' ]s|b\.?s\.?|b\.?tech|b\.?sc\.?|bca|b\.?e\.?|a\.?s\.?|diploma|associate)\b",
    re.IGNORECASE,
)
_ACTION_VERBS = [
    "designed", "deployed", "developed", "implemented", "built", "managed", "led",
    "architected", "engineered", "optimized", "improved", "integrated", "automated",
    "performed", "conducted", "maintained", "migrated", "scaled", "hardened",
    "monitored", "secured", "audited", "delivered", "created", "established",
    "analyzed", "reduced", "increased", "achieved", "spearheaded", "owned",
    "provisioned", "administered", "configured", "troubleshot", "supported",
]
_DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "Cybersecurity": ["cyber", "security", "pentest", "penetration", "siem", "soc", "incident response", "fortinet", "firewall"],
    "Cloud": ["cloud", "aws", "azure", "gcp", "serverless", "kubernetes", "distributed systems"],
    "Data Science": ["data science", "machine learning", "statistics", "analytics", "pandas", "numpy", "nlp"],
    "DevOps": ["devops", "ci/cd", "terraform", "ansible", "jenkins", "sre", "site reliability"],
    "Software Engineering": ["software", "backend", "frontend", "full-stack", "full stack", "web development", "microservices"],
    "Embedded Systems": ["embedded", "rtos", "firmware", "microcontroller", "fpga", "arm cortex"],
    "Data Engineering": ["data pipeline", "etl", "spark", "airflow", "data warehouse", "big data"],
    "Networking": ["networking", "tcp/ip", "dns", "routing", "switching", "load balancer"],
    "AI/ML Engineering": ["artificial intelligence", "deep learning", "llm", "recommendation system"],
    "Mobile Development": ["android", "ios", "react native", "flutter", "swift"],
}

_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
}


def parse_date_range(text: str) -> tuple[str, str, float]:
    """Return (start, end, duration_years) parsed from a date range string."""
    m = _DATE_RANGE.search(text)
    if not m:
        return "", "", 0.0
    start, end = m.group("start").strip().title(), m.group("end").strip()
    end_year = _end_year(end)
    duration = _duration_between(start, end)
    return start, end, duration


def _end_year(token: str) -> int | None:
    y = _YEAR.search(token)
    return int(y.group(1)) if y else (date.today().year if token.lower() in ("present", "current", "now") else None)


def _duration_between(start: str, end: str) -> float:
    start_year = _YEAR.search(start)
    end_year = _end_year(end)
    if not start_year or end_year is None:
        return 0.0
    sy, ey = int(start_year.group(1)), end_year
    sm, em = 1.0, 1.0
    for token in start.split():
        if token[:3].lower() in _MONTHS:
            sm = _MONTHS[token[:3].lower()]
            break
    for token in end.split():
        if token[:3].lower() in _MONTHS:
            em = _MONTHS[token[:3].lower()]
            break
    years = (ey - sy) + (em - sm) / 12.0
    return max(0.0, years)


def detect_domains(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for domain, keywords in _DOMAIN_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            found.append(domain)
    return found


def is_responsibility_line(line: str) -> bool:
    low = line.lower().lstrip("-•;: ")
    return any(low.startswith(v) or f" {v} " in f" {low} " for v in _ACTION_VERBS)


def _find_context_sentence(text: str, needle_canonical: str, aliases: list[str]) -> str:
    """Return the best evidence sentence containing the skill (or its alias)."""
    needles = [needle_canonical.lower()] + [a.lower() for a in aliases]
    best = ""
    for sent in split_sentences(text):
        low = sent.lower()
        if any(n in low for n in needles if n):
            if best and is_responsibility_line(sent) and not is_responsibility_line(best):
                best = sent
                break
            if not best:
                best = sent
    return best


class ResumeExtractor:
    def __init__(self, normalizer: SkillNormalizer, ner=None, llm=None) -> None:
        self.normalizer = normalizer
        self.ner = ner
        self.llm = llm

    def extract(self, text: str, candidate_id: str, source_file: str) -> CandidateProfile:
        profile = CandidateProfile(candidate_id=candidate_id, source_file=source_file)
        profile.extraction_confidence = self._overall_confidence(text)

        # Contact / identity
        contact = Contact()
        contact.email = self.ner.email(text) if self.ner else self._email(text)
        contact.phone = self._phone(text)
        contact.name = self.ner.person_name(text) if self.ner else self._regex_name(text)
        urls = self.ner.urls(text) if self.ner else self._urls(text)
        for u in urls:
            low = u.lower()
            if "linkedin" in low:
                contact.linkedin = u
            elif "github" in low:
                contact.github = u
            elif "http" in low:
                contact.portfolio = u
        profile.contact = contact

        sections = self._segments(text)
        profile.education = self._extract_education(sections)
        profile.experience = self._extract_experience(sections)
        profile.projects = self._extract_projects(sections)
        profile.certifications = self._extract_certifications(sections)
        profile.skills = self._extract_skills(sections)
        profile.domains = detect_domains(text)
        profile.total_duration_years = sum(e.duration_years for e in profile.experience)

        if detect_injection(text):
            profile.extraction_confidence = min(profile.extraction_confidence, 0.2)
        return profile

    # -- email / phone / urls / name ------------------------------------------
    @staticmethod
    def _email(text: str) -> str:
        m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
        return m.group(0) if m else ""

    @staticmethod
    def _phone(text: str) -> str:
        m = _PHONE.search(text)
        return m.group(1).strip() if m else ""

    @staticmethod
    def _urls(text: str) -> list[str]:
        return re.findall(r"(?:(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com)/[^\s]+)", text)

    @staticmethod
    def _regex_name(text: str) -> str:
        lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
        for ln in lines[:6]:
            tokens = ln.split()
            if 1 <= len(tokens) <= 4 and all(t[:1].isupper() for t in tokens if t):
                if re.search(r"[@/]", ln):
                    continue
                return " ".join(tokens)
        return ""

    @staticmethod
    def _overall_confidence(text: str) -> float:
        conf = 0.6
        if len(text) > 500:
            conf += 0.2
        if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text):
            conf += 0.1
        return min(1.0, conf)

    # -- segmentation ---------------------------------------------------------
    def _segments(self, text: str) -> dict[str, str]:
        from app.ingestion.preprocess import segment_sections

        out: dict[str, str] = {}
        for seg in segment_sections(text):
            label = seg["label"]
            out[label] = out.get(label, "") + "\n" + seg["content"]
        return out

    # -- section extractors ---------------------------------------------------
    def _extract_education(self, sections: dict[str, str]) -> list[EducationEntry]:
        raw = sections.get("education", "")
        entries: list[EducationEntry] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            m = _DEGREE_PATTERN.search(line)
            if not m:
                continue
            entry = EducationEntry()
            entry.degree = m.group(1)
            rest = line[: m.start()] + " " + line[m.end() :]
            parts = [p for p in re.split(r"[|;·,]\s*", rest) if p.strip()]
            for part in parts:
                y = _YEAR.search(part)
                if y:
                    entry.graduation_year = y.group(1)
                    continue
                low = part.lower()
                if any(
                    token in low
                    for token in (
                        "university", "college", "institute", "school",
                        " of technology", " iit", " nit", "academy", "universit",
                    )
                ) and len(part.split()) >= 2:
                    entry.institution = part.strip()
                elif not entry.field:
                    entry.field = part.strip()
                elif not entry.institution:
                    entry.institution = part.strip()
            if entry.degree or entry.institution:
                entries.append(entry)
        return entries

    def _extract_experience(self, sections: dict[str, str]) -> list[ExperienceEntry]:
        raw = sections.get("experience", "") + "\n" + sections.get("internship", "")
        return self._parse_blocks(raw, kind="experience")

    def _extract_projects(self, sections: dict[str, str]) -> list[ProjectEntry]:
        raw = sections.get("projects", "")
        return self._parse_blocks(raw, kind="project")

    def _parse_blocks(self, raw: str, kind: str) -> list[Any]:
        """Split a section into role/project blocks and parse each."""
        blocks = self._split_blocks(raw)
        out: list[Any] = []
        for block in blocks:
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            if kind == "experience":
                entry = ExperienceEntry()
                self._fill_header(entry, lines[0])
                for line in lines[1:]:
                    if is_responsibility_line(line):
                        entry.responsibilities.append(line.lstrip("-•;: ").strip())
                    else:
                        entry.responsibilities.append(line.lstrip("-•;: ").strip())
                start, end, dur = parse_date_range(block)
                entry.start_date, entry.end_date, entry.duration_years = start, end, dur
                entry.technologies = self.normalizer.match_text(block)
                entry.domain = ", ".join(detect_domains(block))
                out.append(entry)
            else:
                entry = ProjectEntry()
                entry.title = lines[0]
                entry.description = " ".join(lines[1:])[:600]
                start, end, dur = parse_date_range(block)
                entry.duration_years = dur
                entry.technologies = self.normalizer.match_text(block)
                entry.domain = ", ".join(detect_domains(block))
                out.append(entry)
        return out

    def _split_blocks(self, raw: str) -> list[str]:
        lines = raw.splitlines()
        blocks: list[str] = []
        current: list[str] = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                if current:
                    blocks.append("\n".join(current))
                    current = []
                continue
            current.append(stripped)
        if current:
            blocks.append("\n".join(current))
        return blocks

    def _fill_header(self, entry: ExperienceEntry, first_line: str) -> None:
        line = _DATE_RANGE.sub(" ", first_line)
        parts = [p.strip() for p in re.split(r"[|;·,]\s*", line) if p.strip()]
        if not parts:
            return
        entry.title = parts[0]
        company_candidates = [p for p in parts[1:] if _company_like(p)]
        entry.company = company_candidates[0] if company_candidates else (parts[1] if len(parts) > 1 else "")

    def _extract_certifications(self, sections: dict[str, str]) -> list[CertificationEntry]:
        raw = sections.get("certifications", "")
        certs: list[CertificationEntry] = []
        for line in raw.splitlines():
            line = line.strip().rstrip(".")
            if not line or line.lower().startswith(("certification", "license")):
                continue
            entry = CertificationEntry()
            parts = [p for p in re.split(r"[|;·]\s*", line) if p.strip()]
            entry.name = parts[0] if parts else line
            for part in parts[1:]:
                if _YEAR.search(part):
                    entry.date = _YEAR.search(part).group(1)
                else:
                    entry.issuer = part
            certs.append(entry)
        return certs

    def _extract_skills(self, sections: dict[str, str]) -> list[Any]:
        from app.models.evidence import EvidenceRecord, SkillClaim, SourceSection
        from app.config import thresholds as thresholds_cfg

        context_weights = thresholds_cfg()["context_weight"]
        claims: dict[str, SkillClaim] = {}

        # 1) Skills-section bare mentions (explicit=False, evidence strength low)
        skills_raw = sections.get("skills", "")
        if skills_raw:
            for canonical in self.normalizer.match_text(skills_raw):
                claim = claims.setdefault(
                    canonical, SkillClaim(raw_skill=canonical, canonical_skill=canonical)
                )
                claim.category = self.normalizer.ontology.category(canonical)
                ctx = float(context_weights.get("SKILLS", 0.3))
                claim.evidence.append(
                    EvidenceRecord(
                        evidence_id=f"EV-{len(claim.evidence)}-{canonical}",
                        skill_canonical=canonical,
                        source_section=SourceSection.SKILLS,
                        evidence_text=_context( skills_raw, canonical, 160),
                        confidence=0.7,
                        explicit=False,
                        context_weight=ctx,
                        depth=0.2,
                    )
                )

        # 2) Free-text mentions in experience/projects/internship/coursework
        for label, section_enum in (
            ("experience", SourceSection.EXPERIENCE),
            ("projects", SourceSection.PROJECT),
            ("internship", SourceSection.INTERNSHIP),
            ("coursework", SourceSection.COURSEWORK),
            ("header", SourceSection.HEADER),
        ):
            content = sections.get(label, "")
            if not content:
                continue
            section_key = section_enum.value
            ctx = float(context_weights.get(section_key, 0.3))
            for canonical in self.normalizer.match_text(content):
                claim = claims.setdefault(
                    canonical, SkillClaim(raw_skill=canonical, canonical_skill=canonical)
                )
                claim.category = self.normalizer.ontology.category(canonical)
                sentence = _find_context_sentence(content, canonical, [])
                explicit = is_responsibility_line(sentence or content)
                depth = _depth_of(sentence or content)
                # attach duration/recency when inside a dated block
                dur, rec = _block_aging(label, content, canonical)
                confidence = 0.75 + 0.15 * explicit + 0.05 * (0.0 if sentence else 0.3)
                claim.evidence.append(
                    EvidenceRecord(
                        evidence_id=f"EV-{len(claim.evidence)}-{canonical}",
                        skill_canonical=canonical,
                        source_section=section_enum,
                        evidence_text=sentence or _context(content, canonical, 160),
                        confidence=min(1.0, confidence),
                        explicit=explicit,
                        duration_years=dur,
                        recency_years=rec,
                        context_weight=ctx,
                        depth=depth,
                        relevance=1.0 if section_enum in (SourceSection.EXPERIENCE, SourceSection.PROJECT) else 0.9,
                    )
                )
        return list(claims.values())


def _context(text: str, needle: str, width: int) -> str:
    idx = text.lower().find(needle.lower())
    if idx == -1:
        return text[:width]
    start = max(0, idx - width // 4)
    snippet = text[start : idx + width].strip()
    return snippet


def _depth_of(sentence: str) -> float:
    if not sentence:
        return 0.2
    low = sentence.lower()
    depth = 0.4
    if any(v in low for v in _ACTION_VERBS):
        depth += 0.3
    if any(num in low for num in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]):
        depth += 0.15
    if len(low.split()) >= 8:
        depth += 0.15
    return min(1.0, depth)


def _block_aging(label: str, content: str, canonical: str) -> tuple[float, float]:
    """Best-effort (duration, recency_years) for a skill mention within a section."""
    blocks = [b for b in content.split("\n\n") if b.strip()]
    for block in blocks:
        if canonical.lower() in block.lower():
            _, _, dur = parse_date_range(block)
            end_year = None
            m = _DATE_RANGE.search(block)
            if m:
                end_token = m.group("end")
                end_year = _end_year(end_token)
            recency = (date.today().year - end_year) if end_year else None
            return dur, recency
    return 0.0, None


def _field_like(part: str) -> bool:
    return len(part) > 2 and not _YEAR.match(part)


def _company_like(part: str) -> bool:
    return len(part) >= 3 and not _YEAR.search(part)