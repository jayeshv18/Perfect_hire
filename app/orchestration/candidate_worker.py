from __future__ import annotations

import logging
from typing import Any

from app.database.repositories import (
    AuditRepository,
    BatchRepository,
    CandidateRepository,
    CompatibilityRepository,
    InterviewRepository,
)
from app.integrations.analysis_interface import DemoAnalysisService
from app.models.contracts import ProcessingStatus

logger = logging.getLogger(__name__)


class CandidateWorker:
    def __init__(self, db: Any) -> None:
        self.db = db
        self.batch_repo = BatchRepository(db)
        self.candidate_repo = CandidateRepository(db)
        self.compatibility_repo = CompatibilityRepository(db)
        self.audit_repo = AuditRepository(db)
        self.interview_repo = InterviewRepository(db)
        self.analysis_service = DemoAnalysisService()

    def process_candidate(self, *, candidate_id: str, batch_id: str, job_profile: Any | None = None, resume_document: Any | None = None) -> dict[str, Any]:
        try:
            self.audit_repo.write(event_type="PROCESSING_STARTED", stage="queued", status="started", batch_id=batch_id, candidate_id=candidate_id)
            result = self.analysis_service.analyze_candidate({"candidate_id": candidate_id}, job_profile or {}, [])
            breakdown = result.score_breakdown or {}
            compatibility = self.compatibility_repo.save_result(
                candidate_id=candidate_id,
                batch_id=batch_id,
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
                mandatory_requirements_satisfied=result.eligible,
                explanation_json={"summary": result.candidate_summary or ""},
            )
            if result.eligible:
                questions = [
                    {"question": item.question, "category": item.category, "difficulty": item.difficulty, "source": item.source}
                    for item in result.mock_interview_questions
                ]
                self.interview_repo.save_interview(result_id=compatibility.result_id, questions=questions)
            self.audit_repo.write(event_type="RESULT_SAVED", stage="completed", status="success", batch_id=batch_id, candidate_id=candidate_id)
            return {"candidate_id": candidate_id, "status": ProcessingStatus.COMPLETED.value, "score": result.final_score, "eligible": result.eligible, "result_id": compatibility.result_id}
        except Exception as exc:  # pragma: no cover - platform guard
            logger.exception("Candidate processing failed: %s", candidate_id)
            self.audit_repo.write(event_type="PROCESSING_FAILED", stage="failed", status="failed", batch_id=batch_id, candidate_id=candidate_id, message=str(exc))
            return {"candidate_id": candidate_id, "status": ProcessingStatus.FAILED.value, "error": str(exc)}
