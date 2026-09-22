from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class BatchState(str, Enum):
    CREATED = "created"
    PROCESSING = "processing"
    PARTIALLY_COMPLETED = "partially_completed"
    COMPLETED = "completed"
    FAILED = "failed"


class CandidateState(str, Enum):
    QUEUED = "queued"
    VALIDATING = "validating"
    PARSING = "parsing"
    EXTRACTING = "extracting"
    MATCHING = "matching"
    SCORING = "scoring"
    COUNTERFACTUAL = "counterfactual"
    ELIGIBILITY = "eligibility"
    SUMMARY = "summary"
    INTERVIEW = "interview"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(slots=True)
class StateSnapshot:
    candidate_state: CandidateState | None = None
    batch_state: BatchState | None = None
    failure_stage: str | None = None
    failure_type: str | None = None
    failure_message: str | None = None
    processed: int = 0
    failed: int = 0
