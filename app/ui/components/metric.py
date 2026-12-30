from app.ui.components.utils import escape_html
from app.ui.styles import render_badge


def render_metric_card(title: str, value: str, subtitle: str = "") -> str:
    """Returns HTML for an analytics metric card."""
    safe_title = escape_html(title)
    safe_value = escape_html(value)
    safe_subtitle = escape_html(subtitle)

    html = f'''
<div class="metric-card">
<div class="metric-title">{safe_title}</div>
<div class="metric-value">{safe_value}</div>
    '''
    if subtitle:
        html += f'<div class="metric-subtitle">{safe_subtitle}</div>'
    html += '</div>'
    return html

def score_card(score: float, eligible: bool, threshold: int, explanation: str = "") -> str:
    """Returns HTML for a premium score summary card."""
    status_text = "ELIGIBLE" if eligible else "NOT ELIGIBLE"
    status_class = "success" if eligible else "error"
    badge_html = render_badge(status_text, status_class)

    safe_exp = escape_html(explanation)

    return f'''
<div class="score-card-container">
<div class="score-card-title">Compatibility Score</div>
<div>
<span class="score-card-score">{score:.1f}</span><span class="score-card-max">/ 100</span>
</div>
<div style="margin-top: 1.5rem; display: flex; justify-content: center;">
            {badge_html}
</div>
<div class="secondary-text" style="margin-top: 1rem;">
            Threshold: {threshold}
            {f"<br>{safe_exp}" if safe_exp else ""}
</div>
</div>
    '''

def professional_card(title: str, company: str = "", metadata: str = "") -> str:
    """Returns HTML for a compact professional card (Experience/Education)."""
    safe_title = escape_html(title)
    safe_company = escape_html(company)
    safe_meta = escape_html(metadata)

    return f'''
<div class="professional-card">
<p class="prof-title">{safe_title}</p>
        {f'<p class="prof-company">{safe_company}</p>' if company and company != 'N/A' else ''}
        {f'<p class="prof-meta">{safe_meta}</p>' if metadata else ''}
</div>
    '''

def skill_gap_card(skill: str, old_score: float, new_score: float) -> str:
    safe_skill = escape_html(skill)
    delta = new_score - old_score
    return f'''
<div class="premium-card" style="border-left: 4px solid #C08A2A;">
<div class="metric-title">Highest Impact Skill Gap</div>
<div style="font-size: 18px; font-weight: 600; color: #171717; margin-bottom: 0.75rem;">{safe_skill}</div>
<div style="display: flex; gap: 1rem; align-items: baseline;">
<span style="font-size: 20px; font-weight: 500;">{old_score:.1f} &rarr; {new_score:.1f}</span>
<span style="color: #173B32; font-weight: 600; font-size: 15px;">+{delta:.1f}</span>
</div>
<div class="secondary-text" style="margin-top: 0.75rem;">Simulated projection &mdash; does not modify candidate profile.</div>
</div>
    '''
