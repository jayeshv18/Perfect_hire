import json
import logging
from typing import Any

import streamlit as st

from app.config import get_settings
from app.database.models import CandidateProfile, ResumeDocument, User
from app.database.repositories import (
    CompatibilityRepository,
    CounterfactualRepository,
    InterviewRepository,
    JobRepository,
    MatchRepository,
)
from app.database.session import SessionLocal
from app.integrations.assessment_service import AssessmentService
from app.ui.components.assessment import render_assessment_card
from app.ui.components.charts import (
    plot_dimension_bar,
    plot_dimension_radar,
    plot_skill_coverage_bar,
)
from app.ui.components.evidence_graph import render_evidence_relationships
from app.ui.components.metric import professional_card, score_card, skill_gap_card
from app.ui.components.utils import escape_html
from app.ui.styles import render_badge

logger = logging.getLogger(__name__)
settings = get_settings()

if "selected_candidate_id" not in st.session_state or "current_batch_id" not in st.session_state:
    st.markdown("""
<div class="premium-card" style="text-align: center; padding: 4rem 2rem;">
<h3 style="margin-top: 0;">No Candidate Selected</h3>
<p class="secondary-text">Navigate back to Batch Results and select a candidate to view their intelligence profile.</p>
</div>
    """, unsafe_allow_html=True)
    if st.button("← Back to Batch Results"):
        st.switch_page("pages/batch_results.py")
    st.stop()

candidate_id = str(st.session_state["selected_candidate_id"])
batch_id = str(st.session_state["current_batch_id"])

