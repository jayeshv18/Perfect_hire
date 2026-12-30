from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


class ProcessingStatus(StrEnum):
    QUEUED = "queued"
    VALIDATING = "validating"
    PARSING = "parsing"
    EXTRACTING = "extracting"
    MATCHING = "matching"
    SCORING = "scoring"
    COUNTERFACTUAL = "counterfactual"
    ELIGIBILITY = "eligibility"
    SUMMARY = "summary"
    INTERVIEW = "interview"
    COMPLETED = "completed"
    FAILED = "failed"


class BatchStatus(StrEnum):
    CREATED = "created"
    VALIDATING = "validating"
    PROCESSING = "processing"
    PARTIALLY_COMPLETED = "partially_completed"
    COMPLETED = "completed"
    FAILED = "failed"


class MatchType(StrEnum):
    EXACT = "exact"
    SYNONYM = "synonym"
    SEMANTIC = "semantic"
    CONTEXTUAL = "contextual"
    PARTIAL = "partial"
    WEAK = "weak"
    ADJACENT = "adjacent"
    MISSING = "missing"


class GapType(StrEnum):
    MISSING = "missing"
    PARTIAL = "partial"
    WEAK = "weak"


class GapSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EligibilityStatus(StrEnum):
    ELIGIBLE = "eligible"
    NOT_ELIGIBLE = "not_eligible"


Eligibility = EligibilityStatus


class User(BaseModel):
    user_id: UUID = Field(default_factory=uuid4)
    name: str
    email: str
    role: str = "recruiter"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Job(BaseModel):
    job_id: UUID = Field(default_factory=uuid4)
    title: str
    domain: str | None = None
    seniority: str | None = None
    description: str
    created_by: UUID | str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class BatchAnalysis(BaseModel):
    batch_id: UUID = Field(default_factory=uuid4)
    job_id: UUID | str
    threshold: float = 60.0
    status: BatchStatus = BatchStatus.CREATED
    total_candidates: int = 0
    processed_candidates: int = 0
    failed_candidates: int = 0
    eligible_candidates: int = 0
    ineligible_candidates: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


class Candidate(BaseModel):
    candidate_id: UUID = Field(default_factory=uuid4)
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ResumeDocument(BaseModel):
    resume_id: UUID = Field(default_factory=uuid4)
    candidate_id: UUID | str
    batch_id: UUID | str
    filename: str
    original_path: str
    document_type: str = "resume"
    file_size: int = 0
    sha256: str
    source: str = "upload"
    processing_status: ProcessingStatus = ProcessingStatus.QUEUED
    failure_stage: str | None = None
    failure_message: str | None = None
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: datetime | None = None


class Skill(BaseModel):
    skill_id: UUID = Field(default_factory=uuid4)
    canonical_name: str
    category: str = "general"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Evidence(BaseModel):
    evidence_id: UUID = Field(default_factory=uuid4)
    text: str
    source_section: str | None = None
    explicit: bool = True
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    relevance: float = Field(default=0.0, ge=0.0, le=1.0)
    recency: float = Field(default=0.0, ge=0.0, le=1.0)


class CandidateSkill(BaseModel):
    canonical_name: str
    level: str | None = None
    explicit_or_inferred: str = "explicit"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[Evidence] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    candidate_id: UUID = Field(default_factory=uuid4)
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    education: list[dict[str, Any]] = Field(default_factory=list)
    experience: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[dict[str, Any]] = Field(default_factory=list)
    skills: list[CandidateSkill] = Field(default_factory=list)
    structured_json: dict[str, Any] = Field(default_factory=dict)


class JobRequirement(BaseModel):
    requirement_id: UUID = Field(default_factory=uuid4)
    name: str
    category: str
    requirement_type: str = "skill"
    mandatory: bool = True
    importance: float = Field(default=1.0, ge=0.0)
    normalized_skill: str | None = None
    description: str | None = None
    mandatory_or_preferred: str = "mandatory"

    @model_validator(mode="after")
    def sync_mandatory(self) -> JobRequirement:
        if self.mandatory_or_preferred.lower() == "preferred":
            self.mandatory = False
        return self


class AnalysisIntegrityError(Exception):
    """Exception raised when intelligence pipeline data integrity invariants are violated."""


