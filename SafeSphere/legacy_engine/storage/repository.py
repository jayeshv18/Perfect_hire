"""SQLite persistence for batch results (read/review store — not the source of truth)."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime

from app.models.batch_result import BatchResult


class BatchRepository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS batches (
                        batch_id TEXT PRIMARY KEY,
                        job_id TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        status TEXT NOT NULL,
                        result_json TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_batches_created ON batches(created_at);
                    """
                )
                conn.commit()
            finally:
                conn.close()

    # ------------------------------------------------------------------ writes
    def save(self, result: BatchResult) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    "INSERT OR REPLACE INTO batches (batch_id, job_id, created_at, status, result_json) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        result.batch_id,
                        result.job_id,
                        result.created_at,
                        "completed",
                        result.model_dump_json(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    # ------------------------------------------------------------------ reads
    def list_batches(self, limit: int = 20) -> list[BatchResult]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT result_json FROM batches ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        finally:
            conn.close()
        return [self._parse(r["result_json"]) for r in rows]

    def get(self, batch_id: str) -> BatchResult | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT result_json FROM batches WHERE batch_id = ?", (batch_id,)
            ).fetchone()
        finally:
            conn.close()
        return self._parse(row["result_json"]) if row else None

    @staticmethod
    def _parse(json_text: str) -> BatchResult:
        return BatchResult.model_validate_json(json_text)