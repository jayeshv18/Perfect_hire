from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models.contracts import CandidateProfile, Evidence, JobProfile


class IntelligenceService(ABC):
    @abstractmethod
    def process_job_document(self, document: Any, *, source: str = "upload") -> JobProfile:
        raise NotImplementedError

    @abstractmethod
    def process_resume_document(self, document: Any, *, source: str = "upload") -> CandidateProfile:
        raise NotImplementedError

    @abstractmethod
    def extract_evidence(self, document: Any, *, source: str = "upload") -> list[Evidence]:
        raise NotImplementedError

__all__ = ["IntelligenceService"]
