from __future__ import annotations

import logging
import uuid
from typing import Any

from app.database.repositories import (
    AuditRepository,
    BatchRepository,
    CandidateProfileRepository,
    CandidateRepository,
    CompatibilityRepository,
    CounterfactualRepository,
    InterviewRepository,
    MatchRepository,
    ResumeRepository,
    SkillGapRepository,
)
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.models.contracts import ProcessingStatus

logger = logging.getLogger(__name__)


class CandidateWorker:
    def __init__(self, db: Any, batch_id: str | None = None) -> None:
        self.db = db
        self.batch_repo = BatchRepository(db)
        self.candidate_repo = CandidateRepository(db)
        self.compatibility_repo = CompatibilityRepository(db)
        self.profile_repo = CandidateProfileRepository(db)
        self.audit_repo = AuditRepository(db)
        self.interview_repo = InterviewRepository(db)
        self.counterfactual_repo = CounterfactualRepository(db)
        self.match_repo = MatchRepository(db)
        self.resume_repo = ResumeRepository(db)
        self.gap_repo = SkillGapRepository(db)
        self.analysis_service = UnifiedAnalysisService()
        if batch_id is not None:
            self.audit_repo.write(event_type="BATCH_STARTED", stage="queued", status="started", batch_id=str(batch_id), candidate_id=None)

    def process_candidate(self, *, candidate_id: str, batch_id: str, job_profile: Any | None = None, resume_document: Any | None = None) -> dict[str, Any]:
        try:
            self.audit_repo.write(event_type="PROCESSING_STARTED", stage="queued", status="started", batch_id=str(batch_id), candidate_id=str(candidate_id))
            
            if not resume_document or not hasattr(resume_document, "original_path"):
                raise ValueError("Valid resume_document with original_path is required for UnifiedAnalysisService")
                
            result = self.analysis_service.analyze_candidate_pipeline(
                candidate_id=uuid.UUID(candidate_id),
                batch_id=uuid.UUID(batch_id),
                job_profile=job_profile, # type: ignore
                resume_file_path=resume_document.original_path
            )
            
            breakdown = result.score_breakdown.model_dump() if result.score_breakdown else {}
            compatibility = self.compatibility_repo.save_result(
                candidate_id=str(candidate_id),
                batch_id=str(batch_id),
                final_score=result.final_score,
                skill_score=breakdown.get("skill_score", 0.0),
                experience_score=breakdown.get("experience_score", 0.0),
                education_score=breakdown.get("education_score", 0.0),
                responsibility_score=breakdown.get("responsibility_score", 0.0),
                domain_score=breakdown.get("domain_score", 0.0),
                certification_score=breakdown.get("certification_score", 0.0),
                semantic_score=breakdown.get("semantic_score", 0.0),
                preferred_score=breakdown.get("preferred_score", 0.0),
                eligible=result.eligible,
                mandatory_requirements_satisfied=result.mandatory_requirements_satisfied,
                explanation_json={"summary": result.candidate_summary or ""},
            )
            
            if result.candidate_profile:
                # Save profile summaries
                self.profile_repo.save_profile(
                    candidate_id=candidate_id,
                    education_summary="", # could populate from profile
                    experience_summary="",
                    structured_json=result.candidate_profile.model_dump(mode="json")
                )
                # Save candidate skills
                self.profile_repo.save_skills(candidate_id, result.candidate_profile.skills)
                
            if result.counterfactual:
                self.counterfactual_repo.save_counterfactual(
                    result_id=compatibility.result_id,
                    distance_to_threshold=result.counterfactual.distance_to_threshold,
                    highest_impact_skill=result.counterfactual.highest_impact_skills[0] if result.counterfactual.highest_impact_skills else None,
                    projected_score=result.counterfactual.current_score + (result.counterfactual.projected_score_changes[0]["delta"] if result.counterfactual.projected_score_changes else 0),
                    minimum_simulated_path=result.counterfactual.minimum_simulated_path,
                    is_projected_only=result.counterfactual.is_projected_only
                )

            if result.eligible:
                questions = [
                    {"question": item.question, "category": item.category, "difficulty": item.difficulty, "source": item.source}
                    for item in result.mock_interview_questions
                ]
                iset = self.interview_repo.create_interview_set(result_id=compatibility.result_id)
                self.interview_repo.save_interview_questions(interview_id=iset.interview_id, questions=questions)
                
            for match in result.raw_matches:
                self.match_repo.add_match(
                    requirement_id=str(match.requirement_id),
                    candidate_id=candidate_id,
                    batch_id=batch_id,
                    match_type=match.match_type,
                    similarity=match.similarity,
                    evidence_strength=match.evidence_strength,
                    confidence=match.confidence,
                    evidence_text=match.evidence_text,
                    recency=getattr(match, "recency", 0.0),
                    relevance=match.relevance
                )
            for gap in result.skill_gaps:
                self.gap_repo.add_gap(
                    candidate_id=candidate_id,
                    requirement_id=str(gap.requirement_id),
                    batch_id=batch_id,
                    gap_type=gap.gap_type.value,
                    severity=gap.severity.value,
                    reason=gap.reason
                )

            if hasattr(resume_document, "resume_id"):
                self.resume_repo.update_status(resume_document.resume_id, "completed")
                
            self.audit_repo.write(event_type="RESULT_SAVED", stage="completed", status="success", batch_id=str(batch_id), candidate_id=candidate_id)
            return {"candidate_id": candidate_id, "status": ProcessingStatus.COMPLETED.value, "score": result.final_score, "eligible": result.eligible, "result_id": compatibility.result_id}
        except Exception as exc:  # pragma: no cover - platform guard
            logger.exception("Candidate processing failed: %s", candidate_id)
            if resume_document and hasattr(resume_document, "resume_id"):
                self.resume_repo.update_status(resume_document.resume_id, "failed")
            self.audit_repo.write(event_type="PROCESSING_FAILED", stage="failed", status="failed", batch_id=str(batch_id), candidate_id=str(candidate_id), message=str(exc))
            return {"candidate_id": candidate_id, "status": ProcessingStatus.FAILED.value, "error": str(exc)}
