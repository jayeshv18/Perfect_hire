"""Evidence traceability — answer 'why did this requirement get this score'."""

from __future__ import annotations

from app.models.evidence import MatchEdge, MatchType


def explain_edge(edge: MatchEdge) -> str:
    """Human-readable trace for one requirement's match edge."""
    if edge.match_type == MatchType.MISSING:
        return (
            f"Requirement '{edge.requirement_name}' ({edge.requirement_priority}, "
            f"importance {edge.requirement_importance:.0%}): MISSING — no supporting evidence found. "
            "Contribution is zero for this requirement."
        )
    if edge.match_type == MatchType.ADJACENT:
        return (
            f"Requirement '{edge.requirement_name}': ADJACENT — candidate evidence is for the "
            f"related capability '{edge.skill_canonical}', which is not equivalent. "
            f"Match quality 0.25, evidence strength {edge.evidence_strength:.2f}."
        )
    return (
        f"Requirement '{edge.requirement_name}': {edge.match_type.value} — "
        f"evidence: \"{edge.evidence[:140]}\" (source: {edge.source_section}); "
        f"evidence strength {edge.evidence_strength:.2f}, "
        f"context {edge.context_weight:.2f}, recency {edge.recency:.2f}, "
        f"confidence {edge.confidence:.2f}, semantic similarity {edge.semantic_similarity:.2f}."
    )


def trace_requirement(edge: MatchEdge) -> dict:
    """Structured trace: Requirement -> Evidence -> Strength -> Match -> Contribution."""
    quality = {
        "EXACT": 1.0, "SYNONYM": 1.0, "SEMANTIC": 0.9, "CONTEXTUAL": 0.75,
        "PARTIAL": 0.55, "WEAK": 0.35, "ADJACENT": 0.25, "MISSING": 0.0,
    }[edge.match_type.value]
    return {
        "requirement_id": edge.requirement_id,
        "requirement": edge.requirement_name,
        "evidence": edge.evidence,
        "source_section": edge.source_section,
        "match_type": edge.match_type.value,
        "match_quality": quality,
        "evidence_strength": round(edge.evidence_strength, 4),
        "achievement": round(edge.achievement(), 4),
    }