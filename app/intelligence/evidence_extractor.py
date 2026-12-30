import re
import uuid

from app.models.contracts import CandidateSkill, Evidence


class EvidenceExtractor:
    def extract_evidence(self, text: str, skills: list[CandidateSkill], sections: dict[str, str]) -> list[Evidence]:
        evidences = []
        
        # Avoid duplicate sentences
        seen_sentences = set()

        for skill in skills:
            skill_name = skill.canonical_name.lower().strip()
            if not skill_name:
                continue
            
            re.compile(rf'\b{re.escape(skill_name)}\b', re.IGNORECASE)
            # Some aliases for better matching e.g. background workers -> background worker
            aliases = [skill_name]
            if skill_name.endswith('s'):
                aliases.append(skill_name[:-1])
            if '_' in skill_name:
                aliases.append(skill_name.replace('_', ' '))
                
            alias_patterns = [re.compile(rf'\b{re.escape(a)}\b', re.IGNORECASE) for a in aliases]
            
            for section_name, section_text in sections.items():
                # Simple sentence split
                sentences = re.split(r'(?<=[.!?]) +|\n+', section_text)
                for sentence in sentences:
                    sentence = sentence.strip()
                    if not sentence:
                        continue
                        
                    matched = any(p.search(sentence) for p in alias_patterns)
                    
                    if matched:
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
