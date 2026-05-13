from typing import Any

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE
from app.upstage.errors import UpstageSchemaMismatch

_transport: httpx.AsyncBaseTransport | None = None

_EMBED_URL = "/v1/embeddings"
_TIMEOUT_SEC = 15.0
_MAX_ATTEMPTS = 2

EMBED_BATCH_SIZE: int = 100
EMBED_MODEL: str = "embedding-query"

Vector = list[float]


class EmbedResponse(BaseModel):
    vectors: list[Vector]
    usage: dict[str, Any]
    raw: dict[str, Any]


def _parse_response(payload: dict[str, Any], expected: int) -> list[Vector]:
    data = payload.get("data")
    if not isinstance(data, list):
        raise UpstageSchemaMismatch("Embedding 응답에 data 배열이 없습니다")
    by_index: dict[int, Vector] = {}
    for item in data:
        if not isinstance(item, dict):
            raise UpstageSchemaMismatch("Embedding 응답 data 항목 형식 오류")
        idx = item.get("index")
        emb = item.get("embedding")
        if not isinstance(idx, int) or not isinstance(emb, list):
            raise UpstageSchemaMismatch("Embedding 응답에 index/embedding 누락")
        by_index[idx] = [float(x) for x in emb]
    if len(by_index) != expected:
        raise UpstageSchemaMismatch(
            f"Embedding 응답 개수 불일치: expected={expected}, got={len(by_index)}"
        )
    return [by_index[i] for i in range(expected)]


async def embed_batch(texts: list[str]) -> list[Vector]:
    if len(texts) > EMBED_BATCH_SIZE:
        raise ValueError(
            f"embed_batch 입력 {len(texts)} 개가 batch size {EMBED_BATCH_SIZE} 초과"
        )
    if not texts:
        return []

    settings = get_settings()
    sem = SEMAPHORE_TABLE["embed"]
    headers = {
        "Authorization": f"Bearer {settings.upstage_api_key}",
        "Content-Type": "application/json",
    }
    body: dict[str, Any] = {"model": EMBED_MODEL, "input": texts}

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
            response = await client.post(_EMBED_URL, json=body)
            if response.status_code >= 500:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    last_error = e
                    if attempt >= _MAX_ATTEMPTS:
                        raise
                    continue
            response.raise_for_status()
            return _parse_response(response.json(), expected=len(texts))

    assert last_error is not None
    raise last_error
