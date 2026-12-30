
from sqlalchemy import text

from app.database.session import SessionLocal
from app.intelligence.scorer import ScoringEngine
from app.models.contracts import JobProfile, MatchType, RequirementMatch
from app.models.contracts import JobRequirement as ContractJobRequirement


def audit():
    with SessionLocal() as db:
        result_row = db.execute(text("SELECT batch_id, candidate_id, final_score, eligible FROM compatibility_results ORDER BY created_at DESC LIMIT 1")).fetchone()
        batch_id, cand_id, stored_score, eligible = result_row
        
        batch = db.execute(text(f"SELECT job_id FROM batch_analyses WHERE batch_id = '{batch_id}'")).fetchone()
        job_id = batch[0]

        reqs = db.execute(text(f"SELECT requirement_id, requirement_name, category, mandatory_or_preferred, importance FROM job_requirements WHERE job_id = '{job_id}'")).fetchall()
        
        matches = db.execute(text(f"SELECT requirement_id, match_type, confidence, evidence_strength, similarity FROM requirement_matches WHERE candidate_id = '{cand_id}' AND batch_id = '{batch_id}'")).fetchall()
        
        print("="*60)
        print("Deterministic Score Audit")
        print("="*60)
        
        contract_reqs = []
        for r in reqs:
            contract_reqs.append(ContractJobRequirement(
                requirement_id=r[0],
                name=r[1],
                category=r[2],
                mandatory=r[3] == "mandatory",
                importance=r[4]
            ))

        contract_matches = []
        for m in matches:
            req_id, m_type, conf, ev_str, sim = m
            contract_matches.append(RequirementMatch(
                requirement_id=req_id,
                candidate_id=cand_id,
                batch_id=batch_id,
                match_type=MatchType(m_type),
                confidence=conf,
                evidence_strength=ev_str,
                similarity=sim
            ))

        scorer = ScoringEngine()
        job_profile = JobProfile(job_id=job_id, title="Test", requirements=contract_reqs)
        breakdown = scorer.score(job_profile, contract_matches)

        print(f"Stored Score: {stored_score:.4f} | Eligible: {eligible}\n")

        print("Extracted Requirements & Matches:")
        for cr in contract_reqs:
            match = next((m for m in contract_matches if m.requirement_id == cr.requirement_id), None)
            if match:
                print(f"  - [{cr.category.upper()}] {cr.name} (Mandatory: {cr.mandatory}, Weight: {cr.importance}) -> {match.match_type}, Sim: {match.similarity:.2f}, Conf: {match.confidence:.2f}, EvStr: {match.evidence_strength:.2f}")
            else:
                print(f"  - [{cr.category.upper()}] {cr.name} (Mandatory: {cr.mandatory}, Weight: {cr.importance}) -> NO MATCH RECORD")

        print("\nScore Breakdown:")
        print(f"  - Skill: {breakdown.skill_score}")
        print(f"  - Experience: {breakdown.experience_score}")
        print(f"  - Education: {breakdown.education_score}")
        print(f"  - Semantic: {breakdown.semantic_score}")
        print(f"  - Responsibility: {breakdown.responsibility_score}")
        print(f"  - Preferred: {breakdown.preferred_score}")
        print(f"  - Final Recalculated Score: {breakdown.final_score:.4f}")

if __name__ == '__main__':
    audit()
