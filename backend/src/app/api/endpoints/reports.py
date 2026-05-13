from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_session_factory
from app.api.exceptions import problem
from app.api.schemas.report import ReportResponse
from app.models.report import Report
from app.services.pipeline import SessionFactory
from app.upstage.errors import ErrorCode

router = APIRouter(tags=["reports"])


@router.get("/reports/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: str,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
) -> ReportResponse:
    with session_factory() as session:
        row = session.get(Report, report_id)
    if row is None:
        raise problem(
            404,
            code=ErrorCode.NOT_FOUND,
            title="찾을 수 없습니다",
            detail=f"report_id={report_id}",
        )
    return ReportResponse.model_validate_json(row.clean_report)
