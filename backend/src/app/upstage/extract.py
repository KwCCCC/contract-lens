import json
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE
from app.upstage.errors import UpstageSchemaMismatch

_transport: httpx.AsyncBaseTransport | None = None

_EXTRACT_URL = "/v1/information-extraction"
_TIMEOUT_SEC = 30.0
_MAX_ATTEMPTS = 2


class ExtractedFields(BaseModel):
    fields: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


def _parse_response(payload: dict[str, Any]) -> ExtractedFields:
    fields = payload.get("fields")
    if not isinstance(fields, dict):
        raise UpstageSchemaMismatch("Information Extract 응답에 fields 객체가 없습니다")
    return ExtractedFields(fields=fields, raw=payload)


async def extract(file_path: Path, schema: dict[str, Any]) -> ExtractedFields:
    settings = get_settings()
    sem = SEMAPHORE_TABLE["extract"]
    headers = {"Authorization": f"Bearer {settings.upstage_api_key}"}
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
            file_bytes = file_path.read_bytes()
            response = await client.post(
                _EXTRACT_URL,
                files={"document": (file_path.name, file_bytes, "application/pdf")},
                data={"schema": json.dumps(schema)},
            )
            if response.status_code >= 500:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    last_error = e
                    if attempt >= _MAX_ATTEMPTS:
                        raise
                    continue
            response.raise_for_status()
            return _parse_response(response.json())

    assert last_error is not None
    raise last_error
