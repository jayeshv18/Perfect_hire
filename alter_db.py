from sqlalchemy import text
from app.database.session import SessionLocal, engine
from app.database.models import Base

# Create missing tables
Base.metadata.create_all(bind=engine)

# Add missing columns to users
with SessionLocal() as db:
    try:
        db.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255) NOT NULL DEFAULT 'password';"))
        db.execute(text("ALTER TABLE users ADD COLUMN candidate_id VARCHAR(36);"))
        
        # Add options to interview_questions
        db.execute(text("ALTER TABLE interview_questions ADD COLUMN options_json TEXT DEFAULT '[]';"))
        db.execute(text("ALTER TABLE interview_questions ADD COLUMN correct_option_id VARCHAR(255) DEFAULT '';"))
        db.execute(text("ALTER TABLE interview_questions ADD COLUMN explanation TEXT;"))
        db.commit()
    except Exception as e:
        print(f"Error altering (might already exist): {e}")

    # Now create the admin user
    from app.database.repositories import AuthRepository
    repo = AuthRepository(db)
    user = repo.get_user_by_email("admin@example.com")
    if not user:
        print("Creating admin user...")
        repo.create_user("Admin", "admin@example.com", "admin", "ADMIN")
        print("Admin user created")
