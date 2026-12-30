from app.database.session import SessionLocal
from app.database.models import InterviewSet
from app.integrations.assessment_service import AssessmentService
from app.models.contracts import CandidateResult
from sqlalchemy import desc
import uuid

with SessionLocal() as db:
    i_set = db.query(InterviewSet).order_by(desc(InterviewSet.generated_at)).first()
    print("re-running assessment generation...")
    # we can't easily re-run without full objects, but we can see what the LLM returned.
