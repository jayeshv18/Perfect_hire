"""Canonical Job Profile models."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class RequirementPriority(str, Enum):
    MANDATORY = "MANDATORY"
    PREFERRED = "PREFERRED"


class RequirementCategory(str, Enum):
    SKILL = "SKILL"
    EXPERIENCE = "EXPERIENCE"
    EDUCATION = "EDUCATION"
    CERTIFICATION = "CERTIFICATION"
    RESPONSIBILITY = "RESPONSIBILITY"
    DOMAIN = "DOMAIN"
    OTHER = "OTHER"


class Requirement(BaseModel):
    requirement_id: str
    name: str
    category: RequirementCategory = RequirementCategory.SKILL
    priority: RequirementPriority = RequirementPriority.MANDATORY
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    evidence_text: str = ""
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    critical: bool = False


class RequiredExperience(BaseModel):
    min_years: float = Field(default=0.0, ge=0.0)
    preferred_years: float | None = Field(default=None, ge=0.0)
    seniority: str = ""
    domain: str = ""
    raw: str = ""


class EducationRequirement(BaseModel):
    degree: str = ""
    field: str = ""
    preferred_degree: str = ""
    preferred_field: str = ""
    required: bool = True


class JobProfile(BaseModel):
    """Canonical Job Profile — processed once per batch, shared by all candidates."""

    job_id: str
    title: str = ""
    department: str = ""
    domain: str = ""
    location: str = ""
    employment_type: str = ""
    seniority: str = ""
    mandatory_requirements: list[Requirement] = Field(default_factory=list)
    preferred_requirements: list[Requirement] = Field(default_factory=list)
    required_experience: RequiredExperience = Field(default_factory=RequiredExperience)
    education_requirements: list[EducationRequirement] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)  # canonical, all mentioned
    raw_text_hash: str = ""
    raw_text: str = ""

    def all_requirements(self) -> list[Requirement]:
        return self.mandatory_requirements + self.preferred_requirements

    def requirement(self, requirement_id: str) -> Requirement | None:
        for r in self.all_requirements():
            if r.requirement_id == requirement_id:
                return r
        return None

    def summary_fields(self) -> dict[str, str]:
        return {
            "title": self.title or "Role",
            "domain": self.domain or "not specified",
            "seniority": self.seniority or "not specified",
            "experience": self.required_experience.raw or f"{self.required_experience.min_years:g}+ years",
            "education": "; ".join(f"{e.degree} {e.field}".strip() for e in self.education_requirements) or "not specified",
            "responsibilities": "; ".join(self.responsibilities[:4]) or "not listed",
            "skills": ", ".join(self.skills) or "not listed",
        }