from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(50), default="recruiter")
    candidate_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    jobs: Mapped[list[Job]] = relationship(back_populates="created_by_user")


class Job(Base):
    __tablename__ = "jobs"

    job_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.user_id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    seniority: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    created_by_user: Mapped[User | None] = relationship(back_populates="jobs")
    requirements: Mapped[list[JobRequirement]] = relationship(back_populates="job", cascade="all, delete-orphan")
    batches: Mapped[list[BatchAnalysis]] = relationship(back_populates="job", cascade="all, delete-orphan")


class Skill(Base):
    __tablename__ = "skills"

    skill_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    canonical_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    requirements: Mapped[list[JobRequirement]] = relationship(back_populates="skill")
    candidate_links: Mapped[list[CandidateSkillRecord]] = relationship(back_populates="skill")


class JobRequirement(Base):
    __tablename__ = "job_requirements"

    requirement_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.job_id"), nullable=False, index=True)
    requirement_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    requirement_type: Mapped[str] = mapped_column(String(100), default="skill")
    mandatory_or_preferred: Mapped[str] = mapped_column(String(50), default="mandatory")
    importance: Mapped[float] = mapped_column(Float, default=1.0)
    normalized_skill_id: Mapped[str | None] = mapped_column(ForeignKey("skills.skill_id"), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    @property
    def name(self) -> str:
        return self.requirement_name

    @name.setter
    def name(self, value: str) -> None:
        self.requirement_name = value

    job: Mapped[Job] = relationship(back_populates="requirements")
    skill: Mapped[Skill | None] = relationship(back_populates="requirements")


class BatchAnalysis(Base):
    __tablename__ = "batch_analyses"

    batch_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.job_id"), nullable=False, index=True)
    threshold: Mapped[float] = mapped_column(Float, default=60.0)
    status: Mapped[str] = mapped_column(String(50), default="created", index=True)
    total_candidates: Mapped[int] = mapped_column(Integer, default=0)
    processed_candidates: Mapped[int] = mapped_column(Integer, default=0)
    failed_candidates: Mapped[int] = mapped_column(Integer, default=0)
    eligible_candidates: Mapped[int] = mapped_column(Integer, default=0)
    ineligible_candidates: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped[Job] = relationship(back_populates="batches")
    resumes: Mapped[list[ResumeDocument]] = relationship(back_populates="batch", cascade="all, delete-orphan")
    results: Mapped[list[CompatibilityResult]] = relationship(back_populates="batch", cascade="all, delete-orphan")
    batch_result: Mapped[BatchResult | None] = relationship(back_populates="batch", uselist=False)
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="batch")


class Candidate(Base):
    __tablename__ = "candidates"

    candidate_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    resumes: Mapped[list[ResumeDocument]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    profile: Mapped[CandidateProfile | None] = relationship(back_populates="candidate", uselist=False, cascade="all, delete-orphan")
    skills: Mapped[list[CandidateSkillRecord]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    compatibility_results: Mapped[list[CompatibilityResult]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="candidate")


class ResumeDocument(Base):
    __tablename__ = "resume_documents"

    resume_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batch_analyses.batch_id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_path: Mapped[str] = mapped_column(String(500), nullable=False)
    document_type: Mapped[str] = mapped_column(String(50), default="resume")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    sha256: Mapped[str] = mapped_column(String(128), nullable=False)
    source: Mapped[str] = mapped_column(String(100), default="upload")
    processing_status: Mapped[str] = mapped_column(String(50), default="queued", index=True)
    failure_stage: Mapped[str | None] = mapped_column(String(100), nullable=True)
    failure_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    candidate: Mapped[Candidate] = relationship(back_populates="resumes")
    batch: Mapped[BatchAnalysis] = relationship(back_populates="resumes")


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    profile_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), unique=True, nullable=False, index=True)
    education_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    seniority: Mapped[str | None] = mapped_column(String(100), nullable=True)
    structured_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    candidate: Mapped[Candidate] = relationship(back_populates="profile")


class CandidateSkillRecord(Base):
    __tablename__ = "candidate_skills"

    candidate_skill_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.skill_id"), nullable=False, index=True)
    skill_level: Mapped[str | None] = mapped_column(String(100), nullable=True)
    explicit_or_inferred: Mapped[str] = mapped_column(String(50), default="explicit")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    candidate: Mapped[Candidate] = relationship(back_populates="skills")
    skill: Mapped[Skill] = relationship(back_populates="candidate_links")


