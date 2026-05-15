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
from app.prebake.sse_capture import load_recording_from_path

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


def _to_detail(row: Sample) -> SampleDetail:
    recording: SseRecording | None = None
    if row.sse_recording_path:
        p = Path(row.sse_recording_path)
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
