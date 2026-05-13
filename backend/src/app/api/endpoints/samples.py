from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.api.deps import verify_origin
from app.api.schemas.sample import SampleMeta
from app.db import get_session
from app.models.sample import Sample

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
    response_model=SampleMeta,
    operation_id="samples_get",
)
def get_sample(sample_id: str, session: SessionDep) -> SampleMeta:
    row = session.get(Sample, sample_id)
    if row is None:
        raise HTTPException(status_code=404, detail="sample_not_found")
    return _to_meta(row)
