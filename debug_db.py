from app.database.models import (
    BatchAnalysis,
    Candidate,
    CandidateProfile,
    CandidateSkillRecord,
    CompatibilityResult,
    InterviewQuestion,
    InterviewSet,
    RequirementMatchRecord,
    ResumeDocument,
    SkillGapRecord,
)
from app.database.session import SessionLocal

with SessionLocal() as db:
    print("BatchAnalysis:", db.query(BatchAnalysis).count())
    print("Candidate:", db.query(Candidate).count())
    print("ResumeDocument:", db.query(ResumeDocument).count())
    print("CompatibilityResult:", db.query(CompatibilityResult).count())
    print("RequirementMatchRecord:", db.query(RequirementMatchRecord).count())
    print("SkillGapRecord:", db.query(SkillGapRecord).count())
    print("CandidateProfile:", db.query(CandidateProfile).count())
    print("CandidateSkillRecord:", db.query(CandidateSkillRecord).count())
    print("InterviewSet:", db.query(InterviewSet).count())
    print("InterviewQuestion:", db.query(InterviewQuestion).count())
