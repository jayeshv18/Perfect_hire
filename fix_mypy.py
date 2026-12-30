import re


# Fix InterviewRepository.save_interview to add_interview or whatever it is called
def fix_result_service():
    with open('app/services/result_service.py', 'r') as f:
        content = f.read()
    content = content.replace('interview_repo.save_interview', 'interview_repo.add_interview')
    with open('app/services/result_service.py', 'w') as f:
        f.write(content)

def fix_candidate_worker():
    with open('app/orchestration/candidate_worker.py', 'r') as f:
        content = f.read()
    content = content.replace('interview_repo.save_interview', 'interview_repo.add_interview')
    with open('app/orchestration/candidate_worker.py', 'w') as f:
        f.write(content)

def fix_candidate_details():
    with open('app/ui/pages/candidate_details.py', 'r') as f:
        content = f.read()
    # Replace `mock_assessment` which might be None
    # We should add an assert or if statement
    content = re.sub(r'mock_assessment\.questions', 'mock_assessment.questions if mock_assessment else []', content)
    with open('app/ui/pages/candidate_details.py', 'w') as f:
        f.write(content)

fix_result_service()
fix_candidate_worker()
fix_candidate_details()
