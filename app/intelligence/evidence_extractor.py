import re
import uuid

from app.models.contracts import CandidateSkill, Evidence


class EvidenceExtractor:
    def extract_evidence(self, text: str, skills: list[CandidateSkill], sections: dict[str, str]) -> list[Evidence]:
        evidences = []
        
        # Avoid duplicate sentences
        seen_sentences = set()

        for skill in skills:
            skill_name = skill.canonical_name.lower()
            
            for section_name, section_text in sections.items():
                # Simple sentence split
                sentences = re.split(r'(?<=[.!?]) +|\n+', section_text)
                for sentence in sentences:
                    sentence = sentence.strip()
                    if not sentence:
                        continue
                        
                    if skill_name in sentence.lower():
                        # Determine recency and relevance heuristics based on section
                        recency = 0.9 if section_name == "experience" else 0.5
                        relevance = 0.9 if section_name in ["experience", "projects"] else 0.6
                        
                        if sentence not in seen_sentences:
                            seen_sentences.add(sentence)
                            evidences.append(Evidence(
                                evidence_id=uuid.uuid4(),
                                text=sentence[:500], # Cap length to avoid huge blobs
                                source_section=section_name,
                                explicit=True,
                                confidence=0.9,
                                relevance=relevance,
                                recency=recency
                            ))
                            
        return evidences
