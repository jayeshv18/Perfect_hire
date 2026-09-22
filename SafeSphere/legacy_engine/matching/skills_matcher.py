"""Skill requirement matching — builds MatchEdges in the Evidence Graph.

Match type policy (evidence-strength based, deterministic):
  ES >= 0.75 AND explicit        -> EXACT (SYNONYM when the candidate claimed
                                    via an alias only, e.g. "golang" for "Go")
  ES >= 0.55                     -> CONTEXTUAL
  ES >= 0.35                     -> WEAK
  otherwise (claim exists)       -> PARTIAL
  related-skill transfer         -> ADJACENT (never promoted)
  nothing found                  -> MISSING
"""

from __future__ import annotations

import re

from app.models.candidate import CandidateProfile
from app.models.evidence import MatchEdge, MatchType, SkillClaim
from app.models.job import Requirement
from app.nlp.embeddings import lexical_similarity
from app.scoring.evidence_scoring import recency_factor
from app.skills.ontology import SkillOntology

_EXACT_ES = 0.75
_CONTEXT_ES = 0.55
_WEAK_ES = 0.35
_ADJACENT_DISCOUNT = 0.5
_SEMANTIC_ES_CAP = 0.7


class SkillMatcher:
    def __init__(self, ontology: SkillOntology, semantic=None) -> None:
        self.ontology = ontology
        if semantic is None:
            from app.matching.semantic_matcher import SemanticMatcher

            semantic = SemanticMatcher()
        self.semantic = semantic

    def match(self, profile: CandidateProfile, requirement: Requirement) -> MatchEdge:
        base = dict(
            requirement_id=requirement.requirement_id,
            requirement_name=requirement.name,
            candidate_id=profile.candidate_id,
            requirement_importance=requirement.importance,
            requirement_priority=requirement.priority.value,
        )

        # 1) direct canonical claim
        claim = self._find_claim(profile, requirement.name)
        if claim is not None:
            edge = self._from_claim(claim, requirement, base)
            semantic_sim, lexical_sim = self._similarity(requirement, edge.evidence)
            edge.semantic_similarity = semantic_sim
            edge.lexical_similarity = lexical_sim
            return edge

        # 2) related-skill transfer (Docker -> Kubernetes stays ADJACENT)
        related = self._find_related(profile, requirement.name)
        if related:
            es = related["claim"].best_strength * _ADJACENT_DISCOUNT
            best = related["claim"].best_evidence()
            semantic_sim = self._similarity(requirement, best.evidence_text if best else "")[0]
            return MatchEdge(
                **base,
                match_type=MatchType.ADJACENT,
                semantic_similarity=semantic_sim,
                evidence_strength=max(0.0, min(1.0, es)),
                confidence=max(0.3, (best.confidence if best else 0.5) * _ADJACENT_DISCOUNT),
                explicit=best.explicit if best else False,
                recency=recency_factor(best.recency_years) if best else 0.5,
                duration_years=best.duration_years if best else 0.0,
                relevance=(best.relevance if best else 0.8) * _ADJACENT_DISCOUNT,
                evidence=best.evidence_text if best else f"Related: {related['claim'].canonical_skill}",
                source_section=best.source_section.value if best else "OTHER",
                context_weight=(best.context_weight if best else 0.3),
                skill_canonical=related["claim"].canonical_skill,
            )

        # 3) semantic fallback over the whole resume before declaring MISSING
        sim, evidence_text = self._semantic_requirement_vs_resume(profile, requirement)
        if sim >= 0.70:
            return MatchEdge(
                **base,
                match_type=MatchType.SEMANTIC,
                semantic_similarity=sim,
                evidence_strength=min(_SEMANTIC_ES_CAP, sim * 0.8),
                confidence=0.6,
                explicit=True,
                recency=0.7,
                relevance=0.8,
                evidence=evidence_text,
                source_section="OTHER",
                context_weight=0.6,
            )

        # 4) MISSING
        return MatchEdge(
            **base,
            match_type=MatchType.MISSING,
            evidence_strength=0.0,
            confidence=0.95,  # high confidence it is genuinely absent
        )

    # ------------------------------------------------------------------ helpers
    def _find_claim(self, profile: CandidateProfile, canonical: str) -> SkillClaim | None:
        for claim in profile.skills:
            if claim.canonical_skill == canonical:
                return claim
        return None

    def _find_related(
        self, profile: CandidateProfile, canonical: str
    ) -> dict | None:
        best: dict | None = None
        for claim in profile.skills:
            if self.ontology.is_related_to(canonical, claim.canonical_skill):
                if best is None or claim.best_strength > best["claim"].best_strength:
                    best = {"claim": claim, "relates": claim.canonical_skill}
        return best

    def _from_claim(self, claim: SkillClaim, requirement: Requirement, base: dict) -> MatchEdge:
        es = claim.best_strength
        best = claim.best_evidence()
        if best is None:
            return MatchEdge(**base, match_type=MatchType.PARTIAL, evidence_strength=0.3)

        if es >= _EXACT_ES and best.explicit:
            match_type = MatchType.EXACT
        elif es >= _EXACT_ES:
            match_type = MatchType.CONTEXTUAL
        elif es >= _CONTEXT_ES:
            match_type = MatchType.CONTEXTUAL
        elif es >= _WEAK_ES:
            match_type = MatchType.WEAK
        else:
            match_type = MatchType.PARTIAL

        # strong claim expressed only via an alias (e.g. "golang" for "Go")
        if match_type in (MatchType.EXACT, MatchType.CONTEXTUAL) and self._via_synonym(
            claim, requirement.name
        ):
            match_type = MatchType.SYNONYM

        return MatchEdge(
            **base,
            match_type=match_type,
            evidence_strength=es,
            confidence=best.confidence,
            explicit=best.explicit,
            recency=recency_factor(best.recency_years),
            duration_years=best.duration_years,
            relevance=best.relevance,
            evidence=best.evidence_text,
            source_section=best.source_section.value,
            context_weight=best.context_weight,
            skill_canonical=claim.canonical_skill,
        )

    def _via_synonym(self, claim: SkillClaim, canonical: str) -> bool:
        """True when the candidate's best evidence uses an alias of the
        requirement but never the canonical name itself (a real synonym claim,
        e.g. "golang" for "Go", "amazon web services" for "AWS")."""
        best = claim.best_evidence()
        text = (best.evidence_text if best else "").strip()
        if not text or len(text) < 3:
            return False
        if self._contains_token(text, canonical):
            return False
        for alias in self.ontology.aliases_for(canonical):
            a = alias.strip().lower()
            if not a or a == canonical.strip().lower() or len(a) < 2:
                continue
            if self._contains_token(text, a):
                return True
        return False

    @staticmethod
    def _contains_token(text: str, word: str) -> bool:
        pattern = r"(?<![a-z0-9])" + re.escape(word.strip().lower()) + r"(?![a-z0-9])"
        return re.search(pattern, text.lower()) is not None

    def _similarity(self, requirement: Requirement, evidence_text: str) -> tuple[float, float]:
        if not evidence_text:
            return 0.0, 0.0
        a = requirement.evidence_text or requirement.name
        sem = self.semantic.score(a, evidence_text)
        lex = lexical_similarity(a, evidence_text)
        return round(float(sem), 4), round(float(lex), 4)

    def _semantic_requirement_vs_resume(
        self, profile: CandidateProfile, requirement: Requirement
    ) -> tuple[float, str]:
        corpus = self._resume_corpus(profile)
        a = requirement.evidence_text or requirement.name
        best_sim, best_text = 0.0, ""
        for sentence in corpus:
            sim = self.semantic.score(a, sentence)
            if sim > best_sim:
                best_sim, best_text = sim, sentence
        return best_sim, best_text

    @staticmethod
    def _resume_corpus(profile: CandidateProfile) -> list[str]:
        sentences: list[str] = []
        for exp in profile.experience:
            sentences += [r for r in exp.responsibilities if len(r.split()) >= 4]
        for proj in profile.projects:
            if proj.description:
                sentences.append(proj.description)
        return sentences[:60]