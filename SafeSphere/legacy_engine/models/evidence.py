"""Evidence graph data models — the shared intermediate representation."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class MatchType(str, Enum):
    EXACT = "EXACT"
    SYNONYM = "SYNONYM"
    SEMANTIC = "SEMANTIC"
    CONTEXTUAL = "CONTEXTUAL"
    PARTIAL = "PARTIAL"
    WEAK = "WEAK"
    ADJACENT = "ADJACENT"
    MISSING = "MISSING"


class EvidenceLevel(str, Enum):
    NONE = "NONE"
    WEAK = "WEAK"
    PARTIAL = "PARTIAL"
    ADJACENT = "ADJACENT"
    SUFFICIENT = "SUFFICIENT"


class SourceSection(str, Enum):
    EXPERIENCE = "EXPERIENCE"
    PROJECT = "PROJECT"
    INTERNSHIP = "INTERNSHIP"
    CERTIFICATION = "CERTIFICATION"
    COURSEWORK = "COURSEWORK"
    SKILLS = "SKILLS"
    HEADER = "HEADER"
    EDUCATION = "EDUCATION"
    OTHER = "OTHER"


class EvidenceRecord(BaseModel):
    """A single piece of supporting evidence behind a skill claim."""

    evidence_id: str
    skill_canonical: str
    source_section: SourceSection = SourceSection.OTHER
    evidence_text: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    explicit: bool = True
    duration_years: float = Field(default=0.0, ge=0.0)
    recency_years: float | None = Field(default=None, ge=0.0)
    context_weight: float = Field(default=0.3, ge=0.0, le=1.0)
    depth: float = Field(default=0.5, ge=0.0, le=1.0)
    relevance: float = Field(default=1.0, ge=0.0, le=1.0)


class SkillClaim(BaseModel):
    """A normalized skill detected in the resume with its evidence."""

    raw_skill: str
    canonical_skill: str
    category: str = "OTHER"
    match_type: MatchType = MatchType.EXACT
    evidence: list[EvidenceRecord] = Field(default_factory=list)
    best_strength: float = Field(default=0.0, ge=0.0, le=1.0)

    def best_evidence(self) -> EvidenceRecord | None:
        if not self.evidence:
            return None
        return max(self.evidence, key=lambda e: e.confidence)


class MatchEdge(BaseModel):
    """Connection between a job requirement and candidate evidence."""

    requirement_id: str
    requirement_name: str
    candidate_id: str = ""
    category: str = "SKILL"
    match_type: MatchType = MatchType.MISSING
    semantic_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    lexical_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    explicit: bool = False
    recency: float = Field(default=0.0, ge=0.0, le=1.0)
    duration_years: float = Field(default=0.0, ge=0.0)
    relevance: float = Field(default=0.0, ge=0.0, le=1.0)
    requirement_importance: float = Field(default=0.5, ge=0.0, le=1.0)
    requirement_priority: str = "MANDATORY"
    evidence: str = ""
    source_section: str = "OTHER"
    context_weight: float = Field(default=0.3, ge=0.0, le=1.0)
    skill_canonical: str = ""
    hypothetical: bool = False

    def achievement(self) -> float:
        """Normalized contribution 0-1: quality x strength x context x recency x confidence."""
        quality = {
            MatchType.EXACT: 1.00,
            MatchType.SYNONYM: 1.00,
            MatchType.SEMANTIC: 0.90,
            MatchType.CONTEXTUAL: 0.75,
            MatchType.PARTIAL: 0.55,
            MatchType.WEAK: 0.35,
            MatchType.ADJACENT: 0.25,
            MatchType.MISSING: 0.00,
        }[self.match_type]
        return quality * self.evidence_strength * self.context_weight * self.recency * self.confidence


class CandidateGraph(BaseModel):
    """Per-candidate Candidate-Job Evidence Graph (source of truth)."""

    candidate_id: str
    job_id: str = ""
    skills: list[SkillClaim] = Field(default_factory=list)
    edges: list[MatchEdge] = Field(default_factory=list)
    education_notes: list[str] = Field(default_factory=list)
    hypothetical: bool = False

    def edges_for(self, requirement_id: str) -> list[MatchEdge]:
        return [e for e in self.edges if e.requirement_id == requirement_id]

    @model_validator(mode="after")
    def _validate_active_edges(self) -> "CandidateGraph":
        for e in self.edges:
            if e.hypothetical and not self.hypothetical:
                raise ValueError("Graph with hypothetical edges must set hypothetical=True")
        return self