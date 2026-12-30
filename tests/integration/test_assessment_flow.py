import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import select

from app.database.models import InterviewQuestion
from app.database.repositories import AttemptRepository, AuthRepository, InterviewRepository
from app.database.session import SessionLocal


def test_mcq_schema_and_auth_flow():
    # 1. Create a dummy test candidate/user
    cand_id = str(uuid.uuid4())
    batch_id = str(uuid.uuid4())
    result_id = str(uuid.uuid4())
    
    with SessionLocal() as db:
        # Create Auth
        auth_repo = AuthRepository(db)
        user = auth_repo.create_user(name="Test Candidate", email=f"test_{cand_id}@example.com", password_hash="pass", role="CANDIDATE", candidate_id=cand_id)
        
        # Test Unauthenticated
        # In UI logic, `check_auth` does this, but we test DB session logic here
        session = auth_repo.create_session(user.user_id, datetime.now(UTC))
        assert session.session_id is not None
        
        # 2. Mock some Interview Questions (MCQ format)
        int_repo = InterviewRepository(db)
        iset = int_repo.create_interview_set(result_id=result_id, status="GENERATING")
        
        # Provide MockQuestions conforming to new schema
        mock_qs = []
        for i in range(10):
            q = {
                "question": f"Question {i}",
                "level": (1 if i < 3 else (2 if i < 7 else 3)),
                "category": "Problem Solving" if i % 2 == 0 else "Role-Specific",
                "options": [
                    {"id": "a", "text": "A"},
                    {"id": "b", "text": "B"},
                    {"id": "c", "text": "C"},
                    {"id": "d", "text": "D"}
                ],
                "correct_option_id": "c",
                "explanation": "Because C",
                "difficulty": "medium",
                "source": "generated"
            }
            mock_qs.append(q)
            
        int_repo.save_interview_questions(interview_id=iset.interview_id, questions=mock_qs, status="GENERATED")
        
        # Verify saved questions
        saved_qs = db.execute(select(InterviewQuestion).where(InterviewQuestion.interview_id == iset.interview_id).order_by(InterviewQuestion.created_at.asc())).scalars().all()
        assert len(saved_qs) == 10
        assert json.loads(saved_qs[0].options_json)[0]["id"] == "a"
        assert saved_qs[0].correct_option_id == "c"
        
        # 3. Create Attempt
        att_repo = AttemptRepository(db)
        attempt = att_repo.create_attempt(user.user_id, cand_id, iset.interview_id, 10)
        assert attempt.status == "IN_PROGRESS"
        
        # 4. Answer questions
        for idx, sq in enumerate(saved_qs):
            # Answer correctly for first 5, incorrectly for next 5
            ans_id = "c" if idx < 5 else "a"
            is_correct = (ans_id == sq.correct_option_id)
            att_repo.save_answer(attempt.attempt_id, sq.question_id, ans_id, is_correct)
            
        # Verify persistence
        answers = att_repo.get_answers_for_attempt(attempt.attempt_id)
        assert len(answers) == 10
        correct_count = sum(1 for a in answers if a.is_correct)
        assert correct_count == 5
        
        # 5. Submit
        att_repo.update_attempt_status(attempt.attempt_id, "COMPLETED", (correct_count/10.0)*100, correct_count)
        
        final_attempt = att_repo.get_attempt_by_id(attempt.attempt_id)
        assert final_attempt.status == "COMPLETED"
        assert final_attempt.score == 50.0
        assert final_attempt.submitted_at is not None
        
        # 6. Verify duplicate check / retry loop (this is implicitly tested in AssessmentService when calling generate_assessment_for_candidate with LLM, but we can verify it doesn't crash)
