from app.database.session import SessionLocal
from app.database.models import JobRequirement, RequirementMatchRecord, CompatibilityResult, SkillGapRecord
import sys

def main():
    with SessionLocal() as db:
        # Get the latest result
        result = db.query(CompatibilityResult).order_by(CompatibilityResult.created_at.desc()).first()
        if not result:
            print("No CompatibilityResult found.")
            return

        batch_id = result.batch_id
        candidate_id = result.candidate_id
        
        print(f"Audit for Candidate: {candidate_id}, Batch: {batch_id}")
        
        reqs = db.query(JobRequirement).filter(JobRequirement.job_id == result.batch.job_id).all()
        req_map = {r.requirement_id: r for r in reqs}
        
        print(f"\n1. UNIQUE REQUIREMENT COUNT")
        print(f"Total Unique JobRequirements: {len(reqs)}")
        
        matches = db.query(RequirementMatchRecord).filter(
            RequirementMatchRecord.candidate_id == candidate_id,
            RequirementMatchRecord.batch_id == batch_id
        ).all()
        
        exact_reqs = {m.requirement_id for m in matches if m.match_type.upper() == 'EXACT'}
        partial_reqs = {m.requirement_id for m in matches if m.match_type.upper() in ('PARTIAL', 'SEMANTIC', 'ADJACENT')} - exact_reqs
        missing_reqs = {m.requirement_id for m in matches if m.match_type.upper() == 'MISSING'} - exact_reqs - partial_reqs
        
        print(f"Exact (unique): {len(exact_reqs)}")
        print(f"Partial (unique): {len(partial_reqs)}")
        print(f"Missing (unique): {len(missing_reqs)}")
        print(f"Sum (exact+partial+missing): {len(exact_reqs) + len(partial_reqs) + len(missing_reqs)}")
        
        print(f"\n3. LIVE SCORE AUDIT")
        print(f"Final Score: {result.final_score}")
        print("Score Breakdown:")
        print(f"Skill Score: {result.skill_score}")
        print(f"Experience Score: {result.experience_score}")
        print(f"Education Score: {result.education_score}")
        
        print("\nRequirement Matches (Live Arithmetic Data):")
        for m in matches:
            r = req_map.get(m.requirement_id)
            if not r:
                continue
            print(f"- Req: {r.name} | Cat: {r.category} | M/P: {r.mandatory_or_preferred} | Type: {m.match_type} | Sim: {m.similarity:.2f} | Conf: {m.confidence:.2f} | EvStr: {m.evidence_strength:.2f}")

        print(f"\n4. ELIGIBILITY")
        print(f"Final Score >= 60? {result.final_score >= 60}")
        print(f"Mandatory requirements satisfied: {result.mandatory_requirements_satisfied}")
        print(f"Is Eligible: {result.eligible}")

if __name__ == "__main__":
    main()
