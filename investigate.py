import sqlite3

conn = sqlite3.connect('platform.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get the latest batch
cursor.execute("SELECT * FROM batch_analyses ORDER BY created_at DESC LIMIT 1")
batch = cursor.fetchone()
if not batch:
    print("No batch found")
    exit()

batch_id = batch['batch_id']
print(f"Batch ID: {batch_id}")

# Get candidate
cursor.execute("SELECT * FROM candidates WHERE batch_id=? ORDER BY created_at DESC LIMIT 1", (batch_id,))
candidate = cursor.fetchone()
candidate_id = candidate['candidate_id']
print(f"Candidate: {candidate['name']} ({candidate_id})")

# Job requirements
cursor.execute("SELECT * FROM job_requirements WHERE job_id = (SELECT job_id FROM jobs WHERE batch_id=?)", (batch_id,))
requirements = cursor.fetchall()
print(f"\nRequirements ({len(requirements)}):")
for r in requirements:
    print(f" - {r['requirement_name']} ({r['mandatory_or_preferred']})")

# Compatibility Result
cursor.execute("SELECT * FROM compatibility_results WHERE candidate_id=?", (candidate_id,))
res = cursor.fetchone()
if res:
    print(f"\nFinal Score: {res['final_score']}")
    print(f"Eligible: {res['eligible']}")
    print(f"Mandatory Satisfied: {res['mandatory_requirements_satisfied']}")
    print("Dimension Scores:")
    for dim in ['skill', 'experience', 'education', 'responsibility', 'domain', 'certification', 'semantic', 'preferred']:
        print(f" - {dim}: {res[f'{dim}_score']}")

# Requirement Matches
cursor.execute("SELECT r.requirement_name, m.match_type, m.similarity, m.confidence, m.evidence_strength FROM requirement_matches m JOIN job_requirements r ON m.requirement_id = r.requirement_id WHERE m.candidate_id=?", (candidate_id,))
matches = cursor.fetchall()
print("\nRequirement Matches:")
for m in matches:
    print(f" - {m['requirement_name']}: type={m['match_type']}, sim={m['similarity']}, conf={m['confidence']}, ev_strength={m['evidence_strength']}")

# Candidate Skills
cursor.execute("SELECT * FROM candidate_skills WHERE candidate_id=?", (candidate_id,))
skills = cursor.fetchall()
print(f"\nCandidate Skills ({len(skills)}):")
for s in skills:
    print(f" - {s['canonical_name']} (conf={s['confidence']})")

# Evidence
print("\nEvidence counts per skill:")
for s in skills:
    cursor.execute("SELECT COUNT(*) as c FROM evidence WHERE candidate_skill_id=?", (s['candidate_skill_id'],))
    c = cursor.fetchone()['c']
    print(f" - {s['canonical_name']}: {c}")

