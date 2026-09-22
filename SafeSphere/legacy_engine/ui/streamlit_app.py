"""Streamlit entry point. Run: streamlit run app/ui/streamlit_app.py"""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from app.controllers.analysis_controller import AnalysisController
from app.models.batch_result import BatchResult
from app.security.exceptions import SafeSphereError
from app.ui.components import render_intelligence, render_metrics, render_ranking

st.set_page_config(page_title="SafeSphere — Resume/JD Compatibility", layout="wide")


@st.cache_resource
def get_controller() -> AnalysisController:
    return AnalysisController(runs_dir=os.path.join("runs", "observability.jsonl"))


controller = get_controller()

st.title("Resume–Job Description Compatibility Analysis")
st.caption("Evidence-graph-driven, deterministic scoring with counterfactual analysis and mock interviews.")


def _entries_from_uploads(resume_files, zip_file) -> list[dict]:
    entries = []
    if resume_files:
        for f in resume_files:
            entries.append({"filename": f.name, "data": f.getvalue()})
    if zip_file:
        entries.extend(controller.expand_zip(zip_file.getvalue()))
    return entries


def _run_batch(jd_file, resume_files, zip_file) -> None:
    entries = _entries_from_uploads(resume_files, zip_file)
    status = st.status("Analyzing batch…", expanded=False)
    all_done = len(entries)

    def _progress(batch, done, total):
        with status:
            st.write(
                f"Candidates: {done if total else len(entries)}/{all_done} — "
                f"current stage: {list(batch.candidate_states.values())[-1].stage.value if batch.candidate_states else 'running'}"
            )

    try:
        with status:
            st.write("Validating and parsing job description…")
            batch, result = controller.run_batch(
                jd_file.name, jd_file.getvalue(), entries, progress=_progress
            )
        st.session_state["last_result"] = result
        st.session_state["last_batch"] = batch
        st.session_state["selected_candidate_id"] = (
            result.ranking[0].candidate_id if result.ranking else ""
        )
        status.update(label="Completed", state="complete", expanded=False)
    except SafeSphereError as exc:
        status.update(label="Batch failed", state="error")
        st.error(f"Batch failed: {exc.human()}")
    except Exception as exc:  # noqa: BLE001
        status.update(label="Unexpected error", state="error")
        st.error(f"Unexpected error: {exc}")


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("1. Upload")
    jd_file = st.file_uploader("Job Description (.txt / .pdf / .docx)", type=["txt", "pdf", "docx"])
    resume_files = st.file_uploader("Resumes (multiple)", type=["pdf", "docx", "txt"], accept_multiple_files=True)
    zip_file = st.file_uploader("…or a ZIP of resumes", type=["zip"])
    run = st.button("Analyze Batch", type="primary", use_container_width=True)
    st.divider()
    st.header("2. History")
    history = controller.history(limit=15)
    if history:
        labels = {f"{h.created_at[:16]}  |  {h.batch_id}": h.batch_id for h in history}
        selected_label = st.selectbox("Load a past run", list(labels.keys()), index=0)
        if st.button("Load History", use_container_width=True):
            st.session_state["last_result"] = controller.get_history(labels[selected_label])
            st.session_state["selected_candidate_id"] = ""
            st.rerun()
    else:
        st.caption("No past runs yet.")

if run and jd_file and (resume_files or zip_file):
    _run_batch(jd_file, resume_files, zip_file)
elif run:
    st.warning("Upload a job description and at least one resume (or a ZIP).")

# ------------------------------------------------------------------ results
result: BatchResult | None = st.session_state.get("last_result")
if result is None:
    st.info("Upload a job description and resumes in the sidebar, then click **Analyze Batch**.")
    st.stop()

render_metrics(result)
render_intelligence(result)
render_ranking(result)
st.divider()

st.subheader("Candidate detail")
candidates = {r.candidate_id: r.filename for r in result.candidate_results}
if not candidates:
    st.warning("No candidate results to inspect.")
    st.stop()

