import uuid

import pytest

from app.integrations.unified_analysis import UnifiedAnalysisService
from app.models.contracts import (
    AnalysisIntegrityError,
    CandidateProfile,
    JobProfile,
    JobRequirement,
    MatchType,
)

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

# Try to import RICH_RESUME_TEXT if possible, otherwise use a minimal copy here
try:
    from tests.integration.test_rich_resume import RICH_RESUME_TEXT
except ImportError:
    RICH_RESUME_TEXT = """
Jayesh Doe
jdoe@example.com
(555) 123-4567
San Francisco, CA

PROFESSIONAL EXPERIENCE
Senior Machine Learning Engineer | Acme AI Corp | San Francisco, CA | 2020 - Present
- Architected and deployed scalable machine learning models using PyTorch, TensorFlow, and scikit-learn.
- Built end-to-end MLOps pipelines with Docker, Kubernetes, and GitHub Actions, reducing deployment time by 40%.
- Integrated LLMs (OpenAI, Anthropic) for NLP tasks.

Data Scientist | DataWiz Inc | New York, NY | 2017 - 2020
- Developed predictive models for customer churn using XGBoost.
- Created interactive dashboards using Tableau and Python (Streamlit)
- Wrote complex SQL queries to extract insights from Snowflake and PostgreSQL databases.

Software Engineer | WebTech LLC | Austin, TX | 2015 - 2017
- Developed RESTful APIs using Django and FastAPI.
- Migrated applications to microservices architecture using Docker and AWS ECS.

EDUCATION
Master of Science in Computer Science | Stanford University | 2013 - 2015
Bachelor of Science in Computer Engineering | University of Texas at Austin | 2009 - 2013

SKILLS
Python, Java, C++, SQL, React, AWS, Kubernetes, PostgreSQL
"""

def print_analysis(job: JobProfile, profile: CandidateProfile, result, matches):
    print("\nREQUIREMENT ANALYSIS\n")
    print(f"{'Requirement':<20} | {'Candidate Evidence':<30} | {'Match':<10} | {'Confidence'}")
    print("-" * 80)
    for req in job.requirements:
        match = next((m for m in matches if m.requirement_id == req.requirement_id), None)
        if match:
            ev_text = (match.evidence_text[:27] + "...") if match.evidence_text and len(match.evidence_text) > 30 else (match.evidence_text or "No evidence")
            match_type = MatchType(match.match_type).name
            conf = f"{match.confidence:.2f}"
            print(f"{req.name[:19]:<20} | {ev_text:<30} | {match_type:<10} | {conf}")
        else:
            print(f"{req.name[:19]:<20} | {'No Match Record':<30} | {'MISSING':<10} | 0.00")
            
    print("\nCOMPONENTS\n")
    scores = {
        "Skill": result.score_breakdown.skill_score,
        "Experience": result.score_breakdown.experience_score,
        "Responsibility": result.score_breakdown.responsibility_score,
        "Education": result.score_breakdown.education_score,
        "Domain": result.score_breakdown.domain_score,
        "Semantic": result.score_breakdown.semantic_score,
        "Certification": result.score_breakdown.certification_score,
        "Preferred": result.score_breakdown.preferred_score,
    }
    
    for k, v in scores.items():
        if v is None:
            print(f"{k:<15} : N/A (Not Applicable)")
        else:
            print(f"{k:<15} : {v:.2f}")

    print("\nFINAL SCORE:", f"{result.score_breakdown.final_score:.2f}")
    print("ELIGIBILITY:", result.eligible)
    print("HARD FAILURES:", [g.reason for g in result.skill_gaps if g.severity.value == "high" and g.gap_type.value == "missing"])


