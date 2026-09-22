from app.orchestration.batch_orchestrator import BatchOrchestrator


def test_single_resume_is_batch_size_one() -> None:
    batch = BatchOrchestrator().create_batch("job-1", ["resume.pdf"], 60)
    assert len(batch.candidates) == 1
    assert batch.threshold == 60


def test_multiple_resumes_create_independent_candidates() -> None:
    batch = BatchOrchestrator().create_batch("job-1", ["a.pdf", "b.pdf", "c.pdf"], 60)
    assert len(batch.candidates) == 3
    assert len({c.candidate_id for c in batch.candidates}) == 3
