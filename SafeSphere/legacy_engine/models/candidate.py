"""Candidate profile models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.evidence import SkillClaim


class Contact(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""


class EducationEntry(BaseModel):
    degree: str = ""
    institution: str = ""
    field: str = ""
    graduation_year: str = ""
    gpa: str = ""
    coursework: list[str] = Field(default_factory=list)


class ExperienceEntry(BaseModel):
    company: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    duration_years: float = Field(default=0.0, ge=0.0)
    responsibilities: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    domain: str = ""
    seniority: str = ""


class ProjectEntry(BaseModel):
    title: str = ""
    description: str = ""
    technologies: list[str] = Field(default_factory=list)
    domain: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    duration_years: float = Field(default=0.0, ge=0.0)


class CertificationEntry(BaseModel):
    name: str = ""
    issuer: str = ""
    date: str = ""
    domain: str = ""
    duration_years: float = Field(default=0.0, ge=0.0)


class CandidateProfile(BaseModel):
    candidate_id: str = ""
    source_file: str = ""
    contact: Contact = Field(default_factory=Contact)
    education: list[EducationEntry] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[CertificationEntry] = Field(default_factory=list)
    skills: list[SkillClaim] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    total_duration_years: float = Field(default=0.0, ge=0.0)
    extraction_confidence: float = Field(default=0.5, ge=0.0, le=1.0)

    def canonical_skill_set(self) -> set[str]:
        return {s.canonical_skill for s in self.skills}

    def summary_fields(self) -> dict[str, str]:
        return {
            "name": self.contact.name or "Candidate",
            "email": self.contact.email,
            "education": "; ".join(f"{e.degree} {e.field} @ {e.institution}".strip() for e in self.education) or "not listed",
            "experience_years": f"{self.total_duration_years:.1f}",
            "experience": "; ".join(
                f"{e.title} @ {e.company}" for e in self.experience if e.title or e.company
            ) or "not listed",
            "projects": "; ".join(p.title for p in self.projects if p.title) or "not listed",
            "certifications": "; ".join(c.name for c in self.certifications if c.name) or "not listed",
            "skills": ", ".join(sorted(s.canonical_skill for s in self.skills)) or "not listed",
            "domains": ", ".join(self.domains) or "not listed",
        }