"""Question validation — ensures every generated question is graph-grounded."""

from __future__ import annotations

from app.models.batch import CandidateResult
from app.models.interview import InterviewQuestion


class QuestionValidator:
    def validate(
        self, questions: list[InterviewQuestion], result: CandidateResult
    ) -> list[InterviewQuestion]:
        valid_tokens = self._valid_topics(result)
        valid = []
        for q in questions:
            if not q.question or len(q.question) < 25:
                continue
            if not self._grounded(q, valid_tokens):
                continue
            valid.append(q)
        return valid

    @staticmethod
    def _valid_topics(result: CandidateResult) -> set[str]:
        topics: set[str] = set()
        for item in result.match_result.matching_skills:
            topics.add(item.skill.lower())
        for item in result.match_result.partial_skills:
            topics.add(item.skill.lower())
        for item in result.match_result.missing_skills:
            topics.add(item.skill.lower())
        for item in result.match_result.adjacent_skills:
            topics.add(item.skill.lower())
        if result.graph:
            for edge in result.graph.edges:
                if not edge.hypothetical:
                    topics.add(edge.requirement_name.lower())
        return topics

    @staticmethod
    def _grounded(q: InterviewQuestion, valid_tokens: set[str]) -> bool:
        if q.evidence_ref:
            return True  # carries explicit evidence reference
        return q.topic.lower() in valid_tokens