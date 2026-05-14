from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.responses import JSONResponse

from app.api.deps import (
    get_bm25,
    get_case_no_set,
    get_chroma,
    get_law_index,
    get_opt_in_store,
    get_publisher,
    get_session_factory,
    get_task_manager,
    get_upload_tmp_dir,
)
from app.api.exceptions import problem
from app.api.schemas.jobs import CreateJobResponse
from app.api.schemas.opt_in import OptInBody
from app.api.schemas.report import ReportResponse
from app.cache.repository import increment_hit_count, lookup_cache
from app.models.job import Job, JobStage, JobStatus
from app.models.report import Report
from app.pii.restore import restore_report_for_live
from app.services.opt_in_handler import _commit_opt_in_false, _commit_opt_in_true
from app.services.opt_in_store import OptInStore
from app.services.pipeline import SessionFactory, cancel_job, run_pipeline
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.services.source import SourceKind, _detect_source_kind, _stream_and_hash
from app.services.task_manager import TaskManager
from app.sse.pubsub import SsePublisher
from app.upstage.errors import ErrorCode

router = APIRouter(tags=["jobs"])


@router.post("/jobs", response_model=CreateJobResponse)
async def create_job(
    response: Response,
    file: Annotated[UploadFile, File(...)],
    consent_acknowledged: Annotated[bool, Form(...)],
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    task_manager: Annotated[TaskManager, Depends(get_task_manager)],
    opt_in_store: Annotated[OptInStore, Depends(get_opt_in_store)],
    publisher: Annotated[SsePublisher, Depends(get_publisher)],
    bm25: Annotated[Bm25Indexes, Depends(get_bm25)],
    chroma: Annotated[ChromaCollections, Depends(get_chroma)],
    upload_tmp_dir: Annotated[Path, Depends(get_upload_tmp_dir)],
    law_index: Annotated[object, Depends(get_law_index)] = None,
    case_no_set: Annotated[frozenset[str] | None, Depends(get_case_no_set)] = None,
) -> CreateJobResponse:
    if not consent_acknowledged:
        raise problem(
            422,
            code=ErrorCode.VALIDATION_ERROR,
            title="요청이 올바르지 않습니다",
            detail="consent_acknowledged 필수",
        )

    kind = _detect_source_kind(file.filename or "")
    if kind == SourceKind.UNKNOWN:
        raise problem(
            422,
            code=ErrorCode.UNSUPPORTED_FORMAT,
            title="지원하지 않는 파일 형식입니다",
            detail=file.filename or "",
        )

    tmp_path: Path | None = None
    try:
        tmp_path, sha = await _stream_and_hash(file, upload_tmp_dir)

        with session_factory() as session:
            cached = lookup_cache(session, sha=sha)

        if cached is not None:
            now = datetime.now(UTC)
            with session_factory() as session:
                job = Job(
                    sha256=sha,
                    status=JobStatus.DONE,
                    current_stage=JobStage.DONE,
                    completed_at=now,
                    report_id=cached.id,
                    cache_key=sha,
                    opt_in=True,
                    source_kind=kind.value,
                )
                session.add(job)
                session.commit()
                session.refresh(job)
                increment_hit_count(session, sha=sha)
                session.commit()
                job_id = job.id
            tmp_path.unlink(missing_ok=True)
            tmp_path = None
            response.status_code = 200
            return CreateJobResponse(
                job_id=job_id,
                status="done",
                report_id=cached.id,
                report=ReportResponse.model_validate_json(cached.clean_report),
            )

        with session_factory() as session:
            job = Job(sha256=sha, source_kind=kind.value)
            session.add(job)
            session.commit()
            session.refresh(job)
            job_id = job.id

        task_manager.register(
            job_id,
            run_pipeline(
                job_id,
                tmp_path,
                sha,
                original_filename=file.filename or "",
                session_factory=session_factory,
                publisher=publisher,
                opt_in_store=opt_in_store,
                bm25=bm25,
                chroma=chroma,
                law_index=law_index,
                case_no_set=case_no_set if case_no_set is not None else frozenset(),
            ),
        )
        tmp_path = None
        response.status_code = 202
        return CreateJobResponse(
            job_id=job_id,
            status="queued",
            report_id=None,
            report=None,
        )
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


