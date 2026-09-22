"""Counterfactual analysis models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ProjectedChange(BaseModel):
    skill: str
    requirement_id: str = ""
    priority: str = "MANDATORY"
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    projected_score: float = Field(default=0.0, ge=0.0, le=100.0)
    delta: float = Field(default=0.0, ge=-100.0, le=100.0)
    projected_only: bool = True


class CounterfactualAnalysis(BaseModel):
    candidate_id: str = ""
    current_score: float = Field(default=0.0, ge=0.0, le=100.0)
    threshold: float = Field(default=60.0)
    distance_to_threshold: float = Field(default=0.0)
    projected_changes: list[ProjectedChange] = Field(default_factory=list)
    highest_impact_skill: str = ""
    highest_impact_delta: float = Field(default=0.0)
    minimum_simulated_path: list[str] = Field(default_factory=list)
    minimum_path_projected_score: float | None = Field(default=None)
    is_eligible: bool = False
    disclaimer: str = (
        "COUNTERFACTUAL / PROJECTED / HYPOTHETICAL. The candidate does not currently "
        "possess these simulated capabilities. These are compatibility-score simulations, "
        "not predictions of hiring outcomes. The actual candidate profile is never modified."
    )