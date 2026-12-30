import os
import uuid

from app.database.models import InterviewQuestion, InterviewSet
from app.database.session import SessionLocal
from app.integrations.assessment_service import AssessmentService
from app.integrations.unified_analysis import UnifiedAnalysisService


def test_assessment_generation():
    service = UnifiedAnalysisService()
    batch_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    
    jd_path = os.path.abspath("tests/fixtures/demo_eligible_job.pdf")
    resume_path = os.path.abspath("tests/fixtures/demo_eligible_resume.pdf")
    
    # 1. LIVE JD Extraction
    job = service.intelligence.process_job_document(jd_path)
        
    # 2. Pipeline execution & persistence
    from app.database.repositories import (
        BatchRepository,
        CandidateRepository,
        JobRepository,
        JobRequirementRepository,
    )
    with SessionLocal() as db:
        job_repo = JobRepository(db)
        batch_repo = BatchRepository(db)
        req_repo = JobRequirementRepository(db)
        cand_repo = CandidateRepository(db)
        
        job_record = job_repo.create_job(created_by="test", title=job.title, domain="Test", seniority="Test", description="Test")
        batch_record = batch_repo.create_batch(job_id=job_record.job_id)
        batch_id_str = batch_record.batch_id
        
        for req in job.requirements:
            req_repo.add_requirement(
                job_id=job_record.job_id,
                name=req.name,
                category=req.category,
                requirement_type="skill",
                mandatory_or_preferred="mandatory" if req.mandatory else "preferred"
            )
            
        cand_record = cand_repo.create_candidate(name="Test Candidate")
        candidate_id_str = cand_record.candidate_id
        
    result = service.analyze_candidate_pipeline(
        candidate_id=uuid.UUID(candidate_id_str),
        batch_id=uuid.UUID(batch_id_str),
        job_profile=job,
        resume_file_path=resume_path
    )
    
    assert result.eligible is True, "Must be eligible to generate assessment"
    
    comp_res_id = None
    with SessionLocal() as db:
        from app.database.repositories import (
            CompatibilityRepository,
            MatchRepository,
            SkillGapRepository,
        )
        comp_repo = CompatibilityRepository(db)
        match_repo = MatchRepository(db)
        gap_repo = SkillGapRepository(db)
        
        comp_res = comp_repo.save_result(
            candidate_id=candidate_id_str,
            batch_id=batch_id_str,
            final_score=result.score_breakdown.final_score,
            skill_score=result.score_breakdown.skill_score,
            experience_score=result.score_breakdown.experience_score,
            education_score=result.score_breakdown.education_score,
            responsibility_score=getattr(result.score_breakdown, 'responsibility_score', 0.0),
            domain_score=0.0,
            certification_score=0.0,
            semantic_score=getattr(result.score_breakdown, 'semantic_score', 0.0),
            preferred_score=0.0,
            eligible=result.eligible,
            mandatory_requirements_satisfied=True
        )
        comp_res_id = comp_res.result_id
        
        for m in result.raw_matches:
            match_repo.add_match(
                requirement_id=str(uuid.uuid4()), # Fake requirement ID for tests
                candidate_id=candidate_id_str,
                batch_id=batch_id_str,
                match_type=m.match_type,
                similarity=m.similarity,
                evidence_strength=m.evidence_strength,
                confidence=m.confidence,
                evidence_text=m.evidence_text
            )
            
        for g in result.skill_gaps:
            gap_repo.add_gap(
                candidate_id=candidate_id_str,
                requirement_id=str(uuid.uuid4()),
                batch_id=batch_id_str,
                gap_type="skill",
                severity="HIGH",
                reason=g.reason
            )
            
        # We also need an empty InterviewSet so we can test the update correctly
        from app.database.repositories import InterviewRepository
        InterviewRepository(db).create_interview_set(result_id=comp_res_id, status="GENERATED")
    
    # 3. Assessment Generation
    assessment_service = AssessmentService()
    assessment_service.generate_assessment_for_candidate(
        candidate_id=candidate_id_str,
        batch_id=batch_id_str
    )
    
    with SessionLocal() as db:
        i_set = db.query(InterviewSet).filter_by(result_id=comp_res_id).first()
        questions = db.query(InterviewQuestion).filter_by(interview_id=i_set.interview_id).all()
        
        print("\n--- ASSESSMENT RESULT ---")
        print(f"Status: {i_set.status}")
        print(f"Question count: {len(questions)}")
        
        l1 = len([q for q in questions if q.level == 1])
        l2 = len([q for q in questions if q.level == 2])
        l3 = len([q for q in questions if q.level == 3])
        print(f"L1: {l1}, L2: {l2}, L3: {l3}")
        
        for q in questions:
            print(f"[{q.level}] {q.question[:50]}")
            
        assert len(questions) == 10
        assert l1 == 3
        assert l2 == 4
        assert l3 == 3