@router.post("/jobs/{job_id}/cancel", status_code=202)
async def cancel(
    job_id: str,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    task_manager: Annotated[TaskManager, Depends(get_task_manager)],
) -> Response:
    result = await cancel_job(session_factory, task_manager, job_id)
    if result.status == "not_found":
        raise problem(
            404,
            code=ErrorCode.NOT_FOUND,
            title="찾을 수 없습니다",
            detail=f"job_id={job_id}",
        )
    if result.status == "conflict":
        raise problem(
            409,
            code=ErrorCode.CONFLICT,
            title="이미 종료된 분석입니다",
        )
    return Response(status_code=202)


@router.post("/jobs/{job_id}/opt-in", status_code=200)
async def opt_in(
    job_id: str,
    body: OptInBody,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    opt_in_store: Annotated[OptInStore, Depends(get_opt_in_store)],
) -> Response:
    with session_factory() as session:
        job = session.get(Job, job_id)
    if job is None:
        raise problem(
            404,
            code=ErrorCode.NOT_FOUND,
            title="찾을 수 없습니다",
            detail=f"job_id={job_id}",
        )

    if body.opt_in is True:
        entry = await opt_in_store.pop(job_id)
        if entry is None:
            completed = (
                job.completed_at.isoformat() if job.completed_at else ""
            )
            raise problem(
                410,
                code=ErrorCode.GONE,
                title="분석 결과가 만료되었습니다",
                detail=f"job 의 마지막 상태: {job.status.value} ({completed})",
            )
        with session_factory() as session:
            report_id = _commit_opt_in_true(session, entry)
        if report_id is None:
            raise problem(
                410,
                code=ErrorCode.GONE,
                title="분석 결과가 만료되었습니다",
                detail=f"job_id={job_id}",
            )
        return JSONResponse(status_code=200, content={"report_id": report_id})
    else:
        with session_factory() as session:
            _commit_opt_in_false(session, job_id)
        await opt_in_store.pop(job_id)
    return Response(status_code=200)


@router.get("/jobs/{job_id}/result", response_model=ReportResponse)
async def get_result(
    job_id: str,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    opt_in_store: Annotated[OptInStore, Depends(get_opt_in_store)],
) -> ReportResponse:
    with session_factory() as session:
        job = session.get(Job, job_id)
    if job is None:
        raise problem(
            404,
            code=ErrorCode.NOT_FOUND,
            title="찾을 수 없습니다",
            detail=f"job_id={job_id}",
        )

    if job.status in (JobStatus.QUEUED, JobStatus.RUNNING):
        raise problem(
            425,
            code=ErrorCode.TOO_EARLY,
            title="분석이 아직 진행 중입니다",
            stage=job.current_stage,
        )

    if job.status in (JobStatus.FAILED, JobStatus.CANCELLED):
        if job.status is JobStatus.FAILED:
            detail = (
                f"stage={job.current_stage.value} 에서 실패"
                + (f": {job.last_error_type}" if job.last_error_type else "")
            )
        else:
            detail = "cancelled"
        raise problem(
            410,
            code=ErrorCode.GONE,
            title="분석 결과가 없습니다",
            detail=detail,
            stage=job.current_stage,
        )

    if job.report_id is not None:
        with session_factory() as session:
            report_row = session.get(Report, job.report_id)
        if report_row is None:
            raise problem(
                410,
                code=ErrorCode.GONE,
                title="분석 결과가 없습니다",
                detail=f"report_id={job.report_id} 가 존재하지 않음",
            )
        return ReportResponse.model_validate_json(report_row.clean_report)

    entry = await opt_in_store.get(job_id)
    if entry is None:
        raise problem(
            410,
            code=ErrorCode.GONE,
            title="분석 결과가 만료되었습니다",
            detail="opt-in 미결정 후 30분 경과 또는 opt_in=false",
        )
    return restore_report_for_live(entry.clean_report, entry.parties)
