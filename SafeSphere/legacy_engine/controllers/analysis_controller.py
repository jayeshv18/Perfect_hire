"""Analysis controller — window/upload validation, batch execution, persistence."""

from __future__ import annotations

import os
import uuid
from typing import Callable

from app.ingestion.document_service import DocumentService
from app.models.batch import BatchAnalysisJob, ResumeDocument
from app.models.batch_result import BatchResult
from app.observability import events
from app.orchestration.batch_orchestrator import BatchOrchestrator
from app.orchestration.container import AnalysisContainer
from app.security.exceptions import SafeSphereError
from app.security.file_security import FileValidator, ZipSafety
from app.storage.repository import BatchRepository

DEFAULT_DB = os.path.join("data", "safesphere.db")
DEFAULT_RUNS = os.path.join("runs", "observability.jsonl")


class AnalysisController:
    def __init__(
        self,
        container: AnalysisContainer | None = None,
        repository: BatchRepository | None = None,
        runs_dir: str = DEFAULT_RUNS,
        concurrency: int = 1,
    ) -> None:
        self.c = container or AnalysisContainer()
        self.repository = repository or BatchRepository(DEFAULT_DB)
        self.runs_dir = runs_dir
        self.validator = FileValidator()
        self.zip_safety = ZipSafety()
        self.document_service = self.c.document_service
        self.orchestrator = BatchOrchestrator(self.c, workers=concurrency)
        events.configure(self.runs_dir)

    # -------------------------------------------------------------- validation
    def validate_file(self, filename: str, data: bytes) -> dict:
        return self.validator.validate_bytes(data, filename)

    # ------------------------------------------------------------------- batch
    def run_batch(
        self,
        jd_filename: str,
        jd_bytes: bytes,
        resume_entries: list[dict],
        progress: Callable | None = None,
    ) -> tuple[BatchAnalysisJob, BatchResult]:
        """resume_entries: [{"filename": str, "data": bytes}] (zips already expanded)."""
        if not jd_bytes:
            raise SafeSphereError("Job description file is empty")
        if not resume_entries:
            raise SafeSphereError("No resume files were uploaded")

        self.validator.validate_bytes(jd_bytes, jd_filename)
        jd_text = self.document_service.extract_text(jd_bytes, jd_filename).text
        if len(jd_text) < 80:
            raise SafeSphereError("Job description is too short to analyze")

        work_dir = os.path.join("runs", uuid.uuid4().hex[:8])
        os.makedirs(work_dir, exist_ok=True)

        docs: list[ResumeDocument] = []
        for i, entry in enumerate(resume_entries):
            fname = os.path.basename(entry["filename"])
            data = entry["data"]
            self.validator.validate_bytes(data, fname)
            path = os.path.join(work_dir, f"{i:03d}_{fname}")
            with open(path, "wb") as fh:
                fh.write(data)
            docs.append(
                ResumeDocument(
                    candidate_id=f"C-{uuid.uuid4().hex[:8].upper()}",
                    filename=fname,
                    mime=self.validator.validate_bytes(data, fname)["mime"],
                    size_bytes=len(data),
                    raw_bytes_ref=path,
                )
            )

        batch = self.orchestrator.create_batch(jd_text, docs)
        result = self.orchestrator.run(batch, progress=progress)
        self.repository.save(result)
        return batch, result

    def expand_zip(self, zipped_bytes: bytes) -> list[dict]:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            members = self.zip_safety.extract_safe(zipped_bytes, tmp)
            entries = []
            for m in members:
                with open(m["path"], "rb") as fh:
                    entries.append({"filename": m["filename"], "data": fh.read()})
        return entries

    # ------------------------------------------------------------------ history
    def history(self, limit: int = 20) -> list[BatchResult]:
        return self.repository.list_batches(limit)

    def get_history(self, batch_id: str) -> BatchResult | None:
        return self.repository.get(batch_id)