from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models.contracts import CandidateProfile, Evidence, JobProfile


class IntelligenceService(ABC):
    @abstractmethod
    def process_job_document(self, document: Any, *, source: str = "upload") -> JobProfile:
        raise NotImplementedError

    @abstractmethod
    def process_resume_document(self, document: Any, *, source: str = "upload") -> CandidateProfile:
        raise NotImplementedError

    @abstractmethod
    def extract_evidence(self, document: Any, *, source: str = "upload") -> list[Evidence]:
        raise NotImplementedError


class DemoIntelligenceService(IntelligenceService):
    def process_job_document(self, document: Any, *, source: str = "upload") -> JobProfile:
        title = "Senior Python Engineer"
        domain = "software_engineering"
        seniority = "senior"
        requirements = [
            {"name": "Python", "category": "language", "requirement_type": "skill", "mandatory": True, "importance": 1.0},
            {"name": "SQL", "category": "database", "requirement_type": "skill", "mandatory": True, "importance": 0.9},
            {"name": "AWS", "category": "cloud", "requirement_type": "skill", "mandatory": False, "importance": 0.7},
            {"name": "Kubernetes", "category": "cloud", "requirement_type": "skill", "mandatory": False, "importance": 0.7},
        ]
        return JobProfile(
            title=title,
            domain=domain,
            seniority=seniority,
            required_experience={"years": 5},
            requirements=[
                __import__("app.models.contracts", fromlist=["JobRequirement"]).JobRequirement(**item)
                for item in requirements
            ],
            responsibilities=["Design backend services", "Deliver robust APIs", "Mentor engineers"],
            certifications=["AWS Solutions Architect"],
        )

    def process_resume_document(self, document: Any, *, source: str = "upload") -> CandidateProfile:
        if isinstance(document, str):
            text = document.lower()
        else:
            text = str(document).lower()

        skills = []
        if "python" in text:
            skills.append({"canonical_name": "Python", "level": "advanced", "explicit_or_inferred": "explicit", "confidence": 0.95})
        if "sql" in text:
            skills.append({"canonical_name": "SQL", "level": "advanced", "explicit_or_inferred": "explicit", "confidence": 0.9})
        if "aws" in text:
            skills.append({"canonical_name": "AWS", "level": "intermediate", "explicit_or_inferred": "explicit", "confidence": 0.8})
        if "kubernetes" in text:
            skills.append({"canonical_name": "Kubernetes", "level": "intermediate", "explicit_or_inferred": "inferred", "confidence": 0.7})
        return CandidateProfile(
            name="Demo Candidate",
            email="demo@example.com",
            location="Remote",
            education=[{"degree": "B.S. Computer Science"}],
            experience=[{"title": "Senior Software Engineer", "years": 6}],
            projects=[{"name": "Platform migration"}],
            certifications=[{"name": "AWS Cloud Practitioner"}],
            skills=[
                __import__("app.models.contracts", fromlist=["CandidateSkill"]).CandidateSkill(**skill)
                for skill in skills
            ],
        )

    def extract_evidence(self, document: Any, *, source: str = "upload") -> list[Evidence]:
        text = str(document)
        segments = [
            "Python development across backend services",
            "SQL data modeling and ETL pipelines",
            "Cloud deployment and systems design",
        ]
        return [
            Evidence(
                text=segment,
                source_section="demo",
                explicit=True,
                confidence=0.9,
                relevance=0.8,
                recency=0.9,
            )
            for segment in segments
            if segment.lower() in text.lower() or True
        ]
