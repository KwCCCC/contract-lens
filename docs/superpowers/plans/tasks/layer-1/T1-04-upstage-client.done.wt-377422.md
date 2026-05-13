---
name: T1-04-upstage-client
layer: 1
spec_refs: [spec-7 §2.1]
depends_on: [T0-04-settings]
status: done
---

# T1-04 — Upstage httpx client + tenacity + Semaphore + _upstage_call

**Goal:** `upstage/client.py` 에 httpx AsyncClient (default timeout=30s), tenacity 기반 retry (1회 5s±2 backoff), per-module Semaphore 표, `_upstage_call(api, *, stage, mode, job_id, **kwargs)` wrapper.

## Files

- Create: `backend/src/app/upstage/__init__.py`, `backend/src/app/upstage/client.py`, `backend/tests/upstage/__init__.py`, `backend/tests/upstage/test_client.py`

## Acceptance test

```python
# tests/upstage/test_client.py
import asyncio
import httpx
import pytest
from app.upstage.client import UpstageClient, RetryConfig, _upstage_call

@pytest.mark.asyncio
async def test_client_default_timeout_30s():
    c = UpstageClient(api_key='test')
    assert c._client.timeout.read == 30.0

@pytest.mark.asyncio
async def test_retry_one_attempt_on_5xx():
    call_count = 0
    def handler(request):
        nonlocal call_count
        call_count += 1
        return httpx.Response(500, text='err')
    transport = httpx.MockTransport(handler)
    c = UpstageClient(api_key='test', transport=transport)
    with pytest.raises(httpx.HTTPStatusError):
        await c.request('POST', '/v1/document-digitization', json={})
    assert call_count == 2  # 초기 + retry 1

@pytest.mark.asyncio
async def test_semaphore_caps_concurrent_parse_to_1():
    # spec-7 §2.1 Tier 0 cap = parse:1, extract:2, classify:2, chat:5, embed:1
    from app.upstage.client import SEMAPHORE_TABLE
    assert SEMAPHORE_TABLE['parse']._value == 1
    assert SEMAPHORE_TABLE['extract']._value == 2
    assert SEMAPHORE_TABLE['classify']._value == 2
    assert SEMAPHORE_TABLE['chat']._value == 5
    assert SEMAPHORE_TABLE['embed']._value == 1

@pytest.mark.asyncio
async def test_upstage_call_wrapper_signature():
    # _upstage_call(api, *, stage, mode, job_id, **kwargs)
    import inspect
    sig = inspect.signature(_upstage_call)
    params = sig.parameters
    assert 'api' in params
    assert 'stage' in params and params['stage'].kind == inspect.Parameter.KEYWORD_ONLY
    assert 'mode' in params and params['mode'].kind == inspect.Parameter.KEYWORD_ONLY
    assert 'job_id' in params and params['job_id'].kind == inspect.Parameter.KEYWORD_ONLY
```

## DoD

- [x] G-1: 4 test 통과
- [x] G-2: MockTransport stub fixture 로 happy / 4xx / 5xx / timeout 시나리오 단위 test 추가 통과
- [x] G-3: mypy strict + ruff clean. `httpx.AsyncClient` / `tenacity.AsyncRetrying` 타입 명시
- [x] G-4: spec-7 §2.1 — Semaphore Tier 0 cap 표 (parse=1, extract=2, classify=2, chat=5, embed=1) 1:1 매칭

## Implementation pointer

- `RetryConfig` dataclass: `max_attempts: int = 2` (초기 + retry 1회), `wait_seconds: float = 5.0`, `jitter: float = 2.0`
- tenacity: `AsyncRetrying(stop=stop_after_attempt(retry.max_attempts), wait=wait_random(retry.wait_seconds - retry.jitter, retry.wait_seconds + retry.jitter), retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TimeoutException)))`
- `SEMAPHORE_TABLE: dict[str, asyncio.Semaphore] = {'parse': asyncio.Semaphore(1), 'extract': asyncio.Semaphore(2), ...}` — 모듈 import 시점에 생성
- `_upstage_call(api, *, stage, mode, job_id, **kwargs)`: Semaphore acquire → httpx call (tenacity wrap) → response → T1-13 의 cost_events INSERT hook (fire-and-forget) → return response
- `UpstageClient.__init__(api_key, *, transport=None)`: transport 인자는 test 의 MockTransport 주입용
- base_url = `Settings.UPSTAGE_API_BASE` (T0-04 의 Settings 에서 가져옴)
