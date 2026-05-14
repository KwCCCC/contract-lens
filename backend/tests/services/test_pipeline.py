from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.models.job import Job, JobStage, JobStatus
from app.services.opt_in_store import OptInStore
from app.services.pipeline import (
    SessionFactory,
    _analyze_with_stage_events,
    _bump_seq,
    _complete_pipeline_pending_optin,
    _enter_stage,
    _fail_stage,
    _mark_cancelled,
    _transition_running,
    run_pipeline,
)
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.sse.events import (
    CancelledEvent,
    DoneEvent,
    ErrorEvent,
    ProgressEvent,
    StageEvent,
)
from app.sse.pubsub import SsePublisher
from app.upstage.chat import ChatResponse
from app.upstage.extract import ExtractedFields
from app.upstage.parse import Page, ParsedDocument


@pytest.fixture
def session_factory(tmp_path: Path) -> SessionFactory:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_job(
    factory: SessionFactory,
    *,
    status: JobStatus = JobStatus.QUEUED,
    stage: JobStage = JobStage.QUEUED,
) -> str:
    with factory() as session:
        job = Job(sha256="a" * 64, status=status, current_stage=stage)
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _reload(factory: SessionFactory, job_id: str) -> Job:
    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        return job


async def test_transition_running_from_queued(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory)
    await _transition_running(session_factory, job_id)
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.RUNNING
    assert job.started_at is not None


async def test_transition_running_rowcount_zero_raises(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.DONE)
    with pytest.raises(RuntimeError, match="queued state lost"):
        await _transition_running(session_factory, job_id)


async def test_enter_stage_bumps_seq_and_publishes(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)

    await _enter_stage(session_factory, publisher, job_id, JobStage.PARSING)

    job = _reload(session_factory, job_id)
    assert job.current_stage == JobStage.PARSING
    assert job.last_event_seq == 1

    event = await asyncio.wait_for(queue.get(), timeout=0.5)
    assert isinstance(event, StageEvent)
    assert event.stage == JobStage.PARSING
    assert event.seq == 1
    assert event.stage_label  # non-empty


