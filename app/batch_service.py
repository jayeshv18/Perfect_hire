from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.database.repositories import BatchRepository, CandidateRepository, ResumeRepository


class BatchService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.batches = BatchRepository(db)
        self.candidates = CandidateRepository(db)
        self.resumes = ResumeRepository(db)

    def create_batch(self, *, job_id: str, threshold: float = 60.0, status: str = "created") -> Any:
        return self.batches.create_batch(job_id=job_id, threshold=threshold, status=status)

    def get_batch(self, batch_id: str) -> Any:
        return self.batches.get_batch(batch_id)

    def update_status(self, batch_id: str, status: str) -> Any:
        return self.batches.update_status(batch_id, status)

    def register_candidate(self, *, name: str | None = None, email: str | None = None, phone: str | None = None, location: str | None = None) -> Any:
        return self.candidates.create_candidate(name=name, email=email, phone=phone, location=location)

    def register_resume(
        self,
        *,
        candidate_id: str,
        batch_id: str,
        filename: str,
        original_path: str,
        document_type: str,
        file_size: int,
        sha256: str,
        source: str = "upload",
    ) -> Any:
        return self.resumes.create_resume(
            candidate_id=candidate_id,
            batch_id=batch_id,
            filename=filename,
            original_path=original_path,
            document_type=document_type,
            file_size=file_size,
            sha256=sha256,
            source=source,
        )

    def get_candidates(self, batch_id: str) -> list[Any]:
        resumes = self.resumes.get_batch_resumes(batch_id)
        unique_candidates = []
        seen: set[str] = set()
        for resume in resumes:
            if resume.candidate_id not in seen:
                seen.add(resume.candidate_id)
                unique_candidates.append(resume.candidate)
        return unique_candidates

    def get_progress(self, batch_id: str) -> dict[str, Any]:
        return self.batches.get_progress(batch_id)

    def complete_batch(self, batch_id: str) -> Any:
        return self.update_status(batch_id, "completed")

    def fail_candidate(self, candidate_id: str, *, stage: str | None = None, message: str | None = None) -> Any:
        return {"candidate_id": candidate_id, "stage": stage, "message": message}
