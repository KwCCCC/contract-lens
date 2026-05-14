from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Header, Request
from sse_starlette import EventSourceResponse, ServerSentEvent

from app.api.deps import get_opt_in_store, get_publisher, get_session_factory
from app.api.exceptions import problem
from app.api.schemas.report import ReportResponse
from app.models.job import Job, JobStage, JobStatus
from app.models.report import Report
from app.pii.restore import restore_report_for_live
from app.services.opt_in_store import OptInStore, PendingOptIn
from app.services.pipeline import SessionFactory
from app.sse.events import (
    CancelledEvent,
    DoneEvent,
    ErrorEvent,
    SseEvent,
    StageEvent,
)
from app.sse.pubsub import _EOF_SENTINEL, SsePublisher
from app.sse.stage_labels import STAGE_LABELS
from app.upstage.errors import ErrorCode

logger = logging.getLogger(__name__)

router = APIRouter(tags=["sse"])

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}


def _build_catchup_event(
    job: Job,
    report: Report | None,
    opt_in_entry: PendingOptIn | None,
) -> SseEvent:
    seq = job.last_event_seq
    if job.status is JobStatus.QUEUED:
        return StageEvent(
            seq=seq,
            stage=JobStage.QUEUED,
            stage_label=STAGE_LABELS[JobStage.QUEUED],
            started_at=job.current_stage_started_at,
        )
    if job.status is JobStatus.RUNNING:
        return StageEvent(
            seq=seq,
            stage=job.current_stage,
            stage_label=STAGE_LABELS.get(job.current_stage, job.current_stage.value),
            started_at=job.current_stage_started_at,
        )
    if job.status is JobStatus.FAILED:
        return ErrorEvent(
            seq=seq,
            code=job.last_error_type or ErrorCode.INTERNAL_ERROR.value,
            stage=job.current_stage,
            message=job.last_error_detail or "분석 실패",
        )
    if job.status is JobStatus.CANCELLED:
        return CancelledEvent(seq=seq)
    if job.report_id is not None and report is not None:
        return DoneEvent(
            seq=seq,
            job_id=job.id,
            report_id=job.report_id,
            report=ReportResponse.model_validate_json(report.clean_report),
        )
    if opt_in_entry is not None:
        restored = restore_report_for_live(
            opt_in_entry.clean_report, opt_in_entry.parties
        )
        return DoneEvent(seq=seq, job_id=job.id, report_id=None, report=restored)
    return ErrorEvent(
        seq=seq,
        code=ErrorCode.GONE.value,
        message="분석 결과가 만료되었습니다",
    )


def _strip_surrogates(obj: object) -> object:
    if isinstance(obj, str):
        return obj.encode("utf-8", "ignore").decode("utf-8")
    if isinstance(obj, dict):
        return {k: _strip_surrogates(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_strip_surrogates(v) for v in obj]
    return obj


def _to_sse(event: SseEvent) -> ServerSentEvent:
    try:
        data = event.model_dump_json()
    except (UnicodeEncodeError, ValueError):
        logger.warning("sse event seq=%s has bad chars, sanitizing", event.seq)
        sanitized = _strip_surrogates(event.model_dump(mode="json"))
        data = json.dumps(sanitized, ensure_ascii=False)
    return ServerSentEvent(
        data=data,
        event=event.type,
        id=str(event.seq),
    )


def _is_terminal(event: SseEvent) -> bool:
    return event.type in ("done", "error", "cancelled")


def _parse_last_event_id(raw: str | None) -> int:
    if raw is None:
        return 0
    try:
        return int(raw)
    except ValueError:
        return 0


@router.get("/jobs/{job_id}/events")
async def stream_events(
    job_id: str,
    _request: Request,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    publisher: Annotated[SsePublisher, Depends(get_publisher)],
    opt_in_store: Annotated[OptInStore, Depends(get_opt_in_store)],
    _last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> EventSourceResponse:
    with session_factory() as session:
        job = session.get(Job, job_id)
    if job is None:
        raise problem(
            404,
            code=ErrorCode.NOT_FOUND,
            title="찾을 수 없습니다",
            detail=f"job_id={job_id}",
        )

    async def _gen() -> AsyncIterator[ServerSentEvent]:
        queue = await publisher.subscribe(job_id)
        try:
            history = await publisher.get_history(job_id)
            last_seq = _parse_last_event_id(_last_event_id)

            if history:
                terminal_seen = False
                for past in history:
                    if past.seq <= last_seq:
                        continue
                    last_seq = past.seq
                    yield _to_sse(past)
                    if _is_terminal(past):
                        terminal_seen = True
                if terminal_seen:
                    return
            else:
                with session_factory() as session:
                    snapshot = session.get(Job, job_id)
                    report_row: Report | None = None
                    if snapshot is not None and snapshot.report_id is not None:
                        report_row = session.get(Report, snapshot.report_id)
                if snapshot is None:
                    yield _to_sse(
                        ErrorEvent(
                            seq=0,
                            code=ErrorCode.NOT_FOUND.value,
                            message="알 수 없는 분석",
                        )
                    )
                    return

                entry = await opt_in_store.get(job_id)
                catchup = _build_catchup_event(snapshot, report_row, entry)
                yield _to_sse(catchup)
                last_seq = catchup.seq

                if snapshot.status in (
                    JobStatus.DONE,
                    JobStatus.FAILED,
                    JobStatus.CANCELLED,
                ):
                    return

            while True:
                item = await queue.get()
                if item is _EOF_SENTINEL:
                    return
                event = cast(SseEvent, item)
                if event.seq <= last_seq:
                    continue
                last_seq = event.seq
                yield _to_sse(event)
                if _is_terminal(event):
                    return
        finally:
            await publisher.unsubscribe(job_id, queue)

    return EventSourceResponse(_gen(), headers=_SSE_HEADERS, ping=15)
