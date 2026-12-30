import uuid

import pytest

from app.intelligence.evidence_extractor import EvidenceExtractor
from app.models.contracts import (
    CandidateSkill,
    JobProfile,
    JobRequirement,
)


def test_evidence_extractor_aliases():
    extractor = EvidenceExtractor()
    skills = [
        CandidateSkill(canonical_name="background workers", confidence=1.0),
        CandidateSkill(canonical_name="integration testing", confidence=1.0),
    ]
    text = "I built a background worker to handle async tasks. Also did some integration testing."
    sections = {"experience": text}
    
    evs = extractor.extract_evidence(text, skills, sections)
    assert len(evs) == 2
    # background worker (without s) should match 'background workers'
    assert any("background worker" in e.text.lower() for e in evs)

def test_exact_match_ui_rendering():
    from app.ui.styles import render_badge
    assert 'status-success' in render_badge('Python', 'exact')
from app.integrations.unified_analysis import UnifiedAnalysisService


@pytest.fixture
def unified_service():
    return UnifiedAnalysisService()

def test_full_pipeline_eligible_candidate(unified_service):
    # Setup dummy job profile
    reqs = [
        JobRequirement(name="Python", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="FastAPI", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="PostgreSQL", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="Docker", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="AWS", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="Git", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="REST", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="HTTP", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="Linux", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="shell scripting", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="unit testing", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="integration testing", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="code reviews", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="debugging", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="performance", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="reliability", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="observability", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="API design", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="database design", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="background workers", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="Prometheus", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="Grafana", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="OpenTelemetry", category="skill", mandatory_or_preferred="mandatory"),
        JobRequirement(name="Kubernetes", category="skill", mandatory_or_preferred="preferred"),
    ]
    job_profile = JobProfile(
        title="Backend Python Engineer",
        description="We need a backend engineer.",
        requirements=reqs,
        min_experience_years=3
    )

    resume_path = "tests/fixtures/eligible_candidate_backend_python_engineer.txt"
    
    cand_id = uuid.uuid4()
    batch_id = uuid.uuid4()
    
    result = unified_service.analyze_candidate_pipeline(
        candidate_id=cand_id,
        batch_id=batch_id,
        job_profile=job_profile,
        resume_file_path=resume_path
    )
    
    assert result.extracted_skill_count > 0
    assert result.evidence_backed_skill_count >= 24
    
    skill_names = [s.canonical_name.lower() for s in result.candidate_profile.skills]
    
    expected_skills = [
        "python", "fastapi", "postgresql", "docker", "aws", "git", "rest", "http", "linux", "shell scripting",
        "unit testing", "integration testing", "code reviews", "debugging", "performance", "reliability",
        "observability", "api design", "database design", "background workers", "prometheus", "grafana",
        "opentelemetry", "kubernetes"
    ]
    
    missing = [s for s in expected_skills if s not in skill_names]
    assert not missing, f"Missing skills: {missing}"
    
    # Assert score is now much higher
    assert result.compatibility_score > 40.0
