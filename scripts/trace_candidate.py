import json

from sqlalchemy import text

from app.database.session import SessionLocal


def trace():
    with SessionLocal() as db:
        res = db.execute(text("SELECT result_id, candidate_id, batch_id, final_score FROM compatibility_results ORDER BY created_at DESC LIMIT 1")).fetchone()
        if not res:
            print("No compatibility results found.")
            return
        result_id, cand_id, batch_id, score = res
        print(f"Candidate: {cand_id}")
        print(f"Batch: {batch_id}")
        print(f"Score: {score}")

        print("\n--- CandidateProfile ---")
        prof = db.execute(text(f"SELECT structured_json FROM candidate_profiles WHERE candidate_id = '{cand_id}'")).fetchone()
        if prof:
            data = json.loads(prof[0])
            print("Summary:", data.get("summary", ""))
        
        print("\n--- CandidateSkills ---")
        skills = db.execute(text(f"""
            SELECT s.canonical_name, cs.confidence, cs.explicit_or_inferred, cs.evidence_text
            FROM candidate_skills cs
            JOIN skills s ON cs.skill_id = s.skill_id
            WHERE cs.candidate_id = '{cand_id}'
        """)).fetchall()
        for s in skills:
            print(f"Skill: {s[0]} (Conf: {s[1]}, {s[2]}) -> Evidence: {s[3][:60]}..." if s[3] else f"Skill: {s[0]} -> Evidence: None")
            
        print("\n--- JobRequirements ---")
        job_id_row = db.execute(text(f"SELECT job_id FROM batch_analyses WHERE batch_id = '{batch_id}'")).fetchone()
        job_id = job_id_row[0] if job_id_row else None
        reqs = db.execute(text(f"SELECT requirement_id, requirement_name, category, mandatory_or_preferred FROM job_requirements WHERE job_id = '{job_id}'")).fetchall()
        req_map = {r[0]: (r[1], r[2], r[3]) for r in reqs}
        for r in reqs:
            print(f"{r[0]} | {r[1]} | {r[2]} | {r[3]}")
            
        print("\n--- RequirementMatches ---")
        matches = db.execute(text(f"SELECT requirement_id, match_type, similarity, confidence, evidence_text FROM requirement_matches WHERE candidate_id = '{cand_id}' AND batch_id = '{batch_id}'")).fetchall()
        for m in matches:
            req_info = req_map.get(m[0], ("Unknown", "Unknown", "Unknown"))
            print(f"Req: {req_info[0]} ({req_info[1]}) -> {m[1]}, Sim: {m[2]}, Conf: {m[3]}")
            print(f"    Evidence: {m[4][:100]}..." if m[4] else "    Evidence: None")

if __name__ == '__main__':
    trace()
