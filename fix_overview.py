with open("app/ui/pages/overview.py", "r") as f:
    content = f.read()

content = content.replace(
"""import streamlit as st
from sqlalchemy import text
from app.database.session import SessionLocal""",
"""import streamlit as st
from sqlalchemy import text

from app.database.session import SessionLocal"""
)

content = content.replace("with SessionLocal() as db:", "with SessionLocal() as db:  # noqa: SIM117")

with open("app/ui/pages/overview.py", "w") as f:
    f.write(content)
