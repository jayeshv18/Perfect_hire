"""Scoring exports."""

from app.scoring.compatibility_score import CompatibilityScoringService
from app.scoring.evidence_scoring import (
    best_claim_strength,
    duration_factor,
    evidence_strength,
    recency_factor,
)
from app.scoring.explainability import build_contributions
from app.scoring.hard_gates import HardGateChecker

__all__ = [
    "CompatibilityScoringService",
    "HardGateChecker",
    "best_claim_strength",
    "build_contributions",
    "duration_factor",
    "evidence_strength",
    "recency_factor",
]