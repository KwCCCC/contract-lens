import asyncio
import time
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.upstage import pricing
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE

_transport: httpx.AsyncBaseTransport | None = None

_PARSE_URL = "/v1/document-digitization"
_TIMEOUT_SEC = 30.0
_MAX_ATTEMPTS = 4
_RATE_LIMIT_BACKOFF_BASE_SEC = 2.0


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
    raw_pages = payload.get("pages")
    if isinstance(raw_pages, list) and raw_pages:
        pages = [Page.model_validate(p) for p in raw_pages]
    else:
        pages = _pages_from_elements(payload.get("elements") or [])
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


def _pages_from_elements(elements: list[dict[str, Any]]) -> list[Page]:
    by_page: dict[int, list[dict[str, Any]]] = {}
    table_pages: set[int] = set()
    for el in elements:
        if not isinstance(el, dict):
            continue
        page_num = int(el.get("page") or 1)
        category = str(el.get("category") or "")
        if category == "table":
            table_pages.add(page_num)
        content = el.get("content") or {}
        text = content.get("text") if isinstance(content, dict) else None
        if not isinstance(text, str) or not text.strip():
            continue
        if category in {"header", "footer"}:
            continue
        by_page.setdefault(page_num, []).append({"text": text})
    if not by_page and not table_pages:
        return []
    max_page = max([*by_page.keys(), *table_pages], default=1)
    pages: list[Page] = []
    for idx in range(1, max_page + 1):
        pages.append(
            Page(
                paragraphs=by_page.get(idx, []),
                has_table=idx in table_pages,
                has_stamp=False,
                has_handwriting=False,
            )
        )
    return pages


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
            started = time.monotonic()
            response = await client.post(
                _PARSE_URL,
                files={"document": (file_path.name, file_bytes, "application/pdf")},
                data={
                    "model": "document-parse",
                    "output_formats": '["text"]',
                },
            )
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
                "parse",
                stage="parsing",
                response_json=payload,
                latency_ms=latency_ms,
                model="document-parse",
            )
            return _build_doc(payload)

    assert last_error is not None
    raise last_error
