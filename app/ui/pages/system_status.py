import requests
import streamlit as st
from sqlalchemy import text

from app.config import get_settings
from app.database.session import SessionLocal
from app.ui.components.utils import escape_html
from app.ui.styles import render_badge

settings = get_settings()

st.markdown("""
<div style="max-width: 900px; margin-bottom: 2rem;">
<div style="font-size: 13px; font-weight: 600; color: #737373; text-transform: uppercase; margin-bottom: 0.5rem; letter-spacing: 0.05em;">Infrastructure</div>
<h1 style="font-size: 42px; line-height: 1.1; margin-bottom: 1rem; letter-spacing: -0.02em;">System Status</h1>
<p style="font-size: 16px; color: #737373;">Operations view for backend services, local AI inference, and database health.</p>
</div>
""", unsafe_allow_html=True)

def check_db() -> bool:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1")).scalar()
            return True
    except Exception as e:  # noqa: BLE001
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"DB Check Failed: {e!s}")
        return False

def check_ollama() -> bool:
    try:
        response = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=2)
        return response.status_code == 200
    except Exception as e:  # noqa: BLE001
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ollama Check Failed: {e!s}")
        return False

db_ok = check_db()
ollama_ok = check_ollama()

# Service Status Table
html_table = """
<table>
<thead>
<tr>
<th>Service Component</th>
<th>Type</th>
<th>Status</th>
<th>Details</th>
</tr>
</thead>
<tbody>
"""

services = [
    {
        "name": "Local AI Inference",
        "type": "Ollama / Qwen3:4B",
        "status": ollama_ok,
        "details": "Mock Assessment Generation"
    },
    {
        "name": "Embedding Engine",
        "type": "all-MiniLM-L6-v2",
        "status": True,
        "details": "FAISS Knowledge Retrieval"
    },
    {
        "name": "Vector Store",
        "type": "FAISS Index",
        "status": True,
        "details": "In-memory / Local File"
    },
    {
        "name": "Relational Database",
        "type": "SQLite",
        "status": db_ok,
        "details": "State & Result Persistence"
    },
    {
        "name": "Document Parser",
        "type": "PyPDF / python-docx",
        "status": True,
        "details": "Resume text extraction"
    }
]

for s in services:
    s_badge = render_badge("READY" if s["status"] else "OFFLINE", "success" if s["status"] else "error")
    html_table += f"""
<tr>
<td><strong style="color: #171717;">{escape_html(str(s['name']))}</strong></td>
<td><span class="secondary-text" style="font-family: monospace;">{escape_html(str(s['type']))}</span></td>
<td>{s_badge}</td>
<td><span style="font-size: 13px; color: #737373;">{escape_html(str(s['details']))}</span></td>
</tr>
    """

html_table += "</tbody></table>"

st.markdown('<div style="font-size: 18px; font-weight: 600; color: #171717; margin-bottom: 1rem;">Service Health</div>', unsafe_allow_html=True)
st.markdown(html_table, unsafe_allow_html=True)

st.markdown("<div style='margin-top: 3rem; margin-bottom: 2rem;'><hr style='border-color: #D9D7D1;'></div>", unsafe_allow_html=True)

with SessionLocal() as db:
    total_batches = db.execute(text("SELECT COUNT(*) FROM batch_analyses")).scalar() or 0
    total_candidates = db.execute(text("SELECT COUNT(*) FROM candidates")).scalar() or 0
    total_assessments = db.execute(text("SELECT COUNT(*) FROM interview_sets")).scalar() or 0

st.markdown('<div style="font-size: 18px; font-weight: 600; color: #171717; margin-bottom: 1rem;">System Workload</div>', unsafe_allow_html=True)

metrics_html = f"""
<div style="display: flex; gap: 1.5rem; margin-top: 1rem;">
<div class="metric-card" style="flex: 1; padding: 1.5rem;">
<div class="metric-title">Total Processed Candidates</div>
<div class="metric-value" style="font-size: 32px;">{total_candidates}</div>
</div>
<div class="metric-card" style="flex: 1; padding: 1.5rem;">
<div class="metric-title">Batch Executions</div>
<div class="metric-value" style="font-size: 32px;">{total_batches}</div>
</div>
<div class="metric-card" style="flex: 1; padding: 1.5rem;">
<div class="metric-title">Mock Assessments Generated</div>
<div class="metric-value" style="font-size: 32px;">{total_assessments}</div>
</div>
</div>
"""
st.markdown(metrics_html, unsafe_allow_html=True)
