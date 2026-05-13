from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.schemas.problem_details import ProblemDetails
from app.models.job import JobStage
from app.services.classify import NoClausesError
from app.upstage.errors import (
    _TITLES,
    ErrorCode,
    UpstageError,
    UpstageQuotaError,
)

logger = logging.getLogger(__name__)

_PROBLEM_MEDIA_TYPE = "application/problem+json"


class ProblemException(HTTPException):
    def __init__(
        self,
        status: int,
        *,
        code: ErrorCode,
        title: str,
        detail: str | None = None,
        stage: JobStage | None = None,
        item_id: str | None = None,
    ) -> None:
        super().__init__(status_code=status)
        self.problem = ProblemDetails(
            title=title,
            status=status,
            detail=detail,
            code=code,
            stage=stage,
            item_id=item_id,
        )


def problem(
    status: int,
    *,
    code: ErrorCode,
    title: str,
    detail: str | None = None,
    stage: JobStage | None = None,
    item_id: str | None = None,
) -> ProblemException:
    return ProblemException(
        status,
        code=code,
        title=title,
        detail=detail,
        stage=stage,
        item_id=item_id,
    )


def _upstage_status(exc: UpstageError) -> int:
    if isinstance(exc, UpstageQuotaError):
        return 503
    return 502


def _problem_response(body: ProblemDetails) -> JSONResponse:
    return JSONResponse(
        status_code=body.status,
        content=body.model_dump(mode="json", exclude_none=True),
        media_type=_PROBLEM_MEDIA_TYPE,
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemException)
    async def _problem_handler(
        request: Request, exc: ProblemException
    ) -> JSONResponse:
        body = exc.problem.model_copy(update={"instance": request.url.path})
        return _problem_response(body)

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        detail = str(errors[0]) if errors else None
        body = ProblemDetails(
            status=422,
            code=ErrorCode.VALIDATION_ERROR,
            title=_TITLES[ErrorCode.VALIDATION_ERROR],
            detail=detail,
            instance=request.url.path,
        )
        return _problem_response(body)

    @app.exception_handler(NoClausesError)
    async def _no_clauses_handler(
        request: Request, exc: NoClausesError
    ) -> JSONResponse:
        body = ProblemDetails(
            status=422,
            code=ErrorCode.ANALYSIS_NO_CLAUSES,
            title=_TITLES[ErrorCode.ANALYSIS_NO_CLAUSES],
            detail=str(exc),
            instance=request.url.path,
        )
        return _problem_response(body)

    @app.exception_handler(UpstageError)
    async def _upstage_handler(
        request: Request, exc: UpstageError
    ) -> JSONResponse:
        status = _upstage_status(exc)
        body = ProblemDetails(
            status=status,
            code=exc.code,
            title=_TITLES.get(exc.code, exc.code.value),
            detail=exc.detail,
            instance=request.url.path,
        )
        return _problem_response(body)

    @app.exception_handler(Exception)
    async def _internal_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception(
            "unhandled exception", extra={"path": request.url.path}
        )
        body = ProblemDetails(
            status=500,
            code=ErrorCode.INTERNAL_ERROR,
            title=_TITLES[ErrorCode.INTERNAL_ERROR],
            instance=request.url.path,
        )
        return _problem_response(body)
