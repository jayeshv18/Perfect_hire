"""Evidence strength scoring — measures quality of candidate evidence.

Distinguishes a bare mention from demonstrated capability by weighting
explicitness, section context, depth, duration, recency, relevance, and
extraction confidence (all in [0,1]) with configurable weights.
"""

from __future__ import annotations

import math

from app.config import thresholds as thresholds_cfg
from app.models.evidence import EvidenceRecord, SkillClaim

# weights
_WEIGHTS = thresholds_cfg()["evidence_strength"]
_W = {k: float(v) for k, v in _WEIGHTS.items()}
_EXPLICIT_VALUE = 0.95
_BARE_MENTION_VALUE = 0.35
_DEFAULT_RECENCY = 0.7
_DEFAULT_DURATION = 0.5


def recency_factor(recency_years: float | None) -> float:
    if recency_years is None:
        return _DEFAULT_RECENCY
    return math.exp(-0.18 * recency_years)


def duration_factor(duration_years: float) -> float:
    if duration_years is None or duration_years <= 0:
        return _DEFAULT_DURATION
    return min(1.0, duration_years / 3.0)


def depth_factor(depth: float) -> float:
    return max(0.0, min(1.0, depth))


def evidence_strength(record: EvidenceRecord) -> float:
    explicitness = _EXPLICIT_VALUE if record.explicit else _BARE_MENTION_VALUE
    context = record.context_weight
    duration = duration_factor(record.duration_years)
    recency = recency_factor(record.recency_years)
    score = (
        _W["explicitness"] * explicitness
        + _W["context"] * context
        + _W["depth"] * depth_factor(record.depth)
        + _W["duration"] * duration
        + _W["recency"] * recency
        + _W["relevance"] * record.relevance
        + _W["confidence"] * record.confidence
    )
    return max(0.0, min(1.0, score))


def best_claim_strength(claim: SkillClaim) -> float:
    if not claim.evidence:
        return 0.0
    return max(evidence_strength(e) for e in claim.evidence)


def strength_label(value: float) -> str:
    if value >= thresholds_cfg()["evidence_floors"]["strong_min"]:
        return "STRONG"
    if value >= thresholds_cfg()["evidence_floors"]["moderate_min"]:
        return "MODERATE"
    if value >= 0.3:
        return "WEAK"
    return "BARE_MENTION"