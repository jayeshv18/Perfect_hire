"""Evidence Graph builder — wraps the requirement matching engine."""

from __future__ import annotations

from app.matching.matching_service import MatchingService
from app.models.candidate import CandidateProfile
from app.models.evidence import CandidateGraph
from app.models.job import JobProfile
from app.models.matching import MatchResult


class EvidenceGraphBuilder:
    def __init__(self, matching_service: MatchingService | None = None) -> None:
        self.matching = matching_service or MatchingService()

    def build(self, profile: CandidateProfile, job: JobProfile) -> tuple[CandidateGraph, MatchResult]:
        return self.matching.build_graph(profile, job)