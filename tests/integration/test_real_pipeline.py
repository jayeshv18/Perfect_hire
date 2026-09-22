from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "SafeSphere"))

from app.orchestration.container import AnalysisContainer
from app.public_api import parse_job, parse_resume
from app.database.init_db import init_db
from app.database.repositories import (
    BatchRepository,
    CompatibilityRepository,
    CounterfactualRepository,
    InterviewRepository,
    JobRepository,
    UserRepository,
)
from app.database.session import SessionLocal


def test_real_person_1_2_pipeline_generates_and_persists_result(tmp_path) -> None:
    init_db()
    job_path = tmp_path / "job.txt"
    job_path.write_text(
        """Senior Python Engineer\n\nMANDATORY:\n- Python\n- SQL / PostgreSQL\n- REST APIs\n- Docker\n- CI/CD\n- 5+ years of software engineering experience\n\nPREFERRED:\n- Kubernetes\n- AWS\n- Pandas\n- Machine Learning\n\nResponsibilities:\n- Design and implement backend services in Python.\n- Build SQL queries against PostgreSQL and optimize performance.\n- Containerize services with Docker and ship via CI/CD.\n""",
        encoding="utf-8",
    )
    resume_path = tmp_path / "resume.txt"
    resume_path.write_text(
        """ALEX MORGAN\nalex.morgan@example.com\n\nSUMMARY\nSenior backend engineer with 6 years building Python services, analytics pipelines, and cloud-native APIs.\n\nEXPERIENCE\nSenior Backend Engineer, Northstar Analytics, 2021-Present\n- Designed and built Python APIs using FastAPI and REST patterns.\n- Wrote SQL queries and optimized PostgreSQL performance for reporting.\n- Containerized services with Docker and deployed through GitHub Actions.\n- Built data processing jobs using Pandas for internal analytics.\n\nEDUCATION\nB.S. Computer Science, State University, 2018\n\nSKILLS\nPython, SQL, PostgreSQL, Docker, FastAPI, REST APIs, Pandas, CI/CD\n\nCERTIFICATIONS\nAWS Certified Developer Associate\n""",
        encoding="utf-8",
    )

    job = parse_job(str(job_path))
    profile = parse_resume(str(resume_path))
    container = AnalysisContainer()
    graph, match_result = container.matching.build_graph(profile, job)
    score = container.scoring.score(profile, job, graph)
    gaps = container.gap_engine.gaps(graph, job)
    counterfactual = container.counterfactual.simulate(profile, job, graph, gaps, score)
    candidate_result = container.summary.generate(
        __import__("app.models.batch", fromlist=["CandidateResult"]).CandidateResult(
            candidate_id=profile.candidate_id,
            filename=resume_path.name,
            profile=profile,
            graph=graph,
            match_result=match_result,
            score_breakdown=score,
            skill_gaps=gaps,
            counterfactual=counterfactual,
        )
    )
    interview = container.interview.generate(
        __import__("app.models.batch", fromlist=["CandidateResult"]).CandidateResult(
            candidate_id=profile.candidate_id,
            filename=resume_path.name,
            profile=profile,
            graph=graph,
            match_result=match_result,
            score_breakdown=score,
            skill_gaps=gaps,
            counterfactual=counterfactual,
            candidate_summary=candidate_result,
        )
    ) if score.eligible else None

    assert any(skill in {s.canonical_skill for s in profile.skills} for skill in {"Python", "SQL", "Docker"})
    assert score.final_score > 0
    assert score.eligible is True
    assert counterfactual is not None
    assert candidate_result

    with SessionLocal() as db:
        user = UserRepository(db).create_user(name="Alice", email="alice.real@example.com", role="recruiter")
        job_record = JobRepository(db).create_job(
            created_by=user.user_id,
            title=job.title,
            domain=job.domain,
            seniority=job.seniority,
            description=job.raw_text[:2000],
        )
        batch = BatchRepository(db).create_batch(job_id=job_record.job_id, threshold=60.0)
        result_row = CompatibilityRepository(db).save_result(
            candidate_id=profile.candidate_id,
            batch_id=batch.batch_id,
            final_score=score.final_score,
            skill_score=score.skill_score,
            experience_score=score.experience_score,
            education_score=score.education_score,
            responsibility_score=score.responsibility_score,
            domain_score=score.domain_score,
            certification_score=score.certification_score,
            semantic_score=score.semantic_score,
            preferred_score=score.preferred_score,
            eligible=score.eligible,
            mandatory_requirements_satisfied=score.eligible,
            explanation_json={"summary": candidate_result},
        )

        for gap in gaps:
            __import__("app.database.repositories", fromlist=["SkillGapRepository"]).SkillGapRepository(db).add_gap(
                candidate_id=profile.candidate_id,
                requirement_id="00000000-0000-0000-0000-000000000000",
                batch_id=batch.batch_id,
                gap_type="missing",
                severity="medium",
                reason=str(gap.get("reason", "missing requirement")),
            )

        cf_row = CounterfactualRepository(db).save_counterfactual(
            result_id=result_row.result_id,
            distance_to_threshold=max(0.0, 60.0 - score.final_score),
            highest_impact_skill=(counterfactual.highest_impact_skill or "AWS"),
            projected_score=counterfactual.current_score,
            minimum_simulated_path=counterfactual.minimum_simulated_path,
            is_projected_only=counterfactual.is_eligible,
        )

        if interview is not None:
            questions = [{
                "question": q.question,
                "category": q.question_class.value if hasattr(q, "question_class") else "TECHNICAL",
                "difficulty": "medium",
                "source": "real-engine",
            } for q in interview.questions[:3]]
            InterviewRepository(db).save_interview(result_id=result_row.result_id, questions=questions)

        stored = CompatibilityRepository(db).get_result(result_row.result_id)
        assert stored is not None
        assert stored.final_score == score.final_score
        assert stored.eligible is score.eligible
        assert cf_row.result_id == result_row.result_id