with SessionLocal() as db:
    compat_repo = CompatibilityRepository(db)
    cf_repo = CounterfactualRepository(db)
    interview_repo = InterviewRepository(db)
    match_repo = MatchRepository(db)

    # Direct DB queries for convenience since we only have candidate_id and batch_id
    job_repo = JobRepository(db)
    job = job_repo.get_job_by_batch(batch_id)
    req_map = {str(r.requirement_id): str(r.name) for r in job.requirements} if job else {}
    
    resume = db.query(ResumeDocument).filter(ResumeDocument.candidate_id == candidate_id, ResumeDocument.batch_id == batch_id).first()
    result = compat_repo.get_result_by_candidate(candidate_id, batch_id)
    profile = db.query(CandidateProfile).filter(CandidateProfile.candidate_id == candidate_id).first()
    matches = match_repo.get_matches_by_candidate(candidate_id, batch_id)
    counterfactual = cf_repo.get_counterfactual(result.result_id) if result else None

    if not resume or not result:
        st.error("Could not find candidate or analysis results.")
        st.stop()

    cand_name = escape_html(resume.candidate.name if resume.candidate.name else "Unknown Candidate")

    # Hero Section - Asymmetric
    st.markdown(f"""
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase; margin-bottom: 0.5rem; letter-spacing: 0.05em;">Candidate Intelligence</div>
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem;">
<div>
<h1 style="font-size: 42px; line-height: 1.1; margin-bottom: 0.5rem; margin-top: 0; letter-spacing: -0.02em;">{cand_name}</h1>
<p style="font-size: 16px; color: #737373; margin: 0;">{escape_html(str(resume.filename))}</p>
</div>
<div style="text-align: right;">
            {score_card(result.final_score, result.eligible, int(settings.eligibility_threshold), "")}
</div>
</div>
<hr style="border-color: #D9D7D1; margin-bottom: 2rem;">
    """, unsafe_allow_html=True)

    c_left, c_right = st.columns([1.5, 1])

    with c_left:
        st.markdown('<div style="font-size: 18px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Professional Summary</div>', unsafe_allow_html=True)
        if profile and profile.structured_json:
            try:
                prof_data: dict[str, Any] = json.loads(profile.structured_json)
                summary_text = escape_html(prof_data.get('summary', ''))
                if summary_text:
                    st.write(summary_text)

                exp = prof_data.get('experience', [])
                if exp:
                    st.markdown('<div style="font-size: 15px; font-weight: 600; color: #173B32; margin-top: 1.5rem; margin-bottom: 1rem; text-transform: uppercase; letter-spacing: 0.02em;">Experience</div>', unsafe_allow_html=True)
                    for e in exp[:3]:
                        title = str(e.get('title', 'Unknown Role'))
                        company = str(e.get('company', ''))
                        html = professional_card(title, company)
                        st.markdown(html, unsafe_allow_html=True)

                edu = prof_data.get('education', [])
                if edu:
                    st.markdown('<div style="font-size: 15px; font-weight: 600; color: #173B32; margin-top: 1.5rem; margin-bottom: 1rem; text-transform: uppercase; letter-spacing: 0.02em;">Education</div>', unsafe_allow_html=True)
                    for e in edu[:2]:
                        deg_title = str(e.get('degree', 'Unknown Degree'))
                        inst = str(e.get('institution', ''))
                        html = professional_card(deg_title, inst)
                        st.markdown(html, unsafe_allow_html=True)
            except Exception as e:  # noqa: BLE001
                logger.error(f"Error parsing profile JSON: {e!s}")
        else:
            st.info("No structured profile available.")

    with c_right:
        st.markdown('<div style="font-size: 18px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Skill Coverage</div>', unsafe_allow_html=True)
        exact_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() == 'EXACT'}
        partial_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() in ('PARTIAL', 'SEMANTIC', 'ADJACENT')} - exact_reqs
        missing_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() == 'MISSING'} - exact_reqs - partial_reqs
        
        exact = len(exact_reqs)
        partial = len(partial_reqs)
        missing = len(missing_reqs)

        cov_fig = plot_skill_coverage_bar(exact, partial, missing)
        if cov_fig:
            st.plotly_chart(cov_fig, use_container_width=True, config={'displayModeBar': False})
            st.markdown(f"""
<div style="display: flex; justify-content: space-between; font-size: 13px; color: #737373;">
<div><strong>{exact}</strong> Matched</div>
<div><strong>{partial}</strong> Partial</div>
<div><strong>{missing}</strong> Missing</div>
</div>
            """, unsafe_allow_html=True)
        else:
            st.info("Not enough data to display skill coverage.")

    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

    st.markdown('<div style="font-size: 24px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Eligibility & Compatibility</div>', unsafe_allow_html=True)

    e_col1, e_col2 = st.columns([1, 1.5])

    with e_col1:
        if result.eligible:
            st.markdown("""
<div class="premium-card" style="border-left: 4px solid #496B5C;">
<div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#496B5C" stroke-width="2"><polyline points="20 6 9 17 4 12"></polyline></svg>
<span style="font-size: 18px; font-weight: 600; color: #173B32;">Candidate Eligible</span>
</div>
<div class="secondary-text">Passed compatibility threshold and holds all mandatory requirements.</div>
</div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
<div class="premium-card" style="border-left: 4px solid #B64A42;">
<div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#B64A42" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
<span style="font-size: 18px; font-weight: 600; color: #B64A42;">Not Eligible</span>
</div>
            """, unsafe_allow_html=True)

            if result.explanation_json:
                try:
                    exp_data = json.loads(result.explanation_json)
                    blocks = exp_data.get("blocking_requirements", [])
                    if blocks:
                        html_blocks = "".join([f"<li>{escape_html(str(b))}</li>" for b in blocks])
                        html_blocks = ", ".join([escape_html(str(b)) for b in blocks])
                        st.markdown(f"<div style='font-size: 14px; color: #171717; font-weight: 600;'>Reason</div><div style='font-size: 14px; color: #737373;'>Blocking requirement<br>{html_blocks}</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='font-size: 14px; color: #171717; font-weight: 600;'>Reason</div><div style='font-size: 14px; color: #737373;'>Score below threshold ({int(settings.eligibility_threshold)} required)</div>", unsafe_allow_html=True)
                except Exception:  # noqa: BLE001
                    logger.error("Failed to parse explanation_json")
            st.markdown("</div>", unsafe_allow_html=True)

    with e_col2:
        try:
            dim: dict[str, float] = {
                "Skill": float(result.skill_score),
                "Experience": float(result.experience_score),
                "Education": float(result.education_score),
                "Responsibility": float(result.responsibility_score),
                "Domain": float(result.domain_score),
                "Certification": float(result.certification_score)
            }
            dim_valid = {k: v for k, v in dim.items() if v > 0}
            if dim_valid:
                if len(dim_valid) <= 2:
                    r_fig = plot_dimension_bar(dim_valid)
                else:
                    r_fig = plot_dimension_radar(dim_valid)
                if r_fig:
                    st.plotly_chart(r_fig, use_container_width=True, config={'displayModeBar': False})
            else:
                st.info("No applicable dimensions scored.")
        except Exception as e:  # noqa: BLE001
            logger.error(f"Error drawing radar chart: {e!s}")

    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

    # Match Analysis Table
    st.markdown('<div style="font-size: 24px; font-weight: 600; color: #171717; margin-bottom: 1.5rem;">Match Analysis</div>', unsafe_allow_html=True)

    html_match = """
<table>
<thead>
<tr>
<th style="width: 25%;">Requirement</th>
<th style="width: 15%;">Status</th>
<th style="width: 45%;">Evidence</th>
<th style="width: 15%;">Confidence</th>
</tr>
</thead>
<tbody>
    """

    sorted_matches = sorted(matches, key=lambda x: 0 if x.match_type.upper() == 'MISSING' else (1 if x.match_type.upper() != 'EXACT' else 2))

    for m in sorted_matches:
        # Match ID fallback
        fallback = str(m.requirement_id)[:8]
        req_name = req_map.get(str(m.requirement_id), fallback)

        status_text = str(m.match_type).capitalize()
        status_badge = render_badge(status_text, status_text.lower())

        ev_text = m.evidence_text
        ev = escape_html(str(ev_text)) if ev_text else "<span class='secondary-text'>No direct evidence</span>"
        conf = f"{m.confidence:.2f}" if m.confidence else "-"

        html_match += f"""
<tr>
<td><strong style="color: #171717;">{escape_html(str(req_name))}</strong></td>
<td>{status_badge}</td>
<td style="font-size: 13px;">{ev}</td>
<td>{conf}</td>
</tr>
        """
    html_match += "</tbody></table>"
    st.markdown(html_match, unsafe_allow_html=True)

    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

    render_evidence_relationships(sorted_matches, result, req_map)

    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

    # Skill Gap & Improvement
    st.markdown('<div style="font-size: 24px; font-weight: 600; color: #171717; margin-bottom: 1.5rem;">Skill Gap & Improvement Analysis</div>', unsafe_allow_html=True)

    if counterfactual and counterfactual.highest_impact_skill:
        gap_html = skill_gap_card(
            req_map.get(str(counterfactual.highest_impact_skill), str(counterfactual.highest_impact_skill)), 
            float(result.final_score), 
            float(counterfactual.projected_score)
        )
        st.markdown(gap_html, unsafe_allow_html=True)
    else:
        st.info("No significant skill gaps detected.")

    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

    # Mock Assessment

    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

    st.markdown('<div style="font-size: 24px; font-weight: 600; color: #171717; margin-bottom: 1.5rem;">Candidate Account Access</div>', unsafe_allow_html=True)
    
    from app.database.repositories import AuthRepository
    auth_repo = AuthRepository(db)
    cand_user = db.query(User).filter(User.candidate_id == candidate_id).first()
    
    if cand_user:
        st.success(f"Account exists: {cand_user.email}")
    else:
        st.info("No account has been created for this candidate.")
        c_email = st.text_input("Candidate Email", value=f"{candidate_id[:8]}@example.com")
        c_pass = st.text_input("Initial Password", value="password123")
        if st.button("Create Candidate Account", type="primary"):
            auth_repo.create_user(name=cand_name, email=c_email, password_hash=c_pass, role="CANDIDATE", candidate_id=candidate_id)
            st.success("Candidate account created!")
            st.rerun()
            
    st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)
    st.markdown("""
<div style="font-size: 24px; font-weight: 600; color: #171717; margin-bottom: 0.25rem;">Mock Assessment</div>
<div class="secondary-text" style="margin-bottom: 1.5rem;">Personalized from role requirements, candidate evidence, and technical knowledge.</div>
    """, unsafe_allow_html=True)

    if not result.eligible:
        st.info("Mock assessment becomes available after eligibility.")
    else:
        iset = interview_repo.get_interview_set(result.result_id)

        if not iset or iset.status == "GENERATION_FAILED" or (iset.status == "GENERATED" and iset.question_count == 0):
            if st.button("Generate Assessment", type="primary"):
                with st.status("Generating personalized questions...", expanded=True):
                    try:
                        ass_svc = AssessmentService()
                        ass_svc.generate_assessment_for_candidate(candidate_id, batch_id)
                        st.success("Generation complete.")
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        logger.error(f"Generation failed: {e!s}")
                        st.error(f"Assessment generation failed. Please check local AI logs. {e!s}")
        elif iset.status == "GENERATING":
            st.info("Assessment generation is in progress. Please refresh in a moment.")
            if st.button("Refresh"):
                st.rerun()
        else:
            q_list = []
            if iset and iset.questions:
                q_list = list(iset.questions)

            if q_list:
                fund = [q for q in q_list if getattr(q, 'difficulty', 'medium') == 'easy']
                appl = [q for q in q_list if getattr(q, 'difficulty', 'medium') == 'medium']
                adv = [q for q in q_list if getattr(q, 'difficulty', 'medium') == 'hard']

                # Distribution Coverage
                st.markdown(f"""
<div style="display: flex; gap: 1rem; margin-bottom: 2rem;">
<div style="background-color: #F5F3EE; padding: 1rem; border-radius: 4px; border: 1px solid #D9D7D1; display: flex; align-items: center; gap: 1rem;">
<div style="font-size: 24px; font-weight: 700; color: #173B32;">{len(fund)}</div>
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase;">Fundamentals</div>
</div>
<div style="background-color: #F5F3EE; padding: 1rem; border-radius: 4px; border: 1px solid #D9D7D1; display: flex; align-items: center; gap: 1rem;">
<div style="font-size: 24px; font-weight: 700; color: #173B32;">{len(appl)}</div>
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase;">Applied</div>
</div>
<div style="background-color: #F5F3EE; padding: 1rem; border-radius: 4px; border: 1px solid #D9D7D1; display: flex; align-items: center; gap: 1rem;">
<div style="font-size: 24px; font-weight: 700; color: #173B32;">{len(adv)}</div>
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase;">Advanced</div>
</div>
</div>
                """, unsafe_allow_html=True)

                t_fund, t_appl, t_adv = st.tabs(["Fundamentals", "Applied", "Advanced"])
                with t_fund:
                    for i, q in enumerate(fund, 1):
                        render_assessment_card(i, q)
                with t_appl:
                    for i, q in enumerate(appl, len(fund)+1):
                        render_assessment_card(i, q)
                with t_adv:
                    for i, q in enumerate(adv, len(fund)+len(appl)+1):
                        render_assessment_card(i, q)
            else:
                st.warning("Assessment generated but contains no questions.")
