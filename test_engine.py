from app.integrations.unified_analysis import UnifiedAnalysisService
from app.ai.mock_assessment import MockAssessmentEngine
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

from app.database.repositories import MatchRepository, SkillGapRepository
from app.database.session import SessionLocal

with SessionLocal() as db:
    matches = MatchRepository(db).get_matches_by_candidate(str(result.candidate_id))
    gaps = SkillGapRepository(db).get_gaps_by_candidate(str(result.candidate_id))

engine = MockAssessmentEngine()
blueprint = engine.generate_blueprint(job, result.candidate_profile, matches, gaps)
print(f"Blueprint length: {len(blueprint)}")

questions = engine.generate_assessment(job, result.candidate_profile, matches, gaps)
print(f"Questions generated: {len(questions)}")
