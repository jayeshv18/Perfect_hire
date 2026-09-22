"""Public API contract — parse_resume / parse_job return typed objects."""

import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from app.public_api import parse_job, parse_resume
from tests.conftest import ALICE_TEXT, JD_TEXT


@pytest.fixture(scope="module")
def alice_pdf(tmp_path_factory):
    path = tmp_path_factory.mktemp("api") / "alice.txt"
    path.write_text(ALICE_TEXT, encoding="utf-8")
    return str(path)


def test_parse_resume_returns_typed_profile(alice_pdf):
    profile = parse_resume(alice_pdf)
    assert isinstance(profile, object)
    assert profile.candidate_id
    assert len(profile.experience) >= 1
    assert any(s.canonical_skill == "Python" for s in profile.skills)
    assert profile.education and profile.education[0].institution


def test_parse_job_returns_typed_profile(tmp_path):
    jd_path = tmp_path / "jd.txt"
    jd_path.write_text(JD_TEXT, encoding="utf-8")
    job = parse_job(str(jd_path))
    assert job.job_id
    names = {r.name for r in job.all_requirements()}
    assert "Python" in names and "Docker" in names
    assert job.title
    # mandatory vs preferred split preserved
    mand = {r.name for r in job.mandatory_requirements}
    pref = {r.name for r in job.preferred_requirements}
    assert {"Python", "PostgreSQL", "Docker", "REST"} <= mand
    assert {"Kubernetes", "AWS", "Pandas"} <= pref