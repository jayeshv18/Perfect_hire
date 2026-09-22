"""File validation and ZIP archive safety. Resumes are UNTRUSTED data."""

from __future__ import annotations

import hashlib
import io
import os
import re
import zipfile

from app.config import security as security_cfg
from app.security.exceptions import (
    CorruptFileError,
    FileTooLargeError,
    UnsupportedFormatError,
    ZipSafetyError,
)

_MAGIC = {
    b"%PDF": ".pdf",
    b"PK\x03\x04": ".zip",
}

_SUPPORTED_EXTENSIONS = tuple(security_cfg()["file"]["allowed_extensions"])


def _size_limit() -> int:
    return int(security_cfg()["file"]["max_size_mb"]) * 1024 * 1024


def sniff_extension(data: bytes) -> str | None:
    """Sniff real format from magic bytes instead of trusting the extension."""
    for magic, ext in _MAGIC.items():
        if data.startswith(magic):
            return ext
    # DOCX is a ZIP container; distinguish by content
    if data.startswith(b"PK\x03\x04"):
        return ".docx" if b"word/" in data[:512] else ".zip"
    return None


class FileValidator:
    def validate_bytes(self, data: bytes, filename: str = "") -> dict:
        """Raise ValidationError subclasses on invalid input. Returns metadata dict."""
        if not data:
            raise CorruptFileError(f"empty file ({filename})")
        if len(data) > _size_limit():
            raise FileTooLargeError(
                f"{filename} is {len(data) / 1024 / 1024:.1f} MB (limit {_size_limit() / 1024 / 1024:.0f} MB)"
            )

        ext = os.path.splitext(filename)[1].lower() if filename else ""
        if ext and ext in _SUPPORTED_EXTENSIONS:
            pass
        elif ext:
            raise UnsupportedFormatError(f"{ext or filename} is not allowed")

        sha = hashlib.sha256(data).hexdigest()
        return {
            "filename": filename,
            "ext": ext,
            "size_bytes": len(data),
            "sha256": sha,
            "mime": _mime_from_ext(ext),
        }


def _mime_from_ext(ext: str) -> str:
    return {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".doc": "application/msword",
        ".txt": "text/plain",
        ".zip": "application/zip",
    }.get(ext, "application/octet-stream")


class ZipSafety:
    """Safe ZIP extraction: bomb protection, traversal defense, nested ban."""

    def __init__(self) -> None:
        cfg = security_cfg()["zip"]
        self.max_total_bytes = int(cfg["max_total_size_mb"]) * 1024 * 1024
        self.max_files = int(cfg["max_files"])
        self.max_ratio = float(cfg["max_compression_ratio"])
        self.allow_nested = bool(cfg["allow_nested"])
        self.allowed_exts = tuple(cfg["allowed_extensions"])

    def extract_safe(self, data: bytes, dest_dir: str) -> list[dict]:
        """Extract trusted members into dest_dir; returns per-member metadata."""
        try:
            zf = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile as exc:
            raise ZipSafetyError(f"bad zip container: {exc}")

        infos = zf.infolist()
        if len(infos) > self.max_files:
            raise ZipSafetyError(f"too many entries ({len(infos)} > {self.max_files})")
        if any(i.is_dir() for i in infos) and not infos:
            raise ZipSafetyError("empty archive")

        members: list[dict] = []
        total_compressed = 0
        for info in infos:
            if info.is_dir():
                continue
            ext = os.path.splitext(info.filename)[1].lower()
            if ext not in self.allowed_exts:
                raise ZipSafetyError(f"disallowed member type: {info.filename}")
            if self._nested(info.filename) and not self.allow_nested:
                raise ZipSafetyError(f"nested archive not allowed: {info.filename}")
            self._safe_path(info.filename, dest_dir)
            total_compressed += info.compress_size

            raw = zf.read(info)
            # decompression bomb ratio check
            if info.compress_size > 0 and (info.file_size / info.compress_size) > self.max_ratio:
                raise ZipSafetyError(f"compression ratio too high in {info.filename}")
            if info.file_size > (self.max_total_bytes - sum(m["size"] for m in members)):
                raise ZipSafetyError(f"archive expands beyond limit: {info.filename}")

            safe_name = os.path.basename(info.filename)
            target = os.path.join(dest_dir, safe_name)
            with open(target, "wb") as fh:
                fh.write(raw)
            members.append(
                {
                    "filename": safe_name,
                    "original": info.filename,
                    "path": target,
                    "size": len(raw),
                }
            )
        return members

    @staticmethod
    def _safe_path(name: str, dest_dir: str) -> None:
        norm = os.path.normpath(name)
        if norm.startswith("..") or norm.startswith(("\\", "/")) or ":\\" in norm.lower():
            raise ZipSafetyError(f"unsafe path in archive: {name}")
        resolved = os.path.abspath(os.path.join(dest_dir, os.path.basename(norm)))
        if not resolved.startswith(os.path.abspath(dest_dir)):
            raise ZipSafetyError(f"path traversal detected: {name}")

    @staticmethod
    def _nested(name: str) -> bool:
        return name.lower().endswith((".zip", ".jar", ".tar", ".gz", ".rar", ".7z"))