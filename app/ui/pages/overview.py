import streamlit as st

st.header("Find the right candidate for the right role.")
st.markdown("""
<div style="font-size: 1.1rem; color: #667085; max-width: 800px; margin-bottom: 2rem;">
    Upload a job description and one or more resumes to evaluate compatibility, skill gaps, eligibility, and interview readiness.
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([1, 2])

with col1:
    if st.button("Analyze Candidates", type="primary", use_container_width=True):
        st.switch_page("pages/analyze.py")
        
    st.markdown("""
    <div style="margin-top: 2rem; border-left: 4px solid #173B6C; padding-left: 1rem;">
        <h4 style="margin-top: 0; margin-bottom: 0.5rem; color: #172033;">Core Capabilities</h4>
        <ul style="color: #667085; line-height: 1.6; padding-left: 1.2rem; margin: 0;">
            <li>Compatibility scoring</li>
            <li>Evidence-backed skill matching</li>
            <li>Skill gap analysis</li>
            <li>Conditional mock interviews</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

with col2:
    from sqlalchemy import text

    from app.database.session import SessionLocal
    
    with SessionLocal() as db:
        # Fetch actual metrics from database
        total_batches = db.execute(text("SELECT COUNT(*) FROM batch_analyses")).scalar() or 0
        total_candidates = db.execute(text("SELECT COUNT(*) FROM candidates")).scalar() or 0
        total_results = db.execute(text("SELECT COUNT(*) FROM compatibility_results")).scalar() or 0
        
        if total_batches == 0:
            st.markdown("""
            <div style="background-color: #FFFFFF; border: 1px solid #E4E7EC; border-radius: 8px; padding: 3rem; text-align: center;">
                <h3 style="color: #172033; margin-bottom: 0.5rem;">No historical results</h3>
                <p style="color: #667085; margin: 0;">Analyze your first batch of candidates to see metrics here.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("#### System Activity")
            metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
            with metrics_col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-size: 0.875rem; color: #667085; font-weight: 500; margin-bottom: 0.5rem;">Total Batches</div>
                    <div style="font-size: 1.5rem; color: #172033; font-weight: 600;">{total_batches}</div>
                </div>
                """, unsafe_allow_html=True)
            with metrics_col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-size: 0.875rem; color: #667085; font-weight: 500; margin-bottom: 0.5rem;">Total Candidates</div>
                    <div style="font-size: 1.5rem; color: #172033; font-weight: 600;">{total_candidates}</div>
                </div>
                """, unsafe_allow_html=True)
            with metrics_col3:
                st.markdown(f"""
                <div class="metric-card">
                    <div style="font-size: 0.875rem; color: #667085; font-weight: 500; margin-bottom: 0.5rem;">Evaluations</div>
                    <div style="font-size: 1.5rem; color: #172033; font-weight: 600;">{total_results}</div>
                </div>
                """, unsafe_allow_html=True)