selected = st.session_state.get("selected_candidate_id") or result.candidate_results[0].candidate_id
if selected not in candidates:
    selected = result.candidate_results[0].candidate_id
option = st.selectbox(
    "Candidate",
    list(candidates.keys()),
    format_func=lambda cid: f"{candidates[cid]}  ({cid})",
    index=list(candidates.keys()).index(selected) if selected in candidates else 0,
)
_render_candidate(result, option)


def _render_candidate(result: BatchResult, candidate_id: str) -> None:
    cand = next(r for r in result.candidate_results if r.candidate_id == candidate_id)
    if cand.processing_status == "failed":
        st.error(
            f"Processing failed at {cand.failure.failure_stage} "
            f"({cand.failure.failure_type}): {cand.failure.human_readable}"
        )
        return
    bd = cand.score_breakdown
    c1, c2, c3 = st.columns(3)
    c1.metric("Compatibility score", round(bd.final_score, 2))
    c2.metric("Eligible", "YES" if bd.eligible else "NO")
    c3.metric(
        "Hard-gate failures",
        ", ".join(bd.hard_gate_failures) if bd.hard_gate_failures else "none",
    )

    left, right = st.columns([1, 1])
    with left:
        st.markdown("**Score components**")
        comp_df = pd.DataFrame(
            [{"component": c.name, "score": c.score, "contribution": c.contribution}
             for c in bd.components]
        ).set_index("component")
        st.bar_chart(comp_df["score"])
    with right:
        st.markdown("**Top contributions**")
        if bd.contributions:
            contrib_df = pd.DataFrame(
                [{"requirement": c.label, "delta": c.contribution_delta, "type": c.match_type}
                 for c in bd.contributions]
            )
            st.dataframe(contrib_df, use_container_width=True)
        else:
            st.caption("No contributions computed.")

    if cand.skill_gaps:
        st.markdown("**Skill gaps (evidence-based)**")
        gap_df = pd.DataFrame(
            [
                {
                    "requirement": g["required_skill"],
                    "severity": g["gap_severity"],
                    "current level": g["current_evidence_level"],
                    "reason": g["reason"],
                }
                for g in cand.skill_gaps
            ]
        )
        st.dataframe(gap_df, use_container_width=True)

    cf = cand.counterfactual
    if cf:
        st.markdown("**Counterfactual simulation**")
        with st.expander("Projected changes (simulated only)", expanded=True):
            st.caption(cf.disclaimer)
            c1, c2, c3 = st.columns(3)
            c1.metric("Current score", cf.current_score)
            c2.metric("Min-path projected", cf.minimum_path_projected_score if cf.minimum_path_projected_score is not None else "—")
            c3.metric("Highest impact", f"{cf.highest_impact_skill} (+{cf.highest_impact_delta:.1f})" if cf.highest_impact_skill else "—")
            if cf.minimum_simulated_path:
                st.write("**Minimum simulated path:** " + " → ".join(cf.minimum_simulated_path))
            if cf.projected_changes:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {"skill": p.skill, "priority": p.priority, "projected": p.projected_score, "delta": p.delta}
                            for p in cf.projected_changes
                        ]
                    ),
                    use_container_width=True,
                )

    if cand.candidate_summary:
        st.markdown("**Candidate summary**")
        st.markdown(cand.candidate_summary)

    if cand.mock_interview and cand.mock_interview.questions:
        st.markdown("**Mock interview (eligible candidates)**")
        for q in cand.mock_interview.questions:
            with st.expander(f"{q.question_class.value} — {q.topic}"):
                st.write(q.question)
                if q.evidence_ref:
                    st.caption(f"Evidence: {q.evidence_ref}")
    if cand.profile and cand.profile.skills:
        st.markdown("**Normalized skills**")
        st.write(", ".join(sorted(s.canonical_skill for s in cand.profile.skills[:40])))