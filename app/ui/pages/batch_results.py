import streamlit as st
from sqlalchemy import text

from app.database.repositories import CompatibilityRepository, ResumeRepository
from app.database.session import SessionLocal
from app.ui.styles import render_badge, render_metric_card

st.header("Batch Results")

if "current_batch_id" not in st.session_state:
    st.markdown("""
    <div style="background-color: #FFFFFF; border: 1px solid #E4E7EC; border-radius: 8px; padding: 3rem; text-align: center;">
        <h3 style="color: #172033; margin-bottom: 0.5rem;">No batch selected</h3>
        <p style="color: #667085; margin: 0;">Go to 'Analyze Candidates' to process a new batch, or select a historical batch below.</p>
    </div>
    """, unsafe_allow_html=True)
    # Allow selection of historical batches
    with SessionLocal() as db:
        batches = db.execute(text("SELECT batch_id, created_at FROM batch_analyses ORDER BY created_at DESC LIMIT 10")).fetchall()
        if batches:
            selected_batch = st.selectbox("Recent Batches", options=[b[0] for b in batches])
            if st.button("Load Batch"):
                st.session_state["current_batch_id"] = selected_batch
                st.rerun()
else:
    batch_id = st.session_state["current_batch_id"]
    st.write(f"**Batch ID:** `{batch_id}`")
    
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        resume_repo = ResumeRepository(db)
        
        resumes = resume_repo.get_batch_resumes(batch_id)
        
        if not resumes:
            st.warning("No resumes found for this batch.")
        else:
            total_candidates = len(resumes)
            processed = sum(1 for r in resumes if r.processing_status == "completed")
            failed = sum(1 for r in resumes if r.processing_status == "failed")
            
            # Count eligible
            eligible_count = 0
            ineligible_count = 0
            
            table_data = []
            
            for r in resumes:
                result = compat_repo.get_result_by_candidate(str(r.candidate_id))
                
                status_text = r.processing_status.upper()
                if status_text == "COMPLETED":
                    status_badge = render_badge("COMPLETED", "success")
                elif status_text == "FAILED":
                    status_badge = render_badge("FAILED", "error")
                elif status_text == "PROCESSING":
                    status_badge = render_badge("PROCESSING", "warning")
                else:
                    status_badge = render_badge(status_text, "neutral")
                    
                if result:
                    if result.eligible:
                        eligible_count += 1
                        eligibility = render_badge("Eligible", "success")
                    else:
                        ineligible_count += 1
                        eligibility = render_badge("Not Eligible", "error")
                    
                    score = f"{result.final_score:.1f}"
                else:
                    eligibility = "-"
                    score = "-"
                    
                table_data.append({
                    "Candidate": r.candidate.name,
                    "Filename": r.filename,
                    "Compatibility": score,
                    "Eligibility": eligibility,
                    "Status": status_badge,
                    "candidate_id": str(r.candidate_id)
                })
            
            # Metrics Row
            m1, m2, m3, m4, m5 = st.columns(5)
            with m1:
                st.markdown(render_metric_card("Total", str(total_candidates)), unsafe_allow_html=True)
            with m2:
                st.markdown(render_metric_card("Processed", str(processed)), unsafe_allow_html=True)
            with m3:
                st.markdown(render_metric_card("Eligible", str(eligible_count)), unsafe_allow_html=True)
            with m4:
                st.markdown(render_metric_card("Ineligible", str(ineligible_count)), unsafe_allow_html=True)
            with m5:
                st.markdown(render_metric_card("Failed", str(failed)), unsafe_allow_html=True)
                
            st.markdown("### Candidate Results")
            
            # Sort/Filter placeholder (can be expanded via dataframe columns natively)
            st.write("Click on column headers to sort.")
            
            # Render HTML table to support badges
            html_table = "<table><thead><tr><th>Candidate</th><th>Filename</th><th>Compatibility</th><th>Eligibility</th><th>Status</th></tr></thead><tbody>"
            for row in table_data:
                html_table += f"<tr><td>{row['Candidate']}</td><td>{row['Filename']}</td><td>{row['Compatibility']}</td><td>{row['Eligibility']}</td><td>{row['Status']}</td></tr>"
            html_table += "</tbody></table>"
            
            st.markdown(html_table, unsafe_allow_html=True)
            
            st.divider()
            st.markdown("Select a candidate in the **Candidate Details** page for deep analysis.")
