"""DOCX text extraction."""

from __future__ import annotations

import io

from app.security.exceptions import CorruptFileError


def extract_docx_text(data: bytes, filename: str = "document.docx") -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise CorruptFileError("python-docx is not installed") from exc

    try:
        doc = Document(io.BytesIO(data))
        parts: list[str] = []
        for para in doc.paragraphs:
            parts.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts)
    except Exception as exc:
        raise CorruptFileError(f"{filename}: {exc}") from exc