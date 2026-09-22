"""Counterfactual compatibility simulation.

Simulates hypothetical capability additions on a cloned Evidence Graph using the
SAME deterministic scoring function. The actual CandidateProfile is never
modified; hypothetical edges live in a separate namespace.
"""

from __future__ import annotations

from copy import deepcopy

from app.config import thresholds as thresholds_cfg
from app.models.candidate import CandidateProfile
from app.models.counterfactual import CounterfactualAnalysis, ProjectedChange
from app.models.evidence import CandidateGraph, EvidenceRecord, MatchEdge, MatchType, SourceSection
from app.models.job import JobProfile
from app.scoring.compatibility_score import CompatibilityScoringService
from app.scoring.evidence_scoring import evidence_strength


class CounterfactualSimulator:
    def __init__(self, scoring: CompatibilityScoringService | None = None) -> None:
        self.scoring = scoring or CompatibilityScoringService()
        self.cfg = thresholds_cfg()
        self._bundle_es: float | None = None

    # ------------------------------------------------------------------ public
    def simulate(
        self,
        profile: CandidateProfile,
        job: JobProfile,
        graph: CandidateGraph,
        gaps: list[dict],
        current_breakdown,
        threshold: float | None = None,
    ) -> CounterfactualAnalysis:
        threshold = threshold or float(self.cfg["eligibility_threshold"])
        current_score = current_breakdown.final_score
        is_eligible = bool(current_breakdown.eligible)

        gap_skills = [g for g in gaps if g.get("gap_severity", "NONE") not in ("NONE", "LOW")]
        analyzed: list[ProjectedChange] = []

        for gap in gap_skills:
            requirement_id = gap["requirement_id"]
            edge = self._hypothetical_edge(profile, gap)
            projected = self.scoring.score(profile, job, self._hyp_graph(graph, [edge])).final_score
            analyzed.append(
                ProjectedChange(
                    skill=gap["required_skill"],
                    requirement_id=requirement_id,
                    priority=gap.get("requirement_priority", "MANDATORY"),
                    importance=gap.get("importance", 0.5),
                    projected_score=projected,
                    delta=round(projected - current_score, 2),
                    projected_only=True,
                )
            )

        analyzed.sort(key=lambda c: c.delta, reverse=True)
        highest = analyzed[0] if analyzed else None

        # minimum path to the threshold (or upside path for eligible candidates)
        min_path, min_path_score = self._minimum_path(profile, job, graph, gap_skills, current_score, threshold)

        return CounterfactualAnalysis(
            candidate_id=profile.candidate_id,
            current_score=current_score,
            threshold=threshold,
            distance_to_threshold=round(threshold - current_score, 2),
            projected_changes=analyzed,
            highest_impact_skill=highest.skill if highest else "",
            highest_impact_delta=highest.delta if highest else 0.0,
            minimum_simulated_path=min_path,
            minimum_path_projected_score=min_path_score,
            is_eligible=is_eligible,
        )

    # ------------------------------------------------------------------ helpers
    def _hypothetical_edge(self, profile: CandidateProfile, gap: dict) -> MatchEdge:
        self._ensure_bundle_es()
        bundle = self.cfg["counterfactual_bundle"]
        return make_hypothetical_edge(profile, gap, bundle, self._bundle_es)

    def _ensure_bundle_es(self) -> None:
        if self._bundle_es is None:
            bundle = self.cfg["counterfactual_bundle"]
            record = EvidenceRecord(
                evidence_id="CF-BUNDLE",
                skill_canonical="BUNDLE",
                source_section=SourceSection.PROJECT,
                evidence_text="",
                confidence=float(bundle["confidence"]),
                explicit=True,
                duration_years=float(bundle["duration_years"]),
                recency_years=0.2,
                context_weight=float(bundle["context_weight"]),
                depth=float(bundle["depth"]),
                relevance=1.0,
            )
            self._bundle_es = evidence_strength(record)

    @staticmethod
    def _hyp_graph(graph: CandidateGraph, extra_edges: list[MatchEdge]) -> CandidateGraph:
        clone = graph.model_copy(deep=True)
        clone.hypothetical = True
        clone.edges = [e for e in clone.edges if not e.hypothetical] + extra_edges
        return clone

    def _minimum_path(
        self,
        profile: CandidateProfile,
        job: JobProfile,
        graph: CandidateGraph,
        gap_skills: list[dict],
        current_score: float,
        threshold: float,
    ) -> tuple[list[str], float | None]:
        from app.counterfactual.optimizer import CounterfactualOptimizer

        optimizer = CounterfactualOptimizer(self.scoring, self.cfg)
        return optimizer.find_minimum_path(
            profile, job, graph, gap_skills, current_score, threshold
        )


def make_hypothetical_edge(
    profile: CandidateProfile, gap: dict, bundle: dict, bundle_es: float
) -> MatchEdge:
    """Standalone builder shared by the simulator and the optimizer."""
    return MatchEdge(
        requirement_id=gap["requirement_id"],
        requirement_name=gap["required_skill"],
        candidate_id=profile.candidate_id,
        category="SKILL",
        match_type=MatchType.EXACT,
        semantic_similarity=float(bundle["similarity"]),
        evidence_strength=round(float(bundle_es), 4),
        confidence=float(bundle["confidence"]),
        explicit=True,
        recency=float(bundle["recency"]),
        duration_years=float(bundle["duration_years"]),
        relevance=float(bundle.get("relevance", 1.0)),
        requirement_importance=float(gap.get("importance", 0.5)),
        requirement_priority=gap.get("requirement_priority", "MANDATORY"),
        evidence=f"HYPOTHETICAL: credible experience with {gap['required_skill']} (simulated only).",
        source_section="PROJECT",
        context_weight=float(bundle["context_weight"]),
        skill_canonical=gap["required_skill"],
        hypothetical=True,
    )