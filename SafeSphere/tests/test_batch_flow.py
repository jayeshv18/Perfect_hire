"""Full batch flow, ranking, aggregation, storage round-trip, state machine."""

from app.models.batch import CandidateStage
from tests.conftest import run_simple


def test_batch_flow_and_ranking(controller, jd_text, alice_entry, bob_entry):
    batch, result = run_simple(controller, jd_text, [bob_entry, alice_entry])
    assert batch.status.value == "COMPLETED"
    assert result.total_candidates == 2
    assert result.eligible_candidates == 1
    assert result.ineligible_candidates == 1
    assert result.failed_candidates == 0

    scores = [r.score_breakdown.final_score for r in result.candidate_results]
    ranked = [r.score for r in result.ranking]
    assert ranked == sorted(scores, reverse=True)
    assert result.ranking[0].filename == "alice.txt"


def test_intelligence_counts(controller, jd_text, alice_entry, bob_entry):
    _, result = run_simple(controller, jd_text, [alice_entry, bob_entry])
    intel = result.intelligence
    assert intel.processed_candidates == 2
    assert intel.avg_score > 0
    assert intel.max_score > intel.min_score
    assert sum(intel.score_distribution.values()) == 2
    assert any(g["name"] == "SQL" for g in intel.common_missing_skills)


def test_state_machine_terminal_states(controller, jd_text, alice_entry):
    batch, _ = run_simple(controller, jd_text, [alice_entry])
    state = batch.candidate_states[batch.candidate_ids[0]]
    assert state.stage in (CandidateStage.COMPLETED, CandidateStage.FAILED)
    assert state.finished_at is not None
    assert batch.processed_count() == 1


def test_storage_round_trip(controller, jd_text, alice_entry):
    _, result = run_simple(controller, jd_text, [alice_entry])
    stored = controller.get_history(result.batch_id)
    assert stored is not None
    assert stored.batch_id == result.batch_id
    assert stored.ranking[0].candidate_id == result.ranking[0].candidate_id
    assert stored.ranking[0].score == result.ranking[0].score
    assert stored.candidate_results[0].candidate_summary == result.candidate_results[0].candidate_summary


def test_interview_questions_grounded(controller, jd_text, alice_entry):
    _, result = run_simple(controller, jd_text, [alice_entry])
    cand = result.candidate_results[0]
    assert cand.mock_interview is not None and cand.mock_interview.questions
    topics = {q.topic for q in cand.mock_interview.questions}
    assert topics  # non-empty
    for q in cand.mock_interview.questions:
        assert len(q.question) >= 25