from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.database.repositories import JobRepository, JobRequirementRepository, UserRepository


class JobService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.jobs = JobRepository(db)
        self.requirements = JobRequirementRepository(db)
        self.users = UserRepository(db)

    def create_job(self, *, title: str, description: str, domain: str | None = None, seniority: str | None = None, created_by: str | None = None) -> Any:
        if created_by is None:
            email = f"recruiter+{uuid4()}@local.dev"
            default_user = self.users.create_user(name="System Recruiter", email=email, role="recruiter")
            created_by = default_user.user_id
        return self.jobs.create_job(created_by=created_by, title=title, domain=domain, seniority=seniority, description=description)

    def get_job(self, job_id: str) -> Any:
        return self.jobs.get_job(job_id)

    def update_job(self, job_id: str, **updates: Any) -> Any:
        return self.jobs.update_job(job_id, **updates)

    def add_requirement(self, *, job_id: str, name: str, category: str, requirement_type: str = "skill", mandatory_or_preferred: str = "mandatory", importance: float = 1.0, description: str | None = None, requirement_id: str | None = None) -> Any:
        return self.requirements.add_requirement(
            job_id=job_id,
            name=name,
            category=category,
            requirement_type=requirement_type,
            mandatory_or_preferred=mandatory_or_preferred,
            importance=importance,
            description=description,
            requirement_id=requirement_id,
        )

    def get_requirements(self, job_id: str) -> list[Any]:
        return self.requirements.get_requirements(job_id)
