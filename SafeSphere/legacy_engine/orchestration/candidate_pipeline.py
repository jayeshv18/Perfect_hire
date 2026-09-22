"""Per-candidate analysis pipeline with strict stage gating."""

from __future__ import annotations

from datetime import datetime

from app.models.batch import (
    BatchAnalysisJob,
    CandidateFailure,
    CandidateResult,
    CandidateStage,
    ResumeDocument,
)
from app.observability.events import StageTimer
from app.orchestration.container import AnalysisContainer
from app.orchestration.state_machine import CandidateStateMachine
from app.security.exceptions import SafeSphereError
from app.security.file_security import FileValidator


class CandidatePipeline:
    def __init__(self, container: AnalysisContainer) -> None:
        self.c = container
        self.validator = FileValidator()

    def process(self, batch: BatchAnalysisJob, doc: ResumeDocument) -> CandidateResult:
        sm = CandidateStateMachine(batch.candidate_states[doc.candidate_id])
        timer = StageTimer(batch.batch_id, doc.candidate_id)
        try:
            sm.transition(CandidateStage.VALIDATING)
            data = self._read_bytes(doc)
            self.validator.validate_bytes(data, doc.filename)

            sm.transition(CandidateStage.PARSING)
            extracted = self.c.document_service.extract_text(data, doc.filename)
            timer.mark("parse_document", chars=len(extracted.text))

            sm.transition(CandidateStage.EXTRACTING)
            profile = self.c.resume_service.parse_text(
                extracted.text, doc.candidate_id, doc.filename
            )
            sm.transition(CandidateStage.NORMALIZING)

            sm.transition(CandidateStage.MATCHING)
            graph, match_result = self.c.matching.build_graph(profile, batch.job_profile)
            timer.mark("match_requirements")

            sm.transition(CandidateStage.SCORING)
            breakdown = self.c.scoring.score(profile, batch.job_profile, graph)
            gaps = self.c.gap_engine.gaps(graph, batch.job_profile)
            timer.mark("score")

            sm.transition(CandidateStage.COUNTERFACTUAL_ANALYSIS)
            counterfactual = self.c.counterfactual.simulate(
                profile, batch.job_profile, graph, gaps, breakdown
            )
            timer.mark("counterfactual", gaps=len(gaps))

            sm.transition(CandidateStage.ELIGIBILITY_CHECK)
            eligibility = self.c.eligibility.evaluate(breakdown)
            result = CandidateResult(
                candidate_id=doc.candidate_id,
                filename=doc.filename,
                profile=profile,
                graph=graph,
                match_result=match_result,
                score_breakdown=breakdown,
                skill_gaps=gaps,
                counterfactual=counterfactual,
                processing_status="ok",
            )

            sm.transition(CandidateStage.SUMMARY_GENERATION)
            result.candidate_summary = self.c.summary.generate(result)
            timer.mark("summary")

            sm.transition(CandidateStage.INTERVIEW_GENERATION)
            if eligibility.eligible:
                result.mock_interview = self.c.interview.generate(result)
            timer.mark("interview", eligible=eligibility.eligible)

            sm.transition(CandidateStage.COMPLETED)
            return result
        except Exception as exc:  # noqa: BLE001 — stage-gated error isolation
            return self._failure(doc, sm, exc, timer)

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _read_bytes(doc: ResumeDocument) -> bytes:
        if not doc.raw_bytes_ref:
            raise SafeSphereError("resume file bytes unavailable")
        with open(doc.raw_bytes_ref, "rb") as fh:
            return fh.read()

    def _failure(
        self, doc: ResumeDocument, sm: CandidateStateMachine, exc: Exception, timer: StageTimer
    ) -> CandidateResult:
        stage = sm.state.stage.value
        sm.transition(CandidateStage.FAILED, error=repr(exc))
        timer.mark("failed", failed_stage=stage, error=type(exc).__name__)
        human = getattr(exc, "human", lambda: str(exc))()
        failure = CandidateFailure(
            candidate_id=doc.candidate_id,
            filename=doc.filename,
            failure_stage=stage,
            failure_type=type(exc).__name__,
            error_message=repr(exc)[:500],
            human_readable=str(human)[:500],
            timestamp=datetime.utcnow().isoformat(timespec="seconds"),
        )
        return CandidateResult(
            candidate_id=doc.candidate_id,
            filename=doc.filename,
            processing_status="failed",
            failure=failure,
        )