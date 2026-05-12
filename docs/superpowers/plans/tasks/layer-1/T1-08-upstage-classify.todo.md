---
name: T1-08-upstage-classify
layer: 1
spec_refs: [spec-7 §2.4]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-08 — Upstage Document Classification 모듈

**Goal:** `upstage/classify.py` 의 `classify(file_path: Path) -> ContractType` — Document Classify API 호출 (Semaphore=2). 단일 호출, batch 미도입.

## Files

- Create: `backend/src/app/upstage/classify.py`, `backend/tests/upstage/test_classify.py`

## Acceptance test

```python
# tests/upstage/test_classify.py
import httpx, pytest
from pathlib import Path
from app.upstage.classify import classify
from app.upstage.schemas import ContractType

@pytest.mark.asyncio
async def test_classify_returns_contract_type(tmp_path, monkeypatch):
    sample = tmp_path / 'c.pdf'
    sample.write_bytes(b'%PDF stub')
    def handler(request):
        return httpx.Response(200, json={
            'label': 'labor_regular',
            'confidence': 0.92,
        })
    monkeypatch.setattr('app.upstage.classify._transport', httpx.MockTransport(handler))
    result = await classify(sample)
    assert result == ContractType.LABOR_REGULAR

@pytest.mark.asyncio
async def test_classify_unknown_label_raises(tmp_path, monkeypatch):
    sample = tmp_path / 'c.pdf'
    sample.write_bytes(b'%PDF stub')
    def handler(request):
        return httpx.Response(200, json={'label': 'unknown_xyz', 'confidence': 0.5})
    monkeypatch.setattr('app.upstage.classify._transport', httpx.MockTransport(handler))
    from app.upstage.errors import UpstageSchemaMismatch
    with pytest.raises(UpstageSchemaMismatch):
        await classify(sample)

def test_classify_signature():
    import inspect
    sig = inspect.signature(classify)
    assert sig.parameters['file_path'].annotation is Path
    assert sig.return_annotation is ContractType
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: 5 시나리오 stub test 통과
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-7 §5.2 시그니처 = `classify(file_path: Path) -> ContractType`, 단일 호출 (batch parameter 없음)

## Implementation pointer

- spec-7 §2.4: endpoint = `POST /v1/document-classification`, multipart form, `categories` 파라미터로 후보 라벨 제공
- Semaphore = `SEMAPHORE_TABLE['classify']` (cap=2)
- categories = `['labor_regular', 'labor_fixed_term', 'labor_part_time']` (spec-15 해커톤 범위)
- 응답 label → `ContractType[label.upper()]` 변환. 미정의 label → `UpstageSchemaMismatch`
- confidence threshold 분기는 Layer 2 (본 모듈은 raw 분류만 반환)
- batch 미도입 = 함수가 단일 file_path 만 받음 (`list[Path]` 시그니처 금지)
