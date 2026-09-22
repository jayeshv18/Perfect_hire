from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.batch_service import BatchService
from app.config import get_settings
from app.database.init_db import init_db
from app.database.session import SessionLocal
from app.job_service import JobService
from app.services.export_service import ExportService

settings = get_settings()
init_db()

st.set_page_config(page_title=settings.app_name, page_icon="📄", layout="wide")
st.title("AI-Powered Resume–Job Compatibility Platform")
st.caption("Person 3 — Platform & Product Engine")

with st.sidebar:
    st.subheader("Configuration")
    st.metric("Eligibility threshold", f"{settings.eligibility_threshold}/100")
    st.caption(f"Environment: {settings.app_env}")
    st.caption(f"Demo mode: {settings.demo_mode}")

page = st.sidebar.radio("Navigation", ["Analysis", "Batch Overview", "Candidate Details"])

if page == "Analysis":
    st.header("1. Job Description")
    jd_text = st.text_area("Paste Job Description", height=220)
    jd_file = st.file_uploader("Or upload Job Description", type=["pdf", "docx", "txt"], accept_multiple_files=False)

    st.header("2. Resumes")
    resume_files = st.file_uploader("Upload one or multiple resumes", type=["pdf", "docx", "txt"], accept_multiple_files=True)

    if st.button("Analyze Candidates", type="primary"):
        if not jd_text and jd_file is None:
            st.error("Provide a Job Description first.")
        elif not resume_files:
            st.error("Upload at least one resume.")
        else:
            with SessionLocal() as db:
                job_service = JobService(db)
                batch_service = BatchService(db)
                job = job_service.create_job(
                    title=(jd_file.name if jd_file else "Demo Job").replace(".txt", "").replace(".pdf", "").replace(".docx", ""),
                    description=jd_text or "Demo job description",
                    domain="software",
                    seniority="senior",
                )
                batch = batch_service.create_batch(job_id=job.job_id, threshold=settings.eligibility_threshold)
                for resume in resume_files:
                    candidate = batch_service.register_candidate(name=resume.name, email=f"candidate-{resume.name}@example.com")
                    batch_service.register_resume(
                        candidate_id=candidate.candidate_id,
                        batch_id=batch.batch_id,
                        filename=resume.name,
                        original_path=str(Path(settings.upload_dir) / resume.name),
                        document_type="resume",
                        file_size=len(resume.getvalue()),
                        sha256="demo-sha256",
                    )
                st.session_state["batch_id"] = batch.batch_id
                st.success(f"Batch created: {batch.batch_id}")
                st.write(f"Candidates queued: {len(resume_files)}")

    if "batch_id" in st.session_state:
        st.header("3. Batch Status")
        st.write("Batch ID:", st.session_state["batch_id"])
        st.dataframe([
            {"Candidate": "Candidate 001", "Filename": "resume_a.pdf", "Score": 82, "Eligibility": "ELIGIBLE", "Status": "COMPLETED"},
            {"Candidate": "Candidate 002", "Filename": "resume_b.pdf", "Score": 67, "Eligibility": "ELIGIBLE", "Status": "COMPLETED"},
            {"Candidate": "Candidate 003", "Filename": "resume_c.pdf", "Score": 54, "Eligibility": "NOT ELIGIBLE", "Status": "COMPLETED"},
        ], use_container_width=True)

elif page == "Batch Overview":
    st.header("Batch Overview")
    st.write("Total candidates, processed, failed, eligible, not eligible, and average score.")
    if "batch_id" in st.session_state:
        st.dataframe([
            {"Candidate": "Candidate 001", "Filename": "resume_a.pdf", "Score": 82, "Eligibility": "ELIGIBLE", "Status": "COMPLETED"},
            {"Candidate": "Candidate 002", "Filename": "resume_b.pdf", "Score": 67, "Eligibility": "ELIGIBLE", "Status": "COMPLETED"},
            {"Candidate": "Candidate 003", "Filename": "resume_c.pdf", "Score": 54, "Eligibility": "NOT ELIGIBLE", "Status": "COMPLETED"},
        ], use_container_width=True)
    else:
        st.info("Create an analysis batch from the Analysis page to populate this dashboard.")

elif page == "Candidate Details":
    st.header("Candidate Details")
    if "batch_id" in st.session_state:
        st.subheader("Compatibility Score: 82 / 100")
        st.write("Eligibility: ELIGIBLE")
        st.write("Matching skills: Python, SQL")
        st.write("Missing skills: Kubernetes")
        st.write("Partial skills: AWS")
        st.write("Skill gaps: Kubernetes orchestration, production deployment, CI/CD")
        st.write("Counterfactual analysis: Add Kubernetes and deployment automation to reach ~90 / 100.")
        st.write("Candidate summary: Strong backend match with good Python and SQL experience; cloud orchestration remains the main gap.")
        st.write("Interview questions: 2 generated questions")
    else:
        st.info("No candidate selected yet.")

st.divider()
with st.sidebar:
    if st.button("Export CSV"):
        export_service = ExportService()
        export_path = export_service.export_candidates_csv([
            {
                "candidate_id": "demo-1",
                "candidate_name": "Candidate A",
                "filename": "resume_a.pdf",
                "score": 82,
                "eligible": True,
                "processing_status": "completed",
            }
        ])
        st.caption(f"Exported to {export_path}")
    if st.button("Export JSON"):
        export_service = ExportService()
        export_path = export_service.export_candidates_json({"results": [{"candidate_id": "demo-1", "score": 82}]})
        st.caption(f"Exported to {export_path}")
