"""Scoring determinism and weight sanity."""

from app.orchestration.container import AnalysisContainer


def _score(controller, jd, text, candidate_id="C-DET"):
    c = controller.c
    profile = c.resume_service.parse_text(
        c.document_service.extract_text(text.encode("utf-8"), "r.txt").text,
        candidate_id,
        "r.txt",
    )
    job = c.job_service.build_profile(jd, "JOB-DET")
    graph, _ = c.matching.build_graph(profile, job)
    return c.scoring.score(profile, job, graph)


def test_same_input_same_score(controller, jd_text, alice_text):
    b1 = _score(controller, jd_text, alice_text)
    b2 = _score(controller, jd_text, alice_text)
    assert b1.final_score == b2.final_score
    assert b1.eligible == b2.eligible


def test_components_in_range_and_weighted(controller, jd_text, alice_text):
    bd = _score(controller, jd_text, alice_text)
    total = sum(c.score * c.weight for c in bd.components)
    assert 0.0 <= bd.final_score <= 100.0
    assert abs(total - bd.final_score) < 0.02
    for c in bd.components:
        assert 0.0 <= c.score <= 100.0
        assert c.weight >= 0.0


def test_experience_recognition(controller, jd_text, alice_text):
    bd = _score(controller, jd_text, alice_text)
    exp = bd.component("experience")
    assert exp is not None and exp.score >= 75.0


def test_good_candidate_scores_above_weak(controller, jd_text, alice_text, bob_text):
    good = _score(controller, jd_text, alice_text)
    weak = _score(controller, jd_text, bob_text)
    assert good.final_score > weak.final_score
    assert good.eligible


def test_bare_candidate_weak(controller, jd_text, bob_text):
    weak = _score(controller, jd_text, bob_text)
    assert not weak.eligible