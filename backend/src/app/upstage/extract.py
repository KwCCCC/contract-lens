import base64
import json
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.upstage.client import _upstage_call
from app.upstage.errors import UpstageSchemaMismatch
from app.upstage.schemas import EXTRACT_SCHEMA

_transport: httpx.AsyncBaseTransport | None = None

_TIMEOUT_SEC = 120.0
_MAX_ATTEMPTS = 4
_RATE_LIMIT_BACKOFF_BASE_SEC = 2.0
_MODEL = "information-extract"


class ExtractedFields(BaseModel):
    fields: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


def _build_request_body(file_path: Path) -> dict[str, Any]:
    pdf_b64 = base64.b64encode(file_path.read_bytes()).decode("ascii")
    return {
        "model": _MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:application/octet-stream;base64,{pdf_b64}"
                        },
                    }
                ],
            }
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "extract",
                "schema": EXTRACT_SCHEMA,
            },
        },
    }


def _parse_response(payload: dict[str, Any]) -> ExtractedFields:
    fields = payload.get("fields")
    if isinstance(fields, dict):
        return ExtractedFields(fields=fields, raw=payload)
    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str):
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError as e:
                raise UpstageSchemaMismatch(
                    "Information Extract content JSON 디코딩 실패"
                ) from e
            if isinstance(parsed, dict):
                return ExtractedFields(fields=parsed, raw=payload)
    raise UpstageSchemaMismatch("Information Extract 응답에 fields 객체가 없습니다")


async def extract(file_path: Path) -> ExtractedFields:
    body = _build_request_body(file_path)
    response = await _upstage_call(
        "extract",
        json_body=body,
        timeout=_TIMEOUT_SEC,
        max_attempts=_MAX_ATTEMPTS,
        cost_stage="extracting",
        cost_model=_MODEL,
        backoff_base=_RATE_LIMIT_BACKOFF_BASE_SEC,
        transport=_transport,
    )
    return _parse_response(response.json())
