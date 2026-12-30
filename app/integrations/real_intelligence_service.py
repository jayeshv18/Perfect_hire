import json
import logging
from typing import Any

from app.ai.local_llm import LocalLLMService
from app.ingestion.document_parser import DocumentParser
from app.ingestion.section_extractor import SectionExtractor
from app.integrations.intelligence_interface import IntelligenceService
from app.models.contracts import (
    CandidateProfile,
    CandidateSkill,
    Evidence,
    JobProfile,
)

logger = logging.getLogger(__name__)

class RealIntelligenceService(IntelligenceService):
    def __init__(self, llm_service: LocalLLMService | None = None) -> None:
        self.parser = DocumentParser()
        self.section_extractor = SectionExtractor()
        self.llm_service = llm_service or LocalLLMService()

    def process_job_document(self, document: Any, *, source: str = "upload") -> JobProfile:
        text = self.parser.parse(document)
        from typing import Literal

        from pydantic import BaseModel
        class ExtractionJobRequirement(BaseModel):
            name: str
            category: Literal['skill', 'experience', 'education', 'responsibility', 'certification', 'domain']
            mandatory: bool
            importance: float

        class ExtractionJobProfile(BaseModel):
            title: str
            domain: str | None
            seniority: str | None
            requirements: list[ExtractionJobRequirement]
            responsibilities: list[str]
            certifications: list[str]
            
        schema = ExtractionJobProfile.model_json_schema()
        
        prompt = f"""Extract the following job details into the requested JSON schema.
CRITICAL INSTRUCTIONS FOR REQUIREMENTS:
1. Extract EVERY specific technology, tool, platform, and programming language as a SEPARATE requirement.
2. Technologies MUST ALWAYS be categorized as 'skill' (e.g., Python, React, AWS, Kubernetes, Docker). Do NOT categorize a technology as 'experience' even if the JD says "Experience with X".
3. 'experience' category is ONLY for general duration requirements (e.g., "5 years total experience").
4. 'education' is for degrees (e.g., "Bachelor's degree in CS").
5. 'responsibility' is for specific job duties.

IMPORTANT: If the job description mentions specific technologies like Python, React, Kubernetes, AWS, or PostgreSQL, you MUST create a separate JobRequirement for EACH of them, and categorize them as 'skill'.

Job Description Text:
{text[:6000]}
"""
        response = self.llm_service.generate(
            prompt, 
            task_profile="EXTRACTION",
            format=schema,
            num_predict=1200
        )
        
        def _map_to_job_profile(extracted_data: dict[str, Any]) -> JobProfile:
            import re

            from app.models.contracts import JobRequirement
            
            tech_formatting = {
                "python": "Python",
                "c++": "C++",
                "java": "Java",
                "react": "React",
                "fastapi": "FastAPI",
                "postgresql": "PostgreSQL",
                "docker": "Docker",
                "kubernetes": "Kubernetes",
                "aws": "AWS",
                "git": "Git",
                "sql": "SQL",
                "javascript": "JavaScript",
                "typescript": "TypeScript",
                "node.js": "Node.js"
            }
            known_tech = set(tech_formatting.keys())
            
            def normalize_skill_name(name: str) -> str:
                name_lower = name.lower()
                for tech, formatted in tech_formatting.items():
                    if re.search(rf"\b{re.escape(tech)}\b", name_lower):
                        return formatted
                return name.strip()
            
            def normalize_semantic(name: str, cat: str) -> str:
                name = name.strip()
                name = name.removesuffix(".")
                    
                if cat == "experience":
                    if " in a professional" in name:
                        name = name.split(" in a professional")[0]
                elif cat == "education":
                    if " or a closely" in name:
                        name = name.split(" or a closely")[0]
                    elif " or closely" in name:
                        name = name.split(" or closely")[0]
                elif cat == "responsibility":
                    if " for high-throughput" in name:
                        name = name.split(" for high-throughput")[0]
                return name.strip()
            
            normalized_reqs: dict[tuple[str, str], JobRequirement] = {}
            for r in extracted_data.get("requirements", []):
                name = r.get("name", "Unknown").strip()
                category = r.get("category", "skill").lower()
                
                # Filter out generic experience headers
                if category == "experience" and name.lower() in {"experience", "work experience", "professional experience"}:
                    continue
                
                # Robust extraction for local LLM: split comma separated skills
                if "," in name and category == "skill":
                    parts = [part.strip() for part in name.split(",")]
                else:
                    parts = [name]

                for p_name in parts:
                    if not p_name: 
                        continue
                        
                    p_cat = category
                    if p_cat == "skill":
                        p_name = normalize_skill_name(p_name)
                    elif p_name.lower() in known_tech:
                        p_cat = "skill"
                        p_name = normalize_skill_name(p_name)
                    else:
                        p_name = normalize_semantic(p_name, p_cat)
                        
                    key = (p_name.lower(), p_cat)
                    is_mandatory = r.get("mandatory", False)
                    importance = r.get("importance", 1.0)
                    
                    if key in normalized_reqs:
                        if is_mandatory:
                            normalized_reqs[key].mandatory = True
                    else:
                        normalized_reqs[key] = JobRequirement(
                            name=p_name,
                            category=p_cat,
                            mandatory=is_mandatory,
                            importance=importance
                        )
            
            # Fallback: Extract known technologies if the LLM completely missed them
            existing_names = {k[0] for k in normalized_reqs}
            for t in known_tech:
                if t not in existing_names and re.search(rf"\b{re.escape(t)}\b", text.lower()):
                        disp = tech_formatting[t]
                        key = (t, "skill")
                        normalized_reqs[key] = JobRequirement(
                            name=disp,
                            category="skill",
                            mandatory=False,
                            importance=1.0
                        )
                        
            reqs = list(normalized_reqs.values())
                
            return JobProfile(
                title=extracted_data.get("title", "Unknown Title"),
                domain=extracted_data.get("domain"),
                seniority=extracted_data.get("seniority"),
                requirements=reqs,
                responsibilities=extracted_data.get("responsibilities", []),
                certifications=extracted_data.get("certifications", [])
            )
        
        try:
            data = self._extract_json(response)
            return _map_to_job_profile(data)
        except Exception as e:  # noqa: BLE001
            # Retry once
            logger.warning(f"First extraction failed for JobProfile: {e}. Retrying.")
            response = self.llm_service.generate(
                prompt, 
                task_profile="EXTRACTION",
                format=schema,
                num_predict=1500
            )
            try:
                data = self._extract_json(response)
                return _map_to_job_profile(data)
            except Exception as e2:
                logger.exception("Failed to parse JobProfile from LLM on retry")
                raise ValueError(f"Failed to generate JobProfile: {e2}")

    def process_resume_document(self, document: Any, *, source: str = "upload") -> CandidateProfile:
        from pydantic import BaseModel, Field
        
        class ExtractionEducation(BaseModel):
            degree: str
            institution: str

        class ExtractionExperience(BaseModel):
            title: str
            company: str

        class ExtractionProject(BaseModel):
            name: str

        class ExtractionCandidateProfile(BaseModel):
            name: str | None
            email: str | None
            phone: str | None
            location: str | None
            education: list[ExtractionEducation]
            experience: list[ExtractionExperience]
            projects: list[ExtractionProject]
            certifications: list[str]
            skills: list[str] = Field(description="Exhaustive list of all technical skills, tools, and practices found in the resume")
            
        class FallbackCandidateProfile(BaseModel):
            name: str | None = None
            email: str | None = None
            phone: str | None = None
            location: str | None = None
            education: list[str] = Field(default_factory=list)
            experience: list[str] = Field(default_factory=list)
            skills: list[str] = Field(default_factory=list)
            
        text = self.parser.parse(document)
        self.section_extractor.extract_sections(text)
        
        schema = ExtractionCandidateProfile.model_json_schema()
        
        prompt = f"""Extract the following candidate details. For skills, provide an exhaustive list of all technical skills, frameworks, tools, methodologies, and domains mentioned anywhere in the resume.
Resume Text:
{text[:6000]}
"""
        response = self.llm_service.generate(
            prompt,
            task_profile="EXTRACTION",
            format=schema
        )
        
        try:
            data = self._extract_json(response)
            
            # Map back to full CandidateProfile
            cp = CandidateProfile(
                name=data.get("name"),
                email=data.get("email"),
                phone=data.get("phone"),
                location=data.get("location"),
                education=data.get("education", []),
                experience=data.get("experience", []),
                projects=data.get("projects", []),
                certifications=[{"name": cert} if isinstance(cert, str) else cert for cert in data.get("certifications", [])],
            )
            
            for s in data.get("skills", []):
                if isinstance(s, dict):
                    # In case LLM still outputs dict somehow
                    name = s.get("name", s.get("canonical_name", ""))
                    if name:
                        cp.skills.append(CandidateSkill(canonical_name=name, confidence=0.5))
                elif isinstance(s, str):
                    if ":" in s:
                        s = s.split(":", 1)[1]
                    for part in s.split(","):
                        cleaned = part.strip()
                        if cleaned:
                            cp.skills.append(CandidateSkill(canonical_name=cleaned, confidence=0.5))
                
            cp.structured_json = cp.model_dump(mode="json")
            return cp
        except Exception as e:  # noqa: BLE001
            # Retry once with fallback schema
            logger.warning(f"candidate_id=unknown stage=candidate_profile_extraction error=malformed_json attempt=1 model={getattr(self.llm_service.provider, 'model', 'unknown')} response_length={len(response)} error_detail={e}")
            fallback_schema = FallbackCandidateProfile.model_json_schema()
            response = self.llm_service.generate(
                prompt,
                task_profile="EXTRACTION",
                format=fallback_schema
            )
            try:
                data = self._extract_json(response)
                cp = CandidateProfile(
                    name=data.get("name"),
                    email=data.get("email"),
                    phone=data.get("phone"),
                    location=data.get("location"),
                    education=[{"info": edu} for edu in data.get("education", [])],
                    experience=[{"info": exp} for exp in data.get("experience", [])],
                )
                for s in data.get("skills", []):
                    if isinstance(s, str):
                        if ":" in s:
                            s = s.split(":", 1)[1]
                        for part in s.split(","):
                            cleaned = part.strip()
                            if cleaned:
                                cp.skills.append(CandidateSkill(canonical_name=cleaned, confidence=0.5))
                    else:
                        cp.skills.append(CandidateSkill(canonical_name=str(s), confidence=0.5))
                cp.structured_json = cp.model_dump(mode="json")
                return cp
            except Exception as e2:  # noqa: BLE001
                logger.error(f"candidate_id=unknown stage=candidate_profile_extraction error=malformed_json attempt=2 model={getattr(self.llm_service.provider, 'model', 'unknown')} response_length={len(response)}")
                raise ValueError(f"Failed to generate CandidateProfile: {e2}")

    def extract_evidence(self, document: Any, *, source: str = "upload") -> list[Evidence]:
        # To be implemented in Phase 5
        return []

    def _extract_json(self, text: str) -> dict[str, Any]:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        text = text.removesuffix("```")
        return dict(json.loads(text.strip()))
