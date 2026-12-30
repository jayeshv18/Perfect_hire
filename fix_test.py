import re
with open("tests/integration/test_intelligence_integrity.py", "r") as f:
    content = f.read()

content = content.replace("from app.models.models import RequirementMatch, JobRequirement, JobProfile, CandidateResult", "")
content = content.replace("from app.models.models import RequirementMatch", "")
content = content.replace("RequirementMatch(", "type('Match', (object,), {'requirement_id': 0, 'match_type': '', 'evidence_text': ''})(")

# wait, type()() is clumsy. Let's just write a custom class inside the test.
old_test = """def test_unique_requirement_counting():
    \"\"\"Regression test ensuring that matched_unique + partial_unique + missing_unique == total_unique_job_requirements.\"\"\"
    import uuid
    
    
    # Mock some data where multiple evidence maps to same requirement
    req1 = str(uuid.uuid4())
    req2 = str(uuid.uuid4())
    req3 = str(uuid.uuid4())
    
    matches = [
        RequirementMatch(requirement_id=req1, match_type='EXACT', evidence_text="Ev1"),
        RequirementMatch(requirement_id=req1, match_type='EXACT', evidence_text="Ev2"),
        RequirementMatch(requirement_id=req2, match_type='PARTIAL', evidence_text="Ev3"),
        RequirementMatch(requirement_id=req2, match_type='PARTIAL', evidence_text="Ev4"),
        RequirementMatch(requirement_id=req3, match_type='MISSING', evidence_text=""),
    ]"""

new_test = """def test_unique_requirement_counting():
    \"\"\"Regression test ensuring that matched_unique + partial_unique + missing_unique == total_unique_job_requirements.\"\"\"
    import uuid
    from types import SimpleNamespace as RequirementMatch
    
    # Mock some data where multiple evidence maps to same requirement
    req1 = str(uuid.uuid4())
    req2 = str(uuid.uuid4())
    req3 = str(uuid.uuid4())
    
    matches = [
        RequirementMatch(requirement_id=req1, match_type='EXACT', evidence_text="Ev1"),
        RequirementMatch(requirement_id=req1, match_type='EXACT', evidence_text="Ev2"),
        RequirementMatch(requirement_id=req2, match_type='PARTIAL', evidence_text="Ev3"),
        RequirementMatch(requirement_id=req2, match_type='PARTIAL', evidence_text="Ev4"),
        RequirementMatch(requirement_id=req3, match_type='MISSING', evidence_text=""),
    ]"""

content = re.sub(r'def test_unique_requirement_counting\(\):.*?(?=    exact_reqs =)', new_test + '\n', content, flags=re.DOTALL)

with open("tests/integration/test_intelligence_integrity.py", "w") as f:
    f.write(content)
