from app.database.session import SessionLocal
from app.database.models import CandidateProfile, ResumeDocument, JobRequirement, RequirementMatchRecord, CompatibilityResult
from sqlalchemy import desc

with SessionLocal() as db:
    # Get the latest result
    result = db.query(CompatibilityResult).order_by(desc(CompatibilityResult.created_at)).first()
    resume = db.query(ResumeDocument).filter_by(candidate_id=result.candidate_id).first()
    profile = db.query(CandidateProfile).filter_by(candidate_id=result.candidate_id).first()
    
    print("Filename:", resume.filename)
    print("Score:", result.final_score)
    print("Structured JSON:", profile.structured_json if profile else "None")
    
    matches = db.query(RequirementMatchRecord).filter_by(candidate_id=result.candidate_id, batch_id=result.batch_id).all()
    for m in matches:
        print(f"Match: {m.requirement_id} | Type: {m.match_type} | Sim: {m.similarity} | EvStr: {m.evidence_strength} | Conf: {m.confidence}")
        print(f"Evidence: {m.evidence_text}")
