from __future__ import annotations

import hashlib
from pathlib import Path

from app.config import get_settings
from app.utils.exceptions import InvalidFileError, UnsupportedFileTypeError


def _safe_name(name: str) -> str:
    candidate = Path(name).name
    if not candidate or candidate in {".", ".."}:
        raise InvalidFileError("Invalid filename")
    if "/" in name or "\\" in name:
        raise InvalidFileError("Path traversal is not allowed")
    return candidate


def validate_upload(file_path: str | Path, *, expected_kind: str = "resume") -> dict[str, object]:
    settings = get_settings()
    path = Path(file_path)
    if not path.name:
        raise InvalidFileError("Filename is required")

    filename = _safe_name(path.name)
    suffix = path.suffix.lower().lstrip(".")
    allowed = settings.supported_resume_extensions if expected_kind == "resume" else settings.supported_jd_extensions
    if suffix not in allowed:
        raise UnsupportedFileTypeError(f"Unsupported file type: {suffix}")

    if not path.exists() or path.stat().st_size == 0:
        raise InvalidFileError("File is empty or missing")

    if path.stat().st_size > settings.max_file_size_mb * 1024 * 1024:
        raise InvalidFileError("File exceeds configured size limit")

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "filename": filename,
        "suffix": suffix,
        "size": path.stat().st_size,
        "sha256": digest,
        "original_path": str(path),
    }
