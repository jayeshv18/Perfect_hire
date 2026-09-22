"""Candidate processing state machine."""

from __future__ import annotations

from datetime import datetime

from app.models.batch import CandidateStage


class CandidateStateMachine:
    ORDER = [
        CandidateStage.QUEUED,
        CandidateStage.VALIDATING,
        CandidateStage.PARSING,
        CandidateStage.EXTRACTING,
        CandidateStage.NORMALIZING,
        CandidateStage.MATCHING,
        CandidateStage.SCORING,
        CandidateStage.COUNTERFACTUAL_ANALYSIS,
        CandidateStage.ELIGIBILITY_CHECK,
        CandidateStage.SUMMARY_GENERATION,
        CandidateStage.INTERVIEW_GENERATION,
        CandidateStage.COMPLETED,
    ]

    def __init__(self, state) -> None:
        self.state = state

    def transition(self, stage: CandidateStage, error: str | None = None) -> None:
        self.state.stage = stage
        if stage == CandidateStage.FAILED:
            self.state.error = error
            self.state.finished_at = datetime.utcnow().isoformat(timespec="seconds")
        elif stage == CandidateStage.COMPLETED:
            self.state.finished_at = datetime.utcnow().isoformat(timespec="seconds")