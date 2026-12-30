import streamlit as st
from sqlalchemy import text

from app.database.session import SessionLocal

st.markdown("""
<div style="max-width: 900px; margin-bottom: 3rem;">
<h1 style="font-size: 52px; line-height: 1.1; margin-bottom: 1.5rem; letter-spacing: -0.02em;">Understand candidate–role compatibility before the interview begins.</h1>
<p style="font-size: 18px; color: #737373; line-height: 1.5;">
Upload a job description and candidates to evaluate compatibility, skill gaps, eligibility, and technical readiness using deterministic evidence mapping and local AI.
</p>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([1.5, 1])

with col1:
    st.markdown("""
<div style="background-color: #F5F7EC; border: 1px solid #B8D36A; border-radius: 4px; padding: 2.5rem; height: 100%;">
<div style="font-size: 13px; font-weight: 600; color: #496B5C; text-transform: uppercase; margin-bottom: 1rem; letter-spacing: 0.05em;">Intelligence Pipeline</div>
<div style="font-size: 24px; font-weight: 600; color: #173B32; line-height: 1.3; margin-bottom: 2rem;">
Evidence-driven scoring replaces semantic similarity guesses with deterministic verification.
</div>
<div style="display: flex; flex-direction: column; gap: 1rem;">
<div style="display: flex; gap: 1rem; align-items: flex-start;">
<div style="background-color: #173B32; color: #FFFFFF; width: 24px; height: 24px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; flex-shrink: 0;">1</div>
<div>
<div style="font-weight: 600; color: #171717; margin-bottom: 0.25rem;">Extract Requirements</div>
<div style="font-size: 14px; color: #737373;">Parse JD into structured verification nodes.</div>
</div>
</div>
<div style="display: flex; gap: 1rem; align-items: flex-start;">
<div style="background-color: #173B32; color: #FFFFFF; width: 24px; height: 24px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; flex-shrink: 0;">2</div>
<div>
<div style="font-weight: 600; color: #171717; margin-bottom: 0.25rem;">Extract & Match Evidence</div>
<div style="font-size: 14px; color: #737373;">Map candidate skills to requirements backed by textual evidence.</div>
</div>
</div>
<div style="display: flex; gap: 1rem; align-items: flex-start;">
<div style="background-color: #173B32; color: #FFFFFF; width: 24px; height: 24px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; flex-shrink: 0;">3</div>
<div>
<div style="font-weight: 600; color: #171717; margin-bottom: 0.25rem;">Deterministic Scoring</div>
<div style="font-size: 14px; color: #737373;">Calculate compatibility based on verifiable matches and eligibility gates.</div>
</div>
</div>
<div style="display: flex; gap: 1rem; align-items: flex-start;">
<div style="background-color: #173B32; color: #FFFFFF; width: 24px; height: 24px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; flex-shrink: 0;">4</div>
<div>
<div style="font-weight: 600; color: #171717; margin-bottom: 0.25rem;">Generate Assessment</div>
<div style="font-size: 14px; color: #737373;">Construct personalized interview questions for eligible candidates.</div>
</div>
</div>
</div>
</div>
    """, unsafe_allow_html=True)

with col2:
    with SessionLocal() as db:
        total_batches = db.execute(text("SELECT COUNT(*) FROM batch_analyses")).scalar() or 0
        total_candidates = db.execute(text("SELECT COUNT(*) FROM candidates")).scalar() or 0
        total_results = db.execute(text("SELECT COUNT(*) FROM compatibility_results")).scalar() or 0

        st.markdown("""
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase; margin-bottom: 1rem; letter-spacing: 0.05em;">System Metrics</div>
        """, unsafe_allow_html=True)

        if total_batches == 0:
            st.markdown("""
<div class="premium-card" style="text-align: center; padding: 3rem 2rem;">
<h3 style="margin-top: 0;">No historical results</h3>
<p class="secondary-text">Analyze your first batch of candidates to populate system metrics.</p>
</div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
<div class="metric-card">
<div class="metric-title">Candidates Analyzed</div>
<div class="metric-value">{total_candidates}</div>
</div>
<div class="metric-card">
<div class="metric-title">Active Batches</div>
<div class="metric-value">{total_batches}</div>
</div>
<div class="metric-card">
<div class="metric-title">Evaluations Processed</div>
<div class="metric-value">{total_results}</div>
</div>
            """, unsafe_allow_html=True)

st.markdown("<div style='margin-top: 4rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

st.markdown("""
<div style="font-size: 24px; font-weight: 600; color: #171717; margin-bottom: 1.5rem;">Platform Intelligence</div>
""", unsafe_allow_html=True)

p_col1, p_col2, p_col3, p_col4 = st.columns(4)

with p_col1:
    st.markdown("""
<div class="premium-card">
<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 0.5rem;">Evidence Graph</div>
<div class="secondary-text">Every candidate skill match is explicitly backed by raw resume evidence strings.</div>
</div>
    """, unsafe_allow_html=True)
with p_col2:
    st.markdown("""
<div class="premium-card">
<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 0.5rem;">Deterministic Scoring</div>
<div class="secondary-text">Weighted multidimensional scoring enforcing hard eligibility gates and dimensions.</div>
</div>
    """, unsafe_allow_html=True)
with p_col3:
    st.markdown("""
<div class="premium-card">
<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 0.5rem;">Counterfactual Analysis</div>
<div class="secondary-text">Identify highest-impact missing skills to simulate score improvements.</div>
</div>
    """, unsafe_allow_html=True)
with p_col4:
    st.markdown("""
<div class="premium-card">
<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 0.5rem;">RAG Assessment</div>
<div class="secondary-text">Generate personalized interview questions based strictly on the candidate's verified skills.</div>
</div>
    """, unsafe_allow_html=True)

