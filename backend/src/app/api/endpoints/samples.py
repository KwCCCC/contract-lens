from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.api.deps import verify_origin
from app.api.schemas.sample import SampleDetail, SampleMeta
from app.api.schemas.sse_recording import SseRecording
from app.db import get_session
from app.models.sample import Sample
from app.prebake.sample_cli import BACKEND_DIR
from app.prebake.sse_capture import load_recording_from_path

# prebaked SSE 파일 기본 디렉토리 (load_prebaked_sse_paths 와 동일 위치)
_SSE_BASE_DIR = BACKEND_DIR / "seed" / "prebaked_sse"

router = APIRouter(
    prefix="/samples",
    tags=["samples"],
    dependencies=[Depends(verify_origin)],
)

SessionDep = Annotated[Session, Depends(get_session)]


def _to_meta(row: Sample) -> SampleMeta:
    return SampleMeta(
        id=row.id,
        title=row.title,
        industry=row.industry,
        description=row.description,
        prebaked_report_id=row.prebaked_report_id,
        risk_summary=row.risk_summary,
    )


def _resolve_recording_path(raw: str) -> Path:
    """DB 에 저장된 경로 문자열을 절대 Path 로 변환한다.

    - 절대경로면 그대로 반환 (구버전 호환 + 테스트에서 직접 절대경로 주입 시)
    - 상대경로(파일명)면 _SSE_BASE_DIR 기준으로 resolve
    """
    p = Path(raw)
    if p.is_absolute():
        return p
    return _SSE_BASE_DIR / p


def _to_detail(row: Sample) -> SampleDetail:
    recording: SseRecording | None = None
    if row.sse_recording_path:
        p = _resolve_recording_path(row.sse_recording_path)
        if p.exists():
            try:
                recording = load_recording_from_path(p)
            except Exception:
                recording = None
    return SampleDetail(
        **_to_meta(row).model_dump(),
        sse_recording=recording,
    )


@router.get(
    "",
    response_model=list[SampleMeta],
    operation_id="samples_list",
)
def list_samples(session: SessionDep) -> list[SampleMeta]:
    rows = session.exec(
        select(Sample).order_by(Sample.display_order, Sample.id)  # type: ignore[arg-type]
    ).all()
    return [_to_meta(r) for r in rows]


@router.get(
    "/{sample_id}",
    response_model=SampleDetail,
    operation_id="samples_get",
)
def get_sample(sample_id: str, session: SessionDep) -> SampleDetail:
    row = session.get(Sample, sample_id)
    if row is None:
        raise HTTPException(status_code=404, detail="sample_not_found")
    return _to_detail(row)
