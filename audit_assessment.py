from app.database.session import SessionLocal
from app.database.models import InterviewSet, InterviewQuestion
from sqlalchemy import desc
import json

with SessionLocal() as db:
    i_set = db.query(InterviewSet).order_by(desc(InterviewSet.generated_at)).first()
    
    print(f"interview_id: {i_set.interview_id}")
    print(f"status: {i_set.status}")
    print(f"i_set.question_count: {i_set.question_count}")
    questions = db.query(InterviewQuestion).filter_by(interview_id=i_set.interview_id).all()
    print(f"len(questions_in_db): {len(questions)}")
