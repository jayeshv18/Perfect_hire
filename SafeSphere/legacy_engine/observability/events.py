"""Structured observability events.

Batch ID, candidate ID, stage timings, latencies, and failure reasons — never
resume body text or PII.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Any

_LOCK = threading.Lock()
_PATH: str | None = None


def configure(path: str | None = None) -> None:
    global _PATH
    _PATH = path


def emit(event: str, **fields: Any) -> None:
    record = {
        "ts": datetime.utcnow().isoformat(timespec="milliseconds"),
        "event": event,
    }
    record.update(fields)
    path = _PATH
    if not path:
        return
    with _LOCK:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")


class StageTimer:
    def __init__(self, batch_id: str, candidate_id: str = "") -> None:
        self.batch_id = batch_id
        self.candidate_id = candidate_id
        self._start = datetime.utcnow()
        self._last = self._start

    def mark(self, stage: str, **extra: Any) -> float:
        now = datetime.utcnow()
        duration_ms = (now - self._last).total_seconds() * 1000
        emit(
            "stage",
            batch_id=self.batch_id,
            candidate_id=self.candidate_id or None,
            stage=stage,
            duration_ms=round(duration_ms, 1),
            **extra,
        )
        self._last = now
        return duration_ms

    def total_ms(self) -> float:
        return (datetime.utcnow() - self._start).total_seconds() * 1000