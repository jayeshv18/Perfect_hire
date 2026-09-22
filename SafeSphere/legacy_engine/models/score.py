"""Scoring models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ScoreComponent(BaseModel):
    name: str
    score: float = Field(ge=0.0, le=100.0)
    weight: float = Field(ge=0.0, le=1.0)
    contribution: float = Field(ge=0.0, le=100.0)
    notes: str = ""


class Contribution(BaseModel):
    """A single traceable score contribution for explainability."""

    label: str
    requirement_id: str = ""
    match_type: str = ""
    evidence: str = ""
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    contribution_delta: float = Field(default=0.0, ge=-100.0, le=100.0)
    source_section: str = ""


class ScoreBreakdown(BaseModel):
    candidate_id: str = ""
    components: list[ScoreComponent] = Field(default_factory=list)
    final_score: float = Field(default=0.0, ge=0.0, le=100.0)
    eligible: bool = False
    hard_gate_failures: list[str] = Field(default_factory=list)
    partial_data_flags: list[str] = Field(default_factory=list)
    contributions: list[Contribution] = Field(default_factory=list)

    def component(self, name: str) -> ScoreComponent | None:
        for c in self.components:
            if c.name == name:
                return c
        return None