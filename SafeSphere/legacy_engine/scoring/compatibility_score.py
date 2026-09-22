"""Evidence-weighted deterministic compatibility scoring.

The LLM/NLP layer produces structured evidence. This pure-Python engine computes
the 0-100 score. The LLM never sees, sets, or influences this numeric result.
"""

from __future__ import annotations

from app.config import thresholds as thresholds_cfg
from app.config import weights as weight_cfg
from app.matching.matching_service import MatchingService
from app.matching.semantic_matcher import SemanticMatcher
from app.models.candidate import CandidateProfile
from app.models.evidence import CandidateGraph
from app.models.job import JobProfile, RequirementCategory, RequirementPriority
from app.models.score import ScoreBreakdown, ScoreComponent
from app.scoring.explainability import build_contributions
from app.scoring.hard_gates import HardGateChecker


class CompatibilityScoringService:
    def __init__(
        self,
        matching: MatchingService | None = None,
        semantic: SemanticMatcher | None = None,
    ) -> None:
        self.matching = matching or MatchingService()
        self.semantic = semantic or SemanticMatcher()
        self.weights = weight_cfg()
        self.threshold = float(thresholds_cfg()["eligibility_threshold"])
        self.hard_gates = HardGateChecker()

    # ------------------------------------------------------------------ public
    def score(
        self,
        profile: CandidateProfile,
        job: JobProfile,
        graph: CandidateGraph,
    ) -> ScoreBreakdown:
        components: list[ScoreComponent] = []

        skill_score = self._mandatory_group_score(graph, RequirementCategory.SKILL)
        cert_score = self._mandatory_group_score(graph, RequirementCategory.CERTIFICATION)
        preferred_score = self._preferred_score(graph)
        semantic_score = self._semantic_score(profile, job)

        dims = self.matching.dimensions(profile, job)

        raw_parts = [
            ("skill", skill_score),
            ("experience", dims["experience"].score),
            ("responsibility", dims["responsibility"].score),
            ("semantic", semantic_score),
            ("domain", dims["domain"].score),
            ("education", dims["education"].score),
            ("certification", cert_score),
            ("preferred", preferred_score),
        ]

        for name, value in raw_parts:
            weight = self.weights[name]
            components.append(
                ScoreComponent(
                    name=name,
                    score=round(value, 2),
                    weight=weight,
                    contribution=round(value * weight, 2),
                    notes="",
                )
            )

        final_score = round(sum(c.score * c.weight for c in components), 2)
        hard_failures = self.hard_gates.failures(graph, job)
        eligible = final_score >= self.threshold and not hard_failures

        flags = self._partial_data_flags(profile, dims, graph)
        contribs = build_contributions(graph, self.weights, self.threshold)

        return ScoreBreakdown(
            candidate_id=profile.candidate_id,
            components=components,
            final_score=final_score,
            eligible=eligible,
            hard_gate_failures=hard_failures,
            partial_data_flags=flags,
            contributions=contribs,
        )

    # ------------------------------------------------------------------ parts
    @staticmethod
    def _mandatory_group_score(graph: CandidateGraph, category: RequirementCategory) -> float:
        edges = [
            e
            for e in graph.edges
            if e.requirement_priority == RequirementPriority.MANDATORY.value
            and e.category == category.value
        ]
        return _importance_weighted_mean(edges)

    @staticmethod
    def _preferred_score(graph: CandidateGraph) -> float:
        edges = [
            e for e in graph.edges if e.requirement_priority == RequirementPriority.PREFERRED.value
        ]
        return _importance_weighted_mean(edges)

    def _semantic_score(self, profile: CandidateProfile, job: JobProfile) -> float:
        a = job.raw_text[:5000] or self._job_blob(job)
        b = self._resume_blob(profile)
        if not a or not b:
            return 50.0
        return round(self.semantic.score(a, b) * 100.0, 2)

    @staticmethod
    def _job_blob(job: JobProfile) -> str:
        return " ".join(
            [job.title]
            + [r.evidence_text for r in job.mandatory_requirements]
            + job.responsibilities
        )

    @staticmethod
    def _resume_blob(profile: CandidateProfile) -> str:
        parts: list[str] = []
        for exp in profile.experience:
            parts.append(exp.title)
            parts += exp.responsibilities
            parts.append(" ".join(exp.technologies))
        for proj in profile.projects:
            parts += [proj.title, proj.description]
        parts += [" ".join(profile.canonical_skill_set())]
        return " ".join(parts)

    @staticmethod
    def _partial_data_flags(profile: CandidateProfile, dims: dict, graph: CandidateGraph) -> list[str]:
        flags: list[str] = []
        if profile.extraction_confidence < 0.55:
            flags.append("Low-confidence extraction — evidence strength discounted")
        return flags


def _importance_weighted_mean(edges) -> float:
    """Importance-weighted mean of achievement over edges; 100 when no edges."""
    if not edges:
        return 100.0
    total_importance = sum(e.requirement_importance for e in edges)
    if total_importance <= 0:
        return 100.0
    numerator = sum(e.achievement() * e.requirement_importance for e in edges)
    return round((numerator / total_importance) * 100.0, 2)