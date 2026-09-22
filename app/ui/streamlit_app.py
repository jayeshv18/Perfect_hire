from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st
from sqlalchemy import text

from app.batch_service import BatchService
from app.config import get_settings
from app.database.init_db import init_db
from app.database.repositories import CompatibilityRepository, ResumeRepository
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator
from app.services.export_service import ExportService

settings = get_settings()
init_db()

st.set_page_config(page_title=settings.app_name, page_icon="📄", layout="wide")
st.title("AI-Powered Resume–Job Compatibility Platform")

with st.sidebar:
    st.subheader("Configuration")
    st.metric("Eligibility threshold", f"{settings.eligibility_threshold}/100")
    st.caption(f"Environment: {settings.app_env}")
    st.caption(f"Demo mode: {settings.demo_mode}")

page = st.sidebar.radio("Navigation", ["Analysis", "Batch Overview", "Candidate Details"])

# Helper to save uploaded file
def save_uploaded_file(uploaded_file: Any) -> str:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return str(file_path)

if page == "Analysis":
    st.header("1. Job Description")
    jd_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"], accept_multiple_files=False)

    st.header("2. Resumes")
    resume_files = st.file_uploader("Upload one or multiple resumes", type=["pdf", "docx", "txt"], accept_multiple_files=True)

    if st.button("Analyze Candidates", type="primary"):
        if not jd_file:
            st.error("Provide a Job Description first.")
        elif not resume_files:
            st.error("Upload at least one resume.")
        else:
            with st.spinner("Processing..."):
                jd_path = save_uploaded_file(jd_file)
                
                # Use UnifiedAnalysisService to get real JobProfile
                unified_service = UnifiedAnalysisService()
                job_profile = unified_service.intelligence.process_job_document(jd_path)
                
                with SessionLocal() as db:
                    job_service = JobService(db)
                    batch_service = BatchService(db)
                    
                    job = job_service.create_job(
                        title=job_profile.title,
                        description="Extracted via intelligence service",
                        domain=job_profile.domain,
                        seniority=job_profile.seniority,
                    )
                    batch = batch_service.create_batch(job_id=job.job_id, threshold=settings.eligibility_threshold)
                    
                    resume_docs = []
                    for resume in resume_files:
                        r_path = save_uploaded_file(resume)
                        candidate = batch_service.register_candidate(name=resume.name, email=f"candidate-{resume.name}@example.com")
                        resume_doc = batch_service.register_resume(
                            candidate_id=candidate.candidate_id,
                            batch_id=batch.batch_id,
                            filename=resume.name,
                            original_path=r_path,
                            document_type="resume",
                            file_size=len(resume.getvalue()),
                            sha256="sha256-hash-placeholder",
                        )
                        resume_docs.append(resume_doc)
                        
                    st.session_state["batch_id"] = str(batch.batch_id)
                    
                # Process the batch outside of DB session block to avoid long locking
                orchestrator = BatchOrchestrator()
                processed = orchestrator.process_batch(str(batch.batch_id), job_profile, resume_docs)
                
                st.success(f"Batch processing completed: {batch.batch_id}")

    if "batch_id" in st.session_state:
        st.header("3. Batch Status")
        st.write("Batch ID:", st.session_state["batch_id"])
        
        with SessionLocal() as db:
            compat_repo = CompatibilityRepository(db)
            resume_repo = ResumeRepository(db)
            
            resumes = resume_repo.get_batch_resumes(st.session_state["batch_id"])
            table_data = []
            for r in resumes:
                result = compat_repo.get_result_by_candidate(str(r.candidate_id))
                if result:
                    table_data.append({
                        "Candidate": r.candidate.name,
                        "Filename": r.filename,
                        "Score": result.final_score,
                        "Eligibility": "ELIGIBLE" if result.eligible else "NOT ELIGIBLE",
                        "Status": r.processing_status
                    })
                else:
                    table_data.append({
                        "Candidate": r.candidate.name,
                        "Filename": r.filename,
                        "Score": "-",
                        "Eligibility": "-",
                        "Status": r.processing_status
                    })
                    
            st.dataframe(table_data, use_container_width=True)

