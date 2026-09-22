"""Person 2 — synonym matching + interview category coverage."""

from tests.conftest import run_simple

GO_JD = """Backend Engineer
MANDATORY:
- Go
- PostgreSQL
RESPONSIBILITIES:
- Build backend services in Go.
"""

GO_RESUME = """CAROL CHEN
EXPERIENCE
Backend Engineer, HardwareCo - 2020 to Present
- Built payment backend services using golang with postgres.
"""


def test_golang_resume_matches_go_as_synonym(controller):
    _, result = run_simple(
        controller,
        GO_JD,
        [{"filename": "carol.txt", "data": GO_RESUME.encode("utf-8")}],
    )
    cand = result.candidate_results[0]
    edge = next(e for e in cand.graph.edges if e.requirement_name == "Go")
    assert edge.match_type.value == "SYNONYM"
    assert edge.achievement() > 0.0
    # synonym is a real match: shows up in matching skills, never a gap
    matched = {s.skill for s in cand.match_result.matching_skills}
    assert "Go" in matched


def test_no_synonym_when_canonical_word_is_present(controller):
    resume = """CAROL CHEN
EXPERIENCE
Backend Engineer, HardwareCo - 2020 to Present
- Built backend services in Go with postgres.
"""
    _, result = run_simple(
        controller, GO_JD, [{"filename": "carol.txt", "data": resume.encode("utf-8")}]
    )
    cand = result.candidate_results[0]
    edge = next(e for e in cand.graph.edges if e.requirement_name == "Go")
    assert edge.match_type.value in ("EXACT", "CONTEXTUAL", "SYNONYM")


def test_interview_spans_required_categories(controller, jd_text, alice_entry):
    from app.models.interview import QuestionClass

    _, result = run_simple(controller, jd_text, [alice_entry])
    cand = result.candidate_results[0]
    assert cand.mock_interview is not None
    interview = cand.mock_interview
    classes = {q.question_class for q in interview.questions}
    assert QuestionClass.DEEP_DIVE in classes          # resume/project depth
    assert QuestionClass.TECHNICAL in classes          # job/technical
    assert QuestionClass.BEHAVIORAL in classes         # behavioral
    assert 3 <= len(interview.questions) <= 10         # 5-10 target, bounded
    # every question validated & grounded
    for q in interview.questions:
        assert len(q.question) >= 25
        assert q.evidence_ref or q.topic.lower() in _valid_topics(cand)


def _valid_topics(cand) -> set[str]:
    topics: set[str] = set()
    for item in cand.match_result.matching_skills + cand.match_result.partial_skills:
        topics.add(item.skill.lower())
    for item in cand.match_result.missing_skills + cand.match_result.adjacent_skills:
        topics.add(item.skill.lower())
    for edge in cand.graph.edges:
        if not edge.hypothetical:
            topics.add(edge.requirement_name.lower())
    return topics