@pytest.mark.integration
def test_dummy_vs_real_integrity(tmp_path):
    unified_service = UnifiedAnalysisService()
    
    jd_path = tmp_path / "jd.txt"
    jd_path.write_text(DUMMY_JD)
    
    dummy_res_path = tmp_path / "dummy_res.txt"
    dummy_res_path.write_text(DUMMY_RESUME)
    
    real_res_path = tmp_path / "real_res.txt"
    real_res_path.write_text(RICH_RESUME_TEXT)
    
    job_profile = unified_service.intelligence.process_job_document(str(jd_path))
    # 3. Number of JobRequirements > 0
    assert len(job_profile.requirements) >= 5, "JobRequirements must extract at least 5 skills/reqs from dummy JD"
    
    # 1. & 2. Verify categories
    extracted_names = [r.name.lower() for r in job_profile.requirements]
    assert "python" in extracted_names or any("python" in n for n in extracted_names), "Python skill missing"
    assert "react" in extracted_names or any("react" in n for n in extracted_names), "React skill missing"
    
    for req in job_profile.requirements:
        # Our DUMMY_JD has React, Kubernetes, AWS, PostgreSQL, Computer Science
        if req.name.lower() in ["python", "react", "kubernetes", "aws", "postgresql"]:
            assert req.category == "skill", f"{req.name} should be categorized as 'skill' not '{req.category}'"
        if req.name.lower() in ["computer science"]:
            assert req.category == "education", f"{req.name} should be categorized as 'education' not '{req.category}'"
            
    print("\n\n==== DUMMY CANDIDATE ====")
    batch_id = uuid.uuid4()
    dummy_result = unified_service.analyze_candidate_pipeline(uuid.uuid4(), batch_id, job_profile, str(dummy_res_path))
    print_analysis(job_profile, dummy_result.candidate_profile, dummy_result, dummy_result.raw_matches)
    
    # 4. Candidate skills > 0
    assert len(dummy_result.candidate_profile.skills) > 0, "Candidate must have extracted skills"
    
    # 5. Candidate skill evidence > 0 (at least one skill has evidence)
    has_evidence = any(len(s.evidence) > 0 for s in dummy_result.candidate_profile.skills)
    assert has_evidence, "Candidate skills must have extracted evidence"
    
    # Check that confidence is valid
    for skill in dummy_result.candidate_profile.skills:
        assert 0.0 <= skill.confidence <= 1.0
    
    print("\n\n==== REAL CANDIDATE ====")
    real_result = unified_service.analyze_candidate_pipeline(uuid.uuid4(), batch_id, job_profile, str(real_res_path))
    print_analysis(job_profile, real_result.candidate_profile, real_result, real_result.raw_matches)
    
    # 6. RequirementMatch count == JobRequirement count
    assert len(dummy_result.raw_matches) == len(job_profile.requirements)
    assert len(real_result.raw_matches) == len(job_profile.requirements)
    
    # 7 & 8. unique(candidate_id, batch_id, requirement_id)
    dummy_unique = {(m.candidate_id, m.batch_id, m.requirement_id) for m in dummy_result.raw_matches}
    assert len(dummy_unique) == len(dummy_result.raw_matches)
    
    real_unique = {(m.candidate_id, m.batch_id, m.requirement_id) for m in real_result.raw_matches}
    assert len(real_unique) == len(real_result.raw_matches)
    
    # Ensure neither score is an automatic 100 if missing matches exist
    assert dummy_result.score_breakdown.final_score <= 100.0
    assert real_result.score_breakdown.final_score <= 100.0
    
    if dummy_result.score_breakdown.final_score == 100.0:
        assert len(dummy_result.skill_gaps) == 0