class JobProfile(BaseModel):
    job_id: UUID = Field(default_factory=uuid4)
    title: str
    domain: str | None = None
    seniority: str | None = None
    required_experience: dict[str, Any] = Field(default_factory=dict)
    requirements: list[JobRequirement] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class RequirementMatch(BaseModel):
    requirement_id: UUID
    candidate_id: UUID
    batch_id: UUID
    match_type: str
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_text: str | None = None
    relevance: float = Field(default=0.0, ge=0.0, le=1.0)


MatchResult = RequirementMatch


class SkillGap(BaseModel):
    requirement_id: UUID
    candidate_id: UUID
    batch_id: UUID
    gap_type: GapType
    severity: GapSeverity
    reason: str


class ScoreBreakdown(BaseModel):
    skill_score: float | None = Field(default=None, ge=0.0, le=100.0)
    experience_score: float | None = Field(default=None, ge=0.0, le=100.0)
    education_score: float | None = Field(default=None, ge=0.0, le=100.0)
    responsibility_score: float | None = Field(default=None, ge=0.0, le=100.0)
    domain_score: float | None = Field(default=None, ge=0.0, le=100.0)
    certification_score: float | None = Field(default=None, ge=0.0, le=100.0)
    semantic_score: float | None = Field(default=None, ge=0.0, le=100.0)
    preferred_score: float | None = Field(default=None, ge=0.0, le=100.0)
    final_score: float = Field(default=0.0, ge=0.0, le=100.0)


class CounterfactualResult(BaseModel):
    current_score: float = Field(ge=0.0, le=100.0)
    distance_to_threshold: float = Field(ge=0.0)
    highest_impact_skills: list[str] = Field(default_factory=list)
    projected_score_changes: list[dict[str, Any]] = Field(default_factory=list)
    minimum_simulated_path: list[str] = Field(default_factory=list)
    is_projected_only: bool = True


class InterviewQuestion(BaseModel):
    question: str
    category: str
    difficulty: str = "medium"
    source: str = "generated"
    reason: str | None = None


class InterviewSet(BaseModel):
    interview_id: UUID = Field(default_factory=uuid4)
    result_id: UUID | None = None
    question_count: int = 0
    status: str = "generated"
    questions: list[InterviewQuestion] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class CompatibilityResult(BaseModel):
    result_id: UUID = Field(default_factory=uuid4)
    candidate_id: UUID | str
    batch_id: UUID | str
    compatibility_score: float = Field(default=0.0, ge=0.0, le=100.0)
    final_score: float = Field(default=0.0, ge=0.0, le=100.0)
    eligible: bool = False
    mandatory_requirements_satisfied: bool = False
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    partial_skills: list[str] = Field(default_factory=list)
    adjacent_skills: list[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown | None = None
    skill_gaps: list[SkillGap] = Field(default_factory=list)
    counterfactual: CounterfactualResult | None = None
    candidate_summary: str | None = None
    mock_interview_questions: list[InterviewQuestion] = Field(default_factory=list)
    status: ProcessingStatus = ProcessingStatus.COMPLETED
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CandidateResult(CompatibilityResult):
    candidate_profile: CandidateProfile | None = None
    raw_matches: list[RequirementMatch] = Field(default_factory=list)
    extracted_skill_count: int = 0
    verified_jd_skill_count: int = 0
    evidence_backed_skill_count: int = 0


class BatchResult(BaseModel):
    batch_id: UUID
    total_candidates: int = 0
    processed_candidates: int = 0
    eligible_candidates: int = 0
    ineligible_candidates: int = 0
    failed_candidates: int = 0
    average_score: float = 0.0
    common_missing_skills: list[str] = Field(default_factory=list)
    common_skill_gaps: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


__all__ = [
    "BatchAnalysis",
    "BatchResult",
    "BatchStatus",
    "Candidate",
    "CandidateProfile",
    "CandidateResult",
    "CandidateSkill",
    "CompatibilityResult",
    "CounterfactualResult",
    "Eligibility",
    "EligibilityStatus",
    "Evidence",
    "GapSeverity",
    "GapType",
    "InterviewQuestion",
    "InterviewSet",
    "Job",
    "JobProfile",
    "JobRequirement",
    "MatchType",
    "ProcessingStatus",
    "RequirementMatch",
    "ResumeDocument",
    "ScoreBreakdown",
    "Skill",
    "SkillGap",
    "User",
]
