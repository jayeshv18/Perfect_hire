import copy

from app.intelligence.scorer import ScoringEngine
from app.models.contracts import (
    CounterfactualResult,
    JobProfile,
    MatchType,
    RequirementMatch,
)


class CounterfactualEngine:
    def __init__(self, scorer: ScoringEngine, threshold: float = 60.0):
        self.scorer = scorer
        self.threshold = threshold

    def simulate(self, job: JobProfile, current_matches: list[RequirementMatch], current_score: float, has_hard_failures: bool) -> CounterfactualResult | None:
        distance_to_threshold = self.threshold - current_score
        
        # Counterfactual SHOULD RUN IF:
        # A. candidate has a hard mandatory requirement failure
        # OR
        # B. candidate is below the numeric threshold but within 15 points of it
        if not (has_hard_failures or (0 < distance_to_threshold <= 15.0)):
            return None
            
        highest_impact_skill = None
        best_simulated_score = current_score
        
        req_dict = {r.requirement_id: r for r in job.requirements}
        
        # Identify missing or weak matches
        candidates_for_improvement = []
        for match in current_matches:
            if match.similarity < 0.8:
                req = req_dict.get(match.requirement_id)
                if req:
                    candidates_for_improvement.append((req, match))

        # Sort by importance and mandatory flag
        candidates_for_improvement.sort(key=lambda x: (x[0].mandatory, x[0].importance), reverse=True)

        # Simulate what happens if the top missing skill was a perfect match
        if candidates_for_improvement:
            top_req, top_match = candidates_for_improvement[0]
            simulated_matches = copy.deepcopy(current_matches)
            
            # Find and replace the match
            for i, sm in enumerate(simulated_matches):
                if sm.requirement_id == top_match.requirement_id:
                    sm.similarity = 1.0
                    sm.match_type = MatchType.EXACT.value
                    sm.evidence_strength = 1.0
                    sm.confidence = 1.0
                    break
                    
            simulated_breakdown = self.scorer.score(job, simulated_matches)
            best_simulated_score = simulated_breakdown.final_score
            highest_impact_skill = top_req.name

        return CounterfactualResult(
            current_score=current_score,
            distance_to_threshold=max(0.0, self.threshold - current_score),
            highest_impact_skills=[highest_impact_skill] if highest_impact_skill else [],
            projected_score_changes=[{"skill": highest_impact_skill, "delta": best_simulated_score - current_score}] if highest_impact_skill else [],
            minimum_simulated_path=[f"Acquire strong proficiency in {highest_impact_skill}"] if highest_impact_skill else [],
            is_projected_only=True
        )
