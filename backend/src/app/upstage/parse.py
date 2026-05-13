from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE

_transport: httpx.AsyncBaseTransport | None = None

_PARSE_URL = "/v1/document-digitization"
_TIMEOUT_SEC = 30.0
_MAX_ATTEMPTS = 2


class Page(BaseModel):
    paragraphs: list[dict[str, Any]] = Field(default_factory=list)
    has_table: bool = False
    has_stamp: bool = False
    has_handwriting: bool = False


class ParsedDocument(BaseModel):
    pages: list[Page]
    has_table: bool
    has_stamp: bool
    has_handwriting: bool
    raw: dict[str, Any]


def _build_doc(payload: dict[str, Any]) -> ParsedDocument:
    raw_pages = payload.get("pages", []) or []
    pages = [Page.model_validate(p) for p in raw_pages]
    doc_has_table = bool(payload.get("has_table")) or any(p.has_table for p in pages)
    doc_has_stamp = bool(payload.get("has_stamp")) or any(p.has_stamp for p in pages)
    doc_has_handwriting = bool(payload.get("has_handwriting")) or any(
        p.has_handwriting for p in pages
    )
    return ParsedDocument(
        pages=pages,
        has_table=doc_has_table,
        has_stamp=doc_has_stamp,
        has_handwriting=doc_has_handwriting,
        raw=payload,
    )


async def parse(file_path: Path) -> ParsedDocument:
    settings = get_settings()
    sem = SEMAPHORE_TABLE["parse"]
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
                _PARSE_URL,
                files={"document": (file_path.name, file_bytes, "application/pdf")},
                data={"model": "document-parse"},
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
            return _build_doc(response.json())

    assert last_error is not None
    raise last_error
