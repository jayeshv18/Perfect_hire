"""Plain text extraction with encoding detection."""

from __future__ import annotations

from app.security.exceptions import CorruptFileError


def extract_txt_text(data: bytes, filename: str = "document.txt") -> str:
    try:
        import charset_normalizer
    except ImportError:
        charset_normalizer = None

    if charset_normalizer is not None:
        best = charset_normalizer.from_bytes(data).best()
        if best:
            return str(best)
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise CorruptFileError(f"unable to decode text file ({filename})")