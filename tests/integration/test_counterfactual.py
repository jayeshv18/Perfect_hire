import copy
import uuid

from app.intelligence.counterfactual import CounterfactualEngine
from app.models.contracts import (
    JobProfile,
    JobRequirement,
    RequirementMatch,
    ScoreBreakdown,
)


# A fake scoring engine that just returns the current score.
class FakeScoringEngine:
    def __init__(self, fixed_score: float = 100.0):
        self.fixed_score = fixed_score
        
    def score(self, job_profile, matches):
        return ScoreBreakdown(
            final_score=self.fixed_score,
            skill_score=0.0,
            experience_score=0.0,
            education_score=0.0,
            responsibility_score=0.0,
            domain_score=0.0,
            certification_score=0.0,
            semantic_score=0.0,
            preferred_score=0.0
        )

def test_counterfactual_score_100_mandatory_missing_runs():
    engine = CounterfactualEngine(scorer=FakeScoringEngine(100.0), threshold=60.0)
    job = JobProfile(
        title="Test Job",
        requirements=[
            JobRequirement(requirement_id=uuid.uuid4(), name="Kubernetes", category="technical", mandatory=True, importance=1.0)
        ]
    )
    matches = [
        RequirementMatch(
            requirement_id=job.requirements[0].requirement_id,
            candidate_id=uuid.uuid4(),
            batch_id=uuid.uuid4(),
            similarity=0.2,
            match_type="missing",
            evidence_strength=0.0,
            confidence=0.0
        )
    ]
    # score=100, hard_failure=True -> RUNS
    result = engine.simulate(job, matches, current_score=100.0, has_hard_failures=True)
    assert result is not None
    assert result.distance_to_threshold == 0.0
    assert len(result.highest_impact_skills) > 0

def test_counterfactual_score_58_no_hard_failure_runs():
    engine = CounterfactualEngine(scorer=FakeScoringEngine(70.0), threshold=60.0)
    job = JobProfile(
        title="Test Job",
        requirements=[
            JobRequirement(requirement_id=uuid.uuid4(), name="Docker", category="technical", mandatory=False, importance=1.0)
        ]
    )
    matches = [
        RequirementMatch(
            requirement_id=job.requirements[0].requirement_id,
            candidate_id=uuid.uuid4(),
            batch_id=uuid.uuid4(),
            similarity=0.4,
            match_type="partial",
            evidence_strength=0.5,
            confidence=0.5
        )
    ]
    # score=58, hard_failure=False -> RUNS (58 is within 15 points of 60 threshold)
    result = engine.simulate(job, matches, current_score=58.0, has_hard_failures=False)
    assert result is not None
    assert result.distance_to_threshold == 2.0
    assert len(result.highest_impact_skills) > 0

def test_counterfactual_score_30_no_hard_failure_does_not_run():
    engine = CounterfactualEngine(scorer=FakeScoringEngine(40.0), threshold=60.0)
    job = JobProfile(title="Test Job")
    matches = []
    # score=30, hard_failure=False -> DOES NOT RUN (distance is 30, which is > 15)
    result = engine.simulate(job, matches, current_score=30.0, has_hard_failures=False)
    assert result is None

def test_counterfactual_non_mutation():
    engine = CounterfactualEngine(scorer=FakeScoringEngine(100.0), threshold=60.0)
    job = JobProfile(
        title="Test Job",
        requirements=[
            JobRequirement(requirement_id=uuid.uuid4(), name="Kubernetes", category="technical", mandatory=True, importance=1.0)
        ]
    )
    matches = [
        RequirementMatch(
            requirement_id=job.requirements[0].requirement_id,
            candidate_id=uuid.uuid4(),
            batch_id=uuid.uuid4(),
            similarity=0.2,
            match_type="missing",
            evidence_strength=0.0,
            confidence=0.0
        )
    ]
    matches_copy = copy.deepcopy(matches)
    
    result = engine.simulate(job, matches, current_score=100.0, has_hard_failures=True)
    assert result is not None
    
    # Assert requirement match unchanged
    assert matches[0].similarity == matches_copy[0].similarity
    assert matches[0].match_type == matches_copy[0].match_type
