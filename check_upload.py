from app.database.session import SessionLocal
from app.database.models import ResumeDocument

with SessionLocal() as db:
    resumes = db.query(ResumeDocument).all()
    for r in resumes[-5:]:
        print(f"File: {r.filename} | Size: {r.file_size} | Hash: {r.sha256}")
