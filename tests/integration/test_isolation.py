import uuid

from app.database.models import RequirementMatchRecord, SkillGapRecord
from app.database.repositories import MatchRepository, SkillGapRepository
from app.database.session import SessionLocal


def test_historical_isolation():
    """Test that candidate_id + batch_id scoping correctly isolates matches and gaps."""
    with SessionLocal() as db:
        match_repo = MatchRepository(db)
        gap_repo = SkillGapRepository(db)
        
        cand_id = str(uuid.uuid4())
        batch1 = str(uuid.uuid4())
        batch2 = str(uuid.uuid4())
        
        # Batch 1 data
        m1 = RequirementMatchRecord(
            match_id=str(uuid.uuid4()), candidate_id=cand_id, batch_id=batch1, requirement_id=str(uuid.uuid4())
        )
        g1 = SkillGapRecord(
            gap_id=str(uuid.uuid4()), candidate_id=cand_id, batch_id=batch1, requirement_id=str(uuid.uuid4())
        )
        
        # Batch 2 data
        m2 = RequirementMatchRecord(
            match_id=str(uuid.uuid4()), candidate_id=cand_id, batch_id=batch2, requirement_id=str(uuid.uuid4())
        )
        g2 = SkillGapRecord(
            gap_id=str(uuid.uuid4()), candidate_id=cand_id, batch_id=batch2, requirement_id=str(uuid.uuid4())
        )
        
        db.add_all([m1, g1, m2, g2])
        db.commit()
        
        b1_matches = match_repo.get_matches_by_candidate(cand_id, batch_id=batch1)
        b1_gaps = gap_repo.get_gaps_by_candidate(cand_id, batch_id=batch1)
        
        assert len(b1_matches) == 1
        assert b1_matches[0].batch_id == batch1
        
        assert len(b1_gaps) == 1
        assert b1_gaps[0].batch_id == batch1
        
        b2_matches = match_repo.get_matches_by_candidate(cand_id, batch_id=batch2)
        assert len(b2_matches) == 1
        assert b2_matches[0].batch_id == batch2