elif page == "Batch Overview":
    st.header("Batch Overview")
    if "batch_id" in st.session_state:
        with SessionLocal() as db:
            compat_repo = CompatibilityRepository(db)
            resume_repo = ResumeRepository(db)
            
            resumes = resume_repo.get_batch_resumes(st.session_state["batch_id"])
            table_data = []
            for r in resumes:
                result = compat_repo.get_result_by_candidate(str(r.candidate_id))
                if result:
                    table_data.append({
                        "Candidate": r.candidate.name,
                        "Filename": r.filename,
                        "Score": result.final_score,
                        "Eligibility": "ELIGIBLE" if result.eligible else "NOT ELIGIBLE",
                        "Status": r.processing_status
                    })
            st.dataframe(table_data, use_container_width=True)
    else:
        st.info("Create an analysis batch from the Analysis page to populate this dashboard.")

elif page == "Candidate Details":
    st.header("Candidate Details")
    if "batch_id" in st.session_state:
        with SessionLocal() as db:
            compat_repo = CompatibilityRepository(db)
            resume_repo = ResumeRepository(db)
            
            resumes = resume_repo.get_batch_resumes(st.session_state["batch_id"])
            if not resumes:
                st.info("No candidates found.")
            else:
                selected_candidate = st.selectbox("Select Candidate", resumes, format_func=lambda x: f"{x.candidate.name} ({x.filename})")
                
                if selected_candidate:
                    result = compat_repo.get_result_by_candidate(str(selected_candidate.candidate_id))
                    if result:
                        st.subheader(f"Compatibility Score: {result.final_score:.1f} / 100")
                        
                        if result.eligible:
                            st.success("Eligibility: ELIGIBLE")
                        else:
                            # Show if it's blocked by a mandatory requirement
                            if not result.mandatory_requirements_satisfied:
                                # Fetch the blocking gaps
                                blocking_gaps = db.execute(
                                    text(f"SELECT j.requirement_name FROM skill_gaps g JOIN job_requirements j ON g.requirement_id = j.requirement_id WHERE g.candidate_id = '{result.candidate_id}' AND g.severity = 'HIGH'")
                                ).fetchall()
                                blocking_names = ", ".join([g[0] for g in blocking_gaps]) if blocking_gaps else "Unknown"
                                st.error(f"Eligibility: NOT ELIGIBLE\n\nBlocking requirement: {blocking_names}")
                            else:
                                st.error("Eligibility: NOT ELIGIBLE (Score below threshold)")
                        
                        import json
                        summary = json.loads(result.explanation_json).get("summary", "") if isinstance(result.explanation_json, str) else result.explanation_json.get("summary", "")
                        st.markdown(summary)
                        
                        st.write("Detailed Breakdown:")
                        st.write(f"- Skill Score: {result.skill_score}")
                        st.write(f"- Experience Score: {result.experience_score}")
                        st.write(f"- Semantic Score: {result.semantic_score}")
                        
                    else:
                        st.info("Results not available yet.")
    else:
        st.info("No batch running.")

st.divider()
with st.sidebar:
    if st.button("Export CSV"):
        export_service = ExportService()
        if "batch_id" in st.session_state:
            with SessionLocal() as db:
                compat_repo = CompatibilityRepository(db)
                resume_repo = ResumeRepository(db)
                resumes = resume_repo.get_batch_resumes(st.session_state["batch_id"])
                
                data = []
                for r in resumes:
                    res = compat_repo.get_result_by_candidate(str(r.candidate_id))
                    if res:
                        data.append({
                            "candidate_id": str(r.candidate_id),
                            "candidate_name": r.candidate.name,
                            "filename": r.filename,
                            "score": res.final_score,
                            "eligible": res.eligible,
                            "processing_status": "completed",
                        })
                
                export_path = export_service.export_candidates_csv(data)
                st.caption(f"Exported to {export_path}")
        else:
            st.warning("No batch to export.")
