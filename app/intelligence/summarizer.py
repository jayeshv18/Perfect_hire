
from app.models.contracts import (
    CandidateProfile,
    JobProfile,
    RequirementMatch,
    ScoreBreakdown,
    SkillGap,
)


class CandidateSummarizer:
    def generate_summary(self, profile: CandidateProfile, job: JobProfile, score: ScoreBreakdown, matches: list[RequirementMatch], gaps: list[SkillGap], eligible: bool) -> str:
        summary_lines = []
        
        # Profile Overview
        title = profile.experience[0].get('title', 'Professional') if profile.experience else 'Candidate'
        summary_lines.append(f"**Profile Overview**: {profile.name} is a {title} evaluated for the {job.title} role.")
        
        # Eligibility Status
        summary_lines.append(f"**Eligibility**: {'ELIGIBLE' if eligible else 'NOT ELIGIBLE'} (Score: {score.final_score:.1f}/100)")
        
        # Strongest Aligned Areas
        req_dict = {r.requirement_id: r for r in job.requirements}
        strong_matches = [m for m in matches if m.similarity > 0.8]
        if strong_matches:
            strong_reqs = [req_dict[m.requirement_id].name for m in strong_matches if m.requirement_id in req_dict]
            summary_lines.append(f"**Strongest Aligned Areas**: Demonstrated high proficiency in {', '.join(strong_reqs[:5])}.")
            
        # Major Gaps
        critical_gaps = [g for g in gaps if g.severity.value == 'high']
        if critical_gaps:
            summary_lines.append("**Major Gaps**: " + "; ".join([g.reason for g in critical_gaps]))
        elif gaps:
            summary_lines.append("**Minor Gaps**: " + "; ".join([g.reason for g in gaps[:3]]))
        else:
            summary_lines.append("**Gaps**: No critical or minor gaps identified.")
            
        return "\n\n".join(summary_lines)