class RequirementMatchRecord(Base):
    __tablename__ = "requirement_matches"
    __table_args__ = (
        UniqueConstraint("candidate_id", "batch_id", "requirement_id", name="uq_requirement_match"),
    )

    match_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    requirement_id: Mapped[str] = mapped_column(ForeignKey("job_requirements.requirement_id"), nullable=False, index=True)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batch_analyses.batch_id"), nullable=False, index=True)
    match_type: Mapped[str] = mapped_column(String(50), default="exact")
    similarity: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_strength: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    recency: Mapped[float] = mapped_column(Float, default=0.0)
    relevance: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class SkillGapRecord(Base):
    __tablename__ = "skill_gaps"

    gap_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    requirement_id: Mapped[str] = mapped_column(ForeignKey("job_requirements.requirement_id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batch_analyses.batch_id"), nullable=False, index=True)
    gap_type: Mapped[str] = mapped_column(String(50), default="missing")
    severity: Mapped[str] = mapped_column(String(50), default="medium")
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class CompatibilityResult(Base):
    __tablename__ = "compatibility_results"

    result_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batch_analyses.batch_id"), nullable=False, index=True)
    final_score: Mapped[float] = mapped_column(Float, default=0.0)
    skill_score: Mapped[float] = mapped_column(Float, default=0.0)
    experience_score: Mapped[float] = mapped_column(Float, default=0.0)
    education_score: Mapped[float] = mapped_column(Float, default=0.0)
    responsibility_score: Mapped[float] = mapped_column(Float, default=0.0)
    domain_score: Mapped[float] = mapped_column(Float, default=0.0)
    certification_score: Mapped[float] = mapped_column(Float, default=0.0)
    semantic_score: Mapped[float] = mapped_column(Float, default=0.0)
    preferred_score: Mapped[float] = mapped_column(Float, default=0.0)
    eligible: Mapped[bool] = mapped_column(Boolean, default=False)
    mandatory_requirements_satisfied: Mapped[bool] = mapped_column(Boolean, default=False)
    explanation_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    candidate: Mapped[Candidate] = relationship(back_populates="compatibility_results")
    batch: Mapped[BatchAnalysis] = relationship(back_populates="results")
    counterfactual: Mapped[CounterfactualAnalysis | None] = relationship(back_populates="result", uselist=False, cascade="all, delete-orphan")
    interview_set: Mapped[InterviewSet | None] = relationship(back_populates="result", uselist=False, cascade="all, delete-orphan")


class CounterfactualAnalysis(Base):
    __tablename__ = "counterfactual_analyses"

    counterfactual_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    result_id: Mapped[str] = mapped_column(ForeignKey("compatibility_results.result_id"), unique=True, nullable=False, index=True)
    distance_to_threshold: Mapped[float] = mapped_column(Float, default=0.0)
    highest_impact_skill: Mapped[str | None] = mapped_column(String(255), nullable=True)
    projected_score: Mapped[float] = mapped_column(Float, default=0.0)
    minimum_simulated_path: Mapped[str] = mapped_column(Text, default="[]")
    is_projected_only: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    result: Mapped[CompatibilityResult] = relationship(back_populates="counterfactual")


class InterviewSet(Base):
    __tablename__ = "interview_sets"

    interview_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    result_id: Mapped[str] = mapped_column(ForeignKey("compatibility_results.result_id"), unique=True, nullable=False, index=True)
    question_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(50), default="generated")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    result: Mapped[CompatibilityResult] = relationship(back_populates="interview_set")
    questions: Mapped[list[InterviewQuestion]] = relationship(back_populates="interview_set", cascade="all, delete-orphan")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    question_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    interview_id: Mapped[str] = mapped_column(ForeignKey("interview_sets.interview_id"), nullable=False, index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[str] = mapped_column(Text, default="[]") # JSON array of {id, text}
    correct_option_id: Mapped[str] = mapped_column(String(255), default="")
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    level: Mapped[int] = mapped_column(Integer, default=1)
    category: Mapped[str] = mapped_column(String(100), default="TECHNICAL")
    target_skill: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_requirement_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    rag_source_ids: Mapped[str] = mapped_column(Text, default="[]")
    generation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_concepts: Mapped[str] = mapped_column(Text, default="[]")
    evaluation_rubric: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="generated")
    difficulty: Mapped[str] = mapped_column(String(50), default="medium")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    interview_set: Mapped[InterviewSet] = relationship(back_populates="questions")


class BatchResult(Base):
    __tablename__ = "batch_results"

    batch_result_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    batch_id: Mapped[str] = mapped_column(ForeignKey("batch_analyses.batch_id"), unique=True, nullable=False, index=True)
    total_candidates: Mapped[int] = mapped_column(Integer, default=0)
    processed_candidates: Mapped[int] = mapped_column(Integer, default=0)
    eligible_candidates: Mapped[int] = mapped_column(Integer, default=0)
    ineligible_candidates: Mapped[int] = mapped_column(Integer, default=0)
    failed_candidates: Mapped[int] = mapped_column(Integer, default=0)
    average_score: Mapped[float] = mapped_column(Float, default=0.0)
    common_missing_skills_json: Mapped[str] = mapped_column(Text, default="[]")
    common_skill_gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    batch: Mapped[BatchAnalysis] = relationship(back_populates="batch_result")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    batch_id: Mapped[str | None] = mapped_column(ForeignKey("batch_analyses.batch_id"), nullable=True, index=True)
    candidate_id: Mapped[str | None] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    stage: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    batch: Mapped[BatchAnalysis | None] = relationship(back_populates="audit_logs")
    candidate: Mapped[Candidate | None] = relationship(back_populates="audit_logs")




class UserSession(Base):
    __tablename__ = "user_sessions"

    session_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

class AssessmentAttempt(Base):
    __tablename__ = "assessment_attempts"

    attempt_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    interview_id: Mapped[str] = mapped_column(ForeignKey("interview_sets.interview_id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="NOT_STARTED") # NOT_STARTED, IN_PROGRESS, SUBMITTED, EVALUATED, COMPLETED, EXPIRED, ABANDONED, EVALUATION_FAILED
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0)

class AssessmentAnswer(Base):
    __tablename__ = "assessment_answers"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),
    )

    answer_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    attempt_id: Mapped[str] = mapped_column(ForeignKey("assessment_attempts.attempt_id"), nullable=False, index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("interview_questions.question_id"), nullable=False, index=True)
    selected_option_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
