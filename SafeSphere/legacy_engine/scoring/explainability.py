"""Explainability — builds traceable per-requirement contribution deltas."""

from __future__ import annotations

from app.models.evidence import CandidateGraph, MatchType
from app.models.score import Contribution


def _share(edge, total_weight: float) -> float:
    return edge.requirement_importance / total_weight if total_weight > 0 else 0.0


def build_contributions(
    graph: CandidateGraph,
    weights: dict[str, float],
    threshold: float,
    top_n: int = 6,
    show_negative: bool = True,
) -> list[Contribution]:
    contribs: list[Contribution] = []

    groups: dict[str, list] = {"MANDATORY": [], "PREFERRED": []}
    for e in graph.edges:
        groups[e.requirement_priority].append(e)

    def _emit(edges, weight: float, bucket: str) -> None:
        total_importance = sum(e.requirement_importance for e in edges)
        for edge in edges:
            share = _share(edge, total_importance)
            achievable = share * 100.0 * weight
            if edge.match_type == MatchType.MISSING or edge.achievement() <= 0.05:
                delta = -achievable
                label = f"{edge.requirement_name} | missing"
                mt = "MISSING"
                ev = ""
                src = ""
            else:
                delta = edge.achievement() * achievable
                label = f"{edge.requirement_name} | {edge.match_type.value}"
                mt = edge.match_type.value
                ev = edge.evidence[:200]
                src = edge.source_section
            contribs.append(
                Contribution(
                    label=label,
                    requirement_id=edge.requirement_id,
                    match_type=mt,
                    evidence=ev,
                    evidence_strength=edge.evidence_strength,
                    contribution_delta=round(delta, 2),
                    source_section=src,
                )
            )

    _emit(groups["MANDATORY"], weights.get("skill", 0.30), "MANDATORY")
    _emit(groups["PREFERRED"], weights.get("preferred", 0.05), "PREFERRED")

    # keep the most informative: highest absolute deltas
    contribs.sort(key=lambda c: abs(c.contribution_delta), reverse=True)
    if show_negative:
        return contribs[:top_n]
    return [c for c in contribs[:top_n] if c.contribution_delta > 0]