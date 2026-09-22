from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.models.contracts import CandidateSkill

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    AuditLog,
    BatchAnalysis,
    BatchResult,
    Candidate,
    CandidateProfile,
    CompatibilityResult,
    CounterfactualAnalysis,
    InterviewQuestion,
    InterviewSet,
    Job,
    JobRequirement,
    RequirementMatchRecord,
    ResumeDocument,
    Skill,
    SkillGapRecord,
    User,
)


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_user(self, *, name: str, email: str, role: str = "recruiter") -> User:
        existing = self.db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if existing is not None:
            return existing
        user = User(name=name, email=email, role=role)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_user(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)


class JobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_job(
        self,
        *,
        created_by: str | None,
        title: str,
        domain: str | None,
        seniority: str | None,
        description: str,
    ) -> Job:
        job = Job(
            created_by=created_by,
            title=title,
            domain=domain,
            seniority=seniority,
            description=description,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_job(self, job_id: str) -> Job | None:
        return self.db.get(Job, job_id)

    def update_job(self, job_id: str, **updates: Any) -> Job | None:
        job = self.db.get(Job, job_id)
        if job is None:
            return None
        for key, value in updates.items():
            if hasattr(job, key):
                setattr(job, key, value)
        self.db.commit()
        self.db.refresh(job)
        return job


class SkillRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_or_create(self, canonical_name: str, category: str = "general") -> Skill:
        skill = self.db.execute(select(Skill).where(Skill.canonical_name == canonical_name)).scalar_one_or_none()
        if skill is not None:
            return skill
        skill = Skill(canonical_name=canonical_name, category=category)
        self.db.add(skill)
        self.db.commit()
        self.db.refresh(skill)
        return skill


class JobRequirementRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_requirement(
        self,
        *,
        job_id: str,
        name: str,
        category: str,
        requirement_type: str = "skill",
        mandatory_or_preferred: str = "mandatory",
        importance: float = 1.0,
        normalized_skill_id: str | None = None,
        description: str | None = None,
    ) -> JobRequirement:
        requirement = JobRequirement(
            job_id=job_id,
            requirement_name=name,
            category=category,
            requirement_type=requirement_type,
            mandatory_or_preferred=mandatory_or_preferred,
            importance=importance,
            normalized_skill_id=normalized_skill_id,
            description=description,
        )
        self.db.add(requirement)
        self.db.commit()
        self.db.refresh(requirement)
        return requirement

    def get_requirements(self, job_id: str) -> list[JobRequirement]:
        return list(self.db.execute(select(JobRequirement).where(JobRequirement.job_id == job_id)).scalars().all())


class BatchRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_batch(self, *, job_id: str, threshold: float = 60.0, status: str = "created") -> BatchAnalysis:
        batch = BatchAnalysis(job_id=job_id, threshold=threshold, status=status)
        self.db.add(batch)
        self.db.commit()
        self.db.refresh(batch)
        return batch

    def get_batch(self, batch_id: str) -> BatchAnalysis | None:
        return self.db.get(BatchAnalysis, batch_id)

    def update_status(self, batch_id: str, status: str) -> BatchAnalysis | None:
        batch = self.db.get(BatchAnalysis, batch_id)
        if batch is None:
            return None
        batch.status = status
        if status == "completed":
            batch.completed_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(batch)
        return batch

    def get_progress(self, batch_id: str) -> dict[str, int | str | None]:
        batch = self.db.get(BatchAnalysis, batch_id)
        if batch is None:
            return {"batch_id": batch_id, "status": None, "total_candidates": 0, "processed_candidates": 0, "failed_candidates": 0, "eligible_candidates": 0, "ineligible_candidates": 0}
        return {
            "batch_id": batch.batch_id,
            "status": batch.status,
            "total_candidates": batch.total_candidates,
            "processed_candidates": batch.processed_candidates,
            "failed_candidates": batch.failed_candidates,
            "eligible_candidates": batch.eligible_candidates,
            "ineligible_candidates": batch.ineligible_candidates,
        }


class CandidateRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_candidate(self, *, name: str | None = None, email: str | None = None, phone: str | None = None, location: str | None = None) -> Candidate:
        if email:
            existing = self.db.execute(select(Candidate).where(Candidate.email == email)).scalars().first()
            if existing is not None:
                return existing
        candidate = Candidate(name=name, email=email, phone=phone, location=location)
        self.db.add(candidate)
        self.db.commit()
        self.db.refresh(candidate)
        return candidate

    def get_candidate(self, candidate_id: str) -> Candidate | None:
        return self.db.get(Candidate, candidate_id)

    def get_by_email(self, email: str) -> Candidate | None:
        if not email:
            return None
        return self.db.execute(select(Candidate).where(Candidate.email == email)).scalar_one_or_none()


class ResumeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_resume(
        self,
        *,
        candidate_id: str,
        batch_id: str,
        filename: str,
        original_path: str,
        document_type: str,
        file_size: int,
        sha256: str,
        source: str = "upload",
        processing_status: str = "queued",
    ) -> ResumeDocument:
        resume = ResumeDocument(
            candidate_id=candidate_id,
            batch_id=batch_id,
            filename=filename,
            original_path=original_path,
            document_type=document_type,
            file_size=file_size,
            sha256=sha256,
            source=source,
            processing_status=processing_status,
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def get_resume(self, resume_id: str) -> ResumeDocument | None:
        return self.db.get(ResumeDocument, resume_id)

    def get_batch_resumes(self, batch_id: str) -> list[ResumeDocument]:
        return list(self.db.execute(select(ResumeDocument).where(ResumeDocument.batch_id == batch_id)).scalars().all())


class CandidateProfileRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_profile(
        self,
        *,
        candidate_id: str,
        education_summary: str | None = None,
        experience_summary: str | None = None,
        domain: str | None = None,
        seniority: str | None = None,
        structured_json: dict[str, Any] | None = None,
    ) -> CandidateProfile:
        profile = self.db.execute(select(CandidateProfile).where(CandidateProfile.candidate_id == candidate_id)).scalar_one_or_none()
        if profile is None:
            profile = CandidateProfile(candidate_id=candidate_id)
            self.db.add(profile)
        profile.education_summary = education_summary
        profile.experience_summary = experience_summary
        profile.domain = domain
        profile.seniority = seniority
        profile.structured_json = json.dumps(structured_json or {})
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def get_profile(self, candidate_id: str) -> CandidateProfile | None:
        return self.db.execute(select(CandidateProfile).where(CandidateProfile.candidate_id == candidate_id)).scalar_one_or_none()

    def save_skills(self, candidate_id: str, skills: list[CandidateSkill]) -> None:
        from app.database.models import CandidateSkillRecord, Skill
        
        for skill in skills:
            s = self.db.execute(select(Skill).where(Skill.canonical_name == skill.canonical_name)).scalar_one_or_none()
            if not s:
                s = Skill(canonical_name=skill.canonical_name, category="technical")
                self.db.add(s)
                self.db.flush()
                
            record = CandidateSkillRecord(
                candidate_id=candidate_id,
                skill_id=s.skill_id,
                skill_level=skill.level,
                explicit_or_inferred=skill.explicit_or_inferred,
                confidence=skill.confidence,
                evidence_source=skill.evidence[0].source_section if skill.evidence else None,
                evidence_text=skill.evidence[0].text if skill.evidence else None,
            )
            self.db.add(record)
        self.db.commit()

class MatchRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_match(
        self,
        *,
        requirement_id: str,
        candidate_id: str,
        batch_id: str,
        match_type: str,
        similarity: float,
        evidence_strength: float,
        confidence: float,
        evidence_text: str | None = None,
        recency: float = 0.0,
        relevance: float = 0.0,
    ) -> RequirementMatchRecord:
        match = RequirementMatchRecord(
            requirement_id=requirement_id,
            candidate_id=candidate_id,
            batch_id=batch_id,
            match_type=match_type,
            similarity=similarity,
            evidence_strength=evidence_strength,
            confidence=confidence,
            evidence_text=evidence_text,
            recency=recency,
            relevance=relevance,
        )
        self.db.add(match)
        self.db.commit()
        self.db.refresh(match)
        return match


class SkillGapRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_gap(
        self,
        *,
        candidate_id: str,
        requirement_id: str,
        batch_id: str,
        gap_type: str,
        severity: str,
        reason: str,
    ) -> SkillGapRecord:
        gap = SkillGapRecord(
            candidate_id=candidate_id,
            requirement_id=requirement_id,
            batch_id=batch_id,
            gap_type=gap_type,
            severity=severity,
            reason=reason,
        )
        self.db.add(gap)
        self.db.commit()
        self.db.refresh(gap)
        return gap


class CompatibilityRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_result(
        self,
        *,
        candidate_id: str,
        batch_id: str,
        final_score: float,
        skill_score: float,
        experience_score: float,
        education_score: float,
        responsibility_score: float,
        domain_score: float,
        certification_score: float,
        semantic_score: float,
        preferred_score: float,
        eligible: bool,
        mandatory_requirements_satisfied: bool,
        explanation_json: dict[str, Any] | None = None,
    ) -> CompatibilityResult:
        result = CompatibilityResult(
            candidate_id=candidate_id,
            batch_id=batch_id,
            final_score=final_score,
            skill_score=skill_score,
            experience_score=experience_score,
            education_score=education_score,
            responsibility_score=responsibility_score,
            domain_score=domain_score,
            certification_score=certification_score,
            semantic_score=semantic_score,
            preferred_score=preferred_score,
            eligible=eligible,
            mandatory_requirements_satisfied=mandatory_requirements_satisfied,
            explanation_json=json.dumps(explanation_json or {}),
        )
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result

    def get_result(self, result_id: str) -> CompatibilityResult | None:
        return self.db.get(CompatibilityResult, result_id)
        
    def get_result_by_candidate(self, candidate_id: str) -> CompatibilityResult | None:
        return self.db.execute(select(CompatibilityResult).where(CompatibilityResult.candidate_id == candidate_id)).scalars().first()


class CounterfactualRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_counterfactual(
        self,
        *,
        result_id: str,
        distance_to_threshold: float,
        highest_impact_skill: str | None,
        projected_score: float,
        minimum_simulated_path: list[str] | None,
        is_projected_only: bool,
    ) -> CounterfactualAnalysis:
        analysis = CounterfactualAnalysis(
            result_id=result_id,
            distance_to_threshold=distance_to_threshold,
            highest_impact_skill=highest_impact_skill,
            projected_score=projected_score,
            minimum_simulated_path=json.dumps(minimum_simulated_path or []),
            is_projected_only=is_projected_only,
        )
        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def get_counterfactual(self, result_id: str) -> CounterfactualAnalysis | None:
        return self.db.execute(select(CounterfactualAnalysis).where(CounterfactualAnalysis.result_id == result_id)).scalar_one_or_none()


class InterviewRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_interview(self, *, result_id: str, questions: list[dict[str, str]]) -> InterviewSet:
        interview = InterviewSet(result_id=result_id, question_count=len(questions), status="generated")
        self.db.add(interview)
        self.db.commit()
        self.db.refresh(interview)
        for question in questions:
            self.db.add(
                InterviewQuestion(
                    interview_id=interview.interview_id,
                    question=question.get("question", ""),
                    category=question.get("category", "TECHNICAL"),
                    source=question.get("source", "generated"),
                    difficulty=question.get("difficulty", "medium"),
                )
            )
        self.db.commit()
        self.db.refresh(interview)
        return interview

    def get_interview_set(self, candidate_id: str) -> InterviewSet | None:
        # Get result first to find the interview set
        result = self.db.execute(select(CompatibilityResult).where(CompatibilityResult.candidate_id == candidate_id)).scalars().first()
        if not result:
            return None
        return self.db.execute(select(InterviewSet).where(InterviewSet.result_id == result.result_id)).scalar_one_or_none()


class BatchResultRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_batch_result(
        self,
        *,
        batch_id: str,
        total_candidates: int,
        processed_candidates: int,
        eligible_candidates: int,
        ineligible_candidates: int,
        failed_candidates: int,
        average_score: float,
        common_missing_skills: list[str] | None = None,
        common_skill_gaps: list[str] | None = None,
    ) -> BatchResult:
        result = BatchResult(
            batch_id=batch_id,
            total_candidates=total_candidates,
            processed_candidates=processed_candidates,
            eligible_candidates=eligible_candidates,
            ineligible_candidates=ineligible_candidates,
            failed_candidates=failed_candidates,
            average_score=average_score,
            common_missing_skills_json=json.dumps(common_missing_skills or []),
            common_skill_gaps_json=json.dumps(common_skill_gaps or []),
        )
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result

    def get_batch_result(self, batch_id: str) -> BatchResult | None:
        return self.db.execute(select(BatchResult).where(BatchResult.batch_id == batch_id)).scalar_one_or_none()


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def write(
        self,
        *,
        event_type: str,
        stage: str | None = None,
        status: str | None = None,
        batch_id: str | None = None,
        candidate_id: str | None = None,
        message: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLog:
        log = AuditLog(
            batch_id=batch_id,
            candidate_id=candidate_id,
            event_type=event_type,
            stage=stage,
            status=status,
            message=message,
            metadata_json=json.dumps(metadata or {}),
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log


__all__ = [
    "AuditRepository",
    "BatchRepository",
    "BatchResultRepository",
    "CandidateProfileRepository",
    "CandidateRepository",
    "CompatibilityRepository",
    "CounterfactualRepository",
    "InterviewRepository",
    "JobRepository",
    "JobRequirementRepository",
    "MatchRepository",
    "ResumeRepository",
    "SkillGapRepository",
    "SkillRepository",
    "UserRepository",
]
