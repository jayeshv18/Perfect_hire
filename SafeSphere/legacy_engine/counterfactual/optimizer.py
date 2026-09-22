"""Counterfactual optimization — minimal simulated path to the eligibility threshold.

Objective (lexicographic):
  1. minimize number of capabilities needed to reach threshold
  2. maximize projected score at that minimum size
  3. prefer closing higher-importance gaps (used as tie-break)
Search is exhaustive over subsets up to max_path_size.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any

from app.models.candidate import CandidateProfile
from app.models.evidence import CandidateGraph, MatchEdge
from app.models.job import JobProfile
from app.scoring.compatibility_score import CompatibilityScoringService


class CounterfactualOptimizer:
    def __init__(self, scoring: CompatibilityScoringService, cfg: dict) -> None:
        self.scoring = scoring
        self.cfg = cfg
        self.max_path_size = int(cfg["counterfactual"]["max_path_size"])
        self.severity_min = str(cfg["counterfactual"]["severity_min"])

    def find_minimum_path(
        self,
        profile: CandidateProfile,
        job: JobProfile,
        graph: CandidateGraph,
        gap_skills: list[dict],
        current_score: float,
        threshold: float,
    ) -> tuple[list[str], float | None]:
        candidates = [
            g
            for g in gap_skills
            if self._severity_rank(g.get("gap_severity", "NONE")) >= self._severity_rank(self.severity_min)
        ]
        if not candidates:
            return [], None

        best: tuple[int, float, list[dict]] | None = None  # (size, score, combo)

        for size in range(1, min(self.max_path_size, len(candidates)) + 1):
            found_here = False
            for combo in combinations(candidates, size):
                edges = [self._edge_for(g, profile) for g in combo]
                hyp_graph = graph.model_copy(deep=True)
                hyp_graph.hypothetical = True
                hyp_graph.edges = [e for e in hyp_graph.edges if not e.hypothetical] + edges
                projected = self.scoring.score(profile, job, hyp_graph).final_score
                if projected >= threshold:
                    key = (
                        size,
                        projected,
                        sum(g.get("importance", 0.0) for g in combo),
                    )
                    if best is None or key > best:
                        best = (size, projected, list(combo))
                    found_here = True
            if found_here:
                break  # fewest-capabilities layer satisfied

        if best is None:
            return [], None
        path = [g["required_skill"] for g in best[2]]
        return path, round(best[1], 2)

    def _edge_for(self, gap: dict, profile: CandidateProfile) -> MatchEdge:
        from app.counterfactual.simulator import make_hypothetical_edge
        from app.models.evidence import EvidenceRecord, SourceSection
        from app.scoring.evidence_scoring import evidence_strength

        bundle = self.cfg["counterfactual_bundle"]
        record = EvidenceRecord(
            evidence_id="CF-BUNDLE",
            skill_canonical=gap["required_skill"],
            source_section=SourceSection.PROJECT,
            evidence_text="",
            confidence=float(bundle["confidence"]),
            explicit=True,
            duration_years=float(bundle["duration_years"]),
            recency_years=0.2,
            context_weight=float(bundle["context_weight"]),
            depth=float(bundle["depth"]),
            relevance=float(bundle.get("relevance", 1.0)),
        )
        return make_hypothetical_edge(profile, gap, bundle, evidence_strength(record))

    @staticmethod
    def _severity_rank(severity: str) -> int:
        order = {"HIGH": 4, "MEDIUM_HIGH": 3, "MEDIUM": 2, "LOW_MEDIUM": 1, "LOW": 0, "NONE": -1}
        return order.get(severity, 0)