"""Composition root — builds the full service graph once and shares it."""

from __future__ import annotations

import threading

from app.counterfactual.simulator import CounterfactualSimulator
from app.eligibility.eligibility_engine import EligibilityEngine
from app.ingestion.document_service import DocumentService
from app.job.profile_builder import JobProcessingService
from app.matching.matching_service import MatchingService
from app.matching.semantic_matcher import SemanticMatcher
from app.resume.profile_builder import ResumeProcessingService
from app.scoring.compatibility_score import CompatibilityScoringService
from app.skills.ontology import SkillOntology
from app.skills.normalizer import SkillNormalizer
from app.summaries.candidate_summary import CandidateSummaryEngine
from app.interview.question_generator import MockInterviewEngine
from app.nlp.ner import NERExtractor
from app.nlp.llm_client import LLMClient


class AnalysisContainer:
    """Singleton service graph shared across the Streamlit session."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init()
        return cls._instance

    def _init(self) -> None:
        self.ontology = SkillOntology()
        self.normalizer = SkillNormalizer(self.ontology)
        self.semantic = SemanticMatcher()
        self.llm = LLMClient()
        self.ner = NERExtractor()
        self.document_service = DocumentService()
        self.job_service = JobProcessingService(self.normalizer)
        self.resume_service = ResumeProcessingService(self.normalizer, ner=self.ner, llm=self.llm)
        self.matching = MatchingService(self.ontology, self.semantic)
        self.scoring = CompatibilityScoringService(self.matching, self.semantic)
        self.eligibility = EligibilityEngine()
        self.summary = CandidateSummaryEngine(self.llm)
        self.interview = MockInterviewEngine(llm=self.llm)
        self.counterfactual = CounterfactualSimulator(self.scoring)

        from app.evidence.builder import EvidenceGraphBuilder
        from app.gaps.skill_gap_engine import SkillGapEngine

        self.evidence_builder = EvidenceGraphBuilder(self.matching)
        self.gap_engine = SkillGapEngine()