from app.database.session import SessionLocal
from app.database.repositories import AuthRepository
from app.database.models import User

with SessionLocal() as db:
    repo = AuthRepository(db)
    user = repo.get_user_by_email("admin@example.com")
    if not user:
        print("Creating admin...")
        repo.create_user("admin@example.com", "admin", "ADMIN")
        print("Admin created")
