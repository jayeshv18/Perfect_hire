import time
from pathlib import Path

import streamlit as st

from app.batch_service import BatchService
from app.config import get_settings
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator

settings = get_settings()

from typing import Any
def save_uploaded_file(uploaded_file: Any) -> str:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return str(file_path)

st.header("Analyze Candidates")

# STEP 1: Job Description
st.markdown("### STEP 1: Job Description")
jd_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"], accept_multiple_files=False)
if jd_file:
    st.markdown(f"**Selected:** {jd_file.name} ({jd_file.size / 1024:.1f} KB)")

st.divider()

# STEP 2: Resumes
st.markdown("### STEP 2: Candidate Resumes")
resume_files = st.file_uploader("Upload one or multiple resumes", type=["pdf", "docx", "txt"], accept_multiple_files=True)
if resume_files:
    st.markdown(f"**Candidates selected:** {len(resume_files)}")

st.divider()

# STEP 3: Review
st.markdown("### STEP 3: Review")
st.write("**Job Description:**", jd_file.name if jd_file else "None selected")
st.write("**Candidates:**", len(resume_files) if resume_files else 0)

if st.button("Analyze Candidates", type="primary"):
    if not jd_file:
        st.error("Please upload a Job Description.")
    elif not resume_files:
        st.error("Please upload at least one resume.")
    else:
        st.markdown("### Processing State")
        progress_placeholder = st.empty()
        
        with progress_placeholder.container():
            st.info("Initializing analysis batch...")
            
            # Step A: Parse JD
            st.info("Processing Job Description...")
            jd_path = save_uploaded_file(jd_file)
            try:
                unified_service = UnifiedAnalysisService()
                job_profile = unified_service.intelligence.process_job_document(jd_path)
            except Exception as e:  # noqa: BLE001
                import logging
                logging.error(f"Failed to process Job Description: {e!s}")  # noqa: LOG015
                st.error(f"Failed to process Job Description: {e!s}")
                st.stop()
            
            # Step B: Setup Batch
            st.info("Registering candidates in database...")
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
                        file_size=resume.size,
                        sha256="generated",
                    )
                    resume_docs.append(resume_doc)
                    
                st.session_state["current_batch_id"] = str(batch.batch_id)
            
            # Step C: Batch Processing
            with st.status("Running pipeline...", expanded=True) as status:
                st.write("Matching skills & evaluating requirements...")
                orchestrator = BatchOrchestrator()
                processed = orchestrator.process_batch(str(batch.batch_id), job_profile, resume_docs)
                status.update(label=f"Batch {batch.batch_id} processed successfully!", state="complete", expanded=False)
            
            st.success("Analysis complete. Redirecting to results...")
            time.sleep(1)
            st.switch_page("pages/batch_results.py")
