from pathlib import Path

from app.batch_service import BatchService
from app.config import get_settings
from app.database.repositories import CompatibilityRepository
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.models.contracts import ProcessingStatus
from app.orchestration.batch_orchestrator import BatchOrchestrator
from app.utils.exceptions import LocalModelUnavailableError

settings = get_settings()


def run_scenario(name, jd_text, resumes):
    print(f"\n{'='*50}\nSCENARIO: {name}\n{'='*50}")
    
    tmp_dir = Path("./tmp_manual_test")
    tmp_dir.mkdir(exist_ok=True)
    
    jd_path = tmp_dir / "job.txt"
    jd_path.write_text(jd_text)
    
    resume_docs = []
    
    try:
        unified_service = UnifiedAnalysisService()
        job_profile = unified_service.intelligence.process_job_document(str(jd_path))
    except LocalModelUnavailableError as e:
        print("FAILED: Local LLM environment unavailable. Configuration missing or Ollama not running.")
        print(f"Error details: {e}")
        return
    except Exception as e:  # noqa: BLE001
        print(f"FAILED: Unexpected error: {e}")
        return
        
    with SessionLocal() as db:
        job_service = JobService(db)
        batch_service = BatchService(db)
        
        job = job_service.create_job(
            title=job_profile.title,
            description="Manual Test JD",
            domain=job_profile.domain,
            seniority=job_profile.seniority,
        )
        
        for req in job_profile.requirements:
            job_service.add_requirement(
                job_id=job.job_id,
                name=req.name,
                category=req.category,
                mandatory_or_preferred="mandatory" if req.mandatory else "preferred",
                importance=req.importance,
                requirement_id=str(req.requirement_id)
            )
            
        batch = batch_service.create_batch(job_id=job.job_id, threshold=settings.eligibility_threshold)
        batch_id = str(batch.batch_id)
        
        for i, r_text in enumerate(resumes):
            r_path = tmp_dir / f"resume_{i}.txt"
            r_path.write_text(r_text)
            
            c = batch_service.register_candidate(name=f"Candidate {i}", email=f"c{i}@example.com")
            rd = batch_service.register_resume(
                candidate_id=c.candidate_id,
                batch_id=batch.batch_id,
                filename=f"resume_{i}.txt",
                original_path=str(r_path),
                document_type="resume",
                file_size=len(r_text),
                sha256="fake_sha"
            )
            resume_docs.append(rd)
            
    print(f"Batch ID: {batch_id}")
    print(f"Initial Candidate Count: {len(resume_docs)}")
    
    orchestrator = BatchOrchestrator()
    processed = orchestrator.process_batch(batch_id, job_profile, resume_docs)
    
    failed_count = sum(1 for p in processed if getattr(p, 'status', p.get('status', '')) == ProcessingStatus.FAILED.value)
    
    print(f"Processed Count: {len(processed)}")
    print(f"Failed Count: {failed_count}")
    
    # Check DB rows
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        # res_repo removed
        for rd in resume_docs:
            rd_merged = db.merge(rd)
            result = compat_repo.get_result_by_candidate(str(rd_merged.candidate_id))
            if result:
                print(f"Candidate {rd_merged.candidate_id}: Score={result.final_score}, Eligible={result.eligible}")
            else:
                print(f"Candidate {rd_merged.candidate_id}: No Result (Failed)")

jd = """
Job Title: Senior Python Developer

Responsibilities:
- Write Python code
- Manage AWS infrastructure

Requirements:
- Must have 5+ years of Python experience
- Must have AWS experience
- Must know Docker
- Must know Kubernetes
"""
r1 = "Python developer. AWS and Docker experience."
r2 = "Senior Python dev. AWS, Docker, K8s."
r3 = "Junior dev. Knows basic HTML."
r_corrupt = "CORRUPT_DOCUMENT"

run_scenario("1 JD + 1 Resume", jd, [r1])
run_scenario("1 JD + 3 Resumes", jd, [r1, r2, r3])
run_scenario("Failure Isolation", jd, [r1, r_corrupt, r2])

print("\n--- DB ROW COUNTS ---")
from sqlalchemy import text

from app.database.init_db import engine

tables = ["batch_analysis", "candidates", "resume_documents", "candidate_profiles", "candidate_skills", "requirement_matches", "skill_gaps", "compatibility_results", "counterfactual_analyses", "interview_sets", "interview_questions", "batch_results", "audit_logs"]
with engine.connect() as conn:
    for t in tables:
        try:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"{t}: {count}")
        except Exception:  # noqa: BLE001
            print(f"{t}: Error querying table")
