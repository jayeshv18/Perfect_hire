"""Shared pytest fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from app.controllers.analysis_controller import AnalysisController
from app.storage.repository import BatchRepository

JD_TEXT = """Software Engineer (Backend) - Python/Data

We are looking for a backend software engineer to join our data platform team.

MANDATORY:
- Python
- SQL / PostgreSQL
- REST APIs
- Docker
- CI/CD pipelines
- 4+ years of professional software engineering experience

PREFERRED:
- Kubernetes
- AWS
- Pandas
- Machine Learning

Responsibilities:
- Design and implement backend services in Python.
- Build and optimize SQL queries against PostgreSQL.
- Containerize services with Docker and ship them through CI/CD.
- Collaborate with data engineers on data pipelines.
"""

JD_TEXT_WITH_CERT = JD_TEXT + """\n\nCERTIFICATIONS REQUIRED:
- CISSP
"""

JD_TEXT_NO_CERT = JD_TEXT.split("CERTIFICATIONS REQUIRED:")[0].strip()

ALICE_TEXT = """ALICE BROWN
alice.brown@example.com | (555) 123-4567

SUMMARY
Backend software engineer with 6 years building data-heavy Python services.

EXPERIENCE

Senior Backend Engineer, TechNova - 2021 to Present
- Designed and built microservices in Python (FastAPI).
- Wrote and optimized PostgreSQL queries for reporting dashboards.
- Containerized services with Docker and deployed through GitLab CI/CD pipelines.
- Built REST APIs consumed by 200k daily users; wrote pytest unit tests.

Backend Engineer, DataWorks - 2018 to 2021
- Built ETL data pipelines in Python using Pandas.
- Managed MySQL schemas and performance tuning.

PROJECTS
- KafkaStream Insights: Python consumer for Kafka with S3 persistence.
- ML Flask API: served a scikit-learn model behind a REST endpoint.

EDUCATION
B.S. Computer Science, State University, 2018

CERTIFICATIONS
AWS Certified Developer Associate
"""

BOB_TEXT = """BOB JONES
bob.jones@example.com

SUMMARY
Recent graduate who worked on some web stuff.

EXPERIENCE

Junior Web Developer, SmallCo - 2022 to 2023
- Helped maintain an internal Django website.
- Fixed some CSS and wrote basic SQL for lookup tables.

EDUCATION
B.A. General Studies, City College, 2022
"""


@pytest.fixture(scope="session")
def jd_text() -> str:
    return JD_TEXT


@pytest.fixture(scope="session")
def jd_with_cert() -> str:
    return JD_TEXT_WITH_CERT


@pytest.fixture(scope="session")
def alice_text() -> str:
    return ALICE_TEXT


@pytest.fixture(scope="session")
def bob_text() -> str:
    return BOB_TEXT


@pytest.fixture(scope="session")
def controller(tmp_path_factory) -> AnalysisController:
    tmp = tmp_path_factory.mktemp("safesphere")
    repo = BatchRepository(str(tmp / "test.db"))
    return AnalysisController(
        repository=repo,
        runs_dir=str(tmp / "events.jsonl"),
    )


def run_simple(controller, jd: str, resume_entries: list[dict]):
    batch, result = controller.run_batch(
        "jd.txt",
        jd.encode("utf-8"),
        [{"filename": e["filename"], "data": e["data"]} for e in resume_entries],
    )
    return batch, result


@pytest.fixture
def alice_entry() -> dict:
    return {"filename": "alice.txt", "data": ALICE_TEXT.encode("utf-8")}


@pytest.fixture
def bob_entry() -> dict:
    return {"filename": "bob.txt", "data": BOB_TEXT.encode("utf-8")}