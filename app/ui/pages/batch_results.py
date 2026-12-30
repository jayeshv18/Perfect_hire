import streamlit as st
from sqlalchemy import text

from app.database.repositories import CompatibilityRepository, ResumeRepository
from app.database.session import SessionLocal
from app.ui.components.charts import plot_eligibility_funnel, plot_score_distribution
from app.ui.components.utils import escape_html
from app.ui.styles import render_badge

st.markdown("""
<div style="max-width: 900px; margin-bottom: 2rem;">
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase; margin-bottom: 0.5rem; letter-spacing: 0.05em;">Analytics Workspace</div>
<h1 style="font-size: 42px; line-height: 1.1; margin-bottom: 1rem; letter-spacing: -0.02em;">Batch Results</h1>
<p style="font-size: 16px; color: #737373;">Evaluate cohort compatibility, eligibility funnels, and score distributions.</p>
</div>
""", unsafe_allow_html=True)

if "current_batch_id" not in st.session_state:
    st.markdown("""
<div class="premium-card" style="text-align: center; padding: 4rem 2rem;">
<h3 style="margin-top: 0;">No active batch selected</h3>
<p class="secondary-text">Go to 'Analyze Candidates' to process a new batch, or select a historical batch below.</p>
</div>
    """, unsafe_allow_html=True)
    with SessionLocal() as db:
        batches = db.execute(text("SELECT batch_id, created_at FROM batch_analyses ORDER BY created_at DESC LIMIT 10")).fetchall()
        if batches:
            selected_batch = st.selectbox("Recent Batches", options=[b[0] for b in batches])
            if st.button("Load Batch", type="primary"):
                st.session_state["current_batch_id"] = selected_batch
                st.rerun()
else:
    batch_id = st.session_state["current_batch_id"]

    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        resume_repo = ResumeRepository(db)

        resumes = resume_repo.get_batch_resumes(batch_id)

        if not resumes:
            st.warning("No resumes found for this batch.")
        else:
            total_candidates = len(resumes)
            processed = sum(1 for r in resumes if r.processing_status == "completed")

            eligible_count = 0
            scores = []
            table_data = []

            for r in resumes:
                result = compat_repo.get_result_by_candidate(str(r.candidate_id), batch_id)
                status_text = r.processing_status.upper()

                if status_text == "COMPLETED":
                    status_badge = render_badge("COMPLETED", "success")
                elif status_text == "FAILED":
                    status_badge = render_badge("FAILED", "error")
                elif status_text == "PROCESSING":
                    status_badge = render_badge("PROCESSING", "warning")
                else:
                    status_badge = render_badge(status_text, "neutral")

                score_val = 0.0
                if result:
                    score_val = result.final_score
                    scores.append(score_val)
                    if result.eligible:
                        eligible_count += 1
                        eligibility = render_badge("Eligible", "success")
                    else:
                        eligibility = render_badge("Not Eligible", "error")
                    score_str = f"{result.final_score:.1f}"
                else:
                    eligibility = '<span style="color: #737373;">-</span>'
                    score_str = "-"

                table_data.append({
                    "Candidate": r.candidate.name,
                    "Filename": r.filename,
                    "Compatibility": score_str,
                    "score_val": score_val,
                    "Eligibility": eligibility,
                    "is_eligible": result.eligible if result else False,
                    "Status": status_badge,
                    "status_raw": status_text,
                    "candidate_id": str(r.candidate_id)
                })

            st.markdown(f"""
<div style="display: flex; gap: 2rem; align-items: flex-end; margin-bottom: 2rem; border-bottom: 1px solid #D9D7D1; padding-bottom: 1rem;">
<div>
<div style="font-size: 64px; font-weight: 700; color: #171717; line-height: 1; letter-spacing: -0.02em;">{total_candidates}</div>
<div style="font-size: 14px; font-weight: 600; color: #737373; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 0.5rem;">Candidates Analyzed</div>
</div>
<div style="padding-bottom: 0.5rem;">
<div style="font-size: 14px; color: #737373;">Batch ID: <span style="font-family: monospace;">{batch_id}</span></div>
</div>
</div>
            """, unsafe_allow_html=True)

            # Analytics Layout
            col1, col2 = st.columns([1.5, 1])
            with col1:
                st.markdown('<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Compatibility Distribution</div>', unsafe_allow_html=True)
                if len(scores) >= 1:
                    fig_dist = plot_score_distribution(scores)
                    if fig_dist:
                        st.plotly_chart(fig_dist, use_container_width=True, config={'displayModeBar': False})
                else:
                    st.info("Not enough data to display score distribution.")
            with col2:
                st.markdown('<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Eligibility Funnel</div>', unsafe_allow_html=True)
                fig_funnel = plot_eligibility_funnel(total_candidates, processed, eligible_count)
                if fig_funnel:
                    st.plotly_chart(fig_funnel, use_container_width=True, config={'displayModeBar': False})
                else:
                    st.info("Not enough data to display eligibility funnel.")

            st.markdown("<div style='margin-top: 2rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

            # Candidate Table with minimal filtering
            st.markdown('<div style="font-size: 18px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Candidate Results</div>', unsafe_allow_html=True)

            f_col1, f_col2 = st.columns([1, 3])
            with f_col1:
                filter_status = st.selectbox("Filter Eligibility", ["All", "Eligible", "Not Eligible"])

            filtered_data = table_data
            if filter_status == "Eligible":
                filtered_data = [d for d in table_data if d["is_eligible"]]
            elif filter_status == "Not Eligible":
                filtered_data = [d for d in table_data if not d["is_eligible"] and d["status_raw"] == "COMPLETED"]

            # Sort by score descending
            filtered_data.sort(key=lambda x: float(x["score_val"]) if x["score_val"] is not None else 0.0, reverse=True)

            html_table = "<table><thead><tr><th>Candidate</th><th>Filename</th><th>Compatibility</th><th>Eligibility</th><th>Status</th><th>Action</th></tr></thead><tbody>"
            for row in filtered_data:
                c_id = row['candidate_id']
                html_table += f"""
<tr>
<td><strong>{escape_html(str(row['Candidate']))}</strong></td>
<td><span class='secondary-text'>{escape_html(str(row['Filename']))}</span></td>
<td style="font-weight: 600; color: #173B32;">{row['Compatibility']}</td>
<td>{row['Eligibility']}</td>
<td>{row['Status']}</td>
<td style="font-size: 12px; color: #737373;">View Details &rarr;</td>
</tr>
                """
            html_table += "</tbody></table>"

            st.markdown(html_table, unsafe_allow_html=True)

            st.markdown("""
<div style="background-color: #F5F7EC; border: 1px solid #B8D36A; border-radius: 4px; padding: 1rem; margin-top: 1rem; font-size: 14px; color: #496B5C;">
<strong>To view deep analytics for a candidate:</strong> Select the candidate from the dropdown below and navigate to the Candidate Details page.
</div>
            """, unsafe_allow_html=True)

            cand_options = [str(d["candidate_id"]) for d in filtered_data]
            def format_cand(x: str) -> str:
                for d in table_data:
                    if str(d["candidate_id"]) == x:
                        return str(d["Candidate"])
                return x
            selected_cand = st.selectbox("Select Candidate for Deep Analysis", options=cand_options, format_func=format_cand)

            if st.button("View Candidate Profile", type="primary"):
                st.session_state["selected_candidate_id"] = selected_cand
                st.switch_page("pages/candidate_details.py")
