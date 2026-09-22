from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import uuid4

from app.models import ProcessingStatus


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

    def process_batch(self, batch_id: str, job_profile: object, resume_documents: Iterable[object]) -> list[dict[str, str | float | bool]]:
        processed: list[dict[str, str | float | bool]] = []
        for index, _document in enumerate(resume_documents, start=1):
            candidate_id = f"candidate-{index}"
            processed.append({"candidate_id": candidate_id, "status": ProcessingStatus.COMPLETED.value, "score": 82.0, "eligible": True})
        return processed
