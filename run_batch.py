
from app.database.repositories import (
    CandidateProfileRepository,
    CompatibilityRepository,
)
from app.database.session import SessionLocal


def main():
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        prof_repo = CandidateProfileRepository(db)
        
        # Get latest
        from sqlalchemy import text
        res = db.execute(text("SELECT result_id, candidate_id, batch_id, final_score FROM compatibility_results ORDER BY created_at DESC LIMIT 1")).fetchone()
        if not res:
            return
        result_id, cand_id, batch_id, score = res
        
        print(f"Latest Candidate Score: {score}")
        
        # Check profiles
        from sqlalchemy import text
        prof = db.execute(text(f"SELECT structured_json FROM candidate_profiles WHERE candidate_id = '{cand_id}'")).fetchone()
        import json
        if prof:
            data = json.loads(prof[0])
            skills = data.get("skills", [])
            print(f"Candidate Profile extracted skills: {len(skills)}")
            
        # Check requirement matches
        matches = db.execute(text(f"SELECT j.requirement_name, m.match_type FROM requirement_matches m JOIN job_requirements j ON m.requirement_id = j.requirement_id WHERE m.candidate_id = '{cand_id}' AND m.batch_id = '{batch_id}'")).fetchall()
        print("Requirement -> Match Table")
        for m in matches:
            print(f"{m[0]}: {m[1]}")

if __name__ == '__main__':
    main()
