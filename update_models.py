import sys

content = open("app/database/models.py").read()

new_models = """

class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="CANDIDATE") # CANDIDATE, ADMIN
    candidate_id: Mapped[str | None] = mapped_column(String(36), nullable=True) # Link to Candidate if role == CANDIDATE
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

class UserSession(Base):
    __tablename__ = "user_sessions"

    session_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

class AssessmentAttempt(Base):
    __tablename__ = "assessment_attempts"

    attempt_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.candidate_id"), nullable=False, index=True)
    interview_id: Mapped[str] = mapped_column(ForeignKey("interview_sets.interview_id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="NOT_STARTED") # NOT_STARTED, IN_PROGRESS, SUBMITTED, EVALUATED, COMPLETED, EXPIRED, ABANDONED, EVALUATION_FAILED
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0)

class AssessmentAnswer(Base):
    __tablename__ = "assessment_answers"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),
    )

    answer_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    attempt_id: Mapped[str] = mapped_column(ForeignKey("assessment_attempts.attempt_id"), nullable=False, index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("interview_questions.question_id"), nullable=False, index=True)
    selected_option_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
"""

content = content + new_models

# Replace InterviewQuestion fields
import re

old_iq = """class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    question_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    interview_id: Mapped[str] = mapped_column(ForeignKey("interview_sets.interview_id"), nullable=False, index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1)
    category: Mapped[str] = mapped_column(String(100), default="TECHNICAL")
    target_skill: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_requirement_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    rag_source_ids: Mapped[str] = mapped_column(Text, default="[]")
    generation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_concepts: Mapped[str] = mapped_column(Text, default="[]")
    evaluation_rubric: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="generated")
    difficulty: Mapped[str] = mapped_column(String(50), default="medium")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    interview_set: Mapped[InterviewSet] = relationship(back_populates="questions")"""

new_iq = """class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    question_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    interview_id: Mapped[str] = mapped_column(ForeignKey("interview_sets.interview_id"), nullable=False, index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[str] = mapped_column(Text, default="[]") # JSON array of {id, text}
    correct_option_id: Mapped[str] = mapped_column(String(255), default="")
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    level: Mapped[int] = mapped_column(Integer, default=1)
    category: Mapped[str] = mapped_column(String(100), default="TECHNICAL")
    target_skill: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_requirement_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    rag_source_ids: Mapped[str] = mapped_column(Text, default="[]")
    generation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_concepts: Mapped[str] = mapped_column(Text, default="[]")
    evaluation_rubric: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="generated")
    difficulty: Mapped[str] = mapped_column(String(50), default="medium")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    interview_set: Mapped[InterviewSet] = relationship(back_populates="questions")"""

content = content.replace(old_iq, new_iq)
open("app/database/models.py", "w").write(content)

