"""Mock interview models."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class QuestionClass(str, Enum):
    CLAIM_VALIDATION = "CLAIM_VALIDATION"
    DEEP_DIVE = "DEEP_DIVE"
    TECHNICAL = "TECHNICAL"
    PROJECT = "PROJECT"
    ROLE_SPECIFIC = "ROLE_SPECIFIC"
    GAP_TEST = "GAP_TEST"
    SITUATIONAL = "SITUATIONAL"
    BEHAVIORAL = "BEHAVIORAL"
    TROUBLESHOOTING = "TROUBLESHOOTING"
    ARCHITECTURE_DESIGN = "ARCHITECTURE_DESIGN"


class InterviewQuestion(BaseModel):
    question_id: str
    question_class: QuestionClass = QuestionClass.TECHNICAL
    topic: str = ""
    question: str = ""
    evidence_ref: str = ""
    requirement_ref: str = ""


class InterviewSet(BaseModel):
    candidate_id: str = ""
    questions: list[InterviewQuestion] = Field(default_factory=list)

    def by_class(self) -> dict[str, list[InterviewQuestion]]:
        out: dict[str, list[InterviewQuestion]] = {}
        for q in self.questions:
            out.setdefault(q.question_class.value, []).append(q)
        return out