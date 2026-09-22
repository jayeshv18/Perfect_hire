"""Evidence Graph service — central source of truth for downstream analysis."""

from __future__ import annotations

from app.models.evidence import CandidateGraph, MatchType


class EvidenceGraphService:
    """Read-side operations over the candidate-job evidence graph."""

    def edge_for(self, graph: CandidateGraph, requirement_id: str):
        for edge in graph.edges:
            if edge.requirement_id == requirement_id:
                return edge
        return None

    def status_summary(self, graph: CandidateGraph) -> dict[str, int]:
        counts: dict[str, int] = {t.value: 0 for t in MatchType}
        for edge in graph.edges:
            counts[edge.match_type.value] = counts.get(edge.match_type.value, 0) + 1
        return counts

    def actual_edges(self, graph: CandidateGraph):
        return [e for e in graph.edges if not e.hypothetical]

    def active_edges(self, graph: CandidateGraph):
        return [e for e in graph.edges]