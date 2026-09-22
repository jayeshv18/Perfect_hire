from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from app.config import get_settings


class ExportService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.export_dir = Path(self.settings.export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def export_candidates_csv(self, rows: list[dict[str, Any]], file_name: str = "batch_results.csv") -> Path:
        path = self.export_dir / file_name
        with path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=["candidate_id", "candidate_name", "filename", "score", "eligible", "processing_status"])
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        return path

    def export_candidates_json(self, payload: dict[str, Any], file_name: str = "batch_results.json") -> Path:
        path = self.export_dir / file_name
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
