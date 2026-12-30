from uuid import uuid4

import pytest

from app.ai.mock_assessment import MockAssessmentEngine
from app.database.models import (
    Candidate,
    CompatibilityResult,
    Job,
    JobRequirement,
    RequirementMatchRecord,
    ResumeDocument,
    SkillGapRecord,
)
from app.database.repositories import (
    CandidateProfileRepository,
    CompatibilityRepository,
    JobRepository,
    MatchRepository,
    SkillGapRepository,
)
from app.database.session import SessionLocal


@pytest.fixture
def mock_db_data():
    with SessionLocal() as db:
        candidate_id = str(uuid4())
        batch_id = str(uuid4())
        
        # 1. Candidate & Resume
        candidate = Candidate(candidate_id=candidate_id, name="Test User")
        db.add(candidate)
        doc = ResumeDocument(
            candidate_id=candidate_id, 
            batch_id=batch_id, 
            filename="test.pdf", 
            original_path="/tmp/test.pdf",
            sha256="dummy_hash",
            processing_status="completed"
        )
        db.add(doc)
        
        # 2. Job Profile
        job = Job(
            created_by=None,
            title="Backend Engineer",
            domain="Software Engineering",
            seniority="Mid",
            description="We are looking for a Python Backend Engineer."
        )
        db.add(job)
        db.flush()

        from app.database.models import BatchAnalysis
        batch = BatchAnalysis(batch_id=batch_id, job_id=job.job_id)
        db.add(batch)
        db.flush()
        
        # Job Requirement
        req = JobRequirement(
            job_id=job.job_id,
            requirement_name="Python",
            category="skill",
            requirement_type="skill",
            mandatory_or_preferred="mandatory",
            importance=1.0
        )
        db.add(req)
        db.flush()
        
        # 3. Match
        match = RequirementMatchRecord(
            candidate_id=candidate_id,
            batch_id=batch_id,
            requirement_id=req.requirement_id,
            match_type="exact",
            confidence=0.9
        )
        db.add(match)
        
        # 4. Gap
        req2 = JobRequirement(
            job_id=job.job_id,
            requirement_name="Kubernetes",
            category="skill",
            requirement_type="skill",
            mandatory_or_preferred="preferred",
            importance=0.5
        )
        db.add(req2)
        db.flush()
        
        gap = SkillGapRecord(
            candidate_id=candidate_id,
            batch_id=batch_id,
            requirement_id=req2.requirement_id,
            severity="medium"
        )
        db.add(gap)
        
        # 5. Result
        result = CompatibilityResult(
            candidate_id=candidate_id,
            batch_id=batch_id,
            final_score=85.0,
            eligible=True
        )
        db.add(result)
        db.commit()
        
        yield candidate_id, batch_id
        

@pytest.mark.integration
def test_mock_assessment_generation(mock_db_data):
    candidate_id, batch_id = mock_db_data
    
    with SessionLocal() as db:
        CompatibilityRepository(db)
        profile_repo = CandidateProfileRepository(db)
        job_repo = JobRepository(db)
        match_repo = MatchRepository(db)
        gap_repo = SkillGapRepository(db)
        
        job = job_repo.get_job_by_batch(batch_id)
        profile = profile_repo.get_profile(candidate_id)
        matches = match_repo.get_matches_by_candidate(candidate_id)
        gaps = gap_repo.get_gaps_by_candidate(candidate_id)
        
        engine = MockAssessmentEngine()
        
        # Blueprint Test
        blueprint = engine.generate_blueprint(job, profile, matches, gaps, total_questions=10)
        assert len(blueprint) == 10
        
        l1_count = len([i for i in blueprint if i.level == 1])
        l2_count = len([i for i in blueprint if i.level == 2])
        l3_count = len([i for i in blueprint if i.level == 3])
        assert l1_count == 3
        assert l2_count == 4
        assert l3_count == 3
        
        # RAG and LLM Generation Test
        questions = engine.generate_assessment(job, profile, matches, gaps)
        assert len(questions) > 0, "Should generate at least one valid question"
        
        for q in questions:
            assert "level" in q
            assert "question" in q
            assert "expected_concepts" in q
            assert len(q["question"]) >= 10
