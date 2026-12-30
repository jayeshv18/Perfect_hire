import json

import streamlit as st
from sqlalchemy import select

from app.database.models import CompatibilityResult, InterviewSet, InterviewQuestion
from app.database.repositories import AttemptRepository, InterviewRepository
from app.database.session import SessionLocal

st.header("Take Assessment")

from typing import Any
def get_candidate_assessment(db: Any, candidate_id: str) -> InterviewSet | None:
    # Find the latest GENERATED interview for this candidate
    result = db.execute(
        select(InterviewSet)
        .join(CompatibilityResult)
        .where(CompatibilityResult.candidate_id == candidate_id)
        .where(InterviewSet.status == "GENERATED")
        .order_by(InterviewSet.generated_at.desc())
    ).scalar_one_or_none()
    return result # type: ignore

from app.database.models import AssessmentAttempt
def start_or_load_attempt(db: Any, user_id: str, candidate_id: str, interview_id: str, total_questions: int) -> AssessmentAttempt:
    repo = AttemptRepository(db)
    attempt = repo.get_active_attempt(user_id, interview_id)
    if not attempt or attempt.status not in ["NOT_STARTED", "IN_PROGRESS"]:
        attempt = repo.create_attempt(user_id, candidate_id, interview_id, total_questions)
    return attempt

def get_questions(db: Any, interview_id: str) -> list[InterviewQuestion]:
    repo = InterviewRepository(db)
    return repo.get_interview_questions(interview_id)

def calculate_score(db: Any, attempt: AssessmentAttempt, questions: list[InterviewQuestion]) -> tuple[float, int]:
    repo = AttemptRepository(db)
    answers = repo.get_answers_for_attempt(attempt.attempt_id)
    correct_count = sum(1 for a in answers if a.is_correct)
    score = (correct_count / len(questions)) * 100 if questions else 0
    repo.update_attempt_status(attempt.attempt_id, "COMPLETED", score, correct_count)
    return score, correct_count

def render_results(attempt: AssessmentAttempt) -> None:
    st.success("Assessment Completed!")
    st.subheader("Results")
    st.write(f"**Score:** {attempt.score:.1f}%")
    st.write(f"**Correct Answers:** {attempt.correct_answers} / {attempt.total_questions}")
    # Cannot show correct answers as per requirement.

def render_assessment() -> None:
    if "user_id" not in st.session_state or "candidate_id" not in st.session_state:
        st.warning("Candidate profile not linked. Please contact admin.")
        return

    user_id = st.session_state["user_id"]
    candidate_id = st.session_state["candidate_id"]

    with SessionLocal() as db:
        iset = get_candidate_assessment(db, candidate_id)
        if not iset:
            st.info("No active assessments found for your profile.")
            return

        questions = get_questions(db, iset.interview_id)
        if not questions:
            st.error("Assessment has no questions.")
            return

        attempt = start_or_load_attempt(db, user_id, candidate_id, iset.interview_id, len(questions))
        st.session_state["attempt_id"] = attempt.attempt_id
        
        if attempt.status in ["SUBMITTED", "COMPLETED"]:
            render_results(attempt)
            return

        if "current_q_idx" not in st.session_state:
            st.session_state["current_q_idx"] = 0

        idx = st.session_state["current_q_idx"]
        q = questions[idx]
        
        st.subheader(f"Question {idx + 1} of {len(questions)}")
        st.write(q.question)
        
        # Parse options
        options = []
        try:
            options = json.loads(q.options_json)
        except:
            st.error("Error loading question options.")
            
        repo = AttemptRepository(db)
        answers = repo.get_answers_for_attempt(attempt.attempt_id)
        answer_map = {a.question_id: a.selected_option_id for a in answers}
        
        current_selection = answer_map.get(q.question_id)
        
        # Display options
        option_texts = [o["text"] for o in options]
        option_ids = [o["id"] for o in options]
        
        selected_index = option_ids.index(current_selection) if current_selection in option_ids else None
        
        choice = st.radio("Select an option:", option_texts, index=selected_index, key=f"q_{q.question_id}")
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        if col1.button("Previous", disabled=(idx == 0)):
            st.session_state["current_q_idx"] -= 1
            st.rerun()
            
        if col2.button("Save & Next"):
            if choice:
                opt_id = option_ids[option_texts.index(choice)]
                is_correct = (opt_id == q.correct_option_id)
                repo.save_answer(attempt.attempt_id, q.question_id, opt_id, is_correct)
            
            if idx < len(questions) - 1:
                st.session_state["current_q_idx"] += 1
            st.rerun()
            
        if idx == len(questions) - 1:
            if col3.button("Submit Assessment", type="primary"):
                if choice:
                    opt_id = option_ids[option_texts.index(choice)]
                    is_correct = (opt_id == q.correct_option_id)
                    repo.save_answer(attempt.attempt_id, q.question_id, opt_id, is_correct)
                calculate_score(db, attempt, questions)
                st.rerun()

render_assessment()
