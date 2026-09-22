"""Job Description parsing and text extraction."""

from __future__ import annotations

from app.ingestion.document_service import DocumentService
from app.security.exceptions import JDFailureError


class JDParser:
    def __init__(self, document_service: DocumentService | None = None) -> None:
        self.document_service = document_service or DocumentService()

    def parse(self, data: bytes, filename: str = "") -> str:
        try:
            extracted = self.document_service.extract_text(data, filename)
        except Exception as exc:
            raise JDFailureError(f"Job description could not be parsed: {exc}") from exc
        text = extracted.text.strip()
        if not text:
            raise JDFailureError("Job description is empty")
        return text