from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

from app.api.exceptions import register_exception_handlers
from app.api.schemas.report import ReportResponse, RiskSummary
from app.models.job import Job, JobStage, JobStatus
from app.models.report import Report
from app.services.opt_in_store import OptInStore, PendingOptIn
from app.sse.events import AgentStartedEvent, ProgressEvent, StageEvent
from app.sse.handler import stream_events
from app.sse.pubsub import SsePublisher


def _make_session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_job(
    factory: Callable[[], Session],
    *,
    status: JobStatus,
    stage: JobStage,
    seq: int = 0,
    report_id: str | None = None,
    last_error_type: str | None = None,
) -> str:
    with factory() as session:
        job = Job(
            sha256="a" * 64,
            status=status,
            current_stage=stage,
            last_event_seq=seq,
            report_id=report_id,
            last_error_type=last_error_type,
            completed_at=datetime.now(UTC) if status != JobStatus.QUEUED else None,
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _make_report(report_id: str = "rep-x") -> ReportResponse:
    return ReportResponse(
        id=report_id,
        created_at=datetime.now(UTC),
        original_filename=None,
        risk_summary=RiskSummary(
            level="low",
            total_clauses=0,
            red_count=0,
            amber_count=0,
            green_count=0,
            score=100,
        ),
        clauses=[],
    )


async def _drain_generator(
    factory: Callable[[], Session],
    publisher: SsePublisher,
    store: OptInStore,
    job_id: str,
    *,
    limit: int = 10,
    timeout: float = 1.0,
    last_event_id: str | None = None,
) -> list[dict[str, object]]:
    resp = await stream_events(job_id, None, factory, publisher, store, last_event_id)  # type: ignore[arg-type]
    payloads: list[dict[str, object]] = []
    iterator = cast(AsyncIterator[object], resp.body_iterator)
    try:
        while len(payloads) < limit:
            sse = await asyncio.wait_for(iterator.__anext__(), timeout=timeout)
            data = getattr(sse, "data", None)
            if isinstance(data, str) and data.startswith("{"):
                payloads.append(json.loads(data))
    except (StopAsyncIteration, TimeoutError):
        pass
    return payloads


def _build_app(
    tmp_path: Path,
) -> tuple[FastAPI, Callable[[], Session], SsePublisher, OptInStore]:
    from app.sse.handler import router as sse_router

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(sse_router, prefix="/api/v1")

    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    app.state.session_factory = factory
    app.state.sse_publisher = publisher
    app.state.opt_in_store = store
    return app, factory, publisher, store


async def test_sse_unknown_returns_404(tmp_path: Path) -> None:
    app, _, _, _ = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get("/api/v1/jobs/no-such/events")
    assert resp.status_code == 404
    assert resp.json()["code"] == "not_found"


async def test_sse_catchup_running_emits_stage_event(tmp_path: Path) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    job_id = _insert_job(
        factory, status=JobStatus.RUNNING, stage=JobStage.CLASSIFYING, seq=3
    )

    async def _close_after_delay() -> None:
        await asyncio.sleep(0.05)
        await publisher.close(job_id)

    asyncio.get_event_loop().create_task(_close_after_delay())
    payloads = await _drain_generator(factory, publisher, store, job_id)
    assert len(payloads) >= 1
    first = payloads[0]
    assert first["type"] == "stage"
    assert first["stage"] == "classifying"
    assert first["seq"] == 3


async def test_sse_terminal_done_closes_immediately(tmp_path: Path) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    sha = "b" * 64
    with factory() as session:
        rep = _make_report("rep-1")
        session.add(Report(id="rep-1", clean_report=rep.model_dump_json(), sha256=sha))
        session.commit()
    job_id = _insert_job(
        factory, status=JobStatus.DONE, stage=JobStage.DONE, seq=9, report_id="rep-1"
    )

    payloads = await _drain_generator(factory, publisher, store, job_id)
    assert len(payloads) == 1
    assert payloads[0]["type"] == "done"
    assert payloads[0]["report_id"] == "rep-1"


async def test_sse_live_event_relayed_with_seq_dedupe(tmp_path: Path) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    job_id = _insert_job(
        factory, status=JobStatus.RUNNING, stage=JobStage.PARSING, seq=2
    )

    async def _publish_then_close() -> None:
        await asyncio.sleep(0.05)
        await publisher.publish(
            job_id,
            StageEvent(
                seq=2,
                stage=JobStage.PARSING,
                stage_label="dup",
                started_at=datetime.now(UTC),
            ),
        )
        await publisher.publish(
            job_id,
            StageEvent(
                seq=3,
                stage=JobStage.CLASSIFYING,
                stage_label="next",
                started_at=datetime.now(UTC),
            ),
        )
        await asyncio.sleep(0.05)
        await publisher.close(job_id)

    asyncio.get_event_loop().create_task(_publish_then_close())
    payloads = await _drain_generator(factory, publisher, store, job_id, limit=5)
    stages = [p["stage"] for p in payloads if p["type"] == "stage"]
    seqs = [p["seq"] for p in payloads]
    assert stages[0] == "parsing"
    assert "classifying" in stages
    assert seqs.count(2) == 1


async def test_sse_done_via_optin_store_restores_live(tmp_path: Path) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    sha = "c" * 64
    job_id = _insert_job(factory, status=JobStatus.DONE, stage=JobStage.DONE, seq=7)
    await store.put(
        PendingOptIn(
            job_id=job_id,
            cache_key=sha,
            clean_report=_make_report("rep-live"),
            parties={},
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
    )
    payloads = await _drain_generator(factory, publisher, store, job_id)
    assert payloads[0]["type"] == "done"
    assert payloads[0]["report_id"] is None
    report = cast(dict[str, object], payloads[0]["report"])
    assert report["id"] == "rep-live"


def test_to_sse_happy_path_unchanged() -> None:
    from app.sse.handler import _to_sse

    event = StageEvent(
        seq=1,
        stage=JobStage.PARSING,
        stage_label="파싱 중",
        started_at=datetime.now(UTC),
    )
    sse = _to_sse(event)
    assert sse.data == event.model_dump_json()
    assert sse.event == "stage"
    assert sse.id == "1"


def test_to_sse_strips_unpaired_surrogates() -> None:
    from app.sse.events import ErrorEvent
    from app.sse.handler import _to_sse

    event = ErrorEvent(seq=2, code="bad", message="broken\ud95ctext")
    sse = _to_sse(event)
    parsed = json.loads(cast(str, sse.data))
    assert parsed["message"] == "brokentext"
    assert parsed["type"] == "error"
    assert parsed["seq"] == 2
    assert sse.event == "error"
    assert sse.id == "2"


def test_to_sse_strips_surrogates_in_nested_dict() -> None:
    from app.sse.events import AgentMessageEvent
    from app.sse.handler import _to_sse

    event = AgentMessageEvent(
        seq=3,
        cell_id="c1",
        agent_id="a",
        body={"summary": "근태\ud95c 불량", "nested": {"k": "x\ud800y"}},
        ts=datetime.now(UTC),
    )
    sse = _to_sse(event)
    parsed = json.loads(cast(str, sse.data))
    assert parsed["body"]["summary"] == "근태 불량"
    assert parsed["body"]["nested"]["k"] == "xy"


async def test_sse_late_subscriber_replays_full_history(tmp_path: Path) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    job_id = _insert_job(
        factory, status=JobStatus.RUNNING, stage=JobStage.COMPARING, seq=4
    )
    now = datetime.now(UTC)
    await publisher.publish(
        job_id,
        StageEvent(seq=1, stage=JobStage.PARSING, stage_label="p", started_at=now),
    )
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=2, stage=JobStage.COMPARING, item_id="c-1-0", item_status="running"
        ),
    )
    await publisher.publish(
        job_id,
        AgentStartedEvent(seq=3, cell_id="c-1-0", agent_id="a", started_at=now),
    )
    await publisher.publish(
        job_id,
        StageEvent(seq=4, stage=JobStage.COMPARING, stage_label="c", started_at=now),
    )

    async def _close_after_delay() -> None:
        await asyncio.sleep(0.05)
        await publisher.close(job_id)

    asyncio.get_event_loop().create_task(_close_after_delay())
    payloads = await _drain_generator(factory, publisher, store, job_id)
    seqs = [p["seq"] for p in payloads]
    assert seqs == [1, 2, 3, 4]
    types = [p["type"] for p in payloads]
    assert "progress" in types
    assert "agent_started" in types


