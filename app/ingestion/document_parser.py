import io
import re
from pathlib import Path

import docx
import fitz  # type: ignore
import pytesseract  # type: ignore
from PIL import Image


class DocumentParser:
    """Parses various document formats into raw normalized text."""

    def __init__(self) -> None:
        self.tesseract_available = self._check_tesseract()

    def _check_tesseract(self) -> bool:
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:  # noqa: BLE001
            return False

    def parse(self, filepath: str | Path | bytes, filename: str = "") -> str:
        """Parse document into text based on extension or magic bytes."""
        if isinstance(filepath, (str, Path)):
            path = Path(filepath)
            ext = path.suffix.lower()
            if ext == ".pdf":
                return self.parse_pdf(path)
            elif ext in [".docx", ".doc"]:
                return self.parse_docx(path)
            elif ext == ".txt":
                return self.parse_txt(path)
            else:
                return self.parse_txt(path) # Fallback to txt
        
        if isinstance(filepath, bytes):
            ext = Path(filename).suffix.lower() if filename else ".txt"
            if ext == ".pdf":
                return self._parse_pdf_bytes(filepath)
            elif ext in [".docx", ".doc"]:
                return self._parse_docx_bytes(filepath)
            else:
                return filepath.decode("utf-8", errors="ignore")
                
        raise ValueError("Unsupported input type for DocumentParser")

    def parse_pdf(self, path: Path) -> str:
        try:
            doc = fitz.open(str(path))
            return self._extract_fitz(doc)
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"Failed to parse PDF: {e}")

    def _parse_pdf_bytes(self, data: bytes) -> str:
        try:
            doc = fitz.open(stream=data, filetype="pdf")
            return self._extract_fitz(doc)
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"Failed to parse PDF bytes: {e}")

    def _extract_fitz(self, doc: fitz.Document) -> str:
        text_parts = []
        for page in doc:
            page_text = page.get_text("text").strip()
            if page_text:
                text_parts.append(page_text)
            elif self.tesseract_available:
                pix = page.get_pixmap()
                img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                ocr_text = pytesseract.image_to_string(img).strip()
                if ocr_text:
                    text_parts.append(ocr_text)
        return self._normalize_text("\n".join(text_parts))

    def parse_docx(self, path: Path) -> str:
        try:
            doc = docx.Document(str(path))
            return self._normalize_text("\n".join(p.text for p in doc.paragraphs))
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"Failed to parse DOCX: {e}")

    def _parse_docx_bytes(self, data: bytes) -> str:
        try:
            doc = docx.Document(io.BytesIO(data))
            return self._normalize_text("\n".join(p.text for p in doc.paragraphs))
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"Failed to parse DOCX bytes: {e}")

    def parse_txt(self, path: Path) -> str:
        try:
            return self._normalize_text(path.read_text(encoding="utf-8", errors="ignore"))
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"Failed to parse TXT: {e}")

    def _normalize_text(self, text: str) -> str:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n", "\n\n", text)
        text = text.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
        text = text.replace("–", "-").replace("—", "-")
        return text.strip()
