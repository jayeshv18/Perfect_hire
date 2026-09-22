"""PDF text extraction with OCR fallback detection support."""

from __future__ import annotations

import io

from app.security.exceptions import CorruptFileError


def extract_pdf_text(data: bytes, filename: str = "document.pdf") -> tuple[str, int]:
    """Return (text, page_count). Raises CorruptFileError on unreadable PDFs."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise CorruptFileError("pypdf is not installed") from exc

    try:
        reader = PdfReader(io.BytesIO(data))
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception as exc:
                raise CorruptFileError(f"encrypted PDF ({filename})") from exc
        pages: list[str] = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:
                pages.append("")
        return "\n".join(pages), len(reader.pages)
    except CorruptFileError:
        raise
    except Exception as exc:
        raise CorruptFileError(f"{filename}: {exc}") from exc