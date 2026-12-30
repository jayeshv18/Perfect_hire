import json
from typing import Any

import streamlit as st

from app.ui.components.utils import escape_html


def render_assessment_card(index: int, question_obj: Any) -> None:
    cat = getattr(question_obj, 'category', 'TECHNICAL')
    diff = getattr(question_obj, 'difficulty', 'medium').capitalize()
    q_text = getattr(question_obj, 'question', '')

    try:
        concepts = json.loads(getattr(question_obj, 'expected_concepts', '[]'))
    except Exception:  # noqa: BLE001
        concepts = []

    try:
        options = json.loads(getattr(question_obj, 'options_json', '[]'))
    except Exception:
        options = []

    correct_id = getattr(question_obj, 'correct_option_id', '')
    explanation = getattr(question_obj, 'explanation', 'N/A')

    concepts_html = "".join([f"<li style='margin-bottom: 4px;'>{escape_html(c)}</li>" for c in concepts])
    rubric = getattr(question_obj, 'evaluation_rubric', 'N/A')

    options_html = ""
    for o in options:
        is_correct = (str(o.get("id")) == str(correct_id))
        color = "#173B32" if is_correct else "#171717"
        weight = "bold" if is_correct else "normal"
        marker = "✓ " if is_correct else "○ "
        options_html += f"<div style='margin-bottom: 4px; color: {color}; font-weight: {weight};'>{marker}{escape_html(o.get('text', ''))}</div>"

    st.markdown(f"""
<div class="assessment-card">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
<div class="assessment-q-header">Question {index:02d}</div>
<div style="display: flex; gap: 8px;">
<span class="status-badge status-neutral" style="font-weight: 500;">{escape_html(cat)}</span>
<span class="status-badge status-neutral" style="font-weight: 500;">{escape_html(diff)}</span>
</div>
</div>
<p style="font-size: 15px; margin-bottom: 1rem; color: #171717; font-weight: 600;">{escape_html(q_text)}</p>
<div style="margin-bottom: 1.5rem;">
{options_html}
</div>
<div style="font-size: 14px; margin-bottom: 1.5rem; color: #496B5C;">
<strong>Explanation:</strong> {escape_html(explanation)}
</div>
<div style="display: flex; gap: 2rem; margin-top: 1rem; padding-top: 1rem; border-top: 1px solid #D9D7D1;">
<div style="flex: 1;">
<div class="secondary-text" style="font-weight: 600; margin-bottom: 0.5rem; text-transform: uppercase;">Expected Concepts</div>
<ul style="margin: 0; padding-left: 1.2rem; color: #171717; font-size: 14px;">
                    {concepts_html if concepts_html else "<li>None specified</li>"}
</ul>
</div>
<div style="flex: 1;">
<div class="secondary-text" style="font-weight: 600; margin-bottom: 0.5rem; text-transform: uppercase;">Evaluation Rubric</div>
<div style="font-size: 14px; color: #171717;">
                    {escape_html(rubric)}
</div>
</div>
</div>
</div>
    """, unsafe_allow_html=True)