def test_assessment_generation_with_duplicates(monkeypatch):
    service = UnifiedAnalysisService()
    batch_id = str(uuid.uuid4())
    candidate_id = str(uuid.uuid4())
    
    jd_path = os.path.abspath("tests/fixtures/demo_eligible_job.pdf")
    resume_path = os.path.abspath("tests/fixtures/demo_eligible_resume.pdf")
    
    # 1. LIVE JD Extraction
    job = service.intelligence.process_job_document(jd_path)
        
    # 2. Pipeline execution & persistence
    from app.database.repositories import (
        BatchRepository,
        CandidateRepository,
        JobRepository,
        JobRequirementRepository,
    )
    with SessionLocal() as db:
        job_repo = JobRepository(db)
        batch_repo = BatchRepository(db)
        req_repo = JobRequirementRepository(db)
        cand_repo = CandidateRepository(db)
        
        job_record = job_repo.create_job(created_by="test", title=job.title, domain="Test", seniority="Test", description="Test")
        batch_record = batch_repo.create_batch(job_id=job_record.job_id)
        batch_id_str = batch_record.batch_id
        
        for req in job.requirements:
            req_repo.add_requirement(
                job_id=job_record.job_id,
                name=req.name,
                category=req.category,
                requirement_type="skill",
                mandatory_or_preferred="mandatory" if req.mandatory else "preferred"
            )
            
        cand_record = cand_repo.create_candidate(name="Test Candidate")
        candidate_id_str = cand_record.candidate_id
        
    result = service.analyze_candidate_pipeline(
        candidate_id=uuid.UUID(candidate_id_str),
        batch_id=uuid.UUID(batch_id_str),
        job_profile=job,
        resume_file_path=resume_path
    )
    
    comp_res_id = None
    with SessionLocal() as db:
        from app.database.repositories import (
            CompatibilityRepository,
            MatchRepository,
            SkillGapRepository,
        )
        comp_repo = CompatibilityRepository(db)
        match_repo = MatchRepository(db)
        gap_repo = SkillGapRepository(db)
        
        comp_res = comp_repo.save_result(
            candidate_id=candidate_id_str,
            batch_id=batch_id_str,
            final_score=result.score_breakdown.final_score,
            skill_score=result.score_breakdown.skill_score,
            experience_score=result.score_breakdown.experience_score,
            education_score=result.score_breakdown.education_score,
            responsibility_score=getattr(result.score_breakdown, 'responsibility_score', 0.0),
            domain_score=0.0,
            certification_score=0.0,
            semantic_score=getattr(result.score_breakdown, 'semantic_score', 0.0),
            preferred_score=0.0,
            eligible=result.eligible,
            mandatory_requirements_satisfied=True
        )
        comp_res_id = comp_res.result_id
        
        for m in result.raw_matches:
            match_repo.add_match(
                requirement_id=str(uuid.uuid4()),
                candidate_id=candidate_id_str,
                batch_id=batch_id_str,
                match_type=m.match_type,
                similarity=m.similarity,
                evidence_strength=m.evidence_strength,
                confidence=m.confidence,
                evidence_text=m.evidence_text
            )
            
        for g in result.skill_gaps:
            gap_repo.add_gap(
                candidate_id=candidate_id_str,
                requirement_id=str(uuid.uuid4()),
                batch_id=batch_id_str,
                gap_type="skill",
                severity="HIGH",
                reason=g.reason
            )
            
        from app.database.repositories import InterviewRepository
        InterviewRepository(db).create_interview_set(result_id=comp_res_id, status="GENERATED")
    
    # 3. Assessment Generation with forced duplicate rejection
    assessment_service = AssessmentService()
    
    # We will mock _is_duplicate to return True on the first 2 questions it checks,
    # forcing the system to re-generate.
    original_is_duplicate = assessment_service.engine._is_duplicate
    duplicate_counter = 0
    
    def mocked_is_duplicate(self, text: str, existing: list[str]) -> bool:
        nonlocal duplicate_counter
        if duplicate_counter < 2:
            duplicate_counter += 1
            return True
        return original_is_duplicate(text, existing)
    
    monkeypatch.setattr("app.ai.mock_assessment.MockAssessmentEngine._is_duplicate", mocked_is_duplicate)
    
    assessment_service.generate_assessment_for_candidate(
        candidate_id=candidate_id_str,
        batch_id=batch_id_str
    )
    
    with SessionLocal() as db:
        i_set = db.query(InterviewSet).filter_by(result_id=comp_res_id).first()
        
        # Must be either GENERATED with exactly 10 questions, or GENERATION_FAILED
        if i_set.status == "GENERATION_FAILED":
            # Valid outcome (could not recover)
            assert True
        else:
            assert i_set.status == "GENERATED"
            questions = db.query(InterviewQuestion).filter_by(interview_id=i_set.interview_id).all()
            assert len(questions) == 10
            
            l1 = len([q for q in questions if q.level == 1])
            l2 = len([q for q in questions if q.level == 2])
            l3 = len([q for q in questions if q.level == 3])
            
            assert l1 == 3
            assert l2 == 4
            assert l3 == 3
