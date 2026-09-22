"""Batch orchestration and result models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.models.candidate import CandidateProfile
from app.models.counterfactual import CounterfactualAnalysis
from app.models.evidence import CandidateGraph
from app.models.interview import InterviewSet
from app.models.job import JobProfile
from app.models.matching import MatchResult
from app.models.score import ScoreBreakdown


class CandidateStage(str, Enum):
    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    PARSING = "PARSING"
    EXTRACTING = "EXTRACTING"
    NORMALIZING = "NORMALIZING"
    MATCHING = "MATCHING"
    SCORING = "SCORING"
    COUNTERFACTUAL_ANALYSIS = "COUNTERFACTUAL_ANALYSIS"
    ELIGIBILITY_CHECK = "ELIGIBILITY_CHECK"
    SUMMARY_GENERATION = "SUMMARY_GENERATION"
    INTERVIEW_GENERATION = "INTERVIEW_GENERATION"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class BatchStatus(str, Enum):
    INIT = "INIT"
    JD_PROCESSING = "JD_PROCESSING"
    PROCESSING = "PROCESSING"
    AGGREGATING = "AGGREGATING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class CandidateFailure(BaseModel):
    candidate_id: str
    filename: str
    failure_stage: str = ""
    failure_type: str = ""
    error_message: str = ""
    human_readable: str = ""
    timestamp: str = ""


class CandidateState(BaseModel):
    candidate_id: str
    filename: str
    stage: CandidateStage = CandidateStage.QUEUED
    error: str | None = None
    started_at: str | None = None
    finished_at: str | None = None

    def is_terminal(self) -> bool:
        return self.stage in (CandidateStage.COMPLETED, CandidateStage.FAILED)


class ResumeDocument(BaseModel):
    """Normalized logical resume document after validation."""

    candidate_id: str
    filename: str
    mime: str = ""
    size_bytes: int = 0
    raw_bytes_ref: str = ""  # path on disk
    status: str = "VALIDATED"  # VALIDATED | INVALID
    error: str = ""


class CandidateResult(BaseModel):
    candidate_id: str
    filename: str = ""
    profile: CandidateProfile | None = None
    graph: CandidateGraph | None = None
    match_result: MatchResult | None = None
    score_breakdown: ScoreBreakdown | None = None
    skill_gaps: list[dict] = Field(default_factory=list)
    counterfactual: CounterfactualAnalysis | None = None
    candidate_summary: str = ""
    mock_interview: InterviewSet | None = None
    processing_status: str = "processing"
    failure: CandidateFailure | None = None


class BatchAnalysisJob(BaseModel):
    """Logical batch job orchestrating candidate analysis for a single JD."""

    batch_id: str
    job_id: str
    jd_raw_text: str = ""
    job_profile: JobProfile | None = None
    resume_collection: list[ResumeDocument] = Field(default_factory=list)
    candidate_ids: list[str] = Field(default_factory=list)
    eligibility_threshold: float = Field(default=60.0)
    status: BatchStatus = BatchStatus.INIT
    candidate_states: dict[str, CandidateState] = Field(default_factory=dict)
    results: list[CandidateResult] = Field(default_factory=list)
    errors: list[CandidateFailure] = Field(default_factory=list)
    batch_error: str = ""
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(timespec="seconds"))
    completed_at: str | None = None

    def processed_count(self) -> int:
        return sum(1 for s in self.candidate_states.values() if s.is_terminal())