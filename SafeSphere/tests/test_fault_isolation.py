"""Fault isolation — one bad file never fails the whole batch."""

import pytest

from app.security.exceptions import SafeSphereError
from tests.conftest import run_simple


def test_corrupt_pdf_isolated(controller, jd_text, alice_entry):
    corrupt = {"filename": "broken.pdf", "data": b"%PDF-1.4 \xff\x00 corrupt body not really a pdf"}
    _, result = run_simple(controller, jd_text, [alice_entry, corrupt])
    assert result.failed_candidates == 1
    assert result.processed_candidates == 1
    good = [r for r in result.candidate_results if r.processing_status == "ok"]
    bad = [r for r in result.candidate_results if r.processing_status == "failed"]
    assert len(good) == 1
    assert len(bad) == 1
    assert bad[0].failure is not None
    assert bad[0].failure.failure_stage in ("PARSING", "VALIDATING")


def test_unsupported_extension_isolated(controller, jd_text, alice_entry):
    weird = {"filename": "notes.docx", "data": b"%PDF-1.4 fake docx content bytes long enough"}
    _, result = run_simple(controller, jd_text, [alice_entry, weird])
    assert result.failed_candidates == 1
    assert result.processed_candidates == 1


def test_batch_fails_early_on_empty_jd(controller, alice_entry):
    with pytest.raises(SafeSphereError):
        controller.run_batch("jd.txt", b"", [alice_entry])


def test_no_resumes_warns(controller, jd_text):
    with pytest.raises(SafeSphereError):
        controller.run_batch("jd.txt", jd_text.encode("utf-8"), [])