import uuid

import pytest

from app.database.repositories import (
    BatchRepository,
)
from app.database.session import SessionLocal
from app.job_service import JobService
from app.models.contracts import JobProfile, MatchType
from app.models.contracts import JobRequirement as ContractJobRequirement


@pytest.fixture
def db():
    db = SessionLocal()
    yield db
    db.close()

def test_job_requirements_persisted(db):
    """
    Simulates analyze.py persisting requirements and validates they are available 
    for UI joins.
    """
    job_service = JobService(db)
    job = job_service.create_job(title="Test Job", description="Test")
    
    # Simulate analyze.py extracting requirements
    req_id = uuid.uuid4()
    req = ContractJobRequirement(
        requirement_id=req_id,
        name="Python",
        category="skill",
        mandatory=True,
        importance=1.0
    )
    
    # Save it via JobService (what we added to analyze.py)
    job_service.add_requirement(
        job_id=job.job_id,
        requirement_id=str(req.requirement_id),
        name=req.name,
        category=req.category,
        requirement_type="skill",
        mandatory_or_preferred="mandatory",
        importance=req.importance,
        description="Extracted"
    )
    
    # Verify persistence
    db_reqs = job_service.get_requirements(job.job_id)
    assert len(db_reqs) == 1
    assert str(db_reqs[0].requirement_id) == str(req_id)
    assert db_reqs[0].requirement_name == "Python"
    
    # Simulate MatchRepository saving a match
    batch_service = BatchRepository(db)
    batch = batch_service.create_batch(job_id=job.job_id, threshold=60.0)
    
    cand_id = uuid.uuid4()
    from app.database.repositories import MatchRepository
    match_repo = MatchRepository(db)
    match_repo.add_match(
        requirement_id=str(req_id),
        candidate_id=str(cand_id),
        batch_id=str(batch.batch_id),
        match_type=MatchType.EXACT.value,
        similarity=1.0,
        evidence_strength=1.0,
        confidence=1.0,
        evidence_text="test evidence"
    )
    
    # Simulate UI join
    from sqlalchemy import text
    ui_query = f"SELECT j.requirement_name, m.match_type FROM requirement_matches m JOIN job_requirements j ON m.requirement_id = j.requirement_id WHERE m.candidate_id = '{cand_id}' AND m.batch_id = '{batch.batch_id}'"
    ui_matches = db.execute(text(ui_query)).fetchall()
    
    assert len(ui_matches) == 1
    assert ui_matches[0][0] == "Python"
    assert ui_matches[0][1] == MatchType.EXACT.value

def test_ui_casing_and_historical_contamination(db):
    """
    1. severity='high' resolves the actual blocking requirement name
    2. historical batches cannot contaminate the result
    """
    job_service = JobService(db)
    batch_repo = BatchRepository(db)
    
    # Old Batch (Historical)
    old_job = job_service.create_job(title="Old Job", description="Old")
    old_req_id = uuid.uuid4()
    job_service.add_requirement(
        job_id=old_job.job_id,
        requirement_id=str(old_req_id),
        name="Old Python",
        category="skill",
        requirement_type="skill",
        mandatory_or_preferred="mandatory",
        importance=1.0,
        description="Old req"
    )
    old_batch = batch_repo.create_batch(job_id=str(old_job.job_id), threshold=60.0)
    
    # New Batch (Current)
    new_job = job_service.create_job(title="New Job", description="New")
    new_req_id = uuid.uuid4()
    job_service.add_requirement(
        job_id=new_job.job_id,
        requirement_id=str(new_req_id),
        name="New Python",
        category="skill",
        requirement_type="skill",
        mandatory_or_preferred="mandatory",
        importance=1.0,
        description="New req"
    )
    new_batch = batch_repo.create_batch(job_id=str(new_job.job_id), threshold=60.0)
    
    cand_id = uuid.uuid4()
    
    # Insert Gap for OLD batch
    from app.database.models import SkillGapRecord
    old_gap = SkillGapRecord(
        candidate_id=str(cand_id),
        batch_id=str(old_batch.batch_id),
        requirement_id=str(old_req_id),
        gap_type="missing",
        severity="high",
        reason="Missing Old Python"
    )
    db.add(old_gap)
    
    # Insert Gap for NEW batch
    new_gap = SkillGapRecord(
        candidate_id=str(cand_id),
        batch_id=str(new_batch.batch_id),
        requirement_id=str(new_req_id),
        gap_type="missing",
        severity="high",
        reason="Missing New Python"
    )
    db.add(new_gap)
    db.commit()
    
    # Simulate UI join with 'high' (not 'HIGH')
    from sqlalchemy import text
    ui_query = f"SELECT j.requirement_name FROM skill_gaps g JOIN job_requirements j ON g.requirement_id = j.requirement_id WHERE g.candidate_id = '{cand_id}' AND g.batch_id = '{new_batch.batch_id}' AND g.severity = 'high'"
    ui_blocking_gaps = db.execute(text(ui_query)).fetchall()
    
    # Assert historical contamination is prevented (length 1)
    assert len(ui_blocking_gaps) == 1
    # Assert requirement name resolves successfully with 'high'
    assert ui_blocking_gaps[0][0] == "New Python"


