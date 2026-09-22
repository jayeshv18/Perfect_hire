"""Evidence-driven mock interview generation (eligible candidates only)."""

from __future__ import annotations

from app.config import thresholds as thresholds_cfg
from app.eligibility.eligibility_engine import EligibilityEngine
from app.interview.topic_planner import InterviewTopic, InterviewTopicPlanner
from app.interview.validator import QuestionValidator
from app.models.batch import CandidateResult
from app.models.interview import InterviewQuestion, InterviewSet, QuestionClass
from app.nlp.llm_client import LLMClient


class MockInterviewEngine:
    def __init__(
        self,
        planner: InterviewTopicPlanner | None = None,
        llm: LLMClient | None = None,
        max_questions: int = 10,
    ) -> None:
        self.planner = planner or InterviewTopicPlanner()
        self.llm = llm or LLMClient()
        self.validator = QuestionValidator()
        self.max_questions = max_questions
        self.threshold = float(thresholds_cfg()["eligibility_threshold"])

    def generate(self, result: CandidateResult) -> InterviewSet | None:
        breakdown = result.score_breakdown
        eligibility = EligibilityEngine().evaluate(breakdown)
        if not eligibility.eligible:
            return None  # hard gate: interview only when eligible

        topics = self.planner.plan(result, max_topics=max(self.max_questions, 12))
        topics = self._quota_balanced(topics)

        if self.llm.available:
            questions = self._generate_with_llm(result, topics)
            if questions:
                return self.validator.validate(questions, result)

        questions = [self._template_question(t, result, i) for i, t in enumerate(topics)]
        valid = self.validator.validate(questions, result)
        return InterviewSet(candidate_id=result.candidate_id, questions=valid[: self.max_questions])

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def _template_question(topic: InterviewTopic, result: CandidateResult, idx: int) -> InterviewQuestion:
        name = topic.label
        ref = topic.evidence_ref
        if topic.question_class == QuestionClass.DEEP_DIVE:
            text = (
                f"Your resume shows strong evidence for {name}: \"{ref}\". "
                f"Walk me through that work in detail — the context, your specific role, "
                f"the trade-offs you weighed, and the result you achieved."
            )
        elif topic.question_class == QuestionClass.CLAIM_VALIDATION:
            text = (
                f"Your resume mentions {name}" + (f" ({ref})" if ref else "") +
                ". Give me a concrete example where you applied it, including what you built, "
                "how you debugged it, and how you validated it worked."
            )
        elif topic.question_class == QuestionClass.GAP_TEST:
            text = (
                f"This role requires {name}, which is not directly evidenced in your resume. "
                f"How would you approach acquiring and demonstrating that capability quickly, "
                f"and what adjacent experience would you leverage?"
            )
        elif topic.question_class == QuestionClass.TECHNICAL:
            text = (
                f"This role explicitly requires {name}" + (f" ({ref})" if ref else "") +
                ". Describe how you would apply it end-to-end in this job's context — "
                "the setup you'd put in place, the edge cases you'd watch for, and how "
                "you'd measure success."
            )
        elif topic.question_class == QuestionClass.PROJECT:
            text = (
                f"Walk me through the {name} project on your resume: the problem, the "
                f"architecture decisions you made, the technologies involved, and the "
                f"measurable outcome referenced here: \"{ref}\"."
            )
        elif topic.question_class == QuestionClass.ROLE_SPECIFIC:
            text = (
                f"This role asks specifically for {name}. Walk me through how your prior "
                f"experience prepares you to deliver on exactly that responsibility."
            )
        elif topic.question_class == QuestionClass.BEHAVIORAL:
            text = (
                f"On your resume you describe: \"{ref}\". Take me through 'before, during, "
                f"after' — what was at stake, the action you took, and the measurable result."
            )
        elif topic.question_class == QuestionClass.SITUATIONAL:
            text = (
                f"Picture yourself handling {name} in this role with minimal supervision. "
                f"Describe the situation you'd expect, the plan you'd follow, and the "
                f"outcome you'd target."
            )
        elif topic.question_class == QuestionClass.ARCHITECTURE_DESIGN:
            text = (
                f"Design a solution where {name} is the centerpiece. Take me through the "
                f"architecture, trade-offs, scaling behavior, and failure handling."
            )
        elif topic.question_class == QuestionClass.TROUBLESHOOTING:
            text = (
                f"An incident has just surfaced in an area related to {name} ({ref}). "
                f"Walk me through your debugging approach from the first symptom to a "
                f"verified fix."
            )
        else:
            text = f"Tell me about your experience relevant to {name}."
        return InterviewQuestion(
            question_id=f"Q-{idx+1:03d}",
            question_class=topic.question_class,
            topic=name,
            question=text,
            evidence_ref=topic.evidence_ref,
            requirement_ref=topic.requirement_ref,
        )

    def _generate_with_llm(self, result: CandidateResult, topics: list[InterviewTopic]) -> list[InterviewQuestion] | None:
        from app.security.prompt_safety import wrap_untrusted

        lines = [
            f"- {t.question_class.value}: {t.label} | evidence: {t.evidence_ref}"
            for t in topics
        ]
        instruction = (
            "Generate role-specific mock interview questions. One question per topic line. "
            "Each question must reference only capabilities and projects actually present in "
            "the evidence. Never claim the candidate has a skill they lack. Respond with JSON "
            'array: [{"topic": ..., "question": ...}].'
        )
        raw = self.llm.chat(instruction, wrap_untrusted("\n".join(lines)))
        if not raw:
            return None
        import json
        import re

        m = re.search(r"\[.*\]", raw, re.DOTALL)
        if not m:
            return None
        try:
            items = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
        questions = []
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            t = topics[i] if i < len(topics) else None
            questions.append(
                InterviewQuestion(
                    question_id=f"Q-{i+1:03d}",
                    question_class=t.question_class if t else QuestionClass.TECHNICAL,
                    topic=str(item.get("topic", "") or (t.label if t else "")),
                    question=str(item.get("question", "")),
                    evidence_ref=t.evidence_ref if t else "",
                    requirement_ref=t.requirement_ref if t else "",
                )
            )
        return questions

    def _quota_balanced(self, topics: list[InterviewTopic]) -> list[InterviewTopic]:
        """Round-robin across classes, guaranteeing coverage of the core
        interview categories (technical / resume-project / job-specific /
        behavioral) while capping the total at max_questions."""
        buckets: dict[QuestionClass, list[InterviewTopic]] = {}
        for t in topics:
            buckets.setdefault(t.question_class, []).append(t)
        order = [
            QuestionClass.DEEP_DIVE,
            QuestionClass.TECHNICAL,
            QuestionClass.CLAIM_VALIDATION,
            QuestionClass.GAP_TEST,
            QuestionClass.BEHAVIORAL,
            QuestionClass.PROJECT,
            QuestionClass.ROLE_SPECIFIC,
            QuestionClass.SITUATIONAL,
            QuestionClass.ARCHITECTURE_DESIGN,
            QuestionClass.TROUBLESHOOTING,
        ]
        picked: list[InterviewTopic] = []
        used_labels: set[str] = set()

        def take(cls: QuestionClass) -> bool:
            if len(picked) >= self.max_questions:
                return False
            while buckets.get(cls):
                t = buckets[cls].pop(0)
                label = t.label.lower()
                if label in used_labels:
                    continue
                picked.append(t)
                used_labels.add(label)
                return True
            return False

        for cls in order:
            take(cls)
        for cls in order:
            while take(cls):
                pass
        return picked