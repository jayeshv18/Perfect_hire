import logging
from pathlib import Path

import streamlit as st

from app.batch_service import BatchService
from app.config import get_settings
from app.database.session import SessionLocal
from app.integrations.unified_analysis import UnifiedAnalysisService
from app.job_service import JobService
from app.orchestration.batch_orchestrator import BatchOrchestrator
from app.ui.components.utils import escape_html

settings = get_settings()
logger = logging.getLogger(__name__)

from typing import Any


def save_uploaded_file(uploaded_file: Any) -> str:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return str(file_path)

st.markdown("""
<div style="max-width: 900px; margin-bottom: 2rem;">
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase; margin-bottom: 0.5rem; letter-spacing: 0.05em;">New Workspace</div>
<h1 style="font-size: 42px; line-height: 1.1; margin-bottom: 1rem; letter-spacing: -0.02em;">Analyze Candidates</h1>
<p style="font-size: 16px; color: #737373;">Upload one role. Analyze one candidate or an entire hiring batch.</p>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    st.markdown('<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Job Description</div>', unsafe_allow_html=True)
    jd_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"], accept_multiple_files=False, label_visibility="collapsed")
    if jd_file:
        st.markdown(f"""
<div class="premium-card" style="padding: 1rem; margin-top: 1rem; display: flex; align-items: center; gap: 1rem; border-left: 3px solid #173B32;">
<div style="background-color: #F5F3EE; padding: 0.5rem; border-radius: 4px;">📄</div>
<div>
<div style="font-weight: 600; color: #171717; font-size: 14px;">{escape_html(jd_file.name)}</div>
<div class="secondary-text" style="font-size: 12px !important;">{jd_file.size / 1024:.1f} KB</div>
</div>
</div>
        """, unsafe_allow_html=True)

with col2:
    st.markdown('<div style="font-size: 16px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Candidate Resumes</div>', unsafe_allow_html=True)
    resume_files = st.file_uploader("Upload candidates", type=["pdf", "docx", "txt"], accept_multiple_files=True, label_visibility="collapsed")
    if resume_files:
        st.markdown(f"""
<div class="premium-card" style="padding: 1rem; margin-top: 1rem; display: flex; align-items: center; gap: 1rem; border-left: 3px solid #173B32;">
<div style="background-color: #F5F3EE; padding: 0.5rem; border-radius: 4px;">👥</div>
<div>
<div style="font-weight: 600; color: #171717; font-size: 14px;">{len(resume_files)} resumes selected</div>
<div class="secondary-text" style="font-size: 12px !important;">Ready for processing</div>
</div>
</div>
        """, unsafe_allow_html=True)

st.markdown("<div style='margin-top: 2rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

if st.button("Analyze Candidates", type="primary"):
    if not jd_file:
        st.error("Please upload a Job Description.")
    elif not resume_files:
        st.error("Please upload at least one resume.")
    else:
        # Processing visualization flow
        st.markdown("""
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem; padding: 1.5rem; background-color: #FFFFFF; border: 1px solid #D9D7D1; border-radius: 4px;">
<div style="text-align: center;"><div style="font-size: 12px; font-weight: 600; color: #173B32; text-transform: uppercase;">1. Upload</div></div>
<div style="flex: 1; height: 2px; background-color: #173B32; margin: 0 1rem;"></div>
<div style="text-align: center;"><div style="font-size: 12px; font-weight: 600; color: #173B32; text-transform: uppercase;">2. Extract</div></div>
<div style="flex: 1; height: 2px; background-color: #173B32; margin: 0 1rem;"></div>
<div style="text-align: center;"><div style="font-size: 12px; font-weight: 600; color: #173B32; text-transform: uppercase;">3. Match</div></div>
<div style="flex: 1; height: 2px; background-color: #173B32; margin: 0 1rem;"></div>
<div style="text-align: center;"><div style="font-size: 12px; font-weight: 600; color: #173B32; text-transform: uppercase;">4. Score</div></div>
</div>
        """, unsafe_allow_html=True)

        with st.status("Initializing intelligence pipeline...", expanded=True) as status:
            st.write("Processing Job Description...")
            jd_path = save_uploaded_file(jd_file)
            try:
                unified_service = UnifiedAnalysisService()
                job_profile = unified_service.intelligence.process_job_document(jd_path)
            except Exception as e:  # noqa: BLE001
                logger.error(f"Failed to process Job Description: {e!s}")
                status.update(label="Analysis failed", state="error", expanded=True)
                st.error(f"Failed to process Job Description: {e!s}")
                st.stop()

            st.write("Registering requirements...")
            with SessionLocal() as db:
                job_service = JobService(db)
                batch_service = BatchService(db)

                job = job_service.create_job(
                    title=job_profile.title,
                    description="Extracted via intelligence service",
                    domain=job_profile.domain,
                    seniority=job_profile.seniority,
                )

                for req in job_profile.requirements:
                    job_service.add_requirement(
                        job_id=job.job_id,
                        requirement_id=str(req.requirement_id),
                        name=req.name,
                        category=req.category.value if hasattr(req.category, "value") else str(req.category),
                        requirement_type="skill",
                        mandatory_or_preferred="mandatory" if req.mandatory else "preferred",
                        importance=req.importance,
                        description=f"Extracted requirement: {req.name}"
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

            st.write("Matching skills & evaluating requirements...")
            orchestrator = BatchOrchestrator()
            try:
                processed = orchestrator.process_batch(str(batch.batch_id), job_profile, resume_docs)
                num_eligible = sum(1 for p in processed if p.get("eligible", False))

                status.update(label=f"Analysis completed • {num_eligible} eligible", state="complete", expanded=False)
                st.success("Ready.")
                if st.button("View Results", type="primary"):
                    st.switch_page("pages/batch_results.py")
            except Exception as e:  # noqa: BLE001
                logger.error(f"Batch failed: {e!s}")
                status.update(label="Analysis failed", state="error", expanded=True)
                st.error(f"Batch failed: {e!s}")