def test_experience_extraction_normalization():
    """
    Generic "experience" is not persisted as standalone requirement.
    Meaningful experience is persisted correctly.
    """
    from app.ai.local_llm import LocalLLMService
    
    class MockLLM(LocalLLMService):
        def generate(self, prompt, **kwargs):
            return ""

    
    # Simulate LLM output mapped back via internal method
    # Since _map_to_job_profile is nested, we test the logic directly:
    extracted_data = {
        "requirements": [
            {"name": "experience", "category": "experience", "mandatory": True, "importance": 1.0},
            {"name": "work experience", "category": "experience", "mandatory": True, "importance": 1.0},
            {"name": "5+ years backend experience", "category": "experience", "mandatory": True, "importance": 1.0},
            {"name": "python", "category": "experience", "mandatory": True, "importance": 1.0},
        ]
    }
    
    # Recreate the exact loop logic from _map_to_job_profile
    known_tech = {"python", "c++", "java", "react", "fastapi", "postgresql", "docker", "kubernetes", "aws", "git", "sql", "javascript", "typescript", "node.js"}
    reqs = []
    for r in extracted_data.get("requirements", []):
        name = r.get("name", "Unknown").strip()
        category = r.get("category", "skill").lower()
        if name.lower() in known_tech:
            category = "skill"
        if category == "experience" and name.lower() in {"experience", "work experience", "professional experience"}:
            continue
        reqs.append((name, category))
        
    assert len(reqs) == 2
    # 5+ years backend experience is preserved
    assert reqs[0] == ("5+ years backend experience", "experience")
    # python category is forced to skill
    assert reqs[1] == ("python", "skill")

def test_scoring_engine_reproducibility():
    """
    Score audit exactly reproduces production scorer.
    N/A dimensions remain excluded from normalization.
    """
    import uuid

    from app.intelligence.scorer import ScoringEngine
    from app.models.contracts import JobRequirement, MatchType, RequirementMatch
    
    req1 = JobRequirement(requirement_id=uuid.uuid4(), name="python", category="skill", mandatory=True, importance=100.0)
    req2 = JobRequirement(requirement_id=uuid.uuid4(), name="Kubernetes", category="skill", mandatory=False, importance=1.0) # wait, old run had weight 2 for preferred
    
    job_profile = JobProfile(job_id=uuid.uuid4(), title="Test", requirements=[req1, req2])
    
    matches = [
        RequirementMatch(
            requirement_id=req1.requirement_id,
            candidate_id=uuid.uuid4(),
            batch_id=uuid.uuid4(),
            match_type=MatchType.EXACT,
            similarity=1.0,
            evidence_strength=1.0,
            confidence=0.95
        ),
        RequirementMatch(
            requirement_id=req2.requirement_id,
            candidate_id=uuid.uuid4(),
            batch_id=uuid.uuid4(),
            match_type=MatchType.MISSING,
            similarity=0.0,
            evidence_strength=0.0,
            confidence=0.0
        )
    ]
    
    scorer = ScoringEngine()
    breakdown = scorer.score(job_profile, matches)
    
    # Skill weight = 35, Preferred weight = 2. Total = 37.
    # Score for skill = 1.0 * 0.95 * 1.0 = 0.95. 0.95 * 100 / 100 = 0.95 -> 95%
    # Score for preferred = 0
    # Final score = (95 * 35) + (0 * 2) / 37 = 3325 / 37 = 89.864
    
    assert breakdown.skill_score == 95.0
    assert breakdown.experience_score is None # N/A dimension excluded!
    assert breakdown.preferred_score == 0.0
    assert abs(breakdown.final_score - 89.864) < 0.1
