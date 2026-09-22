"""Hard-requirement gate policy.

Some mandatory requirements act as hard gates: failing them makes the candidate
ineligible regardless of the numeric compatibility score. This is a deterministic
rule encoded in policy config — not a scoring fudge and never decided by an LLM.
"""

from __future__ import annotations

from app.config import thresholds as thresholds_cfg
from app.models.evidence import CandidateGraph, MatchType
from app.models.job import JobProfile, RequirementCategory, RequirementPriority


class HardGateChecker:
    def __init__(self) -> None:
        self.hard_gate_categories = {
            str(c) for c in thresholds_cfg()["hard_gate_categories"]
        }

    def failures(self, graph: CandidateGraph, job: JobProfile) -> list[str]:
        failures: list[str] = []
        reqs = {
            r.requirement_id: r
            for r in job.mandatory_requirements
            if r.priority == RequirementPriority.MANDATORY
        }
        for edge in graph.edges:
            req = reqs.get(edge.requirement_id)
            if req is None:
                continue
            is_category_gate = req.category.value in self.hard_gate_categories
            is_explicit_critical = req.critical
            if not (is_category_gate or is_explicit_critical):
                continue
            if edge.match_type in (MatchType.MISSING, MatchType.ADJACENT) and edge.achievement() <= 0.05:
                failures.append(edge.requirement_name)
        return sorted(set(failures))