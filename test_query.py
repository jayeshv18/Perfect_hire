from app.database.session import SessionLocal
from app.database.models import InterviewSet, CompatibilityResult, Candidate
from sqlalchemy import select

with SessionLocal() as db:
    candidate_id = "bc9d2d2c-bef7-4106-a4a2-f4e155788282" # From earlier logs
    result = db.execute(
        select(InterviewSet)
        .join(CompatibilityResult)
        .where(CompatibilityResult.candidate_id == candidate_id)
        .where(InterviewSet.status == "GENERATED")
        .order_by(InterviewSet.generated_at.desc())
    ).scalar_one_or_none()
    print("Found InterviewSet:", result.interview_id if result else None)
