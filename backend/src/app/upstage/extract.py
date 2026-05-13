import asyncio
import base64
import json
import time
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.upstage import pricing
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE
from app.upstage.errors import UpstageSchemaMismatch

_transport: httpx.AsyncBaseTransport | None = None

_EXTRACT_URL = "/v1/information-extraction"
_TIMEOUT_SEC = 120.0
_MAX_ATTEMPTS = 4
_RATE_LIMIT_BACKOFF_BASE_SEC = 2.0
_MODEL = "information-extract"


class ExtractedFields(BaseModel):
    fields: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


def _build_request_body(file_path: Path, schema: dict[str, Any]) -> dict[str, Any]:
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
                "schema": schema,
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


async def extract(file_path: Path, schema: dict[str, Any]) -> ExtractedFields:
    settings = get_settings()
    sem = SEMAPHORE_TABLE["extract"]
    headers = {
        "Authorization": f"Bearer {settings.upstage_api_key}",
        "Content-Type": "application/json",
    }
    body = _build_request_body(file_path, schema)
    last_error: httpx.HTTPStatusError | None = None

    async with (
        sem,
        httpx.AsyncClient(
            base_url=UPSTAGE_API_BASE,
            headers=headers,
            timeout=httpx.Timeout(_TIMEOUT_SEC),
            transport=_transport,
        ) as client,
    ):
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            started = time.monotonic()
            response = await client.post(_EXTRACT_URL, json=body)
            if response.status_code == 429 or response.status_code >= 500:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    last_error = e
                    if attempt >= _MAX_ATTEMPTS:
                        raise
                    await asyncio.sleep(_RATE_LIMIT_BACKOFF_BASE_SEC * (2 ** (attempt - 1)))
                    continue
            response.raise_for_status()
            payload = response.json()
            latency_ms = int((time.monotonic() - started) * 1000)
            await pricing.record_cost(
                "extract",
                stage="extracting",
                response_json=payload,
                latency_ms=latency_ms,
                model=_MODEL,
            )
            return _parse_response(payload)

    assert last_error is not None
    raise last_error
