from app.integrations.unified_analysis import UnifiedAnalysisService
from app.integrations.assessment_service import AssessmentService
import uuid
import os

service = UnifiedAnalysisService()
jd_path = os.path.abspath("tests/fixtures/demo_eligible_job.pdf")
resume_path = os.path.abspath("tests/fixtures/demo_eligible_resume.pdf")

job = service.intelligence.process_job_document(jd_path)
result = service.analyze_candidate_pipeline(
    candidate_id=uuid.uuid4(),
    batch_id=uuid.uuid4(),
    job_profile=job,
    resume_file_path=resume_path
)

assessment_service = AssessmentService()
assessment_service.generate_assessment_for_candidate(
    candidate_id=str(result.candidate_id),
    batch_id=str(result.batch_id)
)

from app.database.session import SessionLocal
from app.database.models import InterviewSet, InterviewQuestion

with SessionLocal() as db:
    i_set = db.query(InterviewSet).filter_by(result_id=str(result.result_id)).first()
    questions = db.query(InterviewQuestion).filter_by(interview_id=i_set.interview_id).all()
    
    print(f"Status: {i_set.status}")
    print(f"Question count: {len(questions)}")
    for q in questions:
        print(f"[{q.level}] {q.question_text[:50]}")
