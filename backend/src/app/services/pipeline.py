from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, cast

from sqlalchemy import CursorResult, text
from sqlmodel import Session

from app.models.job import Job, JobStage, JobStatus
from app.pii.restore import restore_report_for_live
from app.services.analyze import AnalysisResult, analyze_to_clean_report
from app.services.classify import (
    ClassifiedClause,
    ExtractedClause,
    NoClausesError,
)
from app.services.cleanup import Outcome, cleanup_after_pipeline
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.opt_in_store import OptInStore, PendingOptIn
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.services.source import SourceKind, _detect_source_kind
from app.services.task_manager import TaskManager
from app.sse.events import CancelledEvent, DoneEvent, ErrorEvent, ProgressEvent, StageEvent
from app.sse.pubsub import SsePublisher
from app.sse.stage_labels import STAGE_LABELS
from app.upstage.errors import UpstageError
from app.upstage.hwp import convert_hwp

logger = logging.getLogger(__name__)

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


def _format_clause_ref(clause: ExtractedClause) -> str:
    """Compose clause_ref for SSE display: '§{order}'."""
    return f"§{clause.clause_order}"


async def _emit_compare_item_start(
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
            stage=JobStage.COMPARING,
            item_id=card.clause.id,
            item_label=card.clause.clause_text[:40],
            item_status="running",
            item_substep=_format_clause_ref(card.clause),
        ),
    )


async def _emit_compare_item_done(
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
            stage=JobStage.COMPARING,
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
    *,
    original_filename: str,
    law_index: object = None,
    case_no_set: frozenset[str] | None = None,
) -> AnalysisResult:
    async def _on_stage(stage: JobStage) -> None:
        await _enter_stage(session_factory, publisher, job_id, stage)

    async def _on_item_start(card: ClassifiedClause) -> None:
        await _emit_retrieve_item_start(session_factory, publisher, job_id, card)

    async def _on_item_done(card: ClassifiedClause, done: int, total: int) -> None:
        await _emit_retrieve_item_done(
            session_factory, publisher, job_id, card, done, total
        )

    async def _on_compare_start(card: ClassifiedClause) -> None:
        await _emit_compare_item_start(session_factory, publisher, job_id, card)

    async def _on_compare_done(card: ClassifiedClause, done: int, total: int) -> None:
        await _emit_compare_item_done(
            session_factory, publisher, job_id, card, done, total
        )

    broadcaster: MultiAgentBroadcaster | None = None
    if law_index is not None:
        async def _seq_from_db() -> int:
            return await _bump_seq(session_factory, job_id)

        broadcaster = MultiAgentBroadcaster(
            publisher=publisher,
            job_id=job_id,
            seq_factory=_seq_from_db,
        )

    return await analyze_to_clean_report(
        pdf_path,
        bm25,
        chroma,
        original_filename=original_filename,
        on_stage_enter=_on_stage,
        on_retrieve_item_start=_on_item_start,
        on_retrieve_item_done=_on_item_done,
        on_compare_item_start=_on_compare_start,
        on_compare_item_done=_on_compare_done,
        law_index=law_index,
        case_no_set=case_no_set,
        broadcaster=broadcaster,
    )


async def _convert_if_needed(tmp_path: Path) -> Path:
    kind = _detect_source_kind(tmp_path.name)
    if kind in (SourceKind.PDF, SourceKind.IMAGE):
        return tmp_path
    if kind in (SourceKind.HWP, SourceKind.HWPX, SourceKind.DOCX):
        return await convert_hwp(tmp_path)
    raise UpstageError(f"unsupported_source_kind: {kind.value}")


async def _complete_pipeline_pending_optin(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    opt_in_store: OptInStore,
    job_id: str,
    cache_key: str,
    analysis: AnalysisResult,
) -> None:
    completed_at = datetime.now(UTC)
    with session_factory() as session:
        result = session.execute(
            text(
                """
                UPDATE jobs
                SET status='DONE',
                    current_stage='DONE',
                    completed_at=:ts,
                    last_event_seq = last_event_seq + 1
                WHERE id=:id AND status='RUNNING'
                RETURNING last_event_seq
                """
            ),
            {"ts": completed_at, "id": job_id},
        )
        new_seq = cast(int, result.scalar_one())
        session.commit()
    await opt_in_store.put(
        PendingOptIn(
            job_id=job_id,
            cache_key=cache_key,
            clean_report=analysis.report,
            parties=analysis.parties,
            expires_at=completed_at + timedelta(minutes=30),
        )
    )
    live_report = restore_report_for_live(analysis.report, analysis.parties)
    await publisher.publish(
        job_id,
        DoneEvent(
            seq=new_seq,
            job_id=job_id,
            report_id=None,
            report=live_report,
        ),
    )
    await publisher.close(job_id)


async def run_pipeline(
    job_id: str,
    tmp_path: Path,
    cache_key: str,
    *,
    original_filename: str,
    session_factory: SessionFactory,
    publisher: SsePublisher,
    opt_in_store: OptInStore,
    bm25: Bm25Indexes,
    chroma: ChromaCollections,
    law_index: object = None,
    case_no_set: frozenset[str] | None = None,
) -> None:
    outcome: Outcome = Outcome.SUCCESS
    try:
        await _transition_running(session_factory, job_id)

        await _enter_stage(
            session_factory, publisher, job_id, JobStage.FORMAT_CONVERSION
        )
        pdf_path = await _convert_if_needed(tmp_path)

        analysis = await _analyze_with_stage_events(
            session_factory, publisher, job_id, pdf_path, bm25, chroma,
            original_filename=original_filename,
            law_index=law_index,
            case_no_set=case_no_set,
        )
        await _complete_pipeline_pending_optin(
            session_factory,
            publisher,
            opt_in_store,
            job_id,
            cache_key,
            analysis,
        )
    except asyncio.CancelledError:
        outcome = Outcome.CANCEL
        await _mark_cancelled(session_factory, job_id)
        new_seq = await _bump_seq(session_factory, job_id)
        await publisher.publish(job_id, CancelledEvent(seq=new_seq))
        await publisher.close(job_id)
        raise
    except NoClausesError as exc:
        outcome = Outcome.FAILED
        await _fail_stage(
            session_factory,
            job_id,
            error_code="analysis_no_clauses",
            error_message=str(exc),
        )
        new_seq = await _bump_seq(session_factory, job_id)
        await publisher.publish(
            job_id,
            ErrorEvent(seq=new_seq, code="analysis_no_clauses", message=str(exc)),
        )
        await publisher.close(job_id)
    except UpstageError as exc:
        outcome = Outcome.FAILED
        await _fail_stage(
            session_factory,
            job_id,
            error_code=exc.code.value,
            error_message=exc.detail,
        )
        new_seq = await _bump_seq(session_factory, job_id)
        await publisher.publish(
            job_id,
            ErrorEvent(seq=new_seq, code=exc.code.value, message=exc.detail),
        )
        await publisher.close(job_id)
    except Exception:
        outcome = Outcome.FAILED
        logger.exception(
            "unexpected pipeline failure", extra={"job_id": job_id}
        )
        await _fail_stage(
            session_factory,
            job_id,
            error_code="internal_error",
            error_message="내부 오류",
        )
        new_seq = await _bump_seq(session_factory, job_id)
        await publisher.publish(
            job_id,
            ErrorEvent(seq=new_seq, code="internal_error", message="내부 오류"),
        )
        await publisher.close(job_id)
    finally:
        cleanup_after_pipeline(job_id, outcome, tmp_path)


def _ensure_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    raise TypeError(f"unexpected timestamp type: {type(value)!r}")
