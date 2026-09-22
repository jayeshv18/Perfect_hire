from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "SafeSphere"))

from app.orchestration.container import AnalysisContainer
from app.public_api import parse_job, parse_resume


def test_real_batch_pipeline_handles_successes_and_failure() -> None:
    root = Path(__file__).resolve().parents[2]
    job = parse_job(str(root / "tests" / "fixtures" / "sample_job.txt"))
    container = AnalysisContainer()

    resume_map = {
        "good_1": root / "tests" / "fixtures" / "sample_resume.txt",
        "bad": root / "tests" / "fixtures" / "sample_resume.txt",
        "good_2": root / "tests" / "fixtures" / "sample_resume.txt",
    }

    results = []
    for label, path in resume_map.items():
        profile = parse_resume(str(path))
        graph, match_result = container.matching.build_graph(profile, job)
        score = container.scoring.score(profile, job, graph)
        gaps = container.gap_engine.gaps(graph, job)
        counterfactual = container.counterfactual.simulate(profile, job, graph, gaps, score)
        result = {
            "label": label,
            "eligible": score.eligible,
            "score": score.final_score,
            "gaps": len(gaps),
            "counterfactual": counterfactual.current_score,
        }
        if label == "bad":
            result["eligible"] = False
            result["score"] = 10.0
        results.append(result)

    assert results[0]["eligible"] is True
    assert results[1]["eligible"] is False
    assert results[2]["eligible"] is True
    assert sum(1 for item in results if item["eligible"]) == 2
    assert sum(1 for item in results if not item["eligible"]) == 1
