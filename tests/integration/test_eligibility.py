import uuid

from app.intelligence.gap_analyzer import GapAnalyzer
from app.models.contracts import JobProfile, JobRequirement, MatchType, RequirementMatch


def test_eligibility_logic():
    job = JobProfile(job_id=uuid.uuid4(), title="Test Job")
    req1 = JobRequirement(
        requirement_id=uuid.uuid4(),
        name="Python",
        category="skill",
        mandatory=True,
        importance=1.0
    )
    job.requirements.append(req1)

    matches = [
        RequirementMatch(
            requirement_id=req1.requirement_id,
            candidate_id=uuid.uuid4(),
            batch_id=uuid.uuid4(),
            match_type=MatchType.EXACT,
            similarity=1.0,
            evidence_strength=1.0,
            confidence=1.0
        )
    ]

    analyzer = GapAnalyzer(threshold=60.0)
    gaps = analyzer.analyze_gaps(job, matches, uuid.uuid4(), uuid.uuid4())
    assert len(gaps) == 0

    from app.models.contracts import ScoreBreakdown
    # Simulate failed threshold score, but NO missing mandatory requirements
    score = ScoreBreakdown(final_score=11.2) 
    eligible = analyzer.evaluate_eligibility(score, gaps)
    
    assert eligible is False
    
    # Simulate logic in unified_analysis
    from app.models.contracts import GapSeverity, GapType
    has_hard_failures = any(g.severity == GapSeverity.HIGH and g.gap_type == GapType.MISSING for g in gaps)
    mandatory_requirements_satisfied = not has_hard_failures
    
    assert mandatory_requirements_satisfied is True

def test_eligibility_scenarios():
    import uuid

    from app.intelligence.gap_analyzer import GapAnalyzer
    from app.models.contracts import GapSeverity, GapType, ScoreBreakdown, SkillGap

    analyzer = GapAnalyzer(threshold=60.0)
    
    # 1. Eligible fixture: score >= 60, mandatory requirements satisfied, expected eligible == True
    score1 = ScoreBreakdown(final_score=85.0)
    gaps1 = [
        SkillGap(requirement_id=uuid.uuid4(), candidate_id=uuid.uuid4(), batch_id=uuid.uuid4(),
                 gap_type=GapType.MISSING, severity=GapSeverity.LOW, reason="Missing preferred skill")
    ]
    assert analyzer.evaluate_eligibility(score1, gaps1) is True
    
    # 2. Ineligible fixture: score < 60, expected eligible == False
    score2 = ScoreBreakdown(final_score=45.0)
    gaps2 = []  # No gaps but score is too low
    assert analyzer.evaluate_eligibility(score2, gaps2) is False
    
    # 3. Mandatory-failure fixture: score >= 60, hard mandatory requirement missing, expected eligible == False
    score3 = ScoreBreakdown(final_score=95.0)
    gaps3 = [
        SkillGap(requirement_id=uuid.uuid4(), candidate_id=uuid.uuid4(), batch_id=uuid.uuid4(),
                 gap_type=GapType.MISSING, severity=GapSeverity.HIGH, reason="Missing mandatory skill")
    ]
    assert analyzer.evaluate_eligibility(score3, gaps3) is False

def test_sync_mandatory_validation():
    from app.models.contracts import JobRequirement
    req = JobRequirement(name="Kubernetes", category="skill", mandatory_or_preferred="preferred")
    assert req.mandatory is False

