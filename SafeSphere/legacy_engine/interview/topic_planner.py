"""Interview topic planner — derives topics from the Evidence Graph."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.batch import CandidateResult
from app.models.evidence import MatchType
from app.models.interview import QuestionClass
from app.models.job import RequirementCategory


@dataclass
class InterviewTopic:
    question_class: QuestionClass
    label: str
    evidence_ref: str = ""
    requirement_ref: str = ""


class InterviewTopicPlanner:
    def plan(self, result: CandidateResult, max_topics: int = 14) -> list[InterviewTopic]:
        topics: list[InterviewTopic] = []
        seen: set[str] = set()

        # 1) strong evidence -> DEEP_DIVE
        for item in result.match_result.matching_skills:
            if len(topics) >= max_topics:
                break
            if item.match_type in (MatchType.EXACT, MatchType.SEMANTIC, MatchType.CONTEXTUAL) and item.strength >= 0.55:
                key = f"deep-{item.skill}"
                if key in seen or not item.evidence:
                    continue
                seen.add(key)
                topics.append(
                    InterviewTopic(
                        question_class=QuestionClass.DEEP_DIVE,
                        label=item.skill,
                        evidence_ref=item.evidence[:140],
                        requirement_ref=item.requirement_id,
                    )
                )

        # 2) weak claims -> CLAIM_VALIDATION
        for item in result.match_result.partial_skills + [
            s for s in result.match_result.adjacent_skills
        ]:
            if len(topics) >= max_topics:
                break
            key = f"claim-{item.skill}"
            if key in seen:
                continue
            seen.add(key)
            topics.append(
                InterviewTopic(
                    question_class=QuestionClass.CLAIM_VALIDATION,
                    label=item.skill,
                    evidence_ref=getattr(item, "evidence", "")[:140],
                    requirement_ref=item.requirement_id,
                )
            )

        # 3) complementary coverage from weak edges
        if result.graph:
            for edge in result.graph.edges:
                if len(topics) >= max_topics:
                    break
                if edge.match_type in (MatchType.PARTIAL, MatchType.WEAK, MatchType.SEMANTIC) and edge.evidence:
                    key = f"claim-{edge.requirement_name}"
                    if key in seen or not edge.evidence.strip() or edge.hypothetical:
                        continue
                    seen.add(key)
                    topics.append(
                        InterviewTopic(
                            question_class=QuestionClass.CLAIM_VALIDATION,
                            label=edge.requirement_name,
                            evidence_ref=edge.evidence[:140],
                            requirement_ref=edge.requirement_id,
                        )
                    )

        # 4) top missing/high-importance requirements -> GAP_TEST (situational)
        for item in result.match_result.missing_skills[:3]:
            if len(topics) >= max_topics:
                break
            key = f"gap-{item.skill}"
            if key in seen:
                continue
            seen.add(key)
            topics.append(
                InterviewTopic(
                    question_class=QuestionClass.GAP_TEST,
                    label=item.skill,
                    requirement_ref=item.requirement_id,
                )
            )

        used_labels = {t.label.lower() for t in topics}

        # 5) job-critical mandatory requirements not yet covered -> TECHNICAL
        if result.graph:
            by_importance = sorted(
                (e for e in result.graph.edges if not e.hypothetical),
                key=lambda e: e.requirement_importance,
                reverse=True,
            )
            for edge in by_importance:
                if len(topics) >= max_topics:
                    break
                if edge.requirement_priority != "MANDATORY":
                    continue
                if edge.requirement_importance < 0.5:
                    continue
                label = edge.requirement_name.lower()
                if label in used_labels:
                    continue
                used_labels.add(label)
                seen.add(f"tech-{edge.requirement_name}")
                topics.append(
                    InterviewTopic(
                        question_class=QuestionClass.TECHNICAL,
                        label=edge.requirement_name,
                        evidence_ref=edge.evidence[:140],
                        requirement_ref=edge.requirement_id,
                    )
                )

        # 6) resume projects -> PROJECT questions
        if result.profile:
            for proj in result.profile.projects:
                if len(topics) >= max_topics:
                    break
                if not proj.title:
                    continue
                if proj.title.lower() in used_labels:
                    continue
                used_labels.add(proj.title.lower())
                evidence = (proj.description or next(iter(proj.responsibilities), ""))
                if not evidence:
                    continue
                seen.add(f"proj-{proj.title}")
                topics.append(
                    InterviewTopic(
                        question_class=QuestionClass.PROJECT,
                        label=proj.title,
                        evidence_ref=evidence[:140],
                    )
                )

            # 7) real work history -> BEHAVIORAL questions (grounded in a
            #    responsibility line so the validator can keep them)
            for exp in result.profile.experience:
                if len(topics) >= max_topics:
                    break
                if not exp.responsibilities:
                    continue
                label = " / ".join(x for x in (exp.title, exp.company) if x)
                if not label or label.lower() in used_labels:
                    continue
                evidence = next(
                    (r for r in exp.responsibilities if len(r.split()) >= 4), ""
                )
                if not evidence:
                    continue
                used_labels.add(label.lower())
                seen.add(f"beh-{label}")
                topics.append(
                    InterviewTopic(
                        question_class=QuestionClass.BEHAVIORAL,
                        label=label,
                        evidence_ref=evidence[:140],
                    )
                )

        return topics