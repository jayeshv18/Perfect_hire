from app.database.session import SessionLocal
from app.database.models import CompatibilityResult, CandidateProfile, ResumeDocument
from sqlalchemy import desc

with SessionLocal() as db:
    r = db.query(CompatibilityResult).order_by(desc(CompatibilityResult.created_at)).first()
    profile = db.query(CandidateProfile).filter_by(candidate_id=r.candidate_id).first()
    resume = db.query(ResumeDocument).filter_by(candidate_id=r.candidate_id).first()
    print("Resume filename:", resume.filename)
    if profile and profile.structured_json:
        print("Profile JSON:", profile.structured_json)
