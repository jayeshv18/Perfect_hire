import json
import logging
from typing import Any

from app.ai.local_llm import LocalLLMService
from app.ingestion.document_parser import DocumentParser
from app.ingestion.section_extractor import SectionExtractor
from app.integrations.intelligence_interface import IntelligenceService
from app.models.contracts import (
    CandidateProfile,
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
        
        schema = JobProfile.model_json_schema()
        
        prompt = f"""Extract the following job details.
Job Description Text:
{text[:6000]}
"""
        response = self.llm_service.generate(
            prompt, 
            task_profile="EXTRACTION",
            format=schema,
            num_predict=1200
        )
        
        try:
            data = self._extract_json(response)
            return JobProfile(**data)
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
                return JobProfile(**data)
            except Exception as e2:
                logger.exception("Failed to parse JobProfile from LLM on retry")
                raise ValueError(f"Failed to generate JobProfile: {e2}\nResponse: {response}")

    def process_resume_document(self, document: Any, *, source: str = "upload") -> CandidateProfile:
        text = self.parser.parse(document)
        self.section_extractor.extract_sections(text)
        
        schema = CandidateProfile.model_json_schema()
        
        prompt = f"""Extract the following candidate details.
Resume Text:
{text[:6000]}
"""
        response = self.llm_service.generate(
            prompt,
            task_profile="EXTRACTION",
            format=schema,
            num_predict=1500
        )
        
        try:
            data = self._extract_json(response)
            return CandidateProfile(**data)
        except Exception as e:  # noqa: BLE001
            # Retry once
            logger.warning(f"First extraction failed for CandidateProfile: {e}. Retrying.")
            response = self.llm_service.generate(
                prompt,
                task_profile="EXTRACTION",
                format=schema,
                num_predict=2000
            )
            try:
                data = self._extract_json(response)
                return CandidateProfile(**data)
            except Exception as e2:
                logger.exception("Failed to parse CandidateProfile from LLM on retry")
                raise ValueError(f"Failed to generate CandidateProfile: {e2}\nResponse: {response}")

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
