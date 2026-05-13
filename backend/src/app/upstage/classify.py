from pathlib import Path

import httpx

from app.config import get_settings
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE
from app.upstage.errors import UpstageSchemaMismatch
from app.upstage.schemas import ContractType

_transport: httpx.AsyncBaseTransport | None = None

_CLASSIFY_URL = "/v1/document-classification"
_TIMEOUT_SEC = 30.0
_MAX_ATTEMPTS = 2
_CATEGORIES = [member.value for member in ContractType]


def _resolve_label(label: str) -> ContractType:
    try:
        return ContractType(label)
    except ValueError as e:
        raise UpstageSchemaMismatch(f"알 수 없는 계약 분류 라벨: {label}") from e


async def classify(file_path: Path) -> ContractType:
    settings = get_settings()
    sem = SEMAPHORE_TABLE["classify"]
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
                _CLASSIFY_URL,
                files={"document": (file_path.name, file_bytes, "application/pdf")},
                data={"categories": ",".join(_CATEGORIES)},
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
            payload = response.json()
            label = payload.get("label")
            if not isinstance(label, str):
                raise UpstageSchemaMismatch("Document Classify 응답에 label 문자열이 없습니다")
            return _resolve_label(label)

    assert last_error is not None
    raise last_error
