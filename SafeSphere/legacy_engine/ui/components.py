"""Reusable Streamlit render helpers."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.models.batch_result import BatchResult


def render_metrics(result: BatchResult) -> None:
    intel = result.intelligence
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Uploaded", result.total_candidates)
    c2.metric("Processed", intel.processed_candidates if intel else result.processed_candidates)
    c3.metric("Eligible", intel.eligible_candidates if intel else result.eligible_candidates)
    c4.metric("Ineligible", intel.ineligible_candidates if intel else result.ineligible_candidates)
    c5.metric("Failed", intel.failed_candidates if intel else result.failed_candidates)
    c1.metric("Avg Score", f"{intel.avg_score:.1f}" if intel else ("-"))
    c2.metric("Max Score", f"{intel.max_score:.1f}" if intel else "-")
    c3.metric("Min Score", f"{intel.min_score:.1f}" if intel else "-")

    if intel and intel.score_distribution:
        st.subheader("Score distribution")
        dist = pd.DataFrame(
            {"bucket": list(intel.score_distribution.keys()),
             "candidates": list(intel.score_distribution.values())}
        ).set_index("bucket")
        st.bar_chart(dist)


def render_ranking(result: BatchResult) -> None:
    st.subheader("Ranking (deterministic, score-descending)")
    if not result.ranking:
        st.info("No candidates were scored this run.")
        return
    df = pd.DataFrame(
        [
            {
                "Rank": r.rank,
                "Candidate": r.candidate_id,
                "Filename": r.filename,
                "Score": round(r.score, 2),
                "Eligible": "YES" if r.eligible else "NO",
            }
            for r in result.ranking
        ]
    )
    st.dataframe(df.set_index("Rank"), use_container_width=True)


def render_intelligence(result: BatchResult) -> None:
    intel = result.intelligence
    if not intel:
        return
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Most common missing skills**")
        rows = [
            {"Requirement": g["name"], "Candidates missing": g["count"]} for g in intel.common_missing_skills
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True) if rows else st.caption("None")
    with col2:
        st.markdown("**Most common partial/weak evidence**")
        rows = [
            {"Requirement": g["name"], "Count": g["count"]} for g in intel.common_partial_skills
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True) if rows else st.caption("None")

    if intel.common_hard_gate_failures:
        st.warning(
            "".join(
                f"- {g['name']} (x{g['count']})\n" for g in intel.common_hard_gate_failures
            )
        )