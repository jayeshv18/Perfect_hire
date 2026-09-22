import streamlit as st

from app.config import get_settings
from app.ui.styles import apply_global_styles

# Page configuration must be the first Streamlit command
st.set_page_config(
    page_title="Resume-Job Intelligence",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply global custom styles
apply_global_styles()

settings = get_settings()

def global_header() -> None:
    st.markdown(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem;">
            <div>
                <h2 style="margin: 0;">Resume–Job Intelligence</h2>
                <div class="secondary-text">AI-powered candidate–job compatibility and placement intelligence</div>
            </div>
            <div style="text-align: right;">
                <div style="font-weight: 500; font-size: 0.9rem;">Environment: <span style="color: #667085;">{settings.app_env.capitalize()}</span></div>
                <div style="font-weight: 500; font-size: 0.9rem;">Status: <span style="color: #16805A;">Local AI • Ready</span></div>
            </div>
        </div>
        <hr style="margin-top: 0; border-color: #E4E7EC;">
    """, unsafe_allow_html=True)

# Define pages
overview_page = st.Page("pages/overview.py", title="Overview", icon="🏠", default=True)
analyze_page = st.Page("pages/analyze.py", title="Analyze Candidates", icon="📊")
batch_results_page = st.Page("pages/batch_results.py", title="Batch Results", icon="📋")
candidate_details_page = st.Page("pages/candidate_details.py", title="Candidate Details", icon="👤")
system_status_page = st.Page("pages/system_status.py", title="System Status", icon="⚙️")

pg = st.navigation(
    {
        "Navigation": [overview_page, analyze_page, batch_results_page, candidate_details_page],
        "System": [system_status_page]
    }
)

global_header()
pg.run()
