from typing import Any

import streamlit as st

from app.ui.components.utils import escape_html


def render_evidence_relationships(matches: list[Any], profile: Any, req_map: dict[str, str] | None = None) -> None:
    """
    Renders a hierarchical 'graph-like' presentation of Requirements -> Skills -> Evidence
    without duplicating the backend EvidenceGraph complexity.
    """
    if req_map is None:
        req_map = {}

    st.markdown("""
<div style="font-size: 20px; font-weight: 600; color: #171717; margin-bottom: 0.25rem;">Evidence Graph</div>
<div class="secondary-text" style="margin-bottom: 1.5rem;">Every compatibility decision is backed by candidate evidence.</div>
    """, unsafe_allow_html=True)

    if not matches:
        st.info("No evidence mapped to requirements.")
        return

    for match in matches:
        # Resolve Requirement Name
        req_id = str(match.requirement_id)
        req_name = req_map.get(req_id, req_id[:8])
        status = match.match_type.lower()
        confidence = getattr(match, "confidence", 0.0)
        evidence_text = getattr(match, "evidence_text", "")

        # Build UI
        with st.expander(f"{req_name} — {status.capitalize()}"):
            st.markdown(f"**Confidence:** {confidence:.2f}")
            if evidence_text:
                st.markdown(f"<div style='border-left: 3px solid #173B32; padding-left: 1rem; margin-top: 0.5rem; color: #171717; font-size: 14px;'>{escape_html(evidence_text)}</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div class='secondary-text'>No direct evidence extracted.</div>", unsafe_allow_html=True)
