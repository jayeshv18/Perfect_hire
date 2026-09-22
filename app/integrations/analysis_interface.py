from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models.contracts import (
    CandidateResult,
)


class AnalysisService(ABC):
    @abstractmethod
    def analyze_candidate(
        self,
        candidate_profile: dict[str, Any] | Any,
        job_profile: dict[str, Any] | Any,
        evidence: list[Any],
    ) -> CandidateResult:
        raise NotImplementedError

__all__ = ["AnalysisService"]
