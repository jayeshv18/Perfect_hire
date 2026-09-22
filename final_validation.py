import logging
from pathlib import Path

from sqlalchemy import text

logging.basicConfig(level=logging.INFO)

import os

# Force isolated database for final validation
os.environ["DATABASE_URL"] = "sqlite:///data/test_validation.db"

from app.batch_service import BatchService
from app.database.init_db import Base, engine
from app.database.repositories import CompatibilityRepository
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator


def run_validation():
    print("==================================================")
    print("FINAL VALIDATION REPORT")
    print("==================================================")

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    data_dir = Path("data/val_docs")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    jd_path = data_dir / "val_jd.txt"
    jd_path.write_text("Senior Software Engineer. Must know Python, AWS, and Kubernetes. Requires 5 years experience.")
    
    res1_path = data_dir / "val_res1.txt"
    res1_path.write_text("John Doe\nExperience: 6 years software engineering. Built systems using Python, AWS, and Kubernetes.")
    
    res2_path = data_dir / "val_res2_corrupt.pdf"
    res2_path.write_bytes(b"garbage bytes that are not a pdf")
    
    res3_path = data_dir / "val_res3.txt"
    res3_path.write_text("Jane Smith\nRecent bootcamp grad. Knows HTML, CSS, Javascript.")

    unified = UnifiedAnalysisService()
    
    print("\n--- EXTRACTING JOB PROFILE ---")
    job_profile = unified.intelligence.process_job_document(str(jd_path))
    print(f"Extracted Job: {job_profile.title}")
    
    # Keep the session open for the entire workflow
    with SessionLocal() as db:
        job_service = JobService(db)
        batch_service = BatchService(db)
        
        job = job_service.create_job(
            title=job_profile.title,
            description="Validation JD",
            domain=job_profile.domain,
            seniority=job_profile.seniority
        )
        
        batch = batch_service.create_batch(job_id=job.job_id, threshold=50.0)
        
        c1 = batch_service.register_candidate(name="Candidate A (Valid)", email="a@example.com")
        rd1 = batch_service.register_resume(candidate_id=c1.candidate_id, batch_id=batch.batch_id, filename="val_res1.txt", original_path=str(res1_path), document_type="resume", file_size=100, sha256="hash1")
        
        c2 = batch_service.register_candidate(name="Candidate B (Corrupt)", email="b@example.com")
        rd2 = batch_service.register_resume(candidate_id=c2.candidate_id, batch_id=batch.batch_id, filename="val_res2_corrupt.txt", original_path=str(res2_path), document_type="resume", file_size=100, sha256="hash2")
        
        c3 = batch_service.register_candidate(name="Candidate C (Ineligible)", email="c@example.com")
        rd3 = batch_service.register_resume(candidate_id=c3.candidate_id, batch_id=batch.batch_id, filename="val_res3.txt", original_path=str(res3_path), document_type="resume", file_size=100, sha256="hash3")
        
        batch_id = str(batch.batch_id)
        
        print("\n--- PROCESSING 3-CANDIDATE BATCH (Real Pipeline) ---")
        orchestrator = BatchOrchestrator()
        # Ensure instances are loaded before processing (removed unused variable accesses)
        processed = orchestrator.process_batch(batch_id, job_profile, [rd1, rd2, rd3])
        
        print("\n--- BATCH RESULTS ---")
        total = len(processed)
        failed = sum(1 for p in processed if p.get("status") == "failed" or p.get("status") == "error")
        successful = total - failed
        print(f"Total: {total}, Processed: {successful}, Failed: {failed}")
        
        compat_repo = CompatibilityRepository(db)
        
        for c_id, name in [(c1.candidate_id, "Candidate A"), (c2.candidate_id, "Candidate B"), (c3.candidate_id, "Candidate C")]:
            print(f"\n[{name}]")
            result = compat_repo.get_result_by_candidate(str(c_id))
            if not result:
                print("Result: FAILED (No score generated, perfectly isolated)")
            else:
                print(f"Score: {result.final_score:.2f}")
                print(f"Eligible: {result.eligible}")
                matched = [row[0] for row in db.execute(text(f"SELECT j.requirement_name FROM requirement_matches r JOIN job_requirements j ON r.requirement_id = j.requirement_id WHERE r.candidate_id = '{c_id}'")).fetchall()]
                print(f"Matched Skills: {matched}")
                gaps = [row[0] for row in db.execute(text(f"SELECT j.requirement_name FROM skill_gaps g JOIN job_requirements j ON g.requirement_id = j.requirement_id WHERE g.candidate_id = '{c_id}'")).fetchall()]
                print(f"Missing Skills (Gaps): {gaps}")
                
                iv_set = db.execute(text(f"SELECT interview_id FROM interview_sets WHERE result_id = '{result.result_id}'")).fetchone()
                if iv_set:
                    q_count = db.execute(text(f"SELECT COUNT(*) FROM interview_questions WHERE interview_id = '{iv_set[0]}'")).scalar()
                    print(f"Interview Set: CREATED ({q_count} questions)")
                else:
                    print("Interview Set: BLOCKED (Not eligible or failed)")
                    
                if name == "Candidate A":
                    c1_result = result
                    
        print("\n--- COUNTERFACTUAL TEST ---")
        if 'c1_result' in locals():
            print("Checking counterfactual for Candidate A...")
            cf_row = db.execute(text(f"SELECT highest_impact_skill, projected_score FROM counterfactual_analyses WHERE result_id = '{c1_result.result_id}'")).fetchone()
            if cf_row:
                print(f"New Score: {cf_row[1]:.2f} (Old Score: {c1_result.final_score:.2f})")
                print(f"Insights: High impact skill '{cf_row[0]}'...")
                print("Verification: Counterfactual created successfully in isolated persistence layer.")
            else:
                print("Verification: FAILED (No counterfactual analysis found)")

    print("\n--- DATABASE COUNTS ---")
    tables = [
        "batch_analyses", "candidates", "resume_documents", "candidate_profiles", 
        "candidate_skills", "requirement_matches", "skill_gaps", "compatibility_results", 
        "counterfactual_analyses", "interview_sets", "interview_questions", 
        "batch_results", "audit_logs"
    ]
    with engine.connect() as conn:
        for t in tables:
            try:
                count = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
                print(f"{t}: {count}")
            except Exception as e:  # noqa: BLE001
                print(f"Failed to count {t}: {e}")
                
    metrics = unified.intelligence.llm_service.provider.last_metrics
    print("\n--- LAST LLM METRICS ---")
    for k, v in metrics.items():
        print(f"{k}: {v}")

if __name__ == "__main__":
    run_validation()
