import json
import logging
from typing import Any

from app.ai.local_llm import LocalLLMService
from app.models.contracts import CandidateProfile, InterviewQuestion, JobProfile, SkillGap

logger = logging.getLogger(__name__)

class InterviewGenerator:
    def __init__(self, llm_service: LocalLLMService | None = None) -> None:
        self.llm_service = llm_service or LocalLLMService()

    def generate_interview(self, profile: CandidateProfile, job: JobProfile, gaps: list[SkillGap], eligible: bool) -> list[InterviewQuestion]:
        if not eligible:
            return []
            
        gap_reasons = [g.reason for g in gaps[:3]]
        gap_str = ", ".join(gap_reasons) if gap_reasons else "None"
            
        prompt = f"""Generate exactly 3 interview questions for {profile.name} applying for {job.title}.
Candidate gaps: {gap_str}

Output strict JSON:
[
  {{
    "question": "The question text",
    "category": "TECHNICAL or BEHAVIORAL",
    "difficulty": "medium",
    "source": "real-engine",
    "reason": "Why this question is relevant"
  }}
]
"""
        try:
            response = self.llm_service.generate(prompt, task_profile="INTERVIEW")
            data = self._extract_json(response)
            
            questions = []
            for q in data:
                questions.append(InterviewQuestion(
                    question=q.get("question", "Question?"),
                    category=q.get("category", "TECHNICAL"),
                    difficulty=q.get("difficulty", "medium"),
                    source="real-engine",
                    reason=q.get("reason", "")
                ))
            return questions
        except Exception as e:  # noqa: BLE001
            logger.warning(f"Failed to generate mock interview: {e}")
            return []

    def _extract_json(self, text: str) -> Any:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        text = text.removesuffix("```")
        return json.loads(text.strip())
