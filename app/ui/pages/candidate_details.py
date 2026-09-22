import json

import streamlit as st
from sqlalchemy import text

from app.database.repositories import (
    CandidateProfileRepository,
    CompatibilityRepository,
    CounterfactualRepository,
    InterviewRepository,
    ResumeRepository,
)
from app.database.session import SessionLocal
from app.ui.styles import render_badge, render_skill_chip

st.header("Candidate Details")

if "current_batch_id" not in st.session_state:
    st.markdown("""
    <div style="background-color: #FFFFFF; border: 1px solid #E4E7EC; border-radius: 8px; padding: 3rem; text-align: center;">
        <h3 style="color: #172033; margin-bottom: 0.5rem;">No batch selected</h3>
        <p style="color: #667085; margin: 0;">Analyze a batch first to view candidate details.</p>
    </div>
    """, unsafe_allow_html=True)
else:
    batch_id = st.session_state["current_batch_id"]
    with SessionLocal() as db:
        compat_repo = CompatibilityRepository(db)
        resume_repo = ResumeRepository(db)
        profile_repo = CandidateProfileRepository(db)
        cf_repo = CounterfactualRepository(db)
        interview_repo = InterviewRepository(db)
        
        resumes = resume_repo.get_batch_resumes(batch_id)
        
        if not resumes:
            st.info("No candidates found in this batch.")
        else:
            options = {str(r.candidate_id): f"{r.candidate.name} ({r.filename})" for r in resumes}
            selected_id = st.selectbox("Select Candidate", options=list(options.keys()), format_func=lambda x: options[x])
            
            if selected_id:
                resume_info = next((r for r in resumes if str(r.candidate_id) == selected_id), None)
                if resume_info is None:
                    st.error("Candidate not found.")
                    st.stop()
                result = compat_repo.get_result_by_candidate(selected_id)
                
                if resume_info.processing_status == "failed":
                    st.error("Candidate analysis failed.")
                    st.write("Parsing error or processing issue prevented analysis.")
                    st.stop()
                    
                if not result:
                    st.info("Results not available yet.")
                    st.stop()
                    
                # HEADER
                c1, c2 = st.columns([2, 1])
                with c1:
                    st.markdown(f"### {resume_info.candidate.name}")
                    st.caption(f"Resume: {resume_info.filename}")
                with c2:
                    st.markdown(f"<h1 style='text-align: right; color: #173B6C; margin: 0;'>{result.final_score:.1f} / 100</h1>", unsafe_allow_html=True)
                    
                # ELIGIBILITY
                if result.eligible:
                    st.markdown(f"<div style='text-align: right;'>{render_badge('ELIGIBLE', 'success')}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div style='text-align: right;'>{render_badge('NOT ELIGIBLE', 'error')}</div>", unsafe_allow_html=True)
                    if not result.mandatory_requirements_satisfied:
                        blocking_gaps = db.execute(
                            text(f"SELECT j.requirement_name FROM skill_gaps g JOIN job_requirements j ON g.requirement_id = j.requirement_id WHERE g.candidate_id = '{result.candidate_id}' AND g.severity = 'HIGH'")
                        ).fetchall()
                        blocking_names = ", ".join([g[0] for g in blocking_gaps]) if blocking_gaps else "Unknown"
                        st.markdown(f"<div style='text-align: right; color: #C43232; font-weight: 500; font-size: 0.9rem; margin-top: 0.5rem;'>Blocking requirement: {blocking_names}</div>", unsafe_allow_html=True)
                        
                st.divider()
                
                # PROFILE OVERVIEW
                profile = profile_repo.get_profile(selected_id)
                if profile and profile.structured_json:
                    try:
                        p_data = json.loads(profile.structured_json)
                        if p_data.get("summary"):
                            st.markdown("#### Profile Summary")
                            st.write(p_data.get("summary"))
                        
                        exp_cols = st.columns(2)
                        with exp_cols[0]:
                            if p_data.get("experience"):
                                st.markdown("#### Experience")
                                for exp in p_data["experience"]:
                                    st.write(f"- **{exp.get('role', '')}** at {exp.get('company', '')} ({exp.get('duration', '')})")
                        with exp_cols[1]:
                            if p_data.get("education"):
                                st.markdown("#### Education")
                                for edu in p_data["education"]:
                                    st.write(f"- **{edu.get('degree', '')}** in {edu.get('major', '')} ({edu.get('institution', '')})")
                    except Exception as e:  # noqa: BLE001
                        import logging
                        logging.error(f"Error parsing profile JSON: {e!s}")  # noqa: LOG015
                else:
                    try:
                        summary = json.loads(result.explanation_json).get("summary", "") if isinstance(result.explanation_json, str) else result.explanation_json.get("summary", "")
                        st.markdown("#### Profile Summary")
                        st.write(summary)
                    except Exception as e:  # noqa: BLE001
                        import logging
                        logging.error(f"Error parsing explanation JSON: {e!s}")  # noqa: LOG015
                        
                st.divider()
                
                # MATCH ANALYSIS
                st.markdown("#### Match Analysis")
                matches = db.execute(text(f"SELECT j.requirement_name, m.match_type, m.evidence_text FROM requirement_matches m JOIN job_requirements j ON m.requirement_id = j.requirement_id WHERE m.candidate_id = '{selected_id}'")).fetchall()
                if matches:
                    matched = [m for m in matches if m[1] == "full"]
                    partial = [m for m in matches if m[1] == "partial"]
                    missing = [m for m in matches if m[1] == "missing"]
                    
                    st.markdown("**Matched Skills**")
                    if matched:
                        st.markdown(" ".join([render_skill_chip(m[0], "full") for m in matched]), unsafe_allow_html=True)
                    else:
                        st.caption("None")
                        
                    st.markdown("**Partially Matched**")
                    if partial:
                        st.markdown(" ".join([render_skill_chip(m[0], "partial") for m in partial]), unsafe_allow_html=True)
                    else:
                        st.caption("None")
                        
                    st.markdown("**Missing Skills**")
                    if missing:
                        st.markdown(" ".join([render_skill_chip(m[0], "missing") for m in missing]), unsafe_allow_html=True)
                    else:
                        st.caption("None")
                        
                    with st.expander("View Evidence Graph"):
                        for m in matches:
                            req_name, m_type, ev_text = m
                            if m_type == "full":
                                icon = "✅"
                            elif m_type == "partial":
                                icon = "⚠️"
                            else:
                                icon = "❌"
                            st.write(f"**{icon} {req_name}**")
                            st.caption(f"Evidence: {ev_text if ev_text else 'No direct evidence found'}")
                            st.write("---")
                else:
                    st.info("No match analysis available.")
                    
                st.divider()
                
                # SCORE BREAKDOWN
                st.markdown("#### Score Breakdown")
                s_c1, s_c2, s_c3, s_c4 = st.columns(4)
                s_c1.metric("Skill Compatibility", f"{result.skill_score:.1f}")
                s_c2.metric("Experience Alignment", f"{result.experience_score:.1f}")
                s_c3.metric("Education Alignment", f"{result.education_score:.1f}")
                s_c4.metric("Semantic Alignment", f"{result.semantic_score:.1f}")
                
                st.divider()
                
                # COUNTERFACTUAL
                st.markdown("#### What would improve this candidate?")
                cf_result = cf_repo.get_counterfactual(result.result_id)
                if cf_result:
                    st.info(f"**Add {cf_result.highest_impact_skill}**")
                    st.write(f"Projected score: {result.final_score:.1f} → {cf_result.projected_score:.1f} (Delta: +{(cf_result.projected_score - result.final_score):.1f})")
                    st.caption("Simulated only — this does not change the candidate profile.")
                else:
                    st.write("No counterfactual analysis available.")
                    st.caption("Candidate meets threshold easily or requires too many improvements.")
                    
                st.divider()
                
                # MOCK INTERVIEW
                st.markdown("#### Mock Interview")
                if result.eligible:
                    iset = interview_repo.get_interview_set(selected_id)
                    if iset and iset.questions:
                        st.write(f"**Interview Readiness:** High  |  **Questions:** {len(iset.questions)}")
                        for q in iset.questions:
                            with st.expander(f"[{q.category}] {q.question[:60]}..."):
                                st.write(q.question)
                    else:
                        st.write("No interview generated.")
                else:
                    st.markdown("""
                    <div style="background-color: #F7F8FA; border: 1px dashed #E4E7EC; border-radius: 8px; padding: 2rem; text-align: center;">
                        <h4 style="color: #667085; margin: 0;">Mock interview unavailable</h4>
                        <p style="color: #667085; margin-top: 0.5rem; font-size: 0.9rem;">Candidate must meet eligibility criteria first.</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                st.divider()
                
                # EXPORT
                from app.services.export_service import ExportService
                if st.button("Export CSV"):
                    export_service = ExportService()
                    export_path = export_service.export_candidates_csv([{
                        "candidate_id": str(resume_info.candidate_id),
                        "candidate_name": resume_info.candidate.name,
                        "filename": resume_info.filename,
                        "score": result.final_score,
                        "eligible": result.eligible,
                        "processing_status": resume_info.processing_status,
                    }])
                    st.success(f"Exported to {export_path}")
