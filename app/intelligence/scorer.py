from typing import Any, ClassVar

from app.models.contracts import JobProfile, MatchType, RequirementMatch, ScoreBreakdown


class ScoringEngine:
    WEIGHTS: ClassVar[dict[str, float]] = {
        "skill": 35.0,
        "experience": 20.0,
        "responsibility": 15.0,
        "education": 10.0,
        "domain": 10.0,
        "semantic": 5.0,
        "certification": 3.0,
        "preferred": 2.0
    }

    def score(self, job: JobProfile, matches: list[RequirementMatch]) -> ScoreBreakdown:
        mandatory_matches = []
        preferred_matches = []
        
        req_dict = {r.requirement_id: r for r in job.requirements}
        
        for m in matches:
            req = req_dict.get(m.requirement_id)
            if not req: continue
            if req.mandatory:
                mandatory_matches.append((req, m))
            else:
                preferred_matches.append((req, m))
                
        skill_score = self._compute_component_score(mandatory_matches, "skill")
        experience_score = self._compute_component_score(mandatory_matches, "experience")
        education_score = self._compute_component_score(mandatory_matches, "education")
        responsibility_score = self._compute_component_score(mandatory_matches, "responsibility")
        domain_score = self._compute_component_score(mandatory_matches, "domain")
        certification_score = self._compute_component_score(mandatory_matches, "certification")
        semantic_score = self._compute_component_score(mandatory_matches, "semantic")
        preferred_score = self._compute_component_score(preferred_matches, None)

        scores_and_weights = [
            (skill_score, self.WEIGHTS["skill"]),
            (experience_score, self.WEIGHTS["experience"]),
            (responsibility_score, self.WEIGHTS["responsibility"]),
            (education_score, self.WEIGHTS["education"]),
            (domain_score, self.WEIGHTS["domain"]),
            (semantic_score, self.WEIGHTS["semantic"]),
            (certification_score, self.WEIGHTS["certification"]),
            (preferred_score, self.WEIGHTS["preferred"]),
        ]

        achieved = 0.0
        total_applicable_weight = 0.0

        for score_val, weight in scores_and_weights:
            if score_val is not None:
                achieved += score_val * weight
                total_applicable_weight += weight

        final_score = (achieved / total_applicable_weight) if total_applicable_weight > 0 else 0.0

        return ScoreBreakdown(
            skill_score=skill_score,
            experience_score=experience_score,
            education_score=education_score,
            responsibility_score=responsibility_score,
            domain_score=domain_score,
            certification_score=certification_score,
            semantic_score=semantic_score,
            preferred_score=preferred_score,
            final_score=final_score
        )
        
    def _compute_component_score(self, matches: list[tuple[Any, Any]], category_filter: str | None) -> float | None:
        filtered = [m for r, m in matches if category_filter is None or r.category.lower() == category_filter]
        if not filtered:
            return None
            
        total_weight = 0.0
        achieved = 0.0
        
        for req, match in matches:
            if category_filter and req.category.lower() != category_filter:
                continue
                
            weight = req.importance
            total_weight += weight
            
            match_value = match.similarity
            
            # Simple confidence/evidence multiplier
            evidence_multiplier = match.evidence_strength if match.evidence_strength > 0 else 0.5
            if match.match_type == MatchType.EXACT:
                match_value = 1.0
            
            score_for_req = match_value * max(0.1, match.confidence) * evidence_multiplier
                
            achieved += score_for_req * weight
            
        return (achieved / total_weight) * 100.0 if total_weight > 0 else None
