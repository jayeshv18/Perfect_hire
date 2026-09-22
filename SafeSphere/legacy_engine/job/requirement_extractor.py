"""JD requirement extraction — transforms raw JD text into structured requirements."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ingestion.preprocess import segment_sections, split_sentences
from app.models.job import (
    EducationRequirement,
    Requirement,
    RequirementCategory,
    RequirementPriority,
    RequiredExperience,
)
from app.resume.extractor import detect_domains, _DEGREE_PATTERN, is_responsibility_line
from app.skills.normalizer import SkillNormalizer

_YEARS = re.compile(r"(\d+(?:\.\d+)?)\s*\+\s*(?:years?|yrs)", re.IGNORECASE)
_TITLE_FIELD = re.compile(r"(?:job\s*title|title|position|role)\s*[:\-]\s*(.+)", re.IGNORECASE)
_LOCATION_FIELD = re.compile(r"(?:location|loc)\s*[:\-]\s*(.+)", re.IGNORECASE)
_TEAM_FIELD = re.compile(r"(?:department|team)\s*[:\-]\s*(.+)", re.IGNORECASE)
_CERT_KEYWORDS = [
    "certification", "certified", "cissp", "oscp", "cism", "ceh", "ccna", "ccnp",
    "cissp", "cisa", "casp", "security+", "comptia", "gcih", "gsmc", "osep", "aws certified",
    "azure certified", "kubernetes cka", "cks", "gcp certified",
]
_EMPLOYMENT = re.compile(r"full[- ]time|part[- ]time|contract|internship|freelance", re.IGNORECASE)
_SENIORITY = re.compile(r"senior|lead|principal|junior|entry[- ]level|staff|sr\.", re.IGNORECASE)
_PRIORITY_WORDS = re.compile(r"must have|required|essential|mandatory|hard requirement|must-have", re.IGNORECASE)
_PREFERRED_WORDS = re.compile(
    r"preferred|nice to have|nice-to-have|good to have|bonus|plus|desired|a plus", re.IGNORECASE
)

# Explicit prioritization for well-known certifications that act as hard gates.
_HARD_GATE_CERTS = {"CISSP", "OSCP", "CEH", "CISM"}


@dataclass
class RawRequirements:
    title: str = ""
    department: str = ""
    domain: str = ""
    location: str = ""
    employment_type: str = ""
    seniority: str = ""
    experience: RequiredExperience = field(default_factory=RequiredExperience)
    education_reqs: list[EducationRequirement] = field(default_factory=list)
    responsibilities: list[str] = field(default_factory=list)
    mandatory: list[Requirement] = field(default_factory=list)
    preferred: list[Requirement] = field(default_factory=list)
    all_skills: list[str] = field(default_factory=list)


class RequirementExtractor:
    def __init__(self, normalizer: SkillNormalizer) -> None:
        self.normalizer = normalizer
        self._req_seq = 0

    def _next_id(self) -> str:
        self._req_seq += 1
        return f"REQ-{self._req_seq:03d}"

    def extract(self, text: str) -> RawRequirements:
        raw = RawRequirements()
        sections = {s["label"]: s["content"] for s in segment_sections(text)}

        raw.title = self._detect_title(text, sections)
        raw.department = self._first_match(_TEAM_FIELD, text)
        raw.location = self._first_match(_LOCATION_FIELD, text)
        m = _EMPLOYMENT.search(text)
        raw.employment_type = m.group(0) if m else ""
        m = _SENIORITY.search(text)
        raw.seniority = m.group(0) if m else ""
        raw.domain = ", ".join(detect_domains(text)) or ""

        raw.experience = self._extract_experience(text)
        raw.education_reqs = self._extract_education(text)
        raw.responsibilities = self._extract_responsibilities(text, sections)

        reqts_text = (
            sections.get("jd_mandatory", "")
            + "\n"
            + sections.get("jd_requirements", "")
            + "\n"
            + sections.get("jd_certifications", "")
        )
        prefs_text = (
            sections.get("jd_preferred", "")
            + "\n"
            + sections.get("jd_nice_to_have", "")
        )

        # Skills mentioned anywhere inform the profile skill list.
        raw.all_skills = self.normalizer.match_text(reqts_text + "\n" + prefs_text)

        # Requirements from the requirements section (mandatory unless pref keywords)
        for line in self._bullet_lines(reqts_text):
            self._classify_line(raw, line, default_priority=RequirementPriority.MANDATORY)

        # Preferred requirements from the nice-to-have / preferred section
        for line in self._bullet_lines(prefs_text):
            self._classify_line(raw, line, default_priority=RequirementPriority.PREFERRED)

        # If no explicit requirement sections, fall back: scan bullets from the
        # full text, excluding lines already captured as responsibilities.
        if not raw.mandatory and not raw.preferred:
            excluded = set(raw.responsibilities)
            seen = set()
            for line in self._bullet_lines(text):
                if line.rstrip(".") in excluded or line in seen:
                    continue
                seen.add(line)
                self._classify_line(raw, line, default_priority=RequirementPriority.MANDATORY)

        return raw

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _bullet_lines(text: str) -> list[str]:
        lines: list[str] = []
        for line in text.splitlines():
            line = re.sub(r"^[\s\-•·◦‣*▪▫▸›]+", "", line).strip()
            if len(line) >= 3 and not _looks_heading(line):
                lines.append(line)
        return lines

    @staticmethod
    def _detect_title(text: str, sections: dict[str, str]) -> str:
        m = _TITLE_FIELD.search(text)
        if m:
            return m.group(1).strip().split("\n")[0].strip()
        # first substantial short capitalized line
        for line in (text or "").splitlines():
            line = line.strip()
            if 2 <= len(line.split()) <= 8 and sum(1 for t in line.split() if t[:1].isupper()) >= len(line.split()) * 0.6:
                if not _looks_heading(line):
                    return line
        return ""

    def _extract_experience(self, text: str) -> RequiredExperience:
        exp = RequiredExperience(raw="")
        m = _YEARS.search(text)
        if m:
            exp.min_years = float(m.group(1))
            exp.raw = m.group(0)
        else:
            tm = re.search(r"experience\s*[:\-]\s*([^\n.]+)", text, re.IGNORECASE)
            if tm:
                exp.raw = tm.group(1).strip()
                nm = re.search(r"(\d+(?:\.\d+)?)", exp.raw)
                if nm:
                    exp.min_years = float(nm.group(1))
        domain_m = re.search(r"experience (?:in|with|within) ([a-z0-9 ,]+)", text, re.IGNORECASE)
        if domain_m:
            exp.domain = domain_m.group(1).strip()[:80]
        return exp

    def _extract_education(self, text: str) -> list[EducationRequirement]:
        reqs: list[EducationRequirement] = []
        seen = set()
        for line in text.splitlines():
            m = _DEGREE_PATTERN.search(line)
            if not m:
                continue
            degree = m.group(1)
            if degree.lower() in seen:
                continue
            seen.add(degree.lower())
            req = EducationRequirement(degree=degree)
            field_m = re.search(r"in\s+([A-Za-z][A-Za-z ,]*)", line[m.end() :])
            if field_m:
                req.field = field_m.group(1).strip()[:60]
            reqs.append(req)
        return reqs

    def _extract_responsibilities(self, text: str, sections: dict[str, str]) -> list[str]:
        content = sections.get("jd_responsibilities", sections.get("jd_about", ""))
        if not content:
            return []
        duties = []
        for line in self._bullet_lines(content):
            line = line.strip().rstrip(".")
            if len(line.split()) >= 4:
                duties.append(line if not line.lower().startswith(("responsibilities", "duties")) else line)
        return duties[:40]

    def _classify_line(
        self,
        raw: RawRequirements,
        line: str,
        default_priority: RequirementPriority,
    ) -> None:
        if _PREFERRED_WORDS.search(line) and not _PRIORITY_WORDS.search(line):
            priority = RequirementPriority.PREFERRED
        elif _PRIORITY_WORDS.search(line):
            priority = RequirementPriority.MANDATORY
        else:
            priority = default_priority

        added = False
        confidence = 0.82
        importance = 0.9 if priority == RequirementPriority.MANDATORY else 0.45

        # experience
        if _YEARS.search(line) or re.search(r"experience", line, re.IGNORECASE):
            m = _YEARS.search(line)
            if m and raw.experience.min_years <= 0:
                raw.experience.min_years = float(m.group(1))
                raw.experience.raw = line[:160]

        # certifications
        cert = self._find_cert(line)
        if cert:
            name = cert
            if any(ck in cert.lower() for ck in ["certification", "certified"]):
                dm = re.search(r"(certification|certified)\s+[:\-]?\s*(.+)", line, re.IGNORECASE)
                if dm:
                    name = dm.group(2).strip()[:80]
            req = Requirement(
                requirement_id=self._next_id(),
                name=name,
                category=RequirementCategory.CERTIFICATION,
                priority=priority,
                importance=0.95 if name.upper() in _HARD_GATE_CERTS else importance,
                evidence_text=line[:200],
                confidence=confidence + 0.08,
                critical=name.upper() in _HARD_GATE_CERTS,
            )
            (raw.mandatory if priority == RequirementPriority.MANDATORY else raw.preferred).append(req)
            added = True

        # skills
        skill_matches = self.normalizer.match_text(line)
        skills = raw.mandatory if priority == RequirementPriority.MANDATORY else raw.preferred
        for canonical in skill_matches:
            if any(r.category == RequirementCategory.SKILL and r.name == canonical and r.priority == priority for r in skills):
                continue
            skills.append(
                Requirement(
                    requirement_id=self._next_id(),
                    name=canonical,
                    category=RequirementCategory.SKILL,
                    priority=priority,
                    importance=importance,
                    evidence_text=line[:200],
                    confidence=confidence,
                )
            )
            added = True

        # education
        em = _DEGREE_PATTERN.search(line)
        if em and not added:
            req = Requirement(
                requirement_id=self._next_id(),
                name=f"{em.group(1)} in {self._field_after(line, em.end())}".strip(),
                category=RequirementCategory.EDUCATION,
                priority=priority,
                importance=importance,
                evidence_text=line[:200],
                confidence=confidence,
            )
            (raw.mandatory if priority == RequirementPriority.MANDATORY else raw.preferred).append(req)
            added = True

        # responsibility-like or unclassified requests
        if not added and len(line.split()) >= 3:
            req = Requirement(
                requirement_id=self._next_id(),
                name=line[:80],
                category=RequirementCategory.RESPONSIBILITY
                if is_responsibility_line(line)
                else RequirementCategory.OTHER,
                priority=priority,
                importance=importance,
                evidence_text=line[:200],
                confidence=confidence,
            )
            (raw.mandatory if priority == RequirementPriority.MANDATORY else raw.preferred).append(req)

    @staticmethod
    def _field_after(line: str, end: int) -> str:
        m = re.search(r"in\s+([A-Za-z][A-Za-z ,]*)", line[end:])
        return m.group(1).strip()[:60] if m else ""

    def _find_cert(self, line: str) -> str:
        lowered = line.lower()
        for kw in _CERT_KEYWORDS:
            if kw in lowered:
                return kw
        return ""

    @staticmethod
    def _first_match(pattern: re.Pattern, text: str) -> str:
        m = pattern.search(text)
        if m:
            return m.group(1).strip().split("\n")[0].strip()[:60]
        return ""


def _looks_heading(line: str) -> bool:
    from app.ingestion.preprocess import detect_heading

    return detect_heading(line) is not None