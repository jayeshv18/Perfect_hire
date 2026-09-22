"""OCR pipeline for scanned/image-only documents.

Kept deliberately simple: if Tesseract/PyMuPDF rendering is unavailable, the
pipeline reports OCR unavailable and the caller classifies the failure.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass

from app.security.exceptions import OCRFailureError


@dataclass
class OCRResult:
    text: str
    engine: str


class OCRPipeline:
    def __init__(self) -> None:
        self._pytesseract = None
        self._fitz = None
        try:
            import pytesseract

            self._pytesseract = pytesseract
        except Exception:
            self._pytesseract = None
        try:
            import fitz  # PyMuPDF

            self._fitz = fitz
        except Exception:
            self._fitz = None

    @property
    def available(self) -> bool:
        return self._pytesseract is not None and self._fitz is not None

    def run_on_pdf(self, data: bytes, filename: str = "scanned.pdf") -> str:
        if not self.available:
            raise OCRFailureError("OCR engine (Tesseract + PyMuPDF) not configured")
        try:
            doc = self._fitz.open(stream=data, filetype="pdf")
            out: list[str] = []
            for page in doc:
                pix = page.get_pixmap(dpi=200)
                image_bytes = pix.tobytes("png")
                out.append(self._pytesseract.image_to_string(image_bytes))
            return "\n".join(out)
        except Exception as exc:
            raise OCRFailureError(f"{filename}: {exc}") from exc