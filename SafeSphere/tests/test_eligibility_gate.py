"""Eligibility gate — threshold + hard-gate policy, no LLM channel."""

from tests.conftest import run_simple


def test_ineligible_when_below_threshold(controller, jd_text, bob_entry):
    _, result = run_simple(controller, jd_text, [bob_entry])
    cand = result.candidate_results[0]
    assert cand.processing_status == "ok"
    assert cand.score_breakdown.final_score < 60.0
    assert not cand.score_breakdown.eligible
    assert cand.mock_interview is None  # hard gate: no interview for ineligible


def test_hard_gate_certification_missing(controller, jd_with_cert, alice_entry):
    _, result = run_simple(controller, jd_with_cert, [alice_entry])
    cand = result.candidate_results[0]
    bd = cand.score_breakdown
    assert any("cissp" in f.lower() for f in bd.hard_gate_failures)
    assert not bd.eligible


def test_eligible_without_hard_gate_failures(controller, jd_text, alice_entry):
    _, result = run_simple(controller, jd_text, [alice_entry])
    cand = result.candidate_results[0]
    assert cand.score_breakdown.eligible
    assert cand.mock_interview is not None


def test_threshold_from_config_is_60(controller, jd_text, alice_entry):
    from app.config import thresholds as thresholds_cfg

    assert float(thresholds_cfg()["eligibility_threshold"]) == 60.0