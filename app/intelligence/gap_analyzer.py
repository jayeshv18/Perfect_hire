import uuid

from app.models.contracts import (
    GapSeverity,
    GapType,
    JobProfile,
    MatchType,
    RequirementMatch,
    ScoreBreakdown,
    SkillGap,
)


class GapAnalyzer:
    def __init__(self, threshold: float = 60.0):
        self.threshold = threshold

    def analyze_gaps(self, job: JobProfile, matches: list[RequirementMatch], batch_id: uuid.UUID, candidate_id: uuid.UUID) -> list[SkillGap]:
        gaps = []
        req_dict = {r.requirement_id: r for r in job.requirements}

        for match in matches:
            req = req_dict.get(match.requirement_id)
            if not req: continue

            if match.match_type == MatchType.MISSING or match.similarity < 0.3:
                gaps.append(SkillGap(
                    requirement_id=req.requirement_id,
                    candidate_id=candidate_id,
                    batch_id=batch_id,
                    gap_type=GapType.MISSING,
                    severity=GapSeverity.HIGH if req.mandatory else GapSeverity.LOW,
                    reason=f"Missing requirement: {req.name}"
                ))
            elif match.match_type in (MatchType.PARTIAL, MatchType.WEAK, MatchType.ADJACENT) or match.similarity < 0.7:
                gaps.append(SkillGap(
                    requirement_id=req.requirement_id,
                    candidate_id=candidate_id,
                    batch_id=batch_id,
                    gap_type=GapType.PARTIAL,
                    severity=GapSeverity.MEDIUM if req.mandatory else GapSeverity.LOW,
                    reason=f"Partial match for {req.name} ({match.similarity*100:.1f}%)"
                ))
            elif match.evidence_strength < 0.4:
                gaps.append(SkillGap(
                    requirement_id=req.requirement_id,
                    candidate_id=candidate_id,
                    batch_id=batch_id,
                    gap_type=GapType.WEAK,
                    severity=GapSeverity.MEDIUM,
                    reason=f"Weak evidence for {req.name}"
                ))
        return gaps

    def evaluate_eligibility(self, score: ScoreBreakdown, gaps: list[SkillGap]) -> bool:
        if score.final_score < self.threshold:
            return False
            
        for gap in gaps:
            if gap.severity == GapSeverity.HIGH and gap.gap_type == GapType.MISSING:
                # If there's a missing mandatory requirement, they are ineligible.
                return False
                
        return True
