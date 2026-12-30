from datetime import UTC, datetime

import streamlit as st

from app.config import get_settings
from app.database.repositories import AuthRepository
from app.database.session import SessionLocal
from app.ui.styles import apply_global_styles

st.set_page_config(
    page_title="Resume-Job Intelligence",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_global_styles()
settings = get_settings()

def sidebar_identity() -> None:
    st.sidebar.markdown("""
<div style="padding: 1rem 0 2rem 0;">
<div style="font-size: 18px; font-weight: 700; color: #FFFFFF; letter-spacing: 0.05em; line-height: 1.2;">
RESUME–JOB<br>INTELLIGENCE
</div>
<div style="font-size: 12px; color: #A8B7AE; margin-top: 0.75rem; font-weight: 500; line-height: 1.4;">
Candidate intelligence • evidence • compatibility
</div>
</div>
    """, unsafe_allow_html=True)

def sidebar_footer() -> None:
    st.sidebar.markdown("""
<div style="margin-top: 3rem; width: 100%; padding: 1rem 0; border-top: 1px solid rgba(255,255,255,0.1);">
<div style="font-size: 11px; font-weight: 600; color: #A8B7AE; text-transform: uppercase; margin-bottom: 4px;">Local AI</div>
<div style="display: flex; align-items: center; gap: 6px; font-size: 13px; color: #FFFFFF;">
<svg width="8" height="8" viewBox="0 0 24 24" fill="#B8D36A"><circle cx="12" cy="12" r="10"></circle></svg> Ollama • Ready
</div>
</div>
    """, unsafe_allow_html=True)

def logout_button() -> None:
    if st.sidebar.button("Logout"):
        with SessionLocal() as db:
            repo = AuthRepository(db)
            if "session_id" in st.session_state:
                repo.delete_session(st.session_state["session_id"])
        st.session_state.clear()
        st.rerun()

# Define pages using Material Symbols
login_page = st.Page("pages/login.py", title="Login", icon=":material/login:")
overview_page = st.Page("pages/overview.py", title="Overview", icon=":material/dashboard:", default=True)
analyze_page = st.Page("pages/analyze.py", title="Analyze Candidates", icon=":material/analytics:")
batch_results_page = st.Page("pages/batch_results.py", title="Batch Results", icon=":material/table_chart:")
candidate_details_page = st.Page("pages/candidate_details.py", title="Candidate Details", icon=":material/person_search:")
system_status_page = st.Page("pages/system_status.py", title="System Status", icon=":material/settings:")

assessment_taker_page = st.Page("pages/assessment_taker.py", title="Take Assessment", icon=":material/assignment:", default=True)

def check_auth() -> bool:
    if "session_id" not in st.session_state:
        return False
    with SessionLocal() as db:
        repo = AuthRepository(db)
        session = repo.get_session(st.session_state["session_id"])
        expires = session.expires_at.replace(tzinfo=UTC) if session and session.expires_at.tzinfo is None else (session.expires_at if session else None)
        if not session or expires < datetime.now(UTC):
            st.session_state.clear()
            return False
        return True

sidebar_identity()

if not check_auth():
    pg = st.navigation([login_page])
else:
    role = st.session_state.get("user_role", "CANDIDATE")
    logout_button()
    if role == "ADMIN":
        pg = st.navigation(
            {
                "WORKSPACE": [overview_page, analyze_page, batch_results_page, candidate_details_page],
                "SYSTEM": [system_status_page]
            }
        )
    else: # CANDIDATE
        pg = st.navigation(
            {
                "ASSESSMENT": [assessment_taker_page]
            }
        )

sidebar_footer()
pg.run()
