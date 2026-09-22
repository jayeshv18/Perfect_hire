from pathlib import Path

from app.batch_service import BatchService
from app.config import get_settings
from app.database.repositories import CompatibilityRepository, ResumeRepository
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator

settings = get_settings()

def run_smoke_test():
    # Setup mock JD and Resume files in upload_dir
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    jd_path = upload_dir / "smoke_job.txt"
    with open(jd_path, "w") as f:
        f.write("Looking for a Senior Python Engineer with 5 years experience in React, Kubernetes, AWS, and PostgreSQL.")
        
    resume_path_1 = upload_dir / "smoke_resume_1.txt"
    with open(resume_path_1, "w") as f:
        f.write("John Doe\nExperience: 6 years software engineering. Built services in Python and React. Managed Kubernetes clusters on AWS.")
        
    resume_path_2 = upload_dir / "smoke_resume_2.txt"
    with open(resume_path_2, "w") as f:
        f.write("Jane Smith\nExperience: 2 years writing JavaScript and HTML. No backend experience.")
        
    # Simulate UI: Analyze Candidates
    unified_service = UnifiedAnalysisService()
    job_profile = unified_service.intelligence.process_job_document(str(jd_path))
    
    with SessionLocal() as db:
        job_service = JobService(db)
        batch_service = BatchService(db)
        
        job = job_service.create_job(
            title=job_profile.title,
            description="Smoke test",
            domain=job_profile.domain,
            seniority=job_profile.seniority,
        )
        batch = batch_service.create_batch(job_id=job.job_id, threshold=settings.eligibility_threshold)
        
        resume_docs = []
        for r_name, r_path in [("smoke_resume_1.txt", resume_path_1), ("smoke_resume_2.txt", resume_path_2)]:
            candidate = batch_service.register_candidate(name=r_name, email=f"{r_name}@example.com")
            resume_doc = batch_service.register_resume(
                candidate_id=candidate.candidate_id,
                batch_id=batch.batch_id,
                filename=r_name,
                original_path=str(r_path),
                document_type="resume",
                file_size=100,
                sha256="abc",
            )
            resume_docs.append(resume_doc)
            
        batch_id = str(batch.batch_id)
        
    orchestrator = BatchOrchestrator()
    orchestrator.process_batch(batch_id, job_profile, resume_docs)
    
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        resume_repo = ResumeRepository(db)
        
        resumes = resume_repo.get_batch_resumes(batch_id)
        print("CANDIDATE RESULTS:")
        for r in resumes:
            result = compat_repo.get_result_by_candidate(str(r.candidate_id))
            if result:
                print(f"Filename: {r.filename}")
                print(f"Score: {result.final_score}")
                print(f"Eligibility: {result.eligible}")
                print(f"Matched Skills: {result.matching_skills}")
                print(f"Missing Skills: {result.missing_skills}")
                print(f"Skill Gaps: {[g.reason for g in result.skill_gaps]}")
                print(f"Interview Status: {len(result.mock_interview_questions)} questions generated")
                print("-" * 20)

if __name__ == "__main__":
    run_smoke_test()
