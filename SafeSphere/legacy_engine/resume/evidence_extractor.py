"""Evidence extraction — scores the evidence behind every skill claim."""

from __future__ import annotations

from app.models.candidate import CandidateProfile
from app.models.evidence import SkillClaim
from app.scoring.evidence_scoring import best_claim_strength


class EvidenceExtractor:
    """Assigns computed evidence strength to each extracted skill claim."""

    def enrich(self, profile: CandidateProfile) -> CandidateProfile:
        for claim in profile.skills:
            claim.best_strength = best_claim_strength(claim)
        return profile

    @staticmethod
    def best_evidence_text(claim: SkillClaim) -> str:
        best = claim.best_evidence()
        return best.evidence_text if best else ""