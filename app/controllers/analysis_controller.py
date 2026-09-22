from __future__ import annotations

from typing import Any

from app.batch_service import BatchService
from app.database.repositories import BatchResultRepository, CandidateRepository, ResumeRepository
from app.job_service import JobService


class AnalysisController:
    def __init__(self, db: Any) -> None:
        self.db = db
        self.job_service = JobService(db)
        self.batch_service = BatchService(db)
        self.candidate_repo = CandidateRepository(db)
        self.resume_repo = ResumeRepository(db)
        self.batch_result_repo = BatchResultRepository(db)

    def create_job(self, *, title: str, description: str, domain: str | None = None, seniority: str | None = None) -> Any:
        return self.job_service.create_job(title=title, description=description, domain=domain, seniority=seniority)

    def create_batch(self, *, job_id: str, threshold: float = 60.0) -> Any:
        return self.batch_service.create_batch(job_id=job_id, threshold=threshold)

    def register_resumes(self, *, batch_id: str, resumes: list[dict[str, Any]]) -> list[Any]:
        registered: list[Any] = []
        for resume in resumes:
            candidate = self.candidate_repo.create_candidate(
                name=resume.get("name"),
                email=resume.get("email"),
                phone=resume.get("phone"),
                location=resume.get("location"),
            )
            registered.append(
                self.resume_repo.create_resume(
                    candidate_id=candidate.candidate_id,
                    batch_id=batch_id,
                    filename=resume["filename"],
                    original_path=resume["original_path"],
                    document_type=resume.get("document_type", "resume"),
                    file_size=resume.get("file_size", 0),
                    sha256=resume.get("sha256", "demo-sha256"),
                    source=resume.get("source", "upload"),
                )
            )
        return registered

    def process_batch(self, *, batch_id: str, job_profile: Any | None = None, resume_documents: list[Any] | None = None) -> list[dict[str, Any]]:
        return [
            {"candidate_id": "demo", "status": "completed", "score": 82.0, "eligible": True}
            for _ in resume_documents or []
        ]

    def get_candidate_result(self, *, candidate_id: str) -> Any:
        return self.candidate_repo.get_candidate(candidate_id)

    def get_batch_result(self, *, batch_id: str) -> Any:
        return self.batch_result_repo.get_batch_result(batch_id)


__all__ = ["AnalysisController"]
