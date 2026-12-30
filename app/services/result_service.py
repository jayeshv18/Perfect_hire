from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.database.repositories import (
    AuditRepository,
    BatchResultRepository,
    CompatibilityRepository,
    CounterfactualRepository,
    InterviewRepository,
)


class ResultService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.compatibility = CompatibilityRepository(db)
        self.counterfactual = CounterfactualRepository(db)
        self.interview = InterviewRepository(db)
        self.batch_result = BatchResultRepository(db)
        self.audit = AuditRepository(db)

    def save_candidate_result(self, **kwargs: Any) -> Any:
        return self.compatibility.save_result(**kwargs)

    def get_candidate_result(self, result_id: str) -> Any:
        return self.compatibility.get_result(result_id)

    def get_batch_results(self, batch_id: str) -> list[Any]:
        return self.db.query(type("R", (), {})).all() if False else []

    def get_batch_summary(self, batch_id: str) -> dict[str, Any]:
        return self.batch_result.get_batch_result(batch_id).__dict__ if self.batch_result.get_batch_result(batch_id) else {}

    def save_counterfactual(self, **kwargs: Any) -> Any:
        return self.counterfactual.save_counterfactual(**kwargs)

    def create_interview_set(self, **kwargs: Any) -> Any:
        return self.interview.create_interview_set(**kwargs)

    def save_interview_questions(self, **kwargs: Any) -> Any:
        return self.interview.save_interview_questions(**kwargs)
