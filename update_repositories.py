import sys

content = open("app/database/repositories.py").read()

new_repos = """
from app.database.models import User, UserSession, AssessmentAttempt, AssessmentAnswer

class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_by_email(self, email: str) -> User | None:
        return self.db.execute(select(User).where(User.email == email)).scalar_one_or_none()

    def get_user_by_id(self, user_id: str) -> User | None:
        return self.db.execute(select(User).where(User.user_id == user_id)).scalar_one_or_none()

    def create_user(self, email: str, password_hash: str, role: str = "CANDIDATE", candidate_id: str | None = None) -> User:
        user = User(email=email, password_hash=password_hash, role=role, candidate_id=candidate_id)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_session(self, user_id: str, expires_at: datetime) -> UserSession:
        session = UserSession(user_id=user_id, expires_at=expires_at)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id: str) -> UserSession | None:
        return self.db.execute(select(UserSession).where(UserSession.session_id == session_id)).scalar_one_or_none()

    def delete_session(self, session_id: str) -> None:
        session = self.get_session(session_id)
        if session:
            self.db.delete(session)
            self.db.commit()


class AttemptRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_attempt_by_id(self, attempt_id: str) -> AssessmentAttempt | None:
        return self.db.execute(select(AssessmentAttempt).where(AssessmentAttempt.attempt_id == attempt_id)).scalar_one_or_none()

    def get_active_attempt(self, user_id: str, interview_id: str) -> AssessmentAttempt | None:
        return self.db.execute(
            select(AssessmentAttempt)
            .where(AssessmentAttempt.user_id == user_id, AssessmentAttempt.interview_id == interview_id)
            .order_by(AssessmentAttempt.started_at.desc())
        ).scalar_one_or_none()

    def create_attempt(self, user_id: str, candidate_id: str, interview_id: str, total_questions: int) -> AssessmentAttempt:
        attempt = AssessmentAttempt(
            user_id=user_id,
            candidate_id=candidate_id,
            interview_id=interview_id,
            total_questions=total_questions,
            status="IN_PROGRESS",
            started_at=datetime.now(UTC)
        )
        self.db.add(attempt)
        self.db.commit()
        self.db.refresh(attempt)
        return attempt

    def update_attempt_status(self, attempt_id: str, status: str, score: float = 0.0, correct_answers: int = 0) -> None:
        attempt = self.get_attempt_by_id(attempt_id)
        if attempt:
            attempt.status = status
            attempt.score = score
            attempt.correct_answers = correct_answers
            if status == "SUBMITTED":
                attempt.submitted_at = datetime.now(UTC)
            self.db.commit()

    def save_answer(self, attempt_id: str, question_id: str, selected_option_id: str, is_correct: bool) -> AssessmentAnswer:
        # check if answer already exists
        existing = self.db.execute(
            select(AssessmentAnswer)
            .where(AssessmentAnswer.attempt_id == attempt_id, AssessmentAnswer.question_id == question_id)
        ).scalar_one_or_none()
        
        if existing:
            existing.selected_option_id = selected_option_id
            existing.is_correct = is_correct
            existing.answered_at = datetime.now(UTC)
            self.db.commit()
            self.db.refresh(existing)
            return existing
            
        answer = AssessmentAnswer(
            attempt_id=attempt_id,
            question_id=question_id,
            selected_option_id=selected_option_id,
            is_correct=is_correct,
            answered_at=datetime.now(UTC)
        )
        self.db.add(answer)
        self.db.commit()
        self.db.refresh(answer)
        return answer

    def get_answers_for_attempt(self, attempt_id: str) -> list[AssessmentAnswer]:
        return list(self.db.execute(
            select(AssessmentAnswer).where(AssessmentAnswer.attempt_id == attempt_id)
        ).scalars().all())
"""

content = content + new_repos

old_iq = """                    evaluation_rubric=q.get("evaluation_rubric"),
                    source=q.get("source", "generated"),
                )"""

new_iq = """                    evaluation_rubric=q.get("evaluation_rubric"),
                    source=q.get("source", "generated"),
                    options_json=json.dumps(q.get("options", [])),
                    correct_option_id=q.get("correct_option_id", ""),
                    explanation=q.get("explanation"),
                )"""

content = content.replace(old_iq, new_iq)
open("app/database/repositories.py", "w").write(content)
