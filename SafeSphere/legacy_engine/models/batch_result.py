"""Batch result, ranking, and aggregation models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.batch import CandidateResult


class RankedCandidate(BaseModel):
    rank: int
    candidate_id: str
    filename: str
    score: float
    eligible: bool


class BatchIntelligence(BaseModel):
    total_candidates: int = 0
    processed_candidates: int = 0
    failed_candidates: int = 0
    eligible_candidates: int = 0
    ineligible_candidates: int = 0
    avg_score: float = 0.0
    max_score: float = 0.0
    min_score: float = 0.0
    score_distribution: dict[str, int] = Field(default_factory=dict)
    common_missing_skills: list[dict] = Field(default_factory=list)
    common_partial_skills: list[dict] = Field(default_factory=list)
    common_gaps: list[dict] = Field(default_factory=list)
    common_hard_gate_failures: list[dict] = Field(default_factory=list)


class BatchResult(BaseModel):
    batch_id: str
    job_id: str
    total_candidates: int = 0
    processed_candidates: int = 0
    eligible_candidates: int = 0
    ineligible_candidates: int = 0
    failed_candidates: int = 0
    candidate_results: list[CandidateResult] = Field(default_factory=list)
    ranking: list[RankedCandidate] = Field(default_factory=list)
    intelligence: BatchIntelligence | None = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(timespec="seconds"))