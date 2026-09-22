import uuid

from app.ai.embeddings import EmbeddingService
from app.ai.local_llm import LocalLLMService
from app.integrations.real_intelligence_service import RealIntelligenceService
from app.intelligence.counterfactual import CounterfactualEngine
from app.intelligence.evidence_extractor import EvidenceExtractor
from app.intelligence.evidence_graph import EvidenceGraph
from app.intelligence.gap_analyzer import GapAnalyzer
from app.intelligence.interview_generator import InterviewGenerator
from app.intelligence.matcher import MatchingEngine
from app.intelligence.scorer import ScoringEngine
from app.intelligence.skill_normalizer import SkillNormalizer
from app.intelligence.summarizer import CandidateSummarizer
from app.models.contracts import CandidateResult, JobProfile, ProcessingStatus


class UnifiedAnalysisService:
    def __init__(self) -> None:
        self.llm_service = LocalLLMService()
        self.embedding_service = EmbeddingService()
        self.intelligence = RealIntelligenceService(self.llm_service)
        self.skill_normalizer = SkillNormalizer()
        self.evidence_extractor = EvidenceExtractor()
        self.matcher = MatchingEngine(self.embedding_service)
        self.scorer = ScoringEngine()
        self.gap_analyzer = GapAnalyzer()
        self.counterfactual = CounterfactualEngine(self.scorer)
        self.summarizer = CandidateSummarizer()
        self.interview_generator = InterviewGenerator(self.llm_service)

    def analyze_candidate_pipeline(self, candidate_id: uuid.UUID, batch_id: uuid.UUID, job_profile: JobProfile, resume_file_path: str) -> CandidateResult:
        candidate_profile = self.intelligence.process_resume_document(resume_file_path, source="upload")
        candidate_profile.candidate_id = candidate_id

        for skill in candidate_profile.skills:
            normalized = self.skill_normalizer.normalize(skill.canonical_name)
            skill.canonical_name = normalized.canonical_name

        text = self.intelligence.parser.parse(resume_file_path)
        sections = self.intelligence.section_extractor.extract_sections(text)
        evidences = self.evidence_extractor.extract_evidence(text, candidate_profile.skills, sections)

        graph = EvidenceGraph(candidate_profile, job_profile, evidences)

        matches = []
        for req in job_profile.requirements:
            matches.append(self.matcher.match(req, candidate_profile, graph, batch_id))

        score_breakdown = self.scorer.score(job_profile, matches)

        gaps = self.gap_analyzer.analyze_gaps(job_profile, matches, batch_id, candidate_id)
        eligible = self.gap_analyzer.evaluate_eligibility(score_breakdown, gaps)

        from app.models.contracts import GapSeverity, GapType
        has_hard_failures = any(g.severity == GapSeverity.HIGH and g.gap_type == GapType.MISSING for g in gaps)

        cf_result = self.counterfactual.simulate(job_profile, matches, score_breakdown.final_score, has_hard_failures)

        summary = self.summarizer.generate_summary(candidate_profile, job_profile, score_breakdown, matches, gaps, eligible)

        interview_qs = self.interview_generator.generate_interview(candidate_profile, job_profile, gaps, eligible)

        return CandidateResult(
            candidate_profile=candidate_profile,
            candidate_id=candidate_id,
            batch_id=batch_id,
            compatibility_score=score_breakdown.final_score,
            final_score=score_breakdown.final_score,
            eligible=eligible,
            matching_skills=[m.evidence_text for m in matches if m.similarity >= 0.8 and m.evidence_text],
            missing_skills=[g.reason for g in gaps if g.gap_type.value == "missing"],
            partial_skills=[g.reason for g in gaps if g.gap_type.value == "partial"],
            adjacent_skills=[],
            score_breakdown=score_breakdown,
            skill_gaps=gaps,
            counterfactual=cf_result,
            candidate_summary=summary,
            mock_interview_questions=interview_qs,
            status=ProcessingStatus.COMPLETED
        )
