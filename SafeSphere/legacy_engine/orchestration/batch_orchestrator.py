"""Batch orchestrator — JD processing, per-candidate pipeline, aggregation."""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Lock

from app.config import thresholds as thresholds_cfg
from app.observability.events import StageTimer, emit
from app.aggregation.batch_aggregator import BatchAggregator
from app.models.batch import (
    BatchAnalysisJob,
    BatchStatus,
    CandidateState,
    CandidateStage,
    ResumeDocument,
)
from app.models.batch_result import BatchResult
from app.orchestration.candidate_pipeline import CandidatePipeline
from app.orchestration.container import AnalysisContainer


class BatchOrchestrator:
    def __init__(self, container: AnalysisContainer, workers: int = 1) -> None:
        self.c = container
        self.workers = max(1, int(workers))
        self.pipeline = CandidatePipeline(container)
        self.aggregator = BatchAggregator()

    # ------------------------------------------------------------------- create
    @staticmethod
    def create_batch(
        jd_raw_text: str, resume_docs: list[ResumeDocument]
    ) -> BatchAnalysisJob:
        batch_id = uuid.uuid4().hex[:12]
        job_id = f"JOB-{uuid.uuid4().hex[:8].upper()}"
        threshold = float(thresholds_cfg()["eligibility_threshold"])
        states = {
            doc.candidate_id: CandidateState(candidate_id=doc.candidate_id, filename=doc.filename)
            for doc in resume_docs
        }
        return BatchAnalysisJob(
            batch_id=batch_id,
            job_id=job_id,
            jd_raw_text=jd_raw_text[:200_000],
            resume_collection=resume_docs,
            candidate_ids=[d.candidate_id for d in resume_docs],
            eligibility_threshold=threshold,
            candidate_states=states,
        )

    # ---------------------------------------------------------------------- run
    def run(
        self,
        batch: BatchAnalysisJob,
        progress=None,
    ) -> BatchResult:
        timer = StageTimer(batch.batch_id)
        batch.status = BatchStatus.JD_PROCESSING
        emit("batch_start", batch_id=batch.batch_id, job_id=batch.job_id)
        try:
            batch.job_profile = self.c.job_service.build_profile(
                batch.jd_raw_text, batch.job_id
            )
        except Exception as exc:  # noqa: BLE001
            batch.status = BatchStatus.FAILED
            batch.batch_error = repr(exc)[:500]
            emit("batch_failed", batch_id=batch.batch_id, reason=type(exc).__name__)
            raise
        timer.mark("job_processing")
        self._notify(progress, batch)

        batch.status = BatchStatus.PROCESSING
        self._process_candidates(batch, progress)
        timer.mark("candidates", total=len(batch.candidate_ids))

        batch.status = BatchStatus.AGGREGATING
        batch.completed_at = datetime.utcnow().isoformat(timespec="seconds")
        batch.status = BatchStatus.COMPLETED
        self._notify(progress, batch)

        emit(
            "batch_completed",
            batch_id=batch.batch_id,
            processed=len([r for r in batch.results if r.processing_status == "ok"]),
            failed=len(batch.errors),
            total_ms=round(timer.total_ms(), 1),
        )
        return self._to_batch_result(batch)

    # ------------------------------------------------------------------ helpers
    def _process_candidates(self, batch: BatchAnalysisJob, progress=None) -> None:
        docs = list(batch.resume_collection)
        order = {d.candidate_id: i for i, d in enumerate(docs)}
        lock = Lock()
        results: list = [None] * len(docs)

        if self.workers <= 1:
            for i, doc in enumerate(docs):
                batch.candidate_states[doc.candidate_id].started_at = (
                    datetime.utcnow().isoformat(timespec="seconds")
                )
                results[i] = self.pipeline.process(batch, doc)
                self._append(batch, results[i], lock)
                self._notify(progress, batch)
        else:
            def _work(idx: int, doc: ResumeDocument):
                return self.pipeline.process(batch, doc)

            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                futures = {pool.submit(_work, i, d): i for i, d in enumerate(docs)}
                completed = 0
                for fut, idx in sorted(futures.items(), key=lambda kv: kv[1]):
                    results[idx] = fut.result()
                    self._append(batch, results[idx], lock)
                    completed += 1
                    self._notify(progress, batch, completed, len(docs))

        batch.results = [r for r in results if r is not None]

    @staticmethod
    def _append(batch: BatchAnalysisJob, result, lock: Lock) -> None:
        with lock:
            if result.processing_status == "failed" and result.failure:
                batch.errors.append(result.failure)

    @staticmethod
    def _notify(progress, batch: BatchAnalysisJob, done: int = 0, total: int = 0) -> None:
        if progress:
            progress(batch, done, total)

    def _to_batch_result(self, batch: BatchAnalysisJob) -> BatchResult:
        ranking = self.aggregator.rank(batch.results)
        intelligence = self.aggregator.aggregate(batch.results, batch.batch_id)
        return BatchResult(
            batch_id=batch.batch_id,
            job_id=batch.job_id,
            total_candidates=len(batch.candidate_ids),
            processed_candidates=intelligence.processed_candidates,
            eligible_candidates=intelligence.eligible_candidates,
            ineligible_candidates=intelligence.ineligible_candidates,
            failed_candidates=intelligence.failed_candidates,
            candidate_results=batch.results,
            ranking=ranking,
            intelligence=intelligence,
            created_at=batch.created_at,
        )