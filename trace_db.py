
from sqlalchemy import text

from app.database.session import SessionLocal


def trace():
    with SessionLocal() as db:
        # Find result with score ~11.2
        result_row = db.execute(text("SELECT batch_id, candidate_id, final_score, eligible FROM compatibility_results ORDER BY created_at DESC")).fetchall()
        if not result_row:
            print("No results found in DB")
            return
        
        # take the latest one that actually has a score
        batch_id, cand_id, score, eligible = result_row[0]
        print(f"\nTARGET CANDIDATE: {cand_id} | Batch: {batch_id} | Score: {score} | Eligible: {eligible}")

        batch = db.execute(text(f"SELECT job_id FROM batch_analyses WHERE batch_id = '{batch_id}'")).fetchone()
        job_id = batch[0] if batch else None

        # Job Requirements
        reqs = db.execute(text(f"SELECT requirement_id, requirement_name, category FROM job_requirements WHERE job_id = '{job_id}'")).fetchall()
        print(f"\nJOB REQUIREMENTS ({len(reqs)}):")
        for r in reqs:
            print(f"  - {r[0]}: {r[1]} ({r[2]})")

        # Profile Experience
        profile = db.execute(text(f"SELECT structured_json FROM candidate_profiles WHERE candidate_id = '{cand_id}'")).fetchone()
        if profile:
            print("\nCANDIDATE PROFILE JSON:")
            print(profile[0])

        # Matches
        matches = db.execute(text(f"SELECT requirement_id, match_type, confidence, evidence_text FROM requirement_matches WHERE candidate_id = '{cand_id}' AND batch_id = '{batch_id}'")).fetchall()
        print(f"\nMATCHES ({len(matches)}):")
        for m in matches:
            print(f"  - Req: {m[0]} | Type: {m[1]} | Conf: {m[2]}")

        # What happens when we run the UI query?
        ui_query = f"SELECT j.requirement_name, m.match_type, m.evidence_text FROM requirement_matches m JOIN job_requirements j ON m.requirement_id = j.requirement_id WHERE m.candidate_id = '{cand_id}' AND m.batch_id = '{batch_id}'"
        ui_matches = db.execute(text(ui_query)).fetchall()
        print(f"\nUI QUERY RESULTS ({len(ui_matches)}):")
        for um in ui_matches:
            print(f"  - {um[0]}: {um[1]}")

        # Blocking gaps
        blocking_gaps = db.execute(
            text(f"SELECT j.requirement_name FROM skill_gaps g JOIN job_requirements j ON g.requirement_id = j.requirement_id WHERE g.candidate_id = '{cand_id}' AND g.batch_id = '{batch_id}' AND g.severity = 'HIGH'")
        ).fetchall()
        print(f"\nBLOCKING GAPS: {blocking_gaps}")

if __name__ == '__main__':
    trace()
