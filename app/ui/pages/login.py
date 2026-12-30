from datetime import UTC, datetime, timedelta

import streamlit as st

from app.database.repositories import AuthRepository
from app.database.session import SessionLocal

st.header("Login")

def login() -> None:
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")
    
    if st.button("Login"):
        with SessionLocal() as db:
            repo = AuthRepository(db)
            user = repo.get_user_by_email(email)
            if user and user.password_hash == password: # Simple matching for this implementation
                expires = datetime.now(UTC) + timedelta(hours=24)
                session = repo.create_session(user.user_id, expires)
                st.session_state["session_id"] = session.session_id
                st.session_state["user_role"] = user.role
                st.session_state["user_id"] = user.user_id
                if user.candidate_id:
                    st.session_state["candidate_id"] = user.candidate_id
                st.success("Logged in successfully!")
                st.rerun()
            else:
                st.error("Invalid credentials")

login()
