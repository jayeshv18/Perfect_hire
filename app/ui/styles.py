import streamlit as st


def apply_global_styles() -> None:
    st.markdown("""
<style>
        /* Base typography and spacing */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        * {
            font-family: "Inter", "Helvetica Neue", Helvetica, Arial, sans-serif;
        }

        /* Restrict maximum width and center content */
        .block-container {
            max-width: 1400px !important;
            padding-top: 2rem !important;
            padding-bottom: 3rem !important;
            margin: 0 auto !important;
        }

        /* Set primary background */
        .stApp {
            background-color: #F5F3EE;
        }

        /* Headers - Editorial Scaling */
        h1 {
            color: #171717 !important;
            font-weight: 700 !important;
            font-size: 52px !important;
            letter-spacing: -0.02em !important;
            margin-bottom: 1.5rem !important;
        }
        h2 {
            color: #171717 !important;
            font-weight: 650 !important;
            font-size: 36px !important;
            letter-spacing: -0.01em !important;
        }
        h3 {
            color: #171717 !important;
            font-weight: 600 !important;
            font-size: 24px !important;
            margin-top: 2rem !important;
        }
        h4, h5, h6 {
            color: #171717 !important;
            font-weight: 600 !important;
            font-size: 18px !important;
        }

        /* Typography */
        p, div, span, li {
            color: #171717;
            font-size: 15px;
            line-height: 1.6;
        }

        /* Secondary Text */
        .secondary-text {
            color: #737373 !important;
            font-size: 14px !important;
            font-weight: 400 !important;
        }

        /* Buttons */
        .stButton button {
            border-radius: 4px !important;
            font-weight: 500 !important;
            padding: 0.5rem 1rem !important;
            transition: all 0.2s ease !important;
        }
        
        .stButton button p, .stButton button div, .stButton button span {
            color: inherit !important;
        }

        .stButton button[kind="primary"] {
            background-color: #173B32 !important;
            color: #FFFFFF !important;
            border: none !important;
        }
        .stButton button[kind="primary"]:hover {
            background-color: #496B5C !important;
        }

        .stButton button[kind="secondary"] {
            background-color: transparent !important;
            color: #171717 !important;
            border: 1px solid #D9D7D1 !important;
        }
        .stButton button[kind="secondary"]:hover {
            border: 1px solid #737373 !important;
            background-color: rgba(23, 23, 23, 0.05) !important;
        }

        /* Cards */
        .premium-card {
            background-color: #FFFFFF;
            border: 1px solid #D9D7D1;
            padding: 2rem;
            margin-bottom: 1.5rem;
            border-radius: 4px;
        }

        /* Metric Card */
        .metric-card {
            background-color: #FFFFFF;
            border: 1px solid #D9D7D1;
            padding: 2rem;
            margin-bottom: 1rem;
            text-align: left;
        }

        .metric-title {
            font-size: 13px;
            font-weight: 600;
            color: #737373;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.5rem;
        }

        .metric-value {
            font-size: 42px;
            font-weight: 600;
            color: #171717;
            line-height: 1.1;
            letter-spacing: -0.02em;
        }

        .metric-subtitle {
            font-size: 13px;
            color: #737373;
            margin-top: 0.75rem;
        }

        /* Score Card */
        .score-card-container {
            background-color: #FFFFFF;
            border: 1px solid #D9D7D1;
            padding: 3rem 2rem;
            text-align: center;
        }
        .score-card-title {
            font-size: 14px;
            font-weight: 600;
            color: #737373;
            margin-bottom: 1rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .score-card-score {
            font-size: 72px;
            font-weight: 700;
            color: #173B32;
            line-height: 1;
            letter-spacing: -0.02em;
        }
        .score-card-max {
            font-size: 24px;
            font-weight: 500;
            color: #737373;
        }

        /* Badges / Chips */
        .status-badge {
            display: inline-flex;
            align-items: center;
            padding: 4px 10px;
            border-radius: 2px;
            font-size: 12px;
            font-weight: 600;
            line-height: 1.2;
            gap: 6px;
            text-transform: uppercase;
            letter-spacing: 0.02em;
        }

        .status-success {
            background-color: #F0F5EE;
            color: #173B32;
            border: 1px solid #C5DFCE;
        }

        .status-warning {
            background-color: #FDF9F2;
            color: #C08A2A;
            border: 1px solid #EEDBB3;
        }

        .status-error {
            background-color: #FDF4F3;
            color: #B64A42;
            border: 1px solid #F1C9C6;
        }

        .status-neutral {
            background-color: #F5F3EE;
            color: #171717;
            border: 1px solid #D9D7D1;
        }

        .status-accent {
            background-color: #F5F7EC;
            color: #496B5C;
            border: 1px solid #B8D36A;
        }

        /* SVG Icons Inline */
        .icon-success { color: #173B32; width: 14px; height: 14px; }
        .icon-warning { color: #C08A2A; width: 14px; height: 14px; }
        .icon-error { color: #B64A42; width: 14px; height: 14px; }
        .icon-neutral { color: #737373; width: 14px; height: 14px; }
        .icon-accent { color: #496B5C; width: 14px; height: 14px; }

        /* Expandable sections (Streamlit expanders) */
        .streamlit-expanderHeader {
            color: #171717 !important;
            background-color: #FFFFFF !important;
            border: 1px solid #D9D7D1 !important;
            border-radius: 0;
            font-size: 15px !important;
            font-weight: 600 !important;
        }

        /* Dataframes */
        .stDataFrame {
            border: 1px solid #D9D7D1;
        }

        /* File uploader */
        .stFileUploader {
            border: 1px dashed #D9D7D1;
            padding: 1.5rem;
            background-color: #FFFFFF;
        }

        /* Tables */
        table {
            border-collapse: collapse;
            width: 100%;
            margin-bottom: 1.5rem;
            font-size: 14px;
        }
        th, td {
            text-align: left;
            padding: 12px 16px;
            border-bottom: 1px solid #D9D7D1;
            color: #171717;
        }
        th {
            background-color: #FFFFFF;
            font-weight: 600;
            color: #737373;
            text-transform: uppercase;
            font-size: 12px;
            letter-spacing: 0.02em;
        }
        tbody tr {
            background-color: #FFFFFF;
            transition: background-color 0.2s ease;
        }
        tbody tr:hover {
            background-color: #F5F3EE;
        }

        /* Mock Assessment Cards */
        .assessment-card {
            background-color: #FFFFFF;
            border: 1px solid #D9D7D1;
            padding: 2rem;
            margin-bottom: 1.5rem;
            border-left: 4px solid #173B32;
        }
        .assessment-q-header {
            font-weight: 600;
            color: #171717;
            font-size: 18px;
            margin-bottom: 0.5rem;
        }

        /* Professional Card (Experience / Education) */
        .professional-card {
            padding: 1rem 0;
            border-bottom: 1px solid #D9D7D1;
        }
        .professional-card:last-child {
            border-bottom: none;
        }
        .prof-title {
            font-size: 16px;
            font-weight: 600;
            color: #171717;
            margin: 0 0 4px 0;
        }
        .prof-company {
            font-size: 15px;
            font-weight: 500;
            color: #173B32;
            margin: 0 0 4px 0;
        }
        .prof-meta {
            font-size: 13px;
            color: #737373;
            margin: 0;
        }

        /* Sidebar Styling overrides */
        [data-testid="stSidebar"] {
            background-color: #171717;
        }
        [data-testid="stSidebar"] * {
            color: #FFFFFF !important;
        }
        [data-testid="stSidebarNav"] * {
            color: #A8B7AE !important;
        }
        [data-testid="stSidebarNav"] [aria-current="page"] {
            background-color: #173B32 !important;
            border-radius: 4px;
        }
        [data-testid="stSidebarNav"] [aria-current="page"] * {
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
</style>
    """, unsafe_allow_html=True)

def status_icon(status: str) -> str:
    """Returns SVG for a minimal circular icon based on status."""
    if status == "success" or status == "exact":
        return '''<svg class="icon-success" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>'''
    elif status == "warning" or status in ("partial", "adjacent", "semantic"):
        return '''<svg class="icon-warning" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>'''
    elif status == "error" or status == "missing":
        return '''<svg class="icon-error" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>'''
    elif status == "accent":
        return '''<svg class="icon-accent" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>'''
    else:
        return '''<svg class="icon-neutral" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle></svg>'''

def render_badge(text: str, status: str = "neutral") -> str:
    """Returns HTML for a premium status badge with icon."""
    icon_svg = status_icon(status)
    bg_status = "success" if status == "exact" else ("warning" if status in ("partial", "adjacent", "semantic") else ("error" if status == "missing" else status))
    return f'<div class="status-badge status-{bg_status}">{icon_svg} <span>{text}</span></div>'
