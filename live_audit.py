from app.database.session import SessionLocal
from app.database.models import CompatibilityResult, ResumeDocument, CandidateProfile, JobRequirement, RequirementMatchRecord
from sqlalchemy import desc
import json

with SessionLocal() as db:
    r = db.query(CompatibilityResult).order_by(desc(CompatibilityResult.created_at)).first()
    resume = db.query(ResumeDocument).filter_by(candidate_id=r.candidate_id, batch_id=r.batch_id).first()
    profile = db.query(CandidateProfile).filter_by(candidate_id=r.candidate_id).first()
    reqs = db.query(JobRequirement).filter_by(job_id=r.batch.job_id).all()
    matches = db.query(RequirementMatchRecord).filter_by(candidate_id=r.candidate_id, batch_id=r.batch_id).all()

    print("=== A. Resume identity ===")
    print(f"Filename: {resume.filename}")
    print(f"SHA256: {resume.sha256}")
    print(f"candidate_id: {r.candidate_id}")
    print(f"batch_id: {r.batch_id}")
    import pymupdf
    try:
        doc = pymupdf.open(resume.original_path)
        text = "\n".join(page.get_text() for page in doc)
        print(f"Extracted text length: {len(text)}")
    except Exception as e:
        print(f"Failed to read original path {resume.original_path}: {e}")

    print("\n=== B. Candidate extraction ===")
    if profile and profile.structured_json:
        data = profile.structured_json if isinstance(profile.structured_json, dict) else json.loads(profile.structured_json)
        skills = data.get("skills", [])
        print(f"extracted_skill_count: {len(skills)}")
        for s in skills:
            evs = s.get("evidence", [])
            print(f" - Skill: {s.get('canonical_name')} | Conf: {s.get('confidence')} | Evidence count: {len(evs)}")
    else:
        print("No profile JSON found.")

    print("\n=== C. Requirements ===")
    for req in reqs:
        print(f" - Req: {req.name} | Cat: {req.category} | M/P: {req.mandatory_or_preferred} | Weight: {req.importance}")

    print("\n=== D. Matching ===")
    for req in reqs:
        match = next((m for m in matches if m.requirement_id == req.requirement_id), None)
        if match:
            print(f" - {req.name} : {match.match_type} | sim={match.similarity:.2f} | conf={match.confidence:.2f} | ev_str={match.evidence_strength:.2f} | ev_count={1 if match.evidence_text else 0}")
        else:
            print(f" - {req.name} : NO MATCH")

    print("\n=== E. Scoring ===")
    print(f"Live DB Score: {r.final_score}")