async def test_bump_seq_returns_incremented(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    assert await _bump_seq(session_factory, job_id) == 1
    assert await _bump_seq(session_factory, job_id) == 2


async def test_mark_cancelled_running_returns_1(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    rc = await _mark_cancelled(session_factory, job_id)
    assert rc == 1
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.CANCELLED
    assert job.last_error_type == "cancelled"
    assert job.completed_at is not None


async def test_mark_cancelled_queued_returns_1(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.QUEUED)
    rc = await _mark_cancelled(session_factory, job_id)
    assert rc == 1


async def test_mark_cancelled_after_done_returns_0(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.DONE)
    rc = await _mark_cancelled(session_factory, job_id)
    assert rc == 0
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.DONE


async def test_fail_stage_uses_last_error_alias(session_factory: SessionFactory) -> None:
    job_id = _insert_job(
        session_factory, status=JobStatus.RUNNING, stage=JobStage.PARSING
    )
    await _fail_stage(
        session_factory, job_id, error_code="analysis_no_clauses", error_message="0건"
    )
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.FAILED
    assert job.last_error_type == "analysis_no_clauses"
    assert job.last_error_detail == "0건"
    assert job.completed_at is not None
    assert job.current_stage == JobStage.PARSING


async def test_fail_stage_ignores_non_running(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.QUEUED)
    await _fail_stage(session_factory, job_id, error_code="x", error_message="y")
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.QUEUED


def test_job_stage_does_not_have_error_member() -> None:
    member_names = {m.name for m in JobStage}
    assert "ERROR" not in member_names


def _doc(paragraphs: list[str]) -> ParsedDocument:
    return ParsedDocument(
        pages=[Page(paragraphs=[{"text": p} for p in paragraphs])],
        has_table=False,
        has_stamp=False,
        has_handwriting=False,
        raw={},
    )


def _chat_resp(payload: dict[str, Any]) -> ChatResponse:
    return ChatResponse(content=json.dumps(payload), usage={}, raw=payload)


def _compare_payload(severity: str = "amber") -> dict[str, Any]:
    return {
        "comparable": True,
        "severity": severity,
        "summary": "표준 미달",
        "commentary": "변호사 상담을 권합니다.",
        "comparisons": {
            "standard": {"relevant": False, "reason": "미가용"},
            "precedent": {"relevant": False, "reason": "미가용"},
            "stat": {"relevant": False, "reason": "미가용"},
        },
        "highlights": [],
    }


class _FakeChromaCollection:
    def query(self, **kwargs: Any) -> dict[str, Any]:
        return {"ids": [[]], "metadatas": [[]], "documents": [[]]}


def _empty_chroma() -> ChromaCollections:
    return ChromaCollections(
        standards=_FakeChromaCollection(),
        precedents=_FakeChromaCollection(),
        stats=_FakeChromaCollection(),
    )


def _empty_bm25() -> Bm25Indexes:
    return Bm25Indexes()


def _patch_pipeline_three_cards(monkeypatch: pytest.MonkeyPatch) -> None:
    parse_mock = AsyncMock(
        return_value=_doc(["김민수 월 200만원", "해고 30일 예고", "경업금지 1년"])
    )
    extract_mock = AsyncMock(return_value=ExtractedFields(fields={}, raw={}))
    embed_mock = AsyncMock(return_value=[[0.1] * 8, [0.2] * 8, [0.3] * 8])

    classify_payload = {
        "clauses": [
            {"id": "c-1-1", "dimension_keys_raw": ["wage_weekly_rest"]},
            {"id": "c-1-2", "dimension_keys_raw": ["dismissal"]},
            {"id": "c-1-3", "dimension_keys_raw": ["non_compete"]},
        ]
    }
    chat_responses = [
        _chat_resp(classify_payload),
        _chat_resp(_compare_payload("amber")),
        _chat_resp(_compare_payload("green")),
        _chat_resp(_compare_payload("red")),
    ]
    chat_mock = AsyncMock(side_effect=chat_responses)

    monkeypatch.setattr("app.services.analyze.parse", parse_mock)
    monkeypatch.setattr("app.services.analyze.extract", extract_mock)
    monkeypatch.setattr("app.services.retrieval.embed_batch", embed_mock)
    monkeypatch.setattr("app.services.classify.chat", chat_mock)
    monkeypatch.setattr("app.services.comparison.chat", chat_mock)


def _insert_running_job(factory: SessionFactory) -> str:
    return _insert_job(factory, status=JobStatus.RUNNING, stage=JobStage.QUEUED)


async def test_analyze_with_stage_events_emits_six_stages(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_pipeline_three_cards(monkeypatch)
    job_id = _insert_running_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")

    await _analyze_with_stage_events(
        session_factory, publisher, job_id, pdf, _empty_bm25(), _empty_chroma(),
        original_filename="x.pdf",
    )

    stages_seen: list[JobStage] = []
    while not queue.empty():
        event = queue.get_nowait()
        if isinstance(event, StageEvent):
            stages_seen.append(event.stage)
    expected = [
        JobStage.PARSING,
        JobStage.EXTRACTING,
        JobStage.CLASSIFYING,
        JobStage.RETRIEVING,
        JobStage.COMPARING,
        JobStage.ASSEMBLING,
    ]
    assert stages_seen == expected


async def test_analyze_with_stage_events_per_card_running_and_done(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_pipeline_three_cards(monkeypatch)
    job_id = _insert_running_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")

    await _analyze_with_stage_events(
        session_factory, publisher, job_id, pdf, _empty_bm25(), _empty_chroma(),
        original_filename="x.pdf",
    )

    running: list[ProgressEvent] = []
    done: list[ProgressEvent] = []
    while not queue.empty():
        event = queue.get_nowait()
        if isinstance(event, ProgressEvent) and event.stage == JobStage.RETRIEVING:
            if event.item_status == "running":
                running.append(event)
            elif event.item_status == "done":
                done.append(event)
    assert len(running) == 3
    assert len(done) == 3
    assert {e.item_id for e in running} == {"c-1-1", "c-1-2", "c-1-3"}
    done_counts = [e.items_done for e in done]
    assert None not in done_counts
    assert sorted(c for c in done_counts if c is not None) == [1, 2, 3]
    assert all(e.items_total == 3 for e in done)


async def test_comparing_stage_emits_per_cell_progress_event(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_pipeline_three_cards(monkeypatch)
    job_id = _insert_running_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")

    await _analyze_with_stage_events(
        session_factory, publisher, job_id, pdf, _empty_bm25(), _empty_chroma(),
        original_filename="x.pdf",
    )

    starts: list[ProgressEvent] = []
    dones: list[ProgressEvent] = []
    while not queue.empty():
        event = queue.get_nowait()
        if isinstance(event, ProgressEvent) and event.stage == JobStage.COMPARING:
            if event.item_status == "running":
                starts.append(event)
            elif event.item_status == "done":
                dones.append(event)

    assert len(starts) == 3
    assert len(dones) == 3
    assert all(e.item_id is not None for e in starts)
    assert all(e.item_label is not None for e in starts)
    substeps = [e.item_substep for e in starts]
    assert None not in substeps
    assert all(s.startswith("§") for s in substeps if s is not None)
    assert {e.item_id for e in starts} == {"c-1-1", "c-1-2", "c-1-3"}
    done_counts = [e.items_done for e in dones]
    assert None not in done_counts
    assert sorted(c for c in done_counts if c is not None) == [1, 2, 3]
    assert all(e.items_total == 3 for e in dones)


def _insert_queued_job(factory: SessionFactory) -> str:
    return _insert_job(factory, status=JobStatus.QUEUED, stage=JobStage.QUEUED)


async def test_run_pipeline_happy_path_done(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_pipeline_three_cards(monkeypatch)
    job_id = _insert_queued_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    tmp_file = tmp_path / f"{job_id}.pdf"
    tmp_file.write_bytes(b"%PDF-1.4 fake")

    await run_pipeline(
        job_id,
        tmp_file,
        cache_key="a" * 64,
        original_filename="contract.pdf",
        session_factory=session_factory,
        publisher=publisher,
        opt_in_store=OptInStore(),
        bm25=_empty_bm25(),
        chroma=_empty_chroma(),
    )

    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.DONE
    assert job.current_stage == JobStage.DONE
    assert job.completed_at is not None
    assert not tmp_file.exists()

    events: list[Any] = []
    while not queue.empty():
        events.append(queue.get_nowait())
    assert any(isinstance(e, DoneEvent) for e in events)


async def test_run_pipeline_no_clauses_to_failed(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        "app.services.analyze.parse",
        AsyncMock(return_value=_doc([])),
    )
    monkeypatch.setattr(
        "app.services.analyze.extract",
        AsyncMock(return_value=ExtractedFields(fields={}, raw={})),
    )

    job_id = _insert_queued_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    tmp_file = tmp_path / f"{job_id}.pdf"
    tmp_file.write_bytes(b"%PDF-1.4 fake")

    await run_pipeline(
        job_id,
        tmp_file,
        cache_key="b" * 64,
        original_filename="contract.pdf",
        session_factory=session_factory,
        publisher=publisher,
        opt_in_store=OptInStore(),
        bm25=_empty_bm25(),
        chroma=_empty_chroma(),
    )

    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.FAILED
    assert job.last_error_type == "analysis_no_clauses"
    assert not tmp_file.exists()

    errors = [
        e
        for e in _drain(queue)
        if isinstance(e, ErrorEvent)
    ]
    assert len(errors) == 1
    assert errors[0].code == "analysis_no_clauses"


async def test_run_pipeline_cancel_during_running(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    async def _slow_parse(*_a: Any, **_kw: Any) -> Any:
        await asyncio.sleep(5.0)
        raise AssertionError("should be cancelled before reaching here")

    monkeypatch.setattr("app.services.analyze.parse", _slow_parse)

    job_id = _insert_queued_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    tmp_file = tmp_path / f"{job_id}.pdf"
    tmp_file.write_bytes(b"%PDF-1.4 fake")

    task = asyncio.create_task(
        run_pipeline(
            job_id,
            tmp_file,
            cache_key="c" * 64,
            original_filename="contract.pdf",
            session_factory=session_factory,
            publisher=publisher,
            opt_in_store=OptInStore(),
            bm25=_empty_bm25(),
            chroma=_empty_chroma(),
        )
    )
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.CANCELLED
    assert not tmp_file.exists()

    cancelleds = [e for e in _drain(queue) if isinstance(e, CancelledEvent)]
    assert len(cancelleds) == 1


async def test_run_pipeline_unexpected_exception_to_failed(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    async def _boom(*_a: Any, **_kw: Any) -> Any:
        raise RuntimeError("oops")

    monkeypatch.setattr("app.services.analyze.parse", _boom)

    job_id = _insert_queued_job(session_factory)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    tmp_file = tmp_path / f"{job_id}.pdf"
    tmp_file.write_bytes(b"%PDF-1.4 fake")

    await run_pipeline(
        job_id,
        tmp_file,
        cache_key="d" * 64,
        original_filename="contract.pdf",
        session_factory=session_factory,
        publisher=publisher,
        opt_in_store=OptInStore(),
        bm25=_empty_bm25(),
        chroma=_empty_chroma(),
    )

    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.FAILED
    assert job.last_error_type == "internal_error"
    assert not tmp_file.exists()

    errors = [e for e in _drain(queue) if isinstance(e, ErrorEvent)]
    assert errors and errors[0].code == "internal_error"


def _drain(queue: asyncio.Queue[Any]) -> list[Any]:
    out: list[Any] = []
    while not queue.empty():
        out.append(queue.get_nowait())
    return out


async def test_analyze_with_stage_events_db_first_then_publish(
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_pipeline_three_cards(monkeypatch)
    job_id = _insert_running_job(session_factory)
    publisher = SsePublisher()
    await publisher.subscribe(job_id)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")

    order: list[str] = []
    from app.services import pipeline as pipeline_mod

    real_enter = pipeline_mod._enter_stage

    async def _wrap_enter(*a: Any, **kw: Any) -> Any:
        order.append("db")
        return await real_enter(*a, **kw)

    real_publish = publisher.publish

    async def _wrap_publish(*a: Any, **kw: Any) -> Any:
        order.append("publish")
        return await real_publish(*a, **kw)

    monkeypatch.setattr("app.services.pipeline._enter_stage", _wrap_enter)
    publisher.publish = _wrap_publish  # type: ignore[method-assign]

    await _analyze_with_stage_events(
        session_factory, publisher, job_id, pdf, _empty_bm25(), _empty_chroma(),
        original_filename="x.pdf",
    )

    first_db = order.index("db")
    first_publish = order.index("publish")
    assert first_db < first_publish


def _bare_report(report_id: str = "rep-1") -> Any:
    from app.api.schemas.report import ReportResponse, RiskSummary

    return ReportResponse(
        id=report_id,
        created_at=datetime(2026, 5, 13, tzinfo=UTC),
        original_filename="근로계약서.pdf",
        risk_summary=RiskSummary(
            level="low",
            total_clauses=0,
            red_count=0,
            amber_count=0,
            green_count=0,
            score=0,
        ),
        clauses=[],
    )


def _report_with_placeholder_text(text: str) -> Any:
    from app.api.schemas.report import (
        ClauseCard,
        ClauseMetadata,
        Comparisons,
        Paragraph,
        PrecedentCell,
        ReportResponse,
        RiskSummary,
        StandardCell,
        StatCell,
    )

    return ReportResponse(
        id="rep-1",
        created_at=datetime(2026, 5, 13, tzinfo=UTC),
        original_filename="근로계약서.pdf",
        risk_summary=RiskSummary(
            level="low",
            total_clauses=1,
            red_count=0,
            amber_count=0,
            green_count=1,
            score=0,
        ),
        clauses=[
            ClauseCard(
                id="c-1-1",
                clause_order=1,
                page=1,
                dimension_keys=[],
                severity="green",
                summary=text,
                source_text=text,
                paragraphs=[Paragraph(text=text, marks=[])],
                commentary_text="",
                comparisons=Comparisons(
                    standard=StandardCell(relevant=False),
                    precedent=PrecedentCell(relevant=False),
                    stat=StatCell(relevant=False),
                ),
                metadata=ClauseMetadata(),
            )
        ],
    )


async def test_complete_registers_in_optin_store(
    session_factory: SessionFactory,
) -> None:
    from app.services.analyze import AnalysisResult

    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    await publisher.subscribe(job_id)
    store = OptInStore()
    analysis = AnalysisResult(
        report=_bare_report(),
        parties={"<PARTY_1>": "홍길동"},
    )

    await _complete_pipeline_pending_optin(
        session_factory, publisher, store, job_id, "k" * 64, analysis
    )

    entry = await store.get(job_id)
    assert entry is not None
    assert entry.job_id == job_id
    assert entry.cache_key == "k" * 64
    assert entry.parties == {"<PARTY_1>": "홍길동"}
    assert entry.clean_report is analysis.report


async def test_complete_clean_report_keeps_placeholders(
    session_factory: SessionFactory,
) -> None:
    from app.services.analyze import AnalysisResult

    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    await publisher.subscribe(job_id)
    store = OptInStore()
    report = _report_with_placeholder_text("<PARTY_1> 월 200만원")
    analysis = AnalysisResult(
        report=report,
        parties={"<PARTY_1>": "홍길동"},
    )

    await _complete_pipeline_pending_optin(
        session_factory, publisher, store, job_id, "k" * 64, analysis
    )

    entry = await store.get(job_id)
    assert entry is not None
    json_blob = entry.clean_report.model_dump_json()
    assert "홍길동" not in json_blob
    assert "<PARTY_1>" in json_blob


async def test_complete_done_event_uses_restored_live_report(
    session_factory: SessionFactory,
) -> None:
    from app.services.analyze import AnalysisResult

    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)
    store = OptInStore()
    report = _report_with_placeholder_text("<PARTY_1> 월 200만원")
    analysis = AnalysisResult(
        report=report,
        parties={"<PARTY_1>": "홍길동"},
    )

    await _complete_pipeline_pending_optin(
        session_factory, publisher, store, job_id, "k" * 64, analysis
    )

    done_events = [e for e in _drain(queue) if isinstance(e, DoneEvent)]
    assert len(done_events) == 1
    done = done_events[0]
    assert done.report_id is None
    live_json = done.report.model_dump_json()
    assert "홍길동" in live_json
    assert "<PARTY_1>" not in live_json


async def test_complete_expires_at_30min_after_completed_at(
    session_factory: SessionFactory,
) -> None:
    from app.services.analyze import AnalysisResult

    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    await publisher.subscribe(job_id)
    store = OptInStore()
    analysis = AnalysisResult(report=_bare_report(), parties={})

    before = datetime.now(UTC)
    await _complete_pipeline_pending_optin(
        session_factory, publisher, store, job_id, "k" * 64, analysis
    )
    after = datetime.now(UTC)

    entry = await store.get(job_id)
    assert entry is not None
    job = _reload(session_factory, job_id)
    assert job.completed_at is not None
    span = entry.expires_at - _ensure_utc(job.completed_at)
    assert span == timedelta(minutes=30)
    assert before <= _ensure_utc(job.completed_at) <= after


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


async def test_complete_jobs_done_marking_only(
    session_factory: SessionFactory,
) -> None:
    from app.services.analyze import AnalysisResult

    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    await publisher.subscribe(job_id)
    store = OptInStore()
    analysis = AnalysisResult(report=_bare_report(), parties={})

    await _complete_pipeline_pending_optin(
        session_factory, publisher, store, job_id, "k" * 64, analysis
    )

    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.DONE
    assert job.current_stage == JobStage.DONE
    assert job.completed_at is not None
    assert job.report_id is None
    assert job.cache_key is None
