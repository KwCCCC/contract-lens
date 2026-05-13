from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, cast

from sqlalchemy import CursorResult, text
from sqlmodel import Session

from app.models.job import Job, JobStage, JobStatus
from app.services.analyze import AnalysisResult, analyze_to_clean_report
from app.services.classify import ClassifiedClause
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.services.task_manager import TaskManager
from app.sse.events import ProgressEvent, StageEvent
from app.sse.pubsub import SsePublisher
from app.sse.stage_labels import STAGE_LABELS

SessionFactory = Callable[[], Session]

CancelStatus = Literal["not_found", "cancelled", "conflict"]


@dataclass(frozen=True)
class CancelResult:
    status: CancelStatus


_TERMINAL_STATUSES: frozenset[JobStatus] = frozenset(
    {JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED}
)


async def _transition_running(session_factory: SessionFactory, job_id: str) -> None:
    with session_factory() as session:
        result = cast(
            CursorResult[object],
            session.execute(
                text(
                    "UPDATE jobs SET status='RUNNING', started_at=CURRENT_TIMESTAMP "
                    "WHERE id=:id AND status='QUEUED'"
                ),
                {"id": job_id},
            ),
        )
        if result.rowcount == 0:
            raise RuntimeError(f"queued state lost: job_id={job_id}")
        session.commit()


async def _enter_stage(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    stage: JobStage,
) -> None:
    with session_factory() as session:
        result = session.execute(
            text(
                """
                UPDATE jobs
                SET current_stage = :stage,
                    current_stage_started_at = CURRENT_TIMESTAMP,
                    last_event_seq = last_event_seq + 1
                WHERE id = :id
                RETURNING last_event_seq, current_stage_started_at
                """
            ),
            {"stage": stage.name, "id": job_id},
        )
        new_seq, raw_started_at = result.one()
        session.commit()
    started_at = _ensure_datetime(raw_started_at)
    await publisher.publish(
        job_id,
        StageEvent(
            seq=new_seq,
            stage=stage,
            stage_label=STAGE_LABELS[stage],
            started_at=started_at,
        ),
    )


async def _bump_seq(session_factory: SessionFactory, job_id: str) -> int:
    with session_factory() as session:
        result = session.execute(
            text(
                "UPDATE jobs SET last_event_seq = last_event_seq + 1 "
                "WHERE id=:id RETURNING last_event_seq"
            ),
            {"id": job_id},
        )
        new_seq = cast(int, result.scalar_one())
        session.commit()
    return new_seq


async def _mark_cancelled(session_factory: SessionFactory, job_id: str) -> int:
    with session_factory() as session:
        result = cast(
            CursorResult[object],
            session.execute(
                text(
                    "UPDATE jobs SET status='CANCELLED', last_error_type='cancelled', "
                    "completed_at=CURRENT_TIMESTAMP "
                    "WHERE id=:id AND status IN ('QUEUED','RUNNING')"
                ),
                {"id": job_id},
            ),
        )
        session.commit()
        return result.rowcount


async def _fail_stage(
    session_factory: SessionFactory,
    job_id: str,
    error_code: str,
    error_message: str,
) -> None:
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE jobs SET status='FAILED', last_error_type=:ec, "
                "last_error_detail=:em, completed_at=CURRENT_TIMESTAMP "
                "WHERE id=:id AND status='RUNNING'"
            ),
            {"ec": error_code, "em": error_message, "id": job_id},
        )
        session.commit()


async def cancel_job(
    session_factory: SessionFactory,
    task_manager: TaskManager,
    job_id: str,
) -> CancelResult:
    with session_factory() as session:
        job = session.get(Job, job_id)
    if job is None:
        return CancelResult(status="not_found")
    if job.status in _TERMINAL_STATUSES:
        return CancelResult(status="conflict")
    rowcount = await _mark_cancelled(session_factory, job_id)
    if rowcount == 0:
        return CancelResult(status="conflict")
    task_manager.cancel(job_id)
    return CancelResult(status="cancelled")


async def _emit_retrieve_item_start(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    card: ClassifiedClause,
) -> None:
    new_seq = await _bump_seq(session_factory, job_id)
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=new_seq,
            stage=JobStage.RETRIEVING,
            item_id=card.clause.id,
            item_label=card.clause.clause_text[:40],
            item_status="running",
        ),
    )


async def _emit_retrieve_item_done(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    card: ClassifiedClause,
    items_done: int,
    items_total: int,
) -> None:
    new_seq = await _bump_seq(session_factory, job_id)
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=new_seq,
            stage=JobStage.RETRIEVING,
            item_id=card.clause.id,
            item_status="done",
            items_done=items_done,
            items_total=items_total,
        ),
    )


async def _analyze_with_stage_events(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    pdf_path: Path,
    bm25: Bm25Indexes,
    chroma: ChromaCollections,
) -> AnalysisResult:
    async def _on_stage(stage: JobStage) -> None:
        await _enter_stage(session_factory, publisher, job_id, stage)

    async def _on_item_start(card: ClassifiedClause) -> None:
        await _emit_retrieve_item_start(session_factory, publisher, job_id, card)

    async def _on_item_done(card: ClassifiedClause, done: int, total: int) -> None:
        await _emit_retrieve_item_done(
            session_factory, publisher, job_id, card, done, total
        )

    return await analyze_to_clean_report(
        pdf_path,
        bm25,
        chroma,
        on_stage_enter=_on_stage,
        on_retrieve_item_start=_on_item_start,
        on_retrieve_item_done=_on_item_done,
    )


def _ensure_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    raise TypeError(f"unexpected timestamp type: {type(value)!r}")
