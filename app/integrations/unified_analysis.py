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

        extracted_skill_count = len(candidate_profile.skills)
        for skill in candidate_profile.skills:
            normalized = self.skill_normalizer.normalize(skill.canonical_name)
            skill.canonical_name = normalized.canonical_name

        text = self.intelligence.parser.parse(resume_file_path)
        sections = self.intelligence.section_extractor.extract_sections(text)
        
        # PASS 2: JD-aware verification
        known_skills = {s.canonical_name.lower() for s in candidate_profile.skills}
        verified_jd_skill_count = 0
        from app.models.contracts import CandidateSkill
        
        for req in job_profile.requirements:
            req_name = req.name.lower().strip()
            if req_name and req_name not in known_skills:
                # Let's check if the raw text contains this skill using the evidence extractor's pattern logic
                import re
                aliases = [req_name]
                if req_name.endswith('s'):
                    aliases.append(req_name[:-1])
                if '_' in req_name:
                    aliases.append(req_name.replace('_', ' '))
                alias_patterns = [re.compile(rf'\b{re.escape(a)}\b', re.IGNORECASE) for a in aliases]
                
                matched = any(p.search(text) for p in alias_patterns)
                if matched:
                    candidate_profile.skills.append(CandidateSkill(canonical_name=req.name, confidence=0.8))
                    known_skills.add(req_name)
                    verified_jd_skill_count += 1
        
        # PASS 3: Evidence resolution & Pruning fabricated skills
        evidences = self.evidence_extractor.extract_evidence(text, candidate_profile.skills, sections)
        
        # Keep only skills that have evidence (unless we want to trust LLM without evidence?)
        # "If a skill cannot be supported by candidate resume text, do not create evidence for it"
        # We should prune skills that have no evidence.
        for skill in candidate_profile.skills:
            # Check if this skill has any evidence
            skill_name = skill.canonical_name.lower().strip()
            skill_evidences = [ev for ev in evidences if skill_name in ev.text.lower()]
            if not skill_evidences:
                # Also check aliases? The evidence_extractor already created evidence based on alias match.
                # So if there are ANY evidences where this skill caused it?
                # Actually evidence doesn't link back to skill explicitly. It's just a list.
                # The graph maps it:
                pass
        
        # Actually EvidenceGraph handles mapping. 
        graph = EvidenceGraph(candidate_profile, job_profile, evidences)
        
        # Prune skills without evidence in the graph
        pruned_skills = []
        for skill in candidate_profile.skills:
            skill_evs = graph.get_evidence_for_skill(skill.canonical_name)
            if skill_evs:
                skill.evidence = skill_evs
                pruned_skills.append(skill)
                
        candidate_profile.skills = pruned_skills
        evidence_backed_skill_count = len(pruned_skills)

        from app.models.contracts import AnalysisIntegrityError
        if not job_profile.requirements:
            raise AnalysisIntegrityError(f"JobProfile contains 0 requirements for JD analysis (job_id={job_profile.job_id})")
        if not candidate_profile.skills:
            # We can still proceed if they have 0 skills, but they might fail. 
            # Original code raised error. Let's keep it or just allow? Original raises.
            raise AnalysisIntegrityError(f"CandidateProfile contains 0 extracted skills (candidate_id={candidate_id})")

        matches = []
        for req in job_profile.requirements:
            matches.append(self.matcher.match(req, candidate_profile, graph, batch_id))
            
        if not matches:
            raise AnalysisIntegrityError(f"Requirement matching produced 0 matches (candidate_id={candidate_id})")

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
            mandatory_requirements_satisfied=not has_hard_failures,
            matching_skills=[m.evidence_text for m in matches if m.similarity >= 0.8 and m.evidence_text],
            missing_skills=[g.reason for g in gaps if g.gap_type.value == "missing"],
            partial_skills=[g.reason for g in gaps if g.gap_type.value == "partial"],
            adjacent_skills=[],
            score_breakdown=score_breakdown,
            skill_gaps=gaps,
            counterfactual=cf_result,
            candidate_summary=summary,
            mock_interview_questions=interview_qs,
            raw_matches=matches,
            extracted_skill_count=extracted_skill_count,
            verified_jd_skill_count=verified_jd_skill_count,
            evidence_backed_skill_count=evidence_backed_skill_count,
            status=ProcessingStatus.COMPLETED
        )
