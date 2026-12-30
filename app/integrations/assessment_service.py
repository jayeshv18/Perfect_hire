import logging

logger = logging.getLogger(__name__)

from datetime import UTC

from app.ai.mock_assessment import MockAssessmentEngine
from app.database.repositories import (
    CandidateProfileRepository,
    CompatibilityRepository,
    InterviewRepository,
    JobRepository,
    MatchRepository,
    SkillGapRepository,
)
from app.database.session import SessionLocal


class AssessmentService:
    def __init__(self) -> None:
        self.engine = MockAssessmentEngine()

    def generate_assessment_for_candidate(self, candidate_id: str, batch_id: str) -> None:
        import time
        from datetime import datetime
        start_ts = time.time()
        logger.info(f"[{datetime.now().isoformat()}] 1. AssessmentService.generate_assessment_for_candidate START for {candidate_id}")
        
        logger.info(f"[{datetime.now().isoformat()}] 2. Job/profile loading START")
        with SessionLocal() as db:
            compat_repo = CompatibilityRepository(db)
            profile_repo = CandidateProfileRepository(db)
            job_repo = JobRepository(db)
            match_repo = MatchRepository(db)
            gap_repo = SkillGapRepository(db)
            interview_repo = InterviewRepository(db)
            
            result = compat_repo.get_result_by_candidate(candidate_id, batch_id)
            if not result:
                return

            iset = interview_repo.get_interview_set(result.result_id)

            if not result.eligible:
                if not iset:
                    interview_repo.create_interview_set(result_id=result.result_id, status="NOT_ELIGIBLE")
                elif iset.status != "NOT_ELIGIBLE":
                    interview_repo.update_interview_status(iset.interview_id, "NOT_ELIGIBLE")
                return

            # Idempotency and stale-generation recovery
            if iset:
                if iset.status == "GENERATED":
                    if getattr(iset, "question_count", 0) > 0:
                        return
                    else:
                        # 0 questions is a failed generation
                        interview_repo.update_interview_status(iset.interview_id, "GENERATION_FAILED")
                elif iset.status == "GENERATING":
                    from datetime import datetime

                    
                    # check if stale (e.g. > 10 mins)
                    diff = datetime.now(UTC) - iset.generated_at.replace(tzinfo=UTC)
                    if diff.total_seconds() > 600:
                        interview_repo.update_interview_status(iset.interview_id, "GENERATION_FAILED")
                    return

            job = job_repo.get_job_by_batch(batch_id)
            profile = profile_repo.get_profile(candidate_id)
            matches = match_repo.get_matches_by_candidate(candidate_id, batch_id)
            gaps = gap_repo.get_gaps_by_candidate(candidate_id, batch_id)
            logger.info(f"[{datetime.now().isoformat()}] 2. Job/profile loading END. Elapsed: {time.time()-start_ts:.2f}s")

            # Mark as generating
            if not iset:
                iset = interview_repo.create_interview_set(result_id=result.result_id, status="GENERATING")
            else:
                interview_repo.update_interview_status(iset.interview_id, "GENERATING")
            
            try:
                questions = self.engine.generate_assessment(
                    job_profile=job,
                    candidate_profile=profile,
                    matches=matches,
                    gaps=gaps
                )
                
                # --- Hard invariant: accepted count MUST equal the target ---
                total_questions = 10  # default; matches generate_assessment default
                expected_l: dict[int, int] = {1: 3, 2: 4, 3: 3}

                count_ok = len(questions) == total_questions
                level_ok = all(
                    sum(1 for q in questions if q.get("level") == lvl) == cnt
                    for lvl, cnt in expected_l.items()
                )

                if not count_ok or not level_ok:
                    actual_dist = {
                        lvl: sum(1 for q in questions if q.get("level") == lvl)
                        for lvl in (1, 2, 3)
                    }
                    logger.error(
                        f"GENERATION_FAILED: count={len(questions)} (expected {total_questions}), "
                        f"level_dist={actual_dist} (expected {expected_l})"
                    )
                    interview_repo.update_interview_status(iset.interview_id, "GENERATION_FAILED")
                    return
                    
                logger.info(f"[{datetime.now().isoformat()}] 11. InterviewQuestion database persistence START")
                t_pers = time.time()
                # Save
                interview_repo.save_interview_questions(
                    interview_id=iset.interview_id,
                    questions=questions,
                    status="GENERATED"
                )
                logger.info(f"[{datetime.now().isoformat()}] 11. InterviewQuestion database persistence END. Elapsed: {time.time()-t_pers:.2f}s")
                logger.info(f"[{datetime.now().isoformat()}] 12. Final return. Total Elapsed: {time.time()-start_ts:.2f}s")
            except Exception:
                interview_repo.update_interview_status(iset.interview_id, "GENERATION_FAILED")
                raise
