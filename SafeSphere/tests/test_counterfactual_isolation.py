"""Counterfactual isolation — simulation never mutates the real profile/graph."""

import copy


def _build(controller, jd, text):
    c = controller.c
    profile = c.resume_service.parse_text(
        c.document_service.extract_text(text.encode("utf-8"), "r.txt").text,
        "C-CF",
        "r.txt",
    )
    job = c.job_service.build_profile(jd, "JOB-CF")
    graph, _ = c.matching.build_graph(profile, job)
    breakdown = c.scoring.score(profile, job, graph)
    gaps = c.gap_engine.gaps(graph, job)
    return profile, job, graph, breakdown, gaps


def test_profile_and_graph_unchanged_after_simulation(controller, jd_text, alice_text):
    profile, job, graph, breakdown, gaps = _build(controller, jd_text, alice_text)
    profile_before = copy.deepcopy(profile)
    graph_before = copy.deepcopy(graph)

    cf = controller.c.counterfactual.simulate(profile, job, graph, gaps, breakdown)

    assert profile == profile_before
    assert graph == graph_before
    assert not graph.hypothetical
    assert not any(e.hypothetical for e in graph.edges)
    assert cf.disclaimer.startswith("COUNTERFACTUAL")


def test_projected_changes_flagged(controller, jd_text, alice_text):
    profile, job, graph, breakdown, gaps = _build(controller, jd_text, alice_text)
    cf = controller.c.counterfactual.simulate(profile, job, graph, gaps, breakdown)
    assert all(p.projected_only for p in cf.projected_changes)


def test_minimum_path_skills_are_real_gaps(controller, jd_text, alice_text):
    profile, job, graph, breakdown, gaps = _build(controller, jd_text, alice_text)
    cf = controller.c.counterfactual.simulate(profile, job, graph, gaps, breakdown)
    gap_names = {g["required_skill"] for g in gaps}
    for skill in cf.minimum_simulated_path:
        # simulated capabilities correspond only to actual identified gaps
        assert skill in gap_names, f"{skill} is not an identified gap"


def test_hypothetical_candidate_graph_flag_required():
    from pydantic import ValidationError

    from app.models.evidence import CandidateGraph, MatchEdge, MatchType

    edge = MatchEdge(
        requirement_id="R",
        requirement_name="Kubernetes",
        match_type=MatchType.EXACT,
        hypothetical=True,
    )
    try:
        CandidateGraph(candidate_id="c", edges=[edge])
        raised = False
    except ValidationError:
        raised = True
    assert raised, "graph with hypothetical edge must require hypothetical=True"
    # valid when flag set
    g = CandidateGraph(candidate_id="c", edges=[edge], hypothetical=True)
    assert g.hypothetical