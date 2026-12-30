from app.database.session import SessionLocal
from app.database.models import CompatibilityResult, ResumeDocument, CandidateProfile, JobRequirement, RequirementMatchRecord
from sqlalchemy import desc

with SessionLocal() as db:
    r = db.query(CompatibilityResult).order_by(desc(CompatibilityResult.created_at)).first()
    resume = db.query(ResumeDocument).filter_by(candidate_id=r.candidate_id, batch_id=r.batch_id).first()
    reqs = db.query(JobRequirement).filter_by(job_id=r.batch.job_id).all()
    
    print(f"Filename: {resume.filename}")
    print(f"Score: {r.final_score} | Eligible: {r.eligible}")
    print(f"Total Reqs extracted: {len(reqs)}")
    
    for req in reqs:
        print(f" - Req: {req.name} | Cat: {req.category} | M/P: {req.mandatory_or_preferred}")
        
    matches = db.query(RequirementMatchRecord).filter_by(candidate_id=r.candidate_id, batch_id=r.batch_id).all()
    print("Matches:")
    for m in matches:
        req = next((req for req in reqs if req.requirement_id == m.requirement_id), None)
        req_name = req.name if req else "Unknown"
        print(f" - {req_name} : {m.match_type} (sim={m.similarity}, ev={m.evidence_strength}, conf={m.confidence})")
