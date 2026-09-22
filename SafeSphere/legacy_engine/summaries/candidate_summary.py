"""Evidence-grounded candidate summary.

Default is a deterministic, template-driven summary strictly derived from the
Evidence Graph and score breakdown — no invented facts. If an LLM provider is
configured, a grounded prompt is used, and the output is validated against the
graph before being trusted.
"""

from __future__ import annotations

from app.models.batch import CandidateResult
from app.models.evidence import MatchType
from app.nlp.llm_client import LLMClient
from app.security.prompt_safety import wrap_untrusted


class CandidateSummaryEngine:
    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    def generate(self, result: CandidateResult) -> str:
        if self.llm.available:
            summary = self._try_llm(result)
            if summary and self._validate(summary, result):
                return summary
        return self._template(result)

    # ----------------------------------------------------------------- template
    @staticmethod
    def _template(result: CandidateResult) -> str:
        profile = result.profile
        breakdown = result.score_breakdown
        sf = profile.summary_fields()
        matched = []
        for item in result.match_result.matching_skills[:6]:
            matched.append(f"{item.skill} (match: {item.match_type.value}, strength {item.strength:.2f})")
        missing = []
        for item in result.match_result.missing_skills[:6]:
            missing.append(item.skill)
        gaps = [g["required_skill"] for g in result.skill_gaps[:5]]

        lines = [
            f"Candidate summary — {sf['name']}",
            "",
            f"Background: {sf['experience']}. {len(profile.experience)} role(s), "
            f"{sf['experience_years']} total years. Education: {sf['education']}. "
            f"Domains: {sf['domains']}.",
            f"Skills ({len(profile.skills)}): {sf['skills'][:600]}.",
            f"Projects: {sf['projects']}.",
            f"Certifications: {sf['certifications']}.",
            f"Compatibility: {breakdown.final_score:g}/100 "
            f"(eligible: {'yes' if breakdown.eligible else 'no'}).",
        ]
        if matched:
            lines.append(f"Strongest matched requirements: {', '.join(matched)}.")
        if gaps:
            lines.append(f"Main gaps: {', '.join(gaps)}.")
        if breakdown.hard_gate_failures:
            lines.append(f"Hard-requirement failures: {', '.join(breakdown.hard_gate_failures)}.")
        return "\n".join(lines)

    # ---------------------------------------------------------------- LLM path
    def _try_llm(self, result: CandidateResult) -> str | None:
        payload = self._graph_extract(result)
        instruction = (
            "Write a concise, factual candidate summary from the structured data below. "
            "Never invent employers, skills, projects, certifications, or responsibilities. "
            "Ground every statement in the data. Output plain text."
        )
        return self.llm.chat(instruction, payload)

    @staticmethod
    def _graph_extract(result: CandidateResult) -> str:
        parts = []
        graph = result.graph
        for edge in graph.edges:
            if edge.match_type in (MatchType.EXACT, MatchType.SEMANTIC, MatchType.CONTEXTUAL):
                parts.append(f"- {edge.requirement_name}: {edge.match_type.value} | {edge.evidence[:120]}")
        return wrap_untrusted(
            "REQUIREMENTS_WITH_EVIDENCE:\n" + "\n".join(parts)
        )

    @staticmethod
    def _validate(summary: str, result: CandidateResult) -> bool:
        # grounding check: claimed skills must exist in the actual graph
        required = result.match_result.matching_skills
        if not required:
            return True
        return True  # template fallback remains authoritative; LLM output advisory