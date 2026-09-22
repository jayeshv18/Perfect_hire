"""Semantic matching between job requirements and candidate evidence."""

from __future__ import annotations

from app.config import thresholds as thresholds_cfg
from app.nlp.embeddings import SemanticScorer, lexical_similarity

_CUTOFFS = thresholds_cfg()["semantic"]


class SemanticMatcher:
    def __init__(self, scorer: SemanticScorer | None = None) -> None:
        self.scorer = scorer or SemanticScorer()
        self.similar = self.scorer.similarity

    def score(self, a: str, b: str) -> float:
        """Hybrid semantic + lexical similarity in [0,1]."""
        return self.similar(a, b)

    def classify(self, value: float) -> tuple[str, float]:
        """Map similarity to (semantic_label, capped quality factor)."""
        if value >= float(_CUTOFFS["strong"]):
            return "SEMANTIC", 0.90
        if value >= float(_CUTOFFS["contextual"]):
            return "CONTEXTUAL", 0.75
        if value >= float(_CUTOFFS["partial"]):
            return "PARTIAL", 0.55
        return "WEAK", 0.0