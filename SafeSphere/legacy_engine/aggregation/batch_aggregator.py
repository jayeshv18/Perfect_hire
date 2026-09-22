"""Batch aggregation — batch-level intelligence as read-only views over results."""

from __future__ import annotations

from collections import Counter

from app.models.batch import CandidateResult
from app.models.batch_result import BatchIntelligence, RankedCandidate


class BatchAggregator:
    def aggregate(
        self, results: list[CandidateResult], batch_id: str = ""
    ) -> BatchIntelligence:
        intel = BatchIntelligence(total_candidates=len(results))
        scores: list[float] = []
        eligible = failed = 0
        missing_counter: Counter = Counter()
        partial_counter: Counter = Counter()
        gap_counter: Counter = Counter()
        hard_gate_counter: Counter = Counter()

        for r in results:
            if r.processing_status == "failed":
                failed += 1
                continue
            if r.score_breakdown is None:
                failed += 1
                continue
            intel.processed_candidates += 1
            score = r.score_breakdown.final_score
            scores.append(score)
            if r.score_breakdown.eligible:
                eligible += 1
            for item in r.match_result.missing_skills:
                missing_counter[item.skill] += 1
            for item in r.match_result.partial_skills:
                partial_counter[item.skill] += 1
            for gap in r.skill_gaps:
                gap_counter[gap["required_skill"]] += 1
            for name in r.score_breakdown.hard_gate_failures:
                hard_gate_counter[name] += 1

        intel.failed_candidates = failed
        intel.eligible_candidates = eligible
        intel.ineligible_candidates = max(0, intel.processed_candidates - eligible)

        if scores:
            intel.avg_score = round(sum(scores) / len(scores), 2)
            intel.max_score = max(scores)
            intel.min_score = min(scores)
            intel.score_distribution = dict(
                sorted(
                    {
                        "0-39": sum(1 for s in scores if s < 40),
                        "40-59": sum(1 for s in scores if 40 <= s < 60),
                        "60-79": sum(1 for s in scores if 60 <= s < 80),
                        "80-100": sum(1 for s in scores if s >= 80),
                    }.items()
                )
            )

        intel.common_missing_skills = self._top_counter(missing_counter)
        intel.common_partial_skills = self._top_counter(partial_counter)
        intel.common_gaps = self._top_counter(gap_counter)
        intel.common_hard_gate_failures = self._top_counter(hard_gate_counter)
        return intel

    def rank(self, results: list[CandidateResult]) -> list[RankedCandidate]:
        scored = [
            r
            for r in results
            if r.score_breakdown is not None and r.processing_status != "failed"
        ]
        scored.sort(key=lambda r: r.score_breakdown.final_score, reverse=True)
        ranked = []
        for i, r in enumerate(scored, start=1):
            ranked.append(
                RankedCandidate(
                    rank=i,
                    candidate_id=r.candidate_id,
                    filename=r.filename,
                    score=r.score_breakdown.final_score,
                    eligible=r.score_breakdown.eligible,
                )
            )
        return ranked

    @staticmethod
    def _top_counter(counter: Counter, limit: int = 8) -> list[dict]:
        return [
            {"name": name, "count": count, "pct": -1}
            for name, count in counter.most_common(limit)
        ]