"""Canonical Job Profile builder — processed once per batch, shared by all candidates."""

from __future__ import annotations

import hashlib

from app.job.jd_parser import JDParser
from app.job.requirement_extractor import RawRequirements, RequirementExtractor
from app.models.job import JobProfile
from app.skills.normalizer import SkillNormalizer


class JobProcessingService:
    def __init__(
        self,
        normalizer: SkillNormalizer,
        jd_parser: JDParser | None = None,
        extractor: RequirementExtractor | None = None,
    ) -> None:
        self.normalizer = normalizer
        self.jd_parser = jd_parser or JDParser()
        self.extractor = extractor or RequirementExtractor(normalizer)

    def parse_document(self, data: bytes, filename: str, job_id: str) -> JobProfile:
        text = self.jd_parser.parse(data, filename)
        return self.build_profile(text, job_id)

    def build_profile(self, text: str, job_id: str) -> JobProfile:
        raw: RawRequirements = self.extractor.extract(text)
        profile = JobProfile(
            job_id=job_id,
            title=raw.title,
            department=raw.department,
            domain=raw.domain,
            location=raw.location,
            employment_type=raw.employment_type,
            seniority=raw.seniority,
            mandatory_requirements=raw.mandatory,
            preferred_requirements=raw.preferred,
            required_experience=raw.experience,
            education_requirements=raw.education_reqs,
            responsibilities=raw.responsibilities,
            skills=sorted(set(raw.all_skills)),
            raw_text_hash=hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
            raw_text=text[:5000],
        )
        return profile