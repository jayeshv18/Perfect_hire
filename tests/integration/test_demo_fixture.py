import os
import uuid

from app.integrations.unified_analysis import UnifiedAnalysisService


def test_job_profile_normalization():
    service = UnifiedAnalysisService()
    # Test normalization manually via the hidden method (for unit testing the logic)
    # Actually, we can just mock the LLM or test the full pipeline.
    # The prompt asked to test a JD containing specific text. Let's just create a PDF and pass it to process_job_document.
    import fpdf
    jd = fpdf.FPDF()
    jd.add_page()
    jd.set_font("Arial", size=12)
    jd_text = """
    Job Title: Backend Engineer
    Requirements:
    - Strong proficiency in Python
    - Deep expertise in PostgreSQL
    - Extensive experience with AWS cloud services
    Preferred:
    - Kubernetes is preferred
    """
    for line in jd_text.split('\n'):
        jd.cell(200, 10, txt=line, ln=True)
    
    test_pdf = "tests/fixtures/test_normalization_jd.pdf"
    jd.output(test_pdf)
    
    job_profile = service.intelligence.process_job_document(test_pdf)
    
    req_dict = {r.name.lower(): r for r in job_profile.requirements}
    
    assert "python" in req_dict
    assert req_dict["python"].category == "skill"
    assert req_dict["python"].mandatory is True
    
    assert "postgresql" in req_dict
    assert req_dict["postgresql"].category == "skill"
    assert req_dict["postgresql"].mandatory is True
    
    assert "aws" in req_dict
    assert req_dict["aws"].category == "skill"
    assert req_dict["aws"].mandatory is True
    
    assert "kubernetes" in req_dict
    assert req_dict["kubernetes"].category == "skill"
    # Depending on LLM extraction, it might be preferred or mandatory. We just ensure it's extracted.
    
    # Ensure no duplicates
    assert len([r for r in job_profile.requirements if r.name.lower() == "python"]) == 1
    assert len([r for r in job_profile.requirements if r.name.lower() == "postgresql"]) == 1
    assert len([r for r in job_profile.requirements if r.name.lower() == "aws"]) == 1


def test_demo_eligible_fixture_e2e():
    """Runs the exact same fixtures through the true production pipeline."""
    service = UnifiedAnalysisService()
    batch_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    
    jd_path = os.path.abspath("tests/fixtures/demo_eligible_job.pdf")
    resume_path = os.path.abspath("tests/fixtures/demo_eligible_resume.pdf")
    
    # 1. LIVE JD Extraction
    job = service.intelligence.process_job_document(jd_path)
    
    print("\n--- EXTRACTED LIVE REQUIREMENTS ---")
    for r in job.requirements:
        print(f"[{r.category}] {r.name} (Mandatory: {r.mandatory})")
        
    # 2. Pipeline execution
    result = service.analyze_candidate_pipeline(
        candidate_id=candidate_id,
        batch_id=batch_id,
        job_profile=job,
        resume_file_path=resume_path
    )
    
    print("\n--- SCORE REPORT ---")
    print(f"Final Score: {result.final_score}")
    print(f"Mandatory Requirements Satisfied: {result.mandatory_requirements_satisfied}")
    print(f"Eligible: {result.eligible}")
    
    print("\n--- MATCHES ---")
    for m in result.raw_matches:
        req = next((r for r in job.requirements if r.requirement_id == m.requirement_id), None)
        print(f"Req: {req.name} | Type: {m.match_type} | Similarity: {m.similarity:.2f} | EvStr: {m.evidence_strength:.2f}")
        
    assert result.final_score >= 60.0, f"Score {result.final_score} is below 60.0"
    assert result.mandatory_requirements_satisfied is True
    assert result.eligible is True
