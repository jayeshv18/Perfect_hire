from sqlalchemy import text

from app.database.repositories import MatchRepository
from app.database.session import SessionLocal
from app.intelligence.scorer import ScoringEngine
from app.job_service import JobService
from app.models.contracts import JobProfile, JobRequirement, MatchType, RequirementMatch


def run_audit():
    with SessionLocal() as db:
        res = db.execute(text("SELECT result_id, candidate_id, batch_id, final_score FROM compatibility_results ORDER BY created_at DESC LIMIT 1")).fetchone()
        if not res:
            return
        result_id, cand_id, batch_id, score = res
        print(f"Latest Score: {score}")

        job_id_row = db.execute(text(f"SELECT job_id FROM batch_analyses WHERE batch_id = '{batch_id}'")).fetchone()
        job_id = job_id_row[0]

        job_service = JobService(db)
        job_record = job_service.get_job(job_id)
        db_reqs = job_service.get_requirements(job_id)

        reqs = []
        for r in db_reqs:
            reqs.append(JobRequirement(
                requirement_id=r.requirement_id,
                name=r.requirement_name,
                category=r.category,
                mandatory_or_preferred=r.mandatory_or_preferred,
                importance=r.importance,
                description=r.description
            ))
            
        job_profile = JobProfile(
            job_id=job_id,
            title=job_record.title,
            description=job_record.description,
            requirements=reqs,
            min_experience_years=3 # approx
        )

        match_repo = MatchRepository(db)
        db_matches = match_repo.get_matches_by_candidate(cand_id)
        
        matches = []
        for m in db_matches:
            if str(m.batch_id) != str(batch_id):
                continue
            matches.append(RequirementMatch(
                requirement_id=m.requirement_id,
                candidate_id=m.candidate_id,
                batch_id=m.batch_id,
                match_type=MatchType(m.match_type),
                similarity=m.similarity,
                evidence_strength=m.evidence_strength,
                confidence=m.confidence,
                evidence_text=m.evidence_text
            ))

        print("\n--- MATCHES ---")
        for m in matches:
            req = next((r for r in job_profile.requirements if str(r.requirement_id) == str(m.requirement_id)), None)
            if not req:
                continue
            print(f"Req: {req.name} | Cat: {req.category} | Mand: {req.mandatory_or_preferred} | Match: {m.match_type} | Sim: {m.similarity} | Conf: {m.confidence} | EvStr: {m.evidence_strength}")

        print("\n--- SCORING MATH ---")
        scorer = ScoringEngine()
        breakdown = scorer.score(job_profile, matches)
        print(f"Final Score: {breakdown.final_score}")
        print(f"Skill Score: {breakdown.skill_score}")
        print(f"Experience Score: {breakdown.experience_score}")
        print(f"Education Score: {breakdown.education_score}")
        print(f"Semantic Score: {breakdown.semantic_score}")
        print(f"Preferred Score: {breakdown.preferred_score}")
        
        print("\n--- SCORING ENGINE RAW VALUES ---")
        skill_reqs = [r for r in job_profile.requirements if r.category == "skill" and r.mandatory_or_preferred == "mandatory"]
        print(f"Skill requirements count: {len(skill_reqs)}")
        for req in skill_reqs:
            match = next((m for m in matches if str(m.requirement_id) == str(req.requirement_id)), None)
            if match:
                score = scorer._calculate_requirement_score(match, req)
                print(f"  {req.name}: match={match.match_type.value} -> raw_score={score}")
            else:
                print(f"  {req.name}: NO MATCH FOUND")

if __name__ == '__main__':
    run_audit()
