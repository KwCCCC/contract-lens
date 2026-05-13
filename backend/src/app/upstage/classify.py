import asyncio
import base64
import time
from pathlib import Path
from typing import Any

import httpx

from app.config import get_settings
from app.upstage import pricing
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE
from app.upstage.errors import UpstageSchemaMismatch
from app.upstage.schemas import ContractType

_transport: httpx.AsyncBaseTransport | None = None

_CLASSIFY_URL = "/v1/document-classification"
_TIMEOUT_SEC = 60.0
_MAX_ATTEMPTS = 4
_RATE_LIMIT_BACKOFF_BASE_SEC = 2.0
_MODEL = "document-classify"

_CATEGORY_DESCRIPTIONS: dict[ContractType, str] = {
    ContractType.LABOR_REGULAR: "정규직 근로계약서",
    ContractType.LABOR_FIXED_TERM: "기간제(계약직) 근로계약서",
    ContractType.LABOR_PART_TIME: "단시간(파트타임) 근로계약서",
}


def _resolve_label(label: str) -> ContractType:
    try:
        return ContractType(label)
    except ValueError as e:
        raise UpstageSchemaMismatch(f"알 수 없는 계약 분류 라벨: {label}") from e


def _build_request_body(file_path: Path) -> dict[str, Any]:
    pdf_b64 = base64.b64encode(file_path.read_bytes()).decode("ascii")
    one_of = [
        {"const": ct.value, "description": desc}
        for ct, desc in _CATEGORY_DESCRIPTIONS.items()
    ]
    return {
        "model": _MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:application/pdf;base64,{pdf_b64}"
                        },
                    }
                ],
            }
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "document-classify",
                "schema": {
                    "type": "string",
                    "oneOf": one_of,
                },
            },
        },
    }


def _extract_label(payload: dict[str, Any]) -> str:
    label = payload.get("label")
    if isinstance(label, str):
        return label
    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str):
            return content
    raise UpstageSchemaMismatch("Document Classify 응답에서 label 을 찾지 못했습니다")


async def classify(file_path: Path) -> ContractType:
    settings = get_settings()
    sem = SEMAPHORE_TABLE["classify"]
    headers = {
        "Authorization": f"Bearer {settings.upstage_api_key}",
        "Content-Type": "application/json",
    }
    body = _build_request_body(file_path)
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
            response = await client.post(_CLASSIFY_URL, json=body)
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
                "classify",
                stage="classifying",
                response_json=payload,
                latency_ms=latency_ms,
                model=_MODEL,
            )
            label = _extract_label(payload)
            return _resolve_label(label)

    assert last_error is not None
    raise last_error
