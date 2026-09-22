"""Deterministic eligibility engine.

Eligible iff (final_score >= threshold) AND (no hard-requirement gate failures).
The LLM has no channel to alter this decision.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.config import thresholds as thresholds_cfg
from app.models.score import ScoreBreakdown


@dataclass
class EligibilityResult:
    eligible: bool
    score: float
    threshold: float
    reasons: list[str] = field(default_factory=list)


class EligibilityEngine:
    def __init__(self) -> None:
        self.threshold = float(thresholds_cfg()["eligibility_threshold"])

    def evaluate(self, breakdown: ScoreBreakdown) -> EligibilityResult:
        reasons: list[str] = []
        if breakdown.final_score < self.threshold:
            reasons.append(f"Compatibility score {breakdown.final_score:g} is below the {self.threshold:g} threshold")
        if breakdown.hard_gate_failures:
            reasons.append(
                f"Hard requirement gate failures: {', '.join(breakdown.hard_gate_failures)}"
            )
        eligible = (
            breakdown.final_score >= self.threshold and not breakdown.hard_gate_failures
        )
        return EligibilityResult(
            eligible=eligible, score=breakdown.final_score, threshold=self.threshold, reasons=reasons
        )