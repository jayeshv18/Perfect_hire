from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from app.batch_service import BatchService
from app.database.session import SessionLocal
from app.models import ProcessingStatus
from app.orchestration.candidate_worker import CandidateWorker

logger = logging.getLogger(__name__)

@dataclass(slots=True)
class CandidateJob:
    candidate_id: str
    filename: str
    status: ProcessingStatus = ProcessingStatus.QUEUED


@dataclass(slots=True)
class BatchJob:
    batch_id: str
    job_id: str
    candidates: list[CandidateJob]
    threshold: float


class BatchOrchestrator:
    """Platform-owned batch coordination. Domain intelligence is injected later."""

    def create_batch(self, job_id: str, filenames: Iterable[str], threshold: float) -> BatchJob:
        candidates = [CandidateJob(candidate_id=str(uuid4()), filename=name) for name in filenames]
        return BatchJob(
            batch_id=str(uuid4()),
            job_id=job_id,
            candidates=candidates,
            threshold=threshold,
        )

    def process_batch(self, batch_id: str, job_profile: Any, resume_documents: Iterable[Any]) -> list[dict[str, str | float | bool]]:
        processed = []
        with SessionLocal() as db:
            worker = CandidateWorker(db)
            batch_service = BatchService(db)
            batch_service.update_status(batch_id, "processing")
            
            for resume in resume_documents:
                try:
                    if hasattr(resume, '_sa_instance_state'):
                        resume = db.merge(resume)
                    result = worker.process_candidate(
                        candidate_id=str(resume.candidate_id),
                        batch_id=str(batch_id),
                        job_profile=job_profile,
                        resume_document=resume
                    )
                    processed.append(result)
                except Exception as e:
                    logger.exception(f"Failed to process candidate {getattr(resume, 'candidate_id', 'unknown')}")
                    processed.append({
                        "candidate_id": str(getattr(resume, 'candidate_id', 'unknown')),
                        "status": ProcessingStatus.FAILED.value,
                        "error": str(e)
                    })
                    
            from app.database.models import BatchAnalysis
            batch_record = db.get(BatchAnalysis, batch_id)
            if batch_record:
                batch_record.total_candidates = len(processed)
                batch_record.processed_candidates = sum(1 for p in processed if p["status"] == "completed")
                batch_record.failed_candidates = sum(1 for p in processed if p["status"] == "failed")
                batch_record.eligible_candidates = sum(1 for p in processed if p.get("eligible", False))
                batch_record.ineligible_candidates = sum(1 for p in processed if p["status"] == "completed" and not p.get("eligible", False))
                db.commit()
            
            batch_service.update_status(batch_id, "completed")
            
        return processed
