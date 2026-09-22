from __future__ import annotations

import shutil
from pathlib import Path

from app.config import get_settings
from app.utils.exceptions import InvalidFileError


class FileManager:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.upload_root = Path(self.settings.upload_dir)
        self.upload_root.mkdir(parents=True, exist_ok=True)

    def ensure_batch_directory(self, batch_id: str) -> Path:
        batch_dir = self.upload_root / str(batch_id)
        batch_dir.mkdir(parents=True, exist_ok=True)
        return batch_dir

    def store_uploaded_file(self, *, source_path: str | Path, batch_id: str, destination_name: str | None = None) -> str:
        source = Path(source_path)
        if not source.exists():
            raise InvalidFileError("Source file does not exist")
        safe_name = Path(destination_name or source.name).name
        if safe_name in {".", ".."} or "/" in safe_name or "\\" in safe_name:
            raise InvalidFileError("Unsafe destination file name")

        batch_dir = self.ensure_batch_directory(batch_id)
        target = batch_dir / safe_name
        shutil.copy2(source, target)
        return str(target)

    def cleanup_batch_directory(self, batch_id: str) -> None:
        batch_dir = self.upload_root / str(batch_id)
        if batch_dir.exists():
            shutil.rmtree(batch_dir)
