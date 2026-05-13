---
name: T1-10-upstage-embed
layer: 1
spec_refs: [spec-7 §2.6, spec-6 §5.8]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-10 — Upstage Embedding 모듈

**Goal:** `upstage/embed.py` 의 `embed_batch(texts: list[str]) -> list[Vector]` — batch=100 1회 호출 + dict lookup (input order 보존), Semaphore=1.

## Files

- Create: `backend/src/app/upstage/embed.py`, `backend/tests/upstage/test_embed.py`

## Acceptance test

```python
# tests/upstage/test_embed.py
import httpx, pytest
from app.upstage.embed import embed_batch, EMBED_BATCH_SIZE, EMBED_MODEL

@pytest.mark.asyncio
async def test_embed_batch_returns_vectors(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={
            'data': [
                {'index': 0, 'embedding': [0.1] * 4096},
                {'index': 1, 'embedding': [0.2] * 4096},
            ],
            'usage': {'prompt_tokens': 20},
        })
    monkeypatch.setattr('app.upstage.embed._transport', httpx.MockTransport(handler))
    vectors = await embed_batch(['텍스트 A', '텍스트 B'])
    assert len(vectors) == 2
    assert vectors[0][0] == pytest.approx(0.1)
    assert vectors[1][0] == pytest.approx(0.2)

@pytest.mark.asyncio
async def test_embed_preserves_input_order(monkeypatch):
    # spec-6 §5.8: index 가 out-of-order 로 와도 input 순서로 정렬
    def handler(request):
        return httpx.Response(200, json={
            'data': [
                {'index': 1, 'embedding': [0.2] * 4},
                {'index': 0, 'embedding': [0.1] * 4},
            ],
            'usage': {'prompt_tokens': 4},
        })
    monkeypatch.setattr('app.upstage.embed._transport', httpx.MockTransport(handler))
    vectors = await embed_batch(['A', 'B'])
    assert vectors[0][0] == pytest.approx(0.1)
    assert vectors[1][0] == pytest.approx(0.2)

def test_batch_size_constant():
    assert EMBED_BATCH_SIZE == 100

def test_embed_model_constant_is_single_source():
    # spec-6 §5.8: index 측과 query 측이 동일 모델 사용 강제 (단일 상수)
    assert isinstance(EMBED_MODEL, str)
    assert len(EMBED_MODEL) > 0

@pytest.mark.asyncio
async def test_embed_over_batch_size_raises():
    with pytest.raises(ValueError):
        await embed_batch(['x'] * (EMBED_BATCH_SIZE + 1))
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: 5 시나리오 stub test (happy/4xx/5xx/timeout/quota) 통과
- [ ] G-3: mypy strict + ruff clean. `Vector = list[float]` type alias
- [ ] G-4: spec-6 §5.8 — `EMBED_MODEL` 상수가 본 모듈에서 단일 정의 (Layer 2 query 측이 import), spec-7 §2.6 — batch=100 단일 호출

## Implementation pointer

- spec-7 §2.6: endpoint = `POST /v1/embeddings` (OpenAI 호환), Solar embedding 모델
- Semaphore = `SEMAPHORE_TABLE['embed']` (cap=1)
- `EMBED_BATCH_SIZE: int = 100` — 100 초과는 ValueError (호출자가 chunk 분할)
- `EMBED_MODEL: str = 'embedding-query'` 또는 Settings 에서 — *단일 상수 정의 위치*, query/index 양측이 본 상수 import
- 응답 처리: `data` 배열의 각 항목 `{'index': i, 'embedding': [...]}` 를 index 키로 정렬 후 embedding 만 추출
- `Vector = list[float]` 타입 별칭, 차원 수는 모델 결정 (4096 추정)
