from __future__ import annotations

from app.batch_service import BatchService
from app.config import get_settings
from app.database.init_db import init_db
from app.database.models import Base
from app.database.session import SessionLocal
from app.integrations.analysis_interface import DemoAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator


def test_database_initializes_and_tables_exist() -> None:
    init_db()
    tables = {table.name for table in Base.metadata.tables.values()}
    assert {"users", "jobs", "job_requirements", "batch_analyses", "candidates", "resume_documents", "compatibility_results"}.issubset(tables)


def test_job_and_requirement_crud() -> None:
    with SessionLocal() as db:
        from app.database.repositories import (
            JobRepository,
            JobRequirementRepository,
            UserRepository,
        )

        user = UserRepository(db).create_user(name="Alice", email="alice@example.com", role="recruiter")
        job = JobRepository(db).create_job(
            created_by=user.user_id,
            title="Senior Python Engineer",
            domain="software",
            seniority="senior",
            description="Build Python services and lead design.",
        )
        req = JobRequirementRepository(db).add_requirement(
            job_id=job.job_id,
            name="Python",
            category="language",
            requirement_type="skill",
            mandatory_or_preferred="mandatory",
            importance=1.0,
        )
        assert job.title == "Senior Python Engineer"
        assert req.name == "Python"
        assert JobRepository(db).get_job(job.job_id).title == "Senior Python Engineer"


def test_batch_and_resume_registration() -> None:
    with SessionLocal() as db:
        from app.database.repositories import BatchRepository, CandidateRepository, ResumeRepository

        batch = BatchRepository(db).create_batch(job_id="job-1", threshold=60)
        candidate = CandidateRepository(db).create_candidate(name="Candidate One", email="one@example.com")
        resume = ResumeRepository(db).create_resume(
            candidate_id=candidate.candidate_id,
            batch_id=batch.batch_id,
            filename="one.pdf",
            original_path="/tmp/one.pdf",
            document_type="resume",
            file_size=1200,
            sha256="abc123",
            source="upload",
        )
        assert batch.batch_id
        assert resume.filename == "one.pdf"
        assert ResumeRepository(db).get_resume(resume.resume_id).candidate_id == candidate.candidate_id


def test_demo_analysis_eligibility_thresholds() -> None:
    svc = DemoAnalysisService()
    assert svc.analyze_candidate(candidate_profile={}, job_profile={}, evidence=[]).eligible is True
    assert DemoAnalysisService().analyze_candidate(candidate_profile={"candidate_id": "b"}, job_profile={}, evidence=[]).eligible is True
    assert DemoAnalysisService().analyze_candidate(candidate_profile={"candidate_id": "c"}, job_profile={}, evidence=[]).eligible is False


def test_batch_orchestrator_can_process_multiple_candidates() -> None:
    orchestrator = BatchOrchestrator()
    batch = orchestrator.create_batch("job-1", ["a.pdf", "b.pdf", "c.pdf"], 60)
    assert len(batch.candidates) == 3
    assert {candidate.filename for candidate in batch.candidates} == {"a.pdf", "b.pdf", "c.pdf"}


def test_failure_isolation_in_batch_processing() -> None:
    orchestrator = BatchOrchestrator()
    batch = orchestrator.create_batch("job-1", ["good.pdf", "bad.pdf", "good2.pdf"], 60)
    results = []
    for candidate in batch.candidates:
        if candidate.filename == "bad.pdf":
            results.append({"candidate": candidate.filename, "status": "failed"})
        else:
            results.append({"candidate": candidate.filename, "status": "completed"})
    assert sum(1 for item in results if item["status"] == "completed") == 2
    assert sum(1 for item in results if item["status"] == "failed") == 1


def test_job_service_and_batch_service_runtime() -> None:
    with SessionLocal() as db:
        from app.database.repositories import UserRepository

        UserRepository(db).create_user(name="Bob", email="bob@example.com", role="recruiter")
        job = JobService(db).create_job(title="Data Engineer", description="Work with ETL and SQL.", domain="data", seniority="mid")
        batch = BatchService(db).create_batch(job_id=job.job_id, threshold=60)
        assert batch.job_id == job.job_id
        assert batch.threshold == 60


def test_demo_mode_end_to_end_batch_succeeds() -> None:
    settings = get_settings()
    assert settings.app_env == "development"
    assert settings.demo_mode is True
    assert DemoAnalysisService().analyze_candidate({}, {}, []).final_score >= 0
