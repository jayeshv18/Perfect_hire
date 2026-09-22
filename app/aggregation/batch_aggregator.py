from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import BatchAnalysis, CompatibilityResult


class BatchAggregator:
    def __init__(self, db: Session) -> None:
        self.db = db

    def aggregate(self, batch_id: str) -> dict[str, Any]:
        batch = self.db.get(BatchAnalysis, batch_id)
        if batch is None:
            return {"batch_id": batch_id, "total_candidates": 0, "processed_candidates": 0, "eligible_candidates": 0, "ineligible_candidates": 0, "failed_candidates": 0, "average_score": 0.0}
        results = self.db.execute(select(CompatibilityResult).where(CompatibilityResult.batch_id == batch_id)).scalars().all()
        total = max(batch.total_candidates, len(results))
        processed = len(results)
        eligible = sum(1 for result in results if result.eligible)
        ineligible = sum(1 for result in results if not result.eligible)
        average_score = sum(result.final_score for result in results) / processed if processed else 0.0
        return {
            "batch_id": batch.batch_id,
            "total_candidates": total,
            "processed_candidates": processed,
            "eligible_candidates": eligible,
            "ineligible_candidates": ineligible,
            "failed_candidates": batch.failed_candidates,
            "average_score": average_score,
            "common_missing_skills": json.loads("[]"),
            "common_skill_gaps": json.loads("[]"),
        }
