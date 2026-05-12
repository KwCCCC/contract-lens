---
name: T1-09-upstage-chat
layer: 1
spec_refs: [spec-7 §2.5]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-09 — Solar Pro 3 chat 모듈 + JSON mode + seed 분기

**Goal:** `upstage/chat.py` 의 `chat(messages, response_format, seed) -> ChatResponse` — OpenAI 호환 endpoint 호출 (Semaphore=5) + JSON mode helper + `COMPARE_SEED` / `SOLAR_SEED_SUPPORTED` 분기.

## Files

- Create: `backend/src/app/upstage/chat.py`, `backend/tests/upstage/test_chat.py`

## Acceptance test

```python
# tests/upstage/test_chat.py
import httpx, pytest
from app.upstage.chat import chat, ChatResponse, json_mode_response_format

@pytest.mark.asyncio
async def test_chat_returns_response(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={
            'choices': [{'message': {'content': '{"result": "OK"}'}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 5},
        })
    monkeypatch.setattr('app.upstage.chat._transport', httpx.MockTransport(handler))
    r = await chat(
        messages=[{'role': 'user', 'content': '비교 결과 JSON 으로'}],
        response_format=json_mode_response_format(),
        seed=42,
    )
    assert isinstance(r, ChatResponse)
    assert r.content == '{"result": "OK"}'

def test_json_mode_helper_shape():
    fmt = json_mode_response_format()
    assert fmt['type'] == 'json_object'

@pytest.mark.asyncio
async def test_seed_omitted_when_solar_seed_unsupported(monkeypatch):
    # spec-7 §2.5: SOLAR_SEED_SUPPORTED=False 일 때 seed 인자가 body 에서 빠짐
    monkeypatch.setattr('app.upstage.chat.SOLAR_SEED_SUPPORTED', False)
    captured = {}
    def handler(request):
        captured['body'] = request.read()
        return httpx.Response(200, json={'choices': [{'message': {'content': '{}'}}],
                                          'usage': {'prompt_tokens': 1, 'completion_tokens': 1}})
    monkeypatch.setattr('app.upstage.chat._transport', httpx.MockTransport(handler))
    await chat(messages=[{'role': 'user', 'content': 'x'}], response_format=None, seed=42)
    import json
    body = json.loads(captured['body'])
    assert 'seed' not in body

@pytest.mark.asyncio
async def test_seed_included_when_supported(monkeypatch):
    monkeypatch.setattr('app.upstage.chat.SOLAR_SEED_SUPPORTED', True)
    captured = {}
    def handler(request):
        captured['body'] = request.read()
        return httpx.Response(200, json={'choices': [{'message': {'content': '{}'}}],
                                          'usage': {'prompt_tokens': 1, 'completion_tokens': 1}})
    monkeypatch.setattr('app.upstage.chat._transport', httpx.MockTransport(handler))
    await chat(messages=[{'role': 'user', 'content': 'x'}], response_format=None, seed=42)
    import json
    body = json.loads(captured['body'])
    assert body.get('seed') == 42
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 5 시나리오 stub test 통과 (특히 JSON mode 응답 파싱 실패 → UpstageSchemaMismatch)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-7 §2.5 — `COMPARE_SEED` 상수 + `SOLAR_SEED_SUPPORTED` 플래그가 모듈에 존재, json_mode helper 제공

## Implementation pointer

- spec-7 §2.5: endpoint = `POST /v1/chat/completions` (OpenAI 호환), model = `solar-pro-2` 또는 `solar-pro-3` (Settings 에서)
- Semaphore = `SEMAPHORE_TABLE['chat']` (cap=5)
- `COMPARE_SEED: int = 42` — 비교 단계 결정성 강화용 고정 seed
- `SOLAR_SEED_SUPPORTED: bool = Settings.SOLAR_SEED_SUPPORTED` — Solar 가 seed 인자를 받지 않으면 False, body 에서 제외
- `json_mode_response_format() -> dict`: `{'type': 'json_object'}` 반환 — OpenAI 호환 spec
- `ChatResponse(BaseModel)`: `content: str`, `usage: dict`, `raw: dict`
- 응답 파싱: `data['choices'][0]['message']['content']` 추출
