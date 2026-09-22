"""Optional ranking layer — sorts only; never mutates compatibility scores."""

from __future__ import annotations

from app.aggregation.batch_aggregator import BatchAggregator
from app.models.batch import CandidateResult
from app.models.batch_result import RankedCandidate


class Ranker:
    def __init__(self) -> None:
        self.aggregator = BatchAggregator()

    def rank(self, results: list[CandidateResult]) -> list[RankedCandidate]:
        return self.aggregator.rank(results)