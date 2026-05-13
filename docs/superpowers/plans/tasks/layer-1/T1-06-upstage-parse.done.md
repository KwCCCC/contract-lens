---
name: T1-06-upstage-parse
layer: 1
spec_refs: [spec-7 §2.2, spec-15 D-1]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-06 — Upstage Document Parse 모듈

**Goal:** `upstage/parse.py` 의 `parse(file_path: Path) -> ParsedDocument` — Document Parse API 호출 (Semaphore=1, retry 1회), 응답에서 `has_table` / `has_stamp` / `has_handwriting` 신호 추출 + 페이지 단위 paragraph 보존.

## Files

- Create: `backend/src/app/upstage/parse.py`, `backend/tests/upstage/test_parse.py`

## Acceptance test

```python
# tests/upstage/test_parse.py
import httpx, json, pytest
from pathlib import Path
from app.upstage.parse import parse, ParsedDocument

@pytest.mark.asyncio
async def test_parse_returns_parsed_document(tmp_path, monkeypatch):
    sample = tmp_path / 'sample.pdf'
    sample.write_bytes(b'%PDF-1.4 stub')
    def handler(request):
        return httpx.Response(200, json={
            'pages': [{'paragraphs': [{'text': '계약서 본문'}]}],
            'has_table': True,
            'has_stamp': False,
            'has_handwriting': False,
        })
    monkeypatch.setattr('app.upstage.parse._transport', httpx.MockTransport(handler))
    result = await parse(sample)
    assert isinstance(result, ParsedDocument)
    assert result.has_table is True
    assert result.has_stamp is False
    assert len(result.pages) == 1

@pytest.mark.asyncio
async def test_parse_signature_file_path():
    # spec-7 §5.2 시그니처 검증
    import inspect
    sig = inspect.signature(parse)
    assert 'file_path' in sig.parameters
    assert sig.parameters['file_path'].annotation is Path

@pytest.mark.asyncio
async def test_parse_retries_on_5xx(tmp_path, monkeypatch):
    sample = tmp_path / 'sample.pdf'
    sample.write_bytes(b'%PDF stub')
    count = 0
    def handler(request):
        nonlocal count; count += 1
        return httpx.Response(500, text='boom')
    monkeypatch.setattr('app.upstage.parse._transport', httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        await parse(sample)
    assert count == 2  # retry 1회
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: stub fixture 로 happy / 4xx / 5xx / timeout / quota 5 시나리오 단위 test 통과
- [ ] G-3: mypy strict + ruff clean. `ParsedDocument` pydantic v2 BaseModel
- [ ] G-4: spec-7 §5.2 호출 site 표 — 시그니처 `parse(file_path: Path) -> ParsedDocument`, spec-15 D-1 — has_table/has_stamp/has_handwriting 3 신호 필드 존재

## Implementation pointer

- spec-7 §2.2: endpoint = `POST /v1/document-digitization`, multipart form upload, `model=document-parse` 파라미터
- Semaphore = `SEMAPHORE_TABLE['parse']` (cap=1)
- `_upstage_call('parse', stage='parse', mode='live', job_id=..., files={'document': ...})` 통해 호출
- `ParsedDocument`: `pages: list[Page]`, `has_table: bool`, `has_stamp: bool`, `has_handwriting: bool`, `raw: dict[str, Any]` (디버깅용)
- spec-15 D-1: 3 신호는 보고서 카드에 "표 포함 / 도장 발견 / 손글씨 특약 발견" 안내 라벨로 사용 (Layer 2)
- 응답 파싱 시 `has_table` 은 `any(page.has_table for page in pages)` 로 집계 (API 가 page-level 또는 doc-level 어느 쪽으로 주든 호환)
