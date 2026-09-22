"""Matching output models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.evidence import MatchType


class MatchedSkillItem(BaseModel):
    requirement_id: str
    skill: str
    match_type: MatchType = MatchType.EXACT
    evidence: str = ""
    source_section: str = ""
    strength: float = Field(default=0.0, ge=0.0, le=1.0)


class MissingSkillItem(BaseModel):
    requirement_id: str
    skill: str
    priority: str = "MANDATORY"
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    reason: str = ""


class PartialSkillItem(BaseModel):
    requirement_id: str
    skill: str
    evidence: str = ""
    gap_description: str = ""


class AdjacentSkillItem(BaseModel):
    requirement_id: str
    skill: str
    adjacent_via: str = ""
    candidate_skill: str = ""
    evidence: str = ""


class MatchResult(BaseModel):
    candidate_id: str = ""
    matching_skills: list[MatchedSkillItem] = Field(default_factory=list)
    missing_skills: list[MissingSkillItem] = Field(default_factory=list)
    partial_skills: list[PartialSkillItem] = Field(default_factory=list)
    adjacent_skills: list[AdjacentSkillItem] = Field(default_factory=list)
    semantic_mean: float = Field(default=0.0, ge=0.0, le=1.0)
    lexical_mean: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_graph_ref: str = ""