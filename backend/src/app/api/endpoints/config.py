from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.config import Settings, get_settings

router = APIRouter(prefix="/config", tags=["config"])

SettingsDep = Annotated[Settings, Depends(get_settings)]


class ConfigResponse(BaseModel):
    max_upload_mb: int = Field(..., description="단일 업로드 최대 용량 (MB)")
    max_pages: int = Field(..., description="단일 문서 최대 페이지 수")
    allowed_extensions: list[str] = Field(..., description="허용 파일 확장자 목록")
    api_base_prefix: str = Field(..., description="API 라우터 prefix")


@router.get("", response_model=ConfigResponse, operation_id="config_get")
def get_config(settings: SettingsDep) -> ConfigResponse:
    return ConfigResponse(
        max_upload_mb=settings.max_upload_mb,
        max_pages=settings.max_pages,
        allowed_extensions=list(settings.allowed_extensions),
        api_base_prefix=settings.api_base_prefix,
    )
