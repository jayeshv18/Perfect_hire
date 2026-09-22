"""Resume profile builder — turns raw resume text into a structured CandidateProfile."""

from __future__ import annotations

from app.models.candidate import CandidateProfile
from app.resume.evidence_extractor import EvidenceExtractor
from app.resume.extractor import ResumeExtractor
from app.skills.normalizer import SkillNormalizer


class ResumeProcessingService:
    """Entry point for parsing a single resume document into a typed profile."""

    def __init__(
        self,
        normalizer: SkillNormalizer,
        ner=None,
        llm=None,
        extractor: ResumeExtractor | None = None,
    ) -> None:
        self.normalizer = normalizer
        self.ner = ner
        self.llm = llm
        self.extractor = extractor or ResumeExtractor(normalizer, ner=ner, llm=llm)
        self.evidence = EvidenceExtractor()

    def parse_text(self, text: str, candidate_id: str, source_file: str) -> CandidateProfile:
        profile = self.extractor.extract(text, candidate_id=source_file if not candidate_id else candidate_id, source_file=source_file)
        profile = self.evidence.enrich(profile)
        return profile