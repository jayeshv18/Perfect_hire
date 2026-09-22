"""Document ingestion service — parser routing, OCR fallback, text adequacy."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import security as security_cfg
from app.ingestion.docx_parser import extract_docx_text
from app.ingestion.ocr import OCRPipeline
from app.ingestion.pdf_parser import extract_pdf_text
from app.ingestion.preprocess import normalize_whitespace, strip_artifacts
from app.ingestion.txt_parser import extract_txt_text
from app.security.exceptions import CorruptFileError, InsufficientTextError, OCRFailureError


@dataclass
class ExtractedText:
    text: str
    parser: str
    pages: int = 0
    used_ocr: bool = False
    char_count: int = 0


class DocumentService:
    def __init__(self, ocr: OCRPipeline | None = None) -> None:
        self.ocr = ocr or OCRPipeline()
        cfg = security_cfg()["file"]
        self.min_total_text_chars = int(cfg.get("min_total_text_chars", 200))
        self.text_chars_per_page_min = int(cfg.get("text_chars_per_page_min", 100))

    def extract_text(self, data: bytes, filename: str = "") -> ExtractedText:
        ext = filename.lower().rstrip(".").rsplit(".", 1)[-1] if "." in filename else ""
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

        raw: str
        pages = 0
        parser = ext
        if ext == "pdf":
            text, pages = extract_pdf_text(data, filename)
            used_ocr = False
            if self._insufficient(text, pages):
                if self.ocr.available:
                    raw = self.ocr.run_on_pdf(data, filename)
                    used_ocr = True
                else:
                    raise InsufficientTextError(
                        f"scanned PDF without OCR configured ({filename})"
                    )
            else:
                raw = text
            raw = strip_artifacts(raw)
            result = ExtractedText(
                text=normalize_whitespace(raw),
                parser="pdf_ocr" if used_ocr else "pdf",
                pages=pages,
                used_ocr=used_ocr,
            )
        elif ext == "docx":
            raw = extract_docx_text(data, filename)
            result = ExtractedText(text=normalize_whitespace(raw), parser="docx")
        elif ext == "txt":
            raw = extract_txt_text(data, filename)
            result = ExtractedText(text=normalize_whitespace(raw), parser="txt")
        elif ext == "doc":
            raise CorruptFileError("Legacy .doc parsing is not enabled in this deployment")
        else:
            raise CorruptFileError(f"unsupported document type: {filename or ext or '[none]'}")

        result.char_count = len(result.text)
        if result.char_count < self.min_total_text_chars:
            raise InsufficientTextError(
                f"only {result.char_count} characters extracted from {filename}"
            )
        return result

    @staticmethod
    def _insufficient(text: str, pages: int) -> bool:
        if not text.strip():
            return True
        if pages <= 0:
            return False
        return len(text.strip()) < pages