async def test_sse_reconnect_with_last_event_id_skips_replayed(
    tmp_path: Path,
) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    job_id = _insert_job(
        factory, status=JobStatus.RUNNING, stage=JobStage.COMPARING, seq=4
    )
    now = datetime.now(UTC)
    for seq in (1, 2, 3, 4):
        await publisher.publish(
            job_id,
            StageEvent(
                seq=seq, stage=JobStage.COMPARING, stage_label="c", started_at=now
            ),
        )

    async def _close_after_delay() -> None:
        await asyncio.sleep(0.05)
        await publisher.close(job_id)

    asyncio.get_event_loop().create_task(_close_after_delay())
    payloads = await _drain_generator(
        factory, publisher, store, job_id, last_event_id="2"
    )
    seqs = [p["seq"] for p in payloads]
    assert seqs == [3, 4]


async def test_sse_failed_emits_error_event(tmp_path: Path) -> None:
    factory = _make_session_factory(tmp_path)
    publisher = SsePublisher()
    store = OptInStore()
    job_id = _insert_job(
        factory,
        status=JobStatus.FAILED,
        stage=JobStage.COMPARING,
        seq=5,
        last_error_type="upstage_timeout",
    )
    payloads = await _drain_generator(factory, publisher, store, job_id)
    assert payloads[0]["type"] == "error"
    assert payloads[0]["code"] == "upstage_timeout"
