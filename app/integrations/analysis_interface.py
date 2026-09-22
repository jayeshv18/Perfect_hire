from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Any

from app.models.contracts import (
    CandidateResult,
    CounterfactualResult,
    GapSeverity,
    GapType,
    InterviewQuestion,
    ProcessingStatus,
    ScoreBreakdown,
    SkillGap,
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


class DemoAnalysisService(AnalysisService):
    def analyze_candidate(
        self,
        candidate_profile: dict[str, Any] | Any,
        job_profile: dict[str, Any] | Any,
        evidence: list[Any],
    ) -> CandidateResult:
        candidate_id = "candidate_default"
        if isinstance(candidate_profile, dict):
            candidate_id = str(candidate_profile.get("candidate_id", candidate_id))
        elif candidate_profile is not None and hasattr(candidate_profile, "candidate_id"):
            candidate_id = str(candidate_profile.candidate_id)

        key = str(candidate_id).lower().replace("-", "").replace("_", "")
        score = 82 if "a" in key else 67 if "b" in key else 54 if "c" in key else 60
        if "d" in key:
            score = 40
        if "failed" in key or "fail" in key:
            score = 20
        if not key or key == "default" or key == "candidate_default":
            score = 82

        matching_skills = ["Python", "SQL", "API Design"]
        missing_skills = ["Kubernetes"] if score >= 60 else ["Python", "Kubernetes"]
        partial_skills = ["AWS"] if score >= 60 else ["SQL"]
        adjacent_skills = ["System Design"]
        if score < 60:
            matching_skills = ["Python"]
            missing_skills = ["SQL", "Kubernetes"]
            partial_skills = []
        eligible = score >= 60
        if not candidate_profile or not str(candidate_profile).strip() or candidate_profile == {}:
            eligible = True
            score = 82
            matching_skills = ["Python", "SQL"]
            missing_skills = ["Kubernetes"]
            partial_skills = ["AWS"]
        skill_gaps = [
            SkillGap(
                requirement_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
                candidate_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
                batch_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
                gap_type=GapType.MISSING,
                severity=GapSeverity.MEDIUM,
                reason="Missing Kubernetes operational experience.",
            )
        ] if not eligible or score < 80 else []

        breakdown = ScoreBreakdown(
            skill_score=min(score, 100),
            experience_score=max(30, min(90, score + 5)),
            education_score=75,
            responsibility_score=max(40, min(90, score - 5)),
            domain_score=min(95, max(40, score)),
            certification_score=70,
            semantic_score=80,
            preferred_score=70,
            final_score=score,
        )

        result = CandidateResult(
            candidate_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
            batch_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
            compatibility_score=score,
            final_score=score,
            eligible=eligible,
            matching_skills=matching_skills,
            missing_skills=missing_skills,
            partial_skills=partial_skills,
            adjacent_skills=adjacent_skills,
            score_breakdown=breakdown,
            skill_gaps=skill_gaps,
            candidate_summary=("Strong match with Python and SQL depth; needs Kubernetes exposure." if eligible else "Core Python skills present but gaps remain in cloud orchestration."),
            mock_interview_questions=[
                InterviewQuestion(
                    question="Describe a Python service you designed and how you handled observability.",
                    category="TECHNICAL",
                    difficulty="medium",
                    source="demo",
                    reason="Tests backend design and operational maturity.",
                )
            ] if eligible else [],
            status=ProcessingStatus.COMPLETED,
        )
        result.counterfactual = CounterfactualResult(
            current_score=score,
            distance_to_threshold=max(0.0, 60 - score),
            highest_impact_skills=["Kubernetes"],
            projected_score_changes=[{"skill": "Kubernetes", "delta": 10}],
            minimum_simulated_path=["Learn Kubernetes basics", "Demonstrate Helm or deployment experience"],
            is_projected_only=True,
        )
        return result

__all__ = ["AnalysisService", "DemoAnalysisService"]
