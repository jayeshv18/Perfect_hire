from pathlib import Path

from app.batch_service import BatchService
from app.database.repositories import CompatibilityRepository
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator

DUMMY_JD = """
Looking for a Senior Python Engineer with 5 years experience in React, Kubernetes, AWS, and PostgreSQL.
Must have a Computer Science degree.
Responsibilities: Design scalable APIs, manage deployments, mentor juniors.
"""

DUMMY_RESUME = """
John Doe
Experience: 6 years software engineering. Built services in Python and React. Managed Kubernetes clusters on AWS.
Education: BS Computer Science
"""

def print_separator(title):
    print(f"\n{'='*50}\n{title}\n{'='*50}")

def run_forensics():
    # Setup
    print_separator("A. Actual Streamlit runtime call graph / B. Exact service classes used")
    print("UnifiedAnalysisService = ", UnifiedAnalysisService)
    unified_service = UnifiedAnalysisService()
    print("IntelligenceService = ", type(unified_service.intelligence))
    print("MatchingEngine = ", type(unified_service.matcher))
    print("ScoringEngine = ", type(unified_service.scorer))
    print("BatchOrchestrator = ", BatchOrchestrator)

    jd_path = Path("/tmp/forensic_jd.txt")
    jd_path.write_text(DUMMY_JD)
    dummy_res_path = Path("/tmp/forensic_dummy_res.txt")
    dummy_res_path.write_text(DUMMY_RESUME)

    print("\nExtracting JobProfile...")
    job_profile = unified_service.intelligence.process_job_document(str(jd_path))
    
    print_separator("C. JobRequirement count + list")
    print(f"JobRequirement count = {len(job_profile.requirements)}")
    for req in job_profile.requirements:
        print(f" - {req.name} (category: {req.category}, mandatory: {req.mandatory})")

    with SessionLocal() as db:
        job_service = JobService(db)
        batch_service = BatchService(db)
        
        job = job_service.create_job(
            title=job_profile.title,
            description="Extracted via intelligence service",
            domain=job_profile.domain,
            seniority=job_profile.seniority,
        )
        batch = batch_service.create_batch(job_id=job.job_id, threshold=60.0)
        
        candidate = batch_service.register_candidate(name="John Doe Forensic", email="jdoe_forensic@example.com")
        resume_doc = batch_service.register_resume(
            candidate_id=candidate.candidate_id,
            batch_id=batch.batch_id,
            filename="forensic_dummy_res.txt",
            original_path=str(dummy_res_path),
            document_type="resume",
            file_size=100,
            sha256="generated",
        )
        
        batch_id = str(batch.batch_id)
        candidate_id = str(candidate.candidate_id)
        print(f"\nCreated Batch ID: {batch_id}")
        print(f"Created Candidate ID: {candidate_id}")
        
    print_separator("Executing BatchOrchestrator (Streamlit path)")
    orchestrator = BatchOrchestrator()
    processed = orchestrator.process_batch(batch_id, job_profile, [resume_doc])
    print(f"Batch processing returned: {processed}")

    # Now inspect DB directly
    print_separator("K. Persisted row counts")
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        # Check DB tables
        from app.database.models import (
            CandidateProfile,
            CandidateSkillRecord,
            RequirementMatchRecord,
            SkillGapRecord,
        )
        
        c_profile = db.query(CandidateProfile).filter(CandidateProfile.candidate_id == candidate_id).first()
        print(f"CandidateProfile rows (for candidate): {1 if c_profile else 0}")
        
        c_skills = db.query(CandidateSkillRecord).filter(CandidateSkillRecord.candidate_id == candidate_id).all()
        print_separator("D. CandidateSkill count + list")
        print(f"CandidateSkill count = {len(c_skills)}")
        for sk in c_skills:
            print(f" - skill_id: {sk.skill_id} (conf: {sk.confidence})")
            
        matches = db.query(RequirementMatchRecord).filter(RequirementMatchRecord.candidate_id == candidate_id).all()
        print_separator("G. RequirementMatch count + table (from DB)")
        print(f"RequirementMatch count = {len(matches)}")
        for m in matches:
            print(f" - req_id: {m.requirement_id}, match_type: {m.match_type}, similarity: {m.similarity}, evidence: {m.evidence_text}")
            
        gaps = db.query(SkillGapRecord).filter(SkillGapRecord.candidate_id == candidate_id).all()
        print_separator("H. SkillGap count")
        print(f"SkillGap count = {len(gaps)}")
        for g in gaps:
            print(f" - {g.gap_type}: {g.reason}")
            
        result = compat_repo.get_result_by_candidate(candidate_id)
        print_separator("I. Score component inputs/outputs & J. Final score calculation")
        if result:
            print(f"CompatibilityResult found: {result.result_id}")
            print(f"Final Score: {result.final_score}")
            print(f"Eligibility: {result.eligible}")
            print("Score Breakdown:")
            if result.score_breakdown:
                print(result.score_breakdown.model_dump_json(indent=2))
            else:
                print("None")
        else:
            print("NO COMPATIBILITY RESULT FOUND!")

if __name__ == "__main__":
    run_forensics()
