import requests
import streamlit as st
from sqlalchemy import text

from app.config import get_settings
from app.database.session import SessionLocal

st.header("System Status")

settings = get_settings()

def check_db() -> bool:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1")).scalar()
            return True
    except Exception as e:  # noqa: BLE001
        import logging
        logging.error(f"DB Check Failed: {e!s}")  # noqa: LOG015
        return False

def check_ollama() -> bool:
    try:
        response = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=2)
        return response.status_code == 200
    except Exception as e:  # noqa: BLE001
        import logging
        logging.error(f"Ollama Check Failed: {e!s}")  # noqa: LOG015
        return False

db_status = check_db()
ollama_status = check_ollama()

def status_icon(is_ok: bool) -> str:
    return "🟢" if is_ok else "🔴"

def status_text(is_ok: bool, true_text: str = "Ready", false_text: str = "Unavailable") -> str:
    return true_text if is_ok else false_text

st.markdown("""
<div style="background-color: #FFFFFF; border: 1px solid #E4E7EC; border-radius: 8px; padding: 2rem;">
    <h3 style="margin-top: 0;">Infrastructure Health</h3>
    <table style="width: 100%; border-collapse: collapse; margin-top: 1rem;">
        <tr style="border-bottom: 1px solid #E4E7EC;">
            <td style="padding: 1rem 0; font-weight: 500;">Application</td>
            <td style="padding: 1rem 0; text-align: right;">🟢 Ready</td>
        </tr>
        <tr style="border-bottom: 1px solid #E4E7EC;">
            <td style="padding: 1rem 0; font-weight: 500;">Database</td>
            <td style="padding: 1rem 0; text-align: right;">{db_icon} {db_text}</td>
        </tr>
        <tr style="border-bottom: 1px solid #E4E7EC;">
            <td style="padding: 1rem 0; font-weight: 500;">Ollama</td>
            <td style="padding: 1rem 0; text-align: right;">{ol_icon} {ol_text}</td>
        </tr>
        <tr style="border-bottom: 1px solid #E4E7EC;">
            <td style="padding: 1rem 0; font-weight: 500; color: #667085; font-size: 0.9rem; padding-left: 1.5rem;">Model</td>
            <td style="padding: 1rem 0; text-align: right; color: #667085; font-size: 0.9rem;">{model}</td>
        </tr>
        <tr>
            <td style="padding: 1rem 0; font-weight: 500;">Embeddings</td>
            <td style="padding: 1rem 0; text-align: right;">🟢 Ready</td>
        </tr>
    </table>
</div>
""".format(
    db_icon=status_icon(db_status),
    db_text=status_text(db_status, "Connected", "Error"),
    ol_icon=status_icon(ollama_status),
    ol_text=status_text(ollama_status, "Connected", "Error"),
    model=settings.llm_model
), unsafe_allow_html=True)
