"""Skill gap engine — explains gaps instead of listing missing keywords."""

from __future__ import annotations

from app.config import thresholds as thresholds_cfg
from app.models.evidence import CandidateGraph, EvidenceLevel, MatchEdge, MatchType
from app.models.job import JobProfile, RequirementCategory, RequirementPriority


class SkillGapEngine:
    def __init__(self) -> None:
        self.severity_cfg = thresholds_cfg()["gap_severity"]

    def gaps(self, graph: CandidateGraph, job: JobProfile) -> list[dict]:
        gaps: list[dict] = []
        reqs = {r.requirement_id: r for r in job.all_requirements()}
        for edge in graph.edges:
            level = self._evidence_level(edge)
            if level == EvidenceLevel.SUFFICIENT:
                continue
            req = reqs.get(edge.requirement_id)
            priority = edge.requirement_priority
            importance = edge.requirement_importance
            severity = self._severity(level, priority, importance)
            gaps.append(
                {
                    "requirement_id": edge.requirement_id,
                    "required_skill": edge.requirement_name,
                    "candidate_evidence": edge.evidence[:160] if edge.evidence else "No direct evidence",
                    "current_evidence_level": level.value,
                    "gap_severity": severity,
                    "reason": self._reason(edge, level),
                    "requirement_priority": priority,
                    "importance": importance,
                }
            )
        # Only meaningful gaps flow to counterfactual.
        return [g for g in gaps if g["gap_severity"] not in ("NONE", "LOW")]

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _evidence_level(edge: MatchEdge) -> EvidenceLevel:
        if edge.match_type in (MatchType.EXACT, MatchType.SYNONYM):
            return EvidenceLevel.SUFFICIENT
        if edge.match_type in (MatchType.SEMANTIC, MatchType.CONTEXTUAL):
            if edge.evidence_strength >= 0.5:
                return EvidenceLevel.SUFFICIENT
            return EvidenceLevel.PARTIAL
        if edge.match_type == MatchType.PARTIAL:
            return EvidenceLevel.WEAK
        if edge.match_type == MatchType.WEAK:
            return EvidenceLevel.WEAK
        if edge.match_type == MatchType.ADJACENT:
            return EvidenceLevel.ADJACENT
        return EvidenceLevel.NONE

    def _severity(self, level: EvidenceLevel, priority: str, importance: float) -> str:
        mandatory = priority == RequirementPriority.MANDATORY.value
        if level == EvidenceLevel.NONE:
            return self.severity_cfg["mandatory_none"] if mandatory else self.severity_cfg["preferred_none"]
        if level == EvidenceLevel.ADJACENT:
            return self.severity_cfg["mandatory_adjacent"] if mandatory else "LOW"
        if level == EvidenceLevel.WEAK or level == EvidenceLevel.PARTIAL:
            base = (
                self.severity_cfg["mandatory_weak"]
                if mandatory
                else self.severity_cfg["preferred_weak"]
            )
            if mandatory and importance < 0.7:
                return "MEDIUM"
            return base
        return "NONE"

    @staticmethod
    def _reason(edge: MatchEdge, level: EvidenceLevel) -> str:
        if level == EvidenceLevel.NONE:
            return "No direct evidence found in the resume for this requirement"
        if level == EvidenceLevel.ADJACENT:
            return (
                f"Only adjacent evidence found: candidate demonstrates "
                f"'{edge.skill_canonical}', which is related but not equivalent"
            )
        if level == EvidenceLevel.WEAK:
            return (
                f"Weak or indirect evidence only (evidence strength {edge.evidence_strength:.2f}); "
                "mention exists but demonstrated capability is limited"
            )
        if level == EvidenceLevel.PARTIAL:
            return f"Partial evidence (strength {edge.evidence_strength:.2f}); not fully demonstrated"
        return "Insufficient evidence to close the gap"