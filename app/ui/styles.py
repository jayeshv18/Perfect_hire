import streamlit as st


def apply_global_styles() -> None:
    st.markdown("""
        <style>
        /* Base typography and spacing */
        * {
            font-family: "Inter", "Helvetica Neue", Helvetica, Arial, sans-serif;
        }
        
        /* Headers */
        h1, h2, h3, h4, h5, h6 {
            color: #172033 !important;
            font-weight: 600 !important;
        }
        
        /* Secondary Text */
        .secondary-text {
            color: #667085;
            font-size: 0.9rem;
        }
        
        /* Cards */
        .metric-card {
            background-color: #FFFFFF;
            border: 1px solid #E4E7EC;
            border-radius: 8px;
            padding: 1.25rem;
            box-shadow: 0 1px 2px rgba(16, 24, 40, 0.05);
            margin-bottom: 1rem;
        }
        
        /* Badges / Chips */
        .status-badge {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 16px;
            font-size: 0.85rem;
            font-weight: 500;
        }
        
        .status-success {
            background-color: #E7F6EC;
            color: #16805A;
            border: 1px solid #C4EDD4;
        }
        
        .status-warning {
            background-color: #FEF0C7;
            color: #B54708;
            border: 1px solid #FEC84B;
        }
        
        .status-error {
            background-color: #FEE4E2;
            color: #C43232;
            border: 1px solid #FECDCA;
        }
        
        .status-neutral {
            background-color: #F2F4F7;
            color: #344054;
            border: 1px solid #E4E7EC;
        }
        
        /* Skill Chips */
        .skill-chip {
            display: inline-block;
            padding: 0.15rem 0.5rem;
            border-radius: 4px;
            font-size: 0.85rem;
            margin: 0.15rem;
            background-color: #F7F8FA;
            color: #172033;
            border: 1px solid #E4E7EC;
        }
        
        /* Match Types */
        .match-full {
            border-left: 3px solid #16805A;
        }
        .match-partial {
            border-left: 3px solid #B54708;
        }
        .match-missing {
            border-left: 3px solid #C43232;
        }
        .match-preferred {
            border-left: 3px solid #173B6C;
        }
        
        /* Expandable sections (Streamlit expanders) */
        .streamlit-expanderHeader {
            color: #172033 !important;
            background-color: #F7F8FA !important;
            border-radius: 6px;
        }
        
        /* Dataframes */
        .stDataFrame {
            border: 1px solid #E4E7EC;
            border-radius: 8px;
        }
        
        /* Make file uploader look cleaner */
        .stFileUploader {
            border: 1px dashed #E4E7EC;
            border-radius: 8px;
            padding: 1rem;
            background-color: #FFFFFF;
        }
        
        /* Tables */
        table {
            border-collapse: collapse;
            width: 100%;
        }
        th, td {
            text-align: left;
            padding: 8px;
            border-bottom: 1px solid #E4E7EC;
            color: #172033;
        }
        th {
            background-color: #F7F8FA;
            font-weight: 600;
        }
        </style>
    """, unsafe_allow_html=True)

def render_badge(text: str, status: str = "neutral") -> str:
    """Returns HTML for a status badge."""
    return f'<span class="status-badge status-{status}">{text}</span>'

def render_metric_card(title: str, value: str, subtitle: str = "") -> str:
    """Returns HTML for a metric card."""
    html = f'''
    <div class="metric-card">
        <div style="font-size: 0.875rem; color: #667085; font-weight: 500; margin-bottom: 0.5rem;">{title}</div>
        <div style="font-size: 1.5rem; color: #172033; font-weight: 600;">{value}</div>
    '''
    if subtitle:
        html += f'<div style="font-size: 0.875rem; color: #667085; margin-top: 0.25rem;">{subtitle}</div>'
    html += '</div>'
    return html

def render_skill_chip(name: str, match_type: str = "neutral") -> str:
    """Returns HTML for a skill chip."""
    return f'<span class="skill-chip match-{match_type}">{name}</span>'
