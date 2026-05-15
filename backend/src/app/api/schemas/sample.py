from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.sse_recording import SseRecording


class SampleMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="샘플 식별자")
    title: str = Field(..., description="샘플 제목")
    industry: str = Field(..., description="업종")
    description: str = Field(..., description="간단 설명")
    prebaked_report_id: str | None = Field(
        ..., description="사전 분석 리포트 id (참조: GET /reports/{id})"
    )
    risk_summary: str = Field(..., description="리스크 한줄 라벨 (예: '안내 1-2건')")


class SampleDetail(SampleMeta):
    sse_recording: SseRecording | None = Field(
        default=None,
        description="prebake 시 캡처된 SSE 녹화 (없으면 null)",
    )
