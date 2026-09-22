"""Requirement & evidence matching service — builds the Evidence Graph."""

from __future__ import annotations

from app.matching.multi_matchers import (
    CertificationMatcher,
    DimensionScore,
    DomainMatcher,
    EducationMatcher,
    ExperienceMatcher,
    ResponsibilityMatcher,
)
from app.matching.semantic_matcher import SemanticMatcher
from app.matching.skills_matcher import SkillMatcher
from app.models.candidate import CandidateProfile
from app.models.evidence import CandidateGraph, MatchEdge, MatchType
from app.models.job import JobProfile, RequirementCategory
from app.models.matching import (
    AdjacentSkillItem,
    MatchedSkillItem,
    MatchResult,
    MissingSkillItem,
    PartialSkillItem,
)
from app.skills.ontology import SkillOntology


class MatchingService:
    def __init__(
        self,
        ontology: SkillOntology | None = None,
        semantic: SemanticMatcher | None = None,
    ) -> None:
        self.ontology = ontology or SkillOntology()
        self.semantic = semantic or SemanticMatcher()
        self.skill_matcher = SkillMatcher(self.ontology, self.semantic)
        self.experience_matcher = ExperienceMatcher()
        self.education_matcher = EducationMatcher()
        self.responsibility_matcher = ResponsibilityMatcher(self.semantic)
        self.domain_matcher = DomainMatcher()
        self.certification_matcher = CertificationMatcher()

    # ------------------------------------------------------------------ public
    def build_graph(self, profile: CandidateProfile, job: JobProfile) -> tuple[CandidateGraph, MatchResult]:
        edges = self._skill_edges(profile, job)
        graph = CandidateGraph(
            candidate_id=profile.candidate_id,
            job_id=job.job_id,
            skills=profile.skills,
            edges=edges,
            education_notes=[e.institution for e in profile.education if e.institution],
        )
        result = self._build_result(profile, job, edges)
        return graph, result

    # ------------------------------------------------------------------ edges
    def _skill_edges(self, profile: CandidateProfile, job: JobProfile) -> list[MatchEdge]:
        edges: list[MatchEdge] = []
        requirements = [
            r for r in job.all_requirements()
            if r.category in (RequirementCategory.SKILL, RequirementCategory.CERTIFICATION)
        ]
        # dedupe by (name, priority)
        seen: set[tuple[str, str]] = set()
        for req in requirements:
            key = (req.name, req.priority.value)
            if key in seen:
                continue
            seen.add(key)
            if req.category == RequirementCategory.SKILL:
                edges.append(self.skill_matcher.match(profile, req))
            else:
                edges.append(self._cert_edge(profile, req))
        return edges

    @staticmethod
    def _cert_edge(profile: CandidateProfile, requirement) -> MatchEdge:
        base = dict(
            requirement_id=requirement.requirement_id,
            requirement_name=requirement.name,
            candidate_id=profile.candidate_id,
            category=requirement.category.value,
            requirement_importance=requirement.importance,
            requirement_priority=requirement.priority.value,
        )
        held = " ".join((c.name + " " + c.issuer) for c in profile.certifications).lower()
        needle = requirement.name.lower().replace("certified", "").replace("certification", "").strip()
        if needle and needle[:5] in held:
            cert = next((c for c in profile.certifications if c.name), None)
            return MatchEdge(
                **base,
                match_type=MatchType.EXACT,
                evidence_strength=0.9,
                confidence=0.85,
                explicit=True,
                recency=0.8,
                relevance=1.0,
                evidence=f"{cert.name}{' - ' + cert.issuer if cert and cert.issuer else ''}" if cert else "certification held",
                source_section="CERTIFICATION",
                context_weight=0.7,
            )
        return MatchEdge(
            **base, match_type=MatchType.MISSING, evidence_strength=0.0, confidence=0.95
        )

    # ------------------------------------------------------------------ result
    def _build_result(
        self, profile: CandidateProfile, job: JobProfile, edges: list[MatchEdge]
    ) -> MatchResult:
        result = MatchResult(
            candidate_id=profile.candidate_id,
            evidence_graph_ref=f"graph://{job.job_id}/{profile.candidate_id}",
        )

        for edge in edges:
            if edge.semantic_similarity > 0:
                result.semantic_mean += edge.semantic_similarity
            if edge.lexical_similarity > 0:
                result.lexical_mean += edge.lexical_similarity

            if edge.match_type in (MatchType.EXACT, MatchType.SYNONYM, MatchType.SEMANTIC, MatchType.CONTEXTUAL):
                result.matching_skills.append(
                    MatchedSkillItem(
                        requirement_id=edge.requirement_id,
                        skill=edge.requirement_name,
                        match_type=edge.match_type,
                        evidence=edge.evidence,
                        source_section=edge.source_section,
                        strength=edge.evidence_strength,
                    )
                )
            elif edge.match_type == MatchType.PARTIAL:
                result.partial_skills.append(
                    PartialSkillItem(
                        requirement_id=edge.requirement_id,
                        skill=edge.requirement_name,
                        evidence=edge.evidence,
                        gap_description=f"Partial or weak evidence (strength {edge.evidence_strength:.2f})",
                    )
                )
            elif edge.match_type == MatchType.ADJACENT:
                result.adjacent_skills.append(
                    AdjacentSkillItem(
                        requirement_id=edge.requirement_id,
                        skill=edge.requirement_name,
                        adjacent_via=edge.skill_canonical,
                        candidate_skill=edge.skill_canonical or "",
                        evidence=edge.evidence,
                    )
                )
            elif edge.match_type == MatchType.MISSING:
                result.missing_skills.append(
                    MissingSkillItem(
                        requirement_id=edge.requirement_id,
                        skill=edge.requirement_name,
                        priority=edge.requirement_priority,
                        importance=edge.requirement_importance,
                        reason="No direct evidence found",
                    )
                )

        n_edges = len(edges)
        if n_edges:
            result.semantic_mean = round(result.semantic_mean / n_edges, 4)
            result.lexical_mean = round(result.lexical_mean / n_edges, 4)
        return result

    # --- dimension scores consumed by scoring service ------------------------
    def dimensions(self, profile: CandidateProfile, job: JobProfile) -> dict[str, DimensionScore]:
        return {
            "experience": self.experience_matcher.score(profile, job),
            "education": self.education_matcher.score(profile, job),
            "responsibility": self.responsibility_matcher.score(profile, job),
            "domain": self.domain_matcher.score(profile, job),
            "certification": self.certification_matcher.score(profile, job),
        }