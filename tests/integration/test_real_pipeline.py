import pytest

from app.batch_service import BatchService
from app.config import get_settings
from app.database.repositories import CompatibilityRepository, ResumeRepository
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator

settings = get_settings()

@pytest.mark.integration
def test_real_end_to_end_pipeline(tmp_path):
    # Setup mock JD and Resume files in upload_dir
    jd_path = tmp_path / "integration_job.txt"
    jd_path.write_text("Looking for a Senior Python Engineer with 5 years experience in React, Kubernetes, AWS, and PostgreSQL.")
        
    resume_path_1 = tmp_path / "integration_resume_1.txt"
    resume_path_1.write_text("John Doe\nExperience: 6 years software engineering. Built services in Python and React. Managed Kubernetes clusters on AWS.")
        
    # We must explicitly set LLM_ENABLED=1 to hit Ollama.
    # If it fails, the exception LocalModelUnavailableError will bubble up, which is what we want.
    settings.llm_enabled = True
    
    unified_service = UnifiedAnalysisService()
    job_profile = unified_service.intelligence.process_job_document(str(jd_path))
        
    with SessionLocal() as db:
        job_service = JobService(db)
        batch_service = BatchService(db)
        
        job = job_service.create_job(
            title=job_profile.title,
            description="Integration test",
            domain=job_profile.domain,
            seniority=job_profile.seniority,
        )
        batch = batch_service.create_batch(job_id=job.job_id, threshold=settings.eligibility_threshold)
        
        candidate = batch_service.register_candidate(name="Integration Candidate", email="int@example.com")
        resume_doc = batch_service.register_resume(
            candidate_id=candidate.candidate_id,
            batch_id=batch.batch_id,
            filename="integration_resume_1.txt",
            original_path=str(resume_path_1),
            document_type="resume",
            file_size=100,
            sha256="abc",
        )
            
        batch_id = str(batch.batch_id)
        
    orchestrator = BatchOrchestrator()
    processed = orchestrator.process_batch(batch_id, job_profile, [resume_doc])
    
    assert len(processed) == 1
    
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        resume_repo = ResumeRepository(db)
        
        resumes = resume_repo.get_batch_resumes(batch_id)
        assert len(resumes) == 1
        r = resumes[0]
        
        result = compat_repo.get_result_by_candidate(str(r.candidate_id))
        assert result is not None
        assert result.final_score > 0
        
    metrics = unified_service.intelligence.llm_service.provider.last_metrics
    print("\n--- LLM PERFORMANCE METRICS ---")
    print(f"Model: {metrics.get('model')}")
    print(f"Endpoint: {metrics.get('endpoint')}")
    print(f"Task Profile: {metrics.get('task_profile')}")
    print(f"Prompt Eval Count: {metrics.get('prompt_eval_count')}")
    print(f"Eval Count: {metrics.get('eval_count')}")
    print(f"Total Duration (ms): {metrics.get('total_duration', 0) / 1_000_000:.2f}")
    print(f"Response Size (chars): {metrics.get('response_size')}")
    print(f"Final Score: {result.final_score}")
    print("-------------------------------")
