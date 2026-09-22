from typing import Any

from app.models.contracts import CandidateProfile, Evidence, JobProfile


class EvidenceGraph:
    """The Evidence Graph is the central data structure that maps extracted skills to their evidence."""
    
    def __init__(self, candidate: CandidateProfile, job: JobProfile, evidences: list[Evidence]):
        self.candidate = candidate
        self.job = job
        self.evidences = evidences
        self.skill_evidence_map: dict[str, list[Evidence]] = self._map_evidence()

    def _map_evidence(self) -> dict[str, list[Evidence]]:
        # Map canonical skill names (lowercased) to a list of Evidence items
        mapping: dict[str, list[Evidence]] = {skill.canonical_name.lower(): [] for skill in self.candidate.skills}
        for ev in self.evidences:
            for skill in self.candidate.skills:
                if skill.canonical_name.lower() in ev.text.lower() and ev not in mapping[skill.canonical_name.lower()]:
                        mapping[skill.canonical_name.lower()].append(ev)
        return mapping
    
    def get_candidate_skill(self, skill_name: str) -> Any | None:
        skill_name = skill_name.lower()
        for skill in self.candidate.skills:
            if skill.canonical_name.lower() == skill_name:
                return skill
        return None

    def get_evidence_for_skill(self, skill_name: str) -> list[Evidence]:
        return self.skill_evidence_map.get(skill_name.lower(), [])
