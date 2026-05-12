---
name: T1-13-upstage-cost
layer: 1
spec_refs: [spec-7 §2.6, spec-14 §3]
depends_on: [T0-06-sqlmodel-base, T1-04-upstage-client]
status: todo
---

# T1-13 — pricing + _extract_usage + cost_events fire-and-forget hook

**Goal:** `upstage/pricing.py` 의 `_price(api, usage) -> Decimal` (USD) + `_extract_usage(api, response) -> dict` + `_upstage_call` 에 cost_events INSERT fire-and-forget hook 부착.

## Files

- Create: `backend/src/app/upstage/pricing.py`, `backend/tests/upstage/test_pricing.py`
- Modify: `backend/src/app/upstage/client.py` (cost hook 호출 추가)

## Acceptance test

```python
# tests/upstage/test_pricing.py
from decimal import Decimal
from app.upstage.pricing import _price, _extract_usage, PRICE_TABLE

def test_price_returns_decimal():
    p = _price('parse', {'pages': 3})
    assert isinstance(p, Decimal)
    assert p > 0

def test_price_chat_uses_tokens():
    p = _price('chat', {'prompt_tokens': 1000, 'completion_tokens': 500})
    assert p > 0
    assert isinstance(p, Decimal)

def test_extract_usage_parse():
    response = {'pages': [{}, {}, {}]}
    u = _extract_usage('parse', response)
    assert u['pages'] == 3

def test_extract_usage_chat():
    response = {'usage': {'prompt_tokens': 10, 'completion_tokens': 5}}
    u = _extract_usage('chat', response)
    assert u['prompt_tokens'] == 10
    assert u['completion_tokens'] == 5

def test_price_table_covers_all_apis():
    # spec-14 §3: 모든 api 가격 정의 (parse/extract/classify/chat/embed)
    for api in ('parse', 'extract', 'classify', 'chat', 'embed'):
        assert api in PRICE_TABLE

import pytest
@pytest.mark.asyncio
async def test_cost_event_inserted_after_call(monkeypatch, tmp_path):
    # _upstage_call 후 cost_events 1 row 생성 (fire-and-forget)
    import httpx
    from app.upstage.client import _upstage_call
    inserted = []
    async def fake_insert(event):
        inserted.append(event)
    monkeypatch.setattr('app.upstage.pricing.insert_cost_event', fake_insert)
    def handler(request):
        return httpx.Response(200, json={'usage': {'prompt_tokens': 1, 'completion_tokens': 1},
                                          'choices': [{'message': {'content': 'x'}}]})
    monkeypatch.setattr('app.upstage.client._global_transport', httpx.MockTransport(handler))
    await _upstage_call('chat', stage='compare', mode='live', job_id='J-1',
                       json_body={'messages': []})
    assert len(inserted) == 1
    assert inserted[0]['api'] == 'chat'
    assert inserted[0]['stage'] == 'compare'
    assert inserted[0]['job_id'] == 'J-1'
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: cost_events SQLModel INSERT 단위 test 통과 (T0-06 의 모델 사용)
- [ ] G-3: mypy strict + ruff clean. cost_usd 는 `Decimal` 타입 명시
- [ ] G-4: spec-7 §2.6 — stage enum = `compare`/`classify` 단일 (match/synth 폐기), spec-14 §3 — 가격 표 5 api 모두 정의

## Implementation pointer

- spec-14 §3 가격 표 (USD, 2026-05 기준 견적):
  - parse: $0.01 / page
  - extract: $0.01 / page
  - classify: $0.005 / 호출
  - chat (solar-pro-2/3): $0.0001 / prompt_token + $0.0003 / completion_token
  - embed (solar-embedding-1-large): $0.0001 / 1k tokens
- `PRICE_TABLE: dict[str, Callable[[dict], Decimal]]` — api 별 가격 함수
- `_extract_usage(api, response)`:
  - parse: `{'pages': len(response['pages'])}`
  - extract: `{'pages': response.get('pages', 1)}`
  - classify: `{'calls': 1}`
  - chat: `response['usage']` 그대로
  - embed: `{'prompt_tokens': response['usage']['prompt_tokens']}`
- `insert_cost_event(event)`: T0-06 의 `CostEvent` SQLModel 에 INSERT. fire-and-forget = `asyncio.create_task` + 예외 swallow + log
- `_upstage_call` 후처리 hook: 응답 받은 직후 `usage = _extract_usage(api, resp.json())`, `cost = _price(api, usage)`, `asyncio.create_task(insert_cost_event({...}))`
- stage enum 단일 = `'compare'` / `'classify'` 만 허용 (match/synth 키워드는 폐기됨 — spec-7 §2.6 명시)
