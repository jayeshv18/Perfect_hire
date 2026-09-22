import re


def replace_in_file(filepath, pattern, replacement):
    with open(filepath, 'r') as f:
        content = f.read()
    new_content = re.sub(pattern, replacement, content)
    with open(filepath, 'w') as f:
        f.write(new_content)

# 1. matcher.py - Union None issues
with open('app/intelligence/matcher.py', 'r') as f:
    text = f.read()
text = text.replace('best_skill_text = best_skill.canonical_name', 'best_skill_text = best_skill.canonical_name if best_skill else ""')
text = text.replace('confidence = best_skill.confidence', 'confidence = best_skill.confidence if best_skill else 0.0')
with open('app/intelligence/matcher.py', 'w') as f:
    f.write(text)

# 2. embeddings.py - Missing Any
replace_in_file('app/ai/embeddings.py', 'from typing import List, Optional', 'from typing import List, Optional, Any')

# 3. scorer.py - Missing Any
replace_in_file('app/intelligence/scorer.py', 'from app.models.contracts import', 'from typing import Any\nfrom app.models.contracts import')

# 4. candidate_worker.py - Audit params and uuids
replace_in_file('app/orchestration/candidate_worker.py', 
                r'self.audit_repo.write\(\s*action="BATCH_STARTED",\s*batch_id=str\(batch_id\),\s*candidate_id=None,\s*details=\{"message": "Candidate worker started"\}\s*\)',
                'self.audit_repo.write(event_type="BATCH_STARTED", stage="queued", status="started", batch_id=str(batch_id), candidate_id=None)')

replace_in_file('app/orchestration/candidate_worker.py', 
                r'self.audit_repo.write\(\s*action="CANDIDATE_COMPLETED",\s*batch_id=str\(batch_id\),\s*candidate_id=str\(candidate_id\),\s*details=\{"score": compatibility.final_score\}\s*\)',
                'self.audit_repo.write(event_type="CANDIDATE_COMPLETED", stage="processing", status="completed", batch_id=str(batch_id), candidate_id=str(candidate_id))')

replace_in_file('app/orchestration/candidate_worker.py',
                r'batch_id=uuid.UUID\(batch_id\)',
                'batch_id=str(batch_id)')
replace_in_file('app/orchestration/candidate_worker.py',
                r'candidate_id=uuid.UUID\(candidate_id\)',
                'candidate_id=str(candidate_id)')

# JobProfile missing typecast
replace_in_file('app/orchestration/candidate_worker.py',
                r'job_profile=job_profile,',
                'job_profile=job_profile, # type: ignore')
