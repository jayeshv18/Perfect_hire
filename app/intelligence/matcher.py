import uuid

from app.ai.embeddings import EmbeddingService
from app.intelligence.evidence_graph import EvidenceGraph
from app.models.contracts import (
    CandidateProfile,
    JobRequirement,
    MatchType,
    RequirementMatch,
)


class MatchingEngine:
    def __init__(self, embedding_service: EmbeddingService | None = None):
        self.embedding_service = embedding_service or EmbeddingService()

    def match(self, job_req: JobRequirement, candidate: CandidateProfile, graph: EvidenceGraph, batch_id: uuid.UUID) -> RequirementMatch:
        req_name = job_req.normalized_skill or job_req.name
        req_name_lower = req_name.lower()

        exact_match = None
        for skill in candidate.skills:
            if skill.canonical_name.lower() == req_name_lower:
                exact_match = skill
                break
        
        match_type = MatchType.MISSING
        similarity = 0.0
        confidence = 0.0
        best_skill_text = ""
        
        if exact_match:
            match_type = MatchType.EXACT
            similarity = 1.0
            confidence = exact_match.confidence
            best_skill_text = exact_match.canonical_name
        else:
            best_sim = 0.0
            best_skill = None
            for skill in candidate.skills:
                sim = self.embedding_service.similarity(req_name_lower, skill.canonical_name.lower())
                if sim > best_sim:
                    best_sim = sim
                    best_skill = skill
            
            if best_sim > 0.85:
                match_type = MatchType.SEMANTIC
                similarity = best_sim
                best_skill_text = best_skill.canonical_name if best_skill else ""
                confidence = best_skill.confidence if best_skill else 0.0
            elif best_sim > 0.7:
                match_type = MatchType.ADJACENT
                similarity = best_sim
                best_skill_text = best_skill.canonical_name if best_skill else ""
                confidence = best_skill.confidence if best_skill else 0.0
            elif best_sim > 0.5:
                match_type = MatchType.PARTIAL
                similarity = best_sim
                best_skill_text = best_skill.canonical_name if best_skill else ""
                confidence = best_skill.confidence if best_skill else 0.0

        evidences = graph.get_evidence_for_skill(best_skill_text) if best_skill_text else []
        evidence_strength = 0.0
        evidence_text = ""
        relevance = 0.0

        if evidences:
            evidence_strength = min(1.0, len(evidences) * 0.25)
            best_ev = max(evidences, key=lambda e: e.confidence * e.relevance * e.recency)
            evidence_text = best_ev.text
            relevance = best_ev.relevance
        else:
            # Evidence Graph is authoritative. No evidence means it's missing.
            match_type = MatchType.MISSING
        
        if match_type == MatchType.MISSING:
            similarity = 0.0
            evidence_strength = 0.0

        return RequirementMatch(
            requirement_id=job_req.requirement_id,
            candidate_id=candidate.candidate_id,
            batch_id=batch_id,
            match_type=match_type.value,
            similarity=similarity,
            evidence_strength=evidence_strength,
            confidence=confidence,
            evidence_text=evidence_text or None,
            relevance=relevance
        )
