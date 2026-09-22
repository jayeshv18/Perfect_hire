"""Public engineering API.

Matches the Phase-1 contract:

    candidate = parse_resume("resume.pdf")   -> CandidateProfile
    job       = parse_job("job.pdf")          -> JobProfile
"""

from __future__ import annotations

import hashlib
import os

from app.models.candidate import CandidateProfile
from app.models.job import JobProfile
from app.orchestration.container import AnalysisContainer

_container: AnalysisContainer | None = None


def _c() -> AnalysisContainer:
    global _container
    if _container is None:
        _container = AnalysisContainer()
    return _container


def _read_bytes(path_or_bytes) -> tuple[bytes, str]:
    if isinstance(path_or_bytes, (bytes, bytearray)):
        return bytes(path_or_bytes), "document"
    with open(path_or_bytes, "rb") as fh:
        data = fh.read()
    fname = os.path.basename(path_or_bytes)
    return data, fname


def _job_id(filename: str) -> str:
    return f"JOB-{hashlib.sha256(filename.encode('utf-8')).hexdigest()[:8].upper()}"


def parse_resume(filename: str | bytes) -> CandidateProfile:
    """Parse a resume file (pdf/docx/txt) into a structured profile."""
    data, fname = _read_bytes(filename)
    c = _c()
    text = c.document_service.extract_text(data, fname).text
    candidate_id = "C-" + hashlib.sha256(data).hexdigest()[:8].upper()
    return c.resume_service.parse_text(text, candidate_id, fname)


def parse_job(filename: str | bytes) -> JobProfile:
    """Parse a JD file (pdf/docx/txt) into a structured JobProfile."""
    data, fname = _read_bytes(filename)
    c = _c()
    text = c.document_service.extract_text(data, fname).text
    return c.job_service.build_profile(text, _job_id(fname))