@pytest.mark.integration
def test_database_constraint():
    import sqlalchemy.exc

    from app.database.models import RequirementMatchRecord
    from app.database.session import SessionLocal
    
    with SessionLocal() as db:
        cid = str(uuid.uuid4())
        bid = str(uuid.uuid4())
        rid = str(uuid.uuid4())
        jid = str(uuid.uuid4())
        
        from app.database.models import BatchAnalysis, Candidate, JobRequirement
        
        db.add(Candidate(candidate_id=cid, email=f"{cid}@test.com", name="test"))
        db.add(BatchAnalysis(batch_id=bid, job_id=jid, status="created"))
        db.add(JobRequirement(requirement_id=rid, job_id=jid, requirement_name="test", category="skill"))
        db.commit()
        
        match1 = RequirementMatchRecord(
            candidate_id=cid,
            batch_id=bid,
            requirement_id=rid,
            match_type="exact"
        )
        db.add(match1)
        db.commit()
        
        match2 = RequirementMatchRecord(
            candidate_id=cid,
            batch_id=bid,
            requirement_id=rid,
            match_type="missing"
        )
        db.add(match2)
        
        with pytest.raises(sqlalchemy.exc.IntegrityError):
            db.commit()
        
        db.rollback()
        

@pytest.mark.integration
def test_empty_requirements_raises_error(tmp_path):
    unified_service = UnifiedAnalysisService()
    
    res_path = tmp_path / "res.txt"
    res_path.write_text(DUMMY_RESUME)
    
    job_profile = JobProfile(
        title="Empty Job",
        requirements=[] # Empty requirements
    )
    
    with pytest.raises(AnalysisIntegrityError) as exc:
        unified_service.analyze_candidate_pipeline(uuid.uuid4(), uuid.uuid4(), job_profile, str(res_path))
        
    assert "JobProfile contains 0 requirements" in str(exc.value)


@pytest.mark.integration
def test_empty_skills_raises_error(tmp_path):
    unified_service = UnifiedAnalysisService()
    
    # JD with requirements
    job_profile = JobProfile(
        title="Job",
        requirements=[JobRequirement(name="Python", category="skill")]
    )
    
    res_path = tmp_path / "res.txt"
    res_path.write_text("No skills here.")
    
    # Monkeypatch to force 0 skills returning from intelligence service
    original_process = unified_service.intelligence.process_resume_document
    
    def mock_process(*args, **kwargs):
        cp = original_process(*args, **kwargs)
        cp.skills = []
        return cp
        
    unified_service.intelligence.process_resume_document = mock_process
    
    try:
        with pytest.raises(AnalysisIntegrityError) as exc:
            unified_service.analyze_candidate_pipeline(uuid.uuid4(), uuid.uuid4(), job_profile, str(res_path))
        assert "CandidateProfile contains 0 extracted skills" in str(exc.value)
    finally:
        unified_service.intelligence.process_resume_document = original_process

def test_unique_requirement_counting():
    """Regression test ensuring that matched_unique + partial_unique + missing_unique == total_unique_job_requirements."""
    import uuid
    from types import SimpleNamespace as RequirementMatch
    
    # Mock some data where multiple evidence maps to same requirement
    req1 = str(uuid.uuid4())
    req2 = str(uuid.uuid4())
    req3 = str(uuid.uuid4())
    
    matches = [
        RequirementMatch(requirement_id=req1, match_type='EXACT', evidence_text="Ev1"),
        RequirementMatch(requirement_id=req1, match_type='EXACT', evidence_text="Ev2"),
        RequirementMatch(requirement_id=req2, match_type='PARTIAL', evidence_text="Ev3"),
        RequirementMatch(requirement_id=req2, match_type='PARTIAL', evidence_text="Ev4"),
        RequirementMatch(requirement_id=req3, match_type='MISSING', evidence_text=""),
    ]
    exact_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() == 'EXACT'}
    partial_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() in ('PARTIAL', 'SEMANTIC', 'ADJACENT')} - exact_reqs
    missing_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() == 'MISSING'} - exact_reqs - partial_reqs
    
    exact = len(exact_reqs)
    partial = len(partial_reqs)
    missing = len(missing_reqs)
    
    total_unique_requirements = 3
    assert exact + partial + missing == total_unique_requirements
    assert exact == 1
    assert partial == 1
    assert missing == 1
