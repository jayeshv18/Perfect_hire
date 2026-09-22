from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class DocumentMetadata:
    filename: str
    file_size: int
    sha256: str
    document_type: str = "resume"
    uploaded_at: datetime | None = None
    source_path: str | None = None
    batch_id: str | None = None
