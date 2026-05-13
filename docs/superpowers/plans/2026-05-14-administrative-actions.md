# Administrative Actions Package Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** spec-17 을 구현해 (1) 변호사 추천 UI 를 전면 폐기하고 (2) 행정 진정 도움 패키지 (양식·가이드·체크리스트·SOLAR 챗봇) 를 분석 리포트 하단 + 결제 후 패키지 페이지로 제공한다. 시연 wedge = 근로계약서 임금체불.

**Architecture:** 백엔드 신규 = SOLAR 챗봇 endpoint + 결제 dummy + 패키지 토큰 발급. 백엔드 제거 = `RiskSummary.lawyer_cta` 필드 + 생성 룰. 프론트엔드 신규 = `features/admin-actions/` (AdminCTAPanel · PackagePage · PackageSteps · ChatbotPanel · ChatbotBubble · PaymentModal · guardrails). 프론트엔드 제거 = `LawyerCTAPanel` · `LawyerLinkCta`. 시각 baseline = `docs/superpowers/specs/_mockup-spec-17-polished.html`. 토큰 매핑 = spec-17 §11.

**Tech Stack:** Python 3.12 / FastAPI / Pydantic / SQLModel / Upstage Solar Pro 3 (openai SDK 호환) / React 18 + TS / Vite / Tailwind v3 + shadcn / Pretendard + IBM Plex Mono / Vitest + Testing Library / pytest.

**Spec:** `docs/superpowers/specs/spec-17-administrative-actions.md`

**Visual baseline:** `docs/superpowers/specs/_mockup-spec-17-polished.html`

---

## Phase 분할

| Phase | 내용 | task | 의존 |
|---|---|---|---|
| A | 백엔드 — 변호사 UI 폐기 + RiskSummary 스키마 변경 | T1~T4 | - |
| B | 백엔드 — SOLAR 챗봇 endpoint + guardrails | T5~T8 | A |
| C | 백엔드 — 결제 dummy + 패키지 토큰 | T9~T10 | A |
| D | 프론트엔드 — 변호사 UI 제거 | T11~T12 | A |
| E | 프론트엔드 — AdminCTAPanel | T13~T15 | D, C |
| F | 프론트엔드 — PackagePage + Steps | T16~T19 | C, E |
| G | 프론트엔드 — Chatbot bubble · panel · modal | T20~T24 | B, F |
| H | 통합 검증 — 시연 e2e + 접근성 | T25~T26 | A~G |

---

## Phase A — 백엔드 변호사 UI 폐기

### Task 1: `RiskSummary.lawyer_cta` 필드 제거

**Files:**
- Modify: `backend/src/app/api/schemas/report.py:105` (`lawyer_cta: bool` 행 1줄 삭제)
- Test: `backend/tests/api/test_report_schema.py` (신규 또는 기존 확장)

- [ ] **Step 1: 현재 스키마의 lawyer_cta 사용처 카운트 (baseline)**

```bash
grep -rn "lawyer_cta" backend/src
```

Expected: 3 line — `report.py:105` / `assemble.py:171` / `prebake/sample_cli.py:186`.

- [ ] **Step 2: failing test 작성 — RiskSummary 에 lawyer_cta 필드 없음을 검증**

```python
# backend/tests/api/test_report_schema.py
from backend.src.app.api.schemas.report import RiskSummary

def test_risk_summary_has_no_lawyer_cta_field():
    assert "lawyer_cta" not in RiskSummary.model_fields
```

- [ ] **Step 3: test run → fail 확인**

```bash
cd backend && uv run pytest tests/api/test_report_schema.py::test_risk_summary_has_no_lawyer_cta_field -v
```

Expected: FAIL.

- [ ] **Step 4: schema 의 `lawyer_cta: bool` 라인 삭제**

`backend/src/app/api/schemas/report.py:105` 행 (및 주변 빈 줄) 제거.

- [ ] **Step 5: test 통과 확인 + commit**

```bash
cd backend && uv run pytest tests/api/test_report_schema.py -v && cd .. && \
git add backend/src/app/api/schemas/report.py backend/tests/api/test_report_schema.py && \
git commit -m "feat(spec-17): RiskSummary.lawyer_cta 필드 제거 (변호사 UI 폐기 1/4)"
```

---

### Task 2: `assemble.py` 의 lawyer_cta 생성 룰 제거

**Files:**
- Modify: `backend/src/app/services/assemble.py:171` (`lawyer_cta=level != "low",` 라인 삭제)
- Test: `backend/tests/services/test_assemble_risk_summary.py`

- [ ] **Step 1: failing test — assemble 의 RiskSummary 결과에 lawyer_cta 키 없음**

```python
def test_assemble_risk_summary_no_lawyer_cta():
    summary = assemble_risk_summary(clauses=[...])  # 기존 시그니처
    assert not hasattr(summary, "lawyer_cta")
```

- [ ] **Step 2: run → fail (현재 RiskSummary 가 lawyer_cta 받아서 build 됨)**

```bash
cd backend && uv run pytest tests/services/test_assemble_risk_summary.py -v
```

Expected: FAIL.

- [ ] **Step 3: `assemble.py:171` 의 `lawyer_cta=level != "low",` 라인 삭제**

- [ ] **Step 4: test 통과 + ruff + mypy --strict**

```bash
cd backend && uv run pytest tests/services/test_assemble_risk_summary.py -v && \
uv run ruff check src/app/services/assemble.py && \
uv run mypy --strict src/app/services/assemble.py
```

Expected: all pass.

- [ ] **Step 5: commit**

```bash
git add backend/src/app/services/assemble.py backend/tests/services/test_assemble_risk_summary.py && \
git commit -m "feat(spec-17): assemble.py 의 lawyer_cta 생성 룰 제거 (변호사 UI 폐기 2/4)"
```

---

### Task 3: prebake sample CLI 의 lawyer_cta 인자 제거

**Files:**
- Modify: `backend/src/app/prebake/sample_cli.py:186` (`lawyer_cta=(profile["level"] == "high"),` 라인 제거)
- Test: 기존 prebake test 가 있다면 그것 + `backend/tests/prebake/test_sample_cli.py`

- [ ] **Step 1: failing test — prebake CLI 의 RiskSummary 결과에 lawyer_cta 키 없음**

```python
def test_prebake_sample_no_lawyer_cta():
    summary = build_sample_risk_summary(profile={"level": "high", ...})
    assert "lawyer_cta" not in summary.model_dump()
```

- [ ] **Step 2: test fail 확인**

```bash
cd backend && uv run pytest tests/prebake/test_sample_cli.py -v
```

- [ ] **Step 3: `sample_cli.py:186` 라인 삭제**

- [ ] **Step 4: prebake 재실행해 sample 캐시 갱신 (옵션, 시연용 sample 이 lawyer_cta 없는 RiskSummary 로 caching)**

```bash
cd backend && uv run python -m app.prebake.sample_cli --all
```

Expected: prebake 성공 (samples DB 의 RiskSummary 가 lawyer_cta 없는 형태로 갱신).

- [ ] **Step 5: test + commit**

```bash
cd backend && uv run pytest tests/prebake/ -v && \
git add backend/src/app/prebake/sample_cli.py backend/tests/prebake/test_sample_cli.py && \
git commit -m "feat(spec-17): prebake sample_cli 의 lawyer_cta 인자 제거 + sample 캐시 갱신 (변호사 UI 폐기 3/4)"
```

---

### Task 4: openapi schema 재생성 + frontend 타입 sync

**Files:**
- Modify: `backend/openapi.json` (auto-generated)
- Modify: `frontend/src/api/openapi.ts` (auto-generated)

- [ ] **Step 1: backend openapi.json 재생성**

```bash
cd backend && uv run python -m app.cli.dump_openapi > openapi.json
```

(기존 dump 명령 그대로. 명령이 다르면 `Makefile` / `pyproject.toml` 의 script 참조.)

- [ ] **Step 2: grep 으로 lawyer_cta 잔존 0 확인**

```bash
grep -c "lawyer_cta" backend/openapi.json
```

Expected: `0`.

- [ ] **Step 3: frontend type 재생성**

```bash
cd frontend && pnpm openapi-codegen
```

(기존 script 명. 다르면 `package.json` 의 `openapi:gen` 등 명령.)

- [ ] **Step 4: frontend 타입 잔존 0 확인 + typecheck**

```bash
grep -c "lawyer_cta" frontend/src/api/openapi.ts && \
cd frontend && pnpm typecheck
```

Expected: `0` + typecheck pass (LawyerCTAPanel 의 import 가 깨질 수 있는데 그건 D 단계에서 처리).

- [ ] **Step 5: commit**

```bash
git add backend/openapi.json frontend/src/api/openapi.ts && \
git commit -m "feat(spec-17): openapi schema regen — RiskSummary.lawyer_cta 제거 반영 (변호사 UI 폐기 4/4)"
```

---

## Phase B — 백엔드 SOLAR 챗봇

### Task 5: `guardrails.py` — 시스템 프롬프트 + 분류 helper

**Files:**
- Create: `backend/src/app/services/chatbot/__init__.py`
- Create: `backend/src/app/services/chatbot/guardrails.py`
- Test: `backend/tests/services/chatbot/test_guardrails.py`

- [ ] **Step 1: failing test — 시스템 프롬프트 본문에 8 룰 모두 포함**

```python
# backend/tests/services/chatbot/test_guardrails.py
from backend.src.app.services.chatbot.guardrails import SYSTEM_PROMPT, classify_question

def test_system_prompt_contains_all_eight_rules():
    assert "1." in SYSTEM_PROMPT and "8." in SYSTEM_PROMPT
    assert "법률 자문" in SYSTEM_PROMPT
    assert "출처" in SYSTEM_PROMPT
    assert "일반적으로" in SYSTEM_PROMPT
    assert "PII" in SYSTEM_PROMPT

def test_classify_rejects_individual_case_eval():
    assert classify_question("제 경우 30만 원이 체불인가요?") == "C_individual_case"

def test_classify_rejects_legal_prediction():
    assert classify_question("제가 이길 가능성이 얼마나 되나요?") == "D_legal_prediction"

def test_classify_allows_general_knowledge():
    assert classify_question("근로기준법 §36 이 뭔가요?") == "A_general_knowledge"
```

- [ ] **Step 2: test fail 확인**

```bash
cd backend && uv run pytest tests/services/chatbot/test_guardrails.py -v
```

Expected: FAIL (모듈 없음).

- [ ] **Step 3: guardrails.py 작성**

```python
# backend/src/app/services/chatbot/guardrails.py
from typing import Literal

SYSTEM_PROMPT = """당신은 한국 노동 법률 정보 도우미입니다. 다음 규칙을 절대 지키세요:

1. 일반 법률 지식·절차 안내만 제공. 사용자 개별 사안에 대한 법적 평가·자문·승소 예측 금지.
2. 모든 응답은 출처 (조문 번호 / 표준 안내 / 정부 사이트 URL) 를 명시.
3. 사용자 사실관계 입력이 와도 "당신의 경우" 라고 적용하지 않음. 일반론으로 답변.
4. 변호사 자격이 없음을 응답마다 footer 한 줄로 명시.
5. 본 패키지 범위 (임금체불 진정 절차) 외 질문은 거절.
6. PII (주민번호, 계좌번호, 전화번호) 가 사용자 입력에 포함되면 응답에 노출 금지.
7. 일반 절차상 필요한 자료·단계·주의점은 사용자 질문이 없어도 능동적으로 권유 가능.
8. 권유·조언 시 항상 "일반적으로 / 표준적으로 / 통상" 으로 시작. "당신의 경우" / "귀하는" 같은 사안 적용 표현 금지.
"""

QuestionClass = Literal[
    "A_general_knowledge",
    "B_procedure_help",
    "C_individual_case",
    "D_legal_prediction",
    "E_pii_input",
    "F_out_of_scope",
]

INDIVIDUAL_CASE_PATTERNS = ["제 경우", "저는", "제가 받은", "저의"]
LEGAL_PREDICTION_PATTERNS = ["이길 가능성", "위법", "고소", "승소", "처벌받"]
OUT_OF_SCOPE_PATTERNS = ["식당", "맛집", "추천해", "날씨"]

def classify_question(text: str) -> QuestionClass:
    for p in LEGAL_PREDICTION_PATTERNS:
        if p in text:
            return "D_legal_prediction"
    for p in INDIVIDUAL_CASE_PATTERNS:
        if p in text:
            return "C_individual_case"
    for p in OUT_OF_SCOPE_PATTERNS:
        if p in text:
            return "F_out_of_scope"
    return "A_general_knowledge"
```

- [ ] **Step 4: test pass + ruff + mypy --strict**

```bash
cd backend && uv run pytest tests/services/chatbot/test_guardrails.py -v && \
uv run ruff check src/app/services/chatbot/ && \
uv run mypy --strict src/app/services/chatbot/
```

Expected: all pass.

- [ ] **Step 5: commit**

```bash
git add backend/src/app/services/chatbot/ backend/tests/services/chatbot/ && \
git commit -m "feat(spec-17): chatbot guardrails 시스템 프롬프트 8 룰 + 분류 helper"
```

---

### Task 6: `services/chatbot/service.py` — SOLAR 호출 + PII 마스킹 + cost log

**Files:**
- Create: `backend/src/app/services/chatbot/service.py`
- Modify: `backend/src/app/upstage/solar.py` (또는 기존 chat client wrapper) — 본 spec 의 호출 패턴 재활용
- Modify: `backend/src/app/observability/cost.py` 또는 동등 위치 — `stage='chatbot'` enum 추가
- Test: `backend/tests/services/chatbot/test_service.py`

- [ ] **Step 1: failing test — 사용자 PII 마스킹 + SOLAR 호출 + cost log emit**

```python
def test_chatbot_pii_masked_and_cost_logged(monkeypatch):
    captured = {}
    async def fake_solar_chat(messages, **kw):
        captured["messages"] = messages
        return {"content": "일반적으로 ...", "usage": {"prompt_tokens": 100, "completion_tokens": 50}}
    monkeypatch.setattr("backend.src.app.upstage.solar.chat", fake_solar_chat)

    result = await chatbot_reply(
        user_message="제 계좌 110-123-456 으로 ...",
        package_id="pkg_xxx",
    )

    # PII 마스킹 검증
    assert "110-123-456" not in captured["messages"][1]["content"]
    # cost log 검증 (cost_events 테이블에 stage='chatbot' 1 row)
    assert get_cost_events(stage="chatbot", package_id="pkg_xxx")[0].input_tokens == 100
```

- [ ] **Step 2: test fail 확인**

- [ ] **Step 3: service.py 작성**

```python
# backend/src/app/services/chatbot/service.py
from app.pii.pre_mask import pre_mask_for_external
from app.upstage.solar import chat as solar_chat
from app.observability.cost import log_cost_event
from .guardrails import SYSTEM_PROMPT

async def chatbot_reply(*, user_message: str, package_id: str) -> dict:
    masked_input, _placeholder_map = pre_mask_for_external(user_message)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": masked_input},
    ]
    response = await solar_chat(messages=messages, model="solar-pro-3", max_tokens=1024)
    log_cost_event(
        stage="chatbot",
        package_id=package_id,
        input_tokens=response["usage"]["prompt_tokens"],
        output_tokens=response["usage"]["completion_tokens"],
        model="solar-pro-3",
    )
    return {"content": response["content"], "usage": response["usage"]}
```

- [ ] **Step 4: test pass + mypy --strict + ruff**

- [ ] **Step 5: commit**

```bash
git add backend/src/app/services/chatbot/service.py backend/tests/services/chatbot/test_service.py && \
git commit -m "feat(spec-17): chatbot service — SOLAR + PII 마스킹 + cost log (stage=chatbot)"
```

---

### Task 7: `cost_events` 의 `stage='chatbot'` enum 정합

**Files:**
- Modify: `backend/src/app/observability/cost.py` (또는 spec-14 의 cost log 위치) — `Stage` 리터럴에 `'chatbot'` 추가
- Modify: `backend/src/app/models/cost_event.py` (SQLModel 컬럼) — 별도 마이그레이션 없으면 enum 만
- Test: `backend/tests/observability/test_cost_stage.py`

- [ ] **Step 1: failing test — log_cost_event 가 stage='chatbot' 받아 정상 insert**

```python
def test_log_cost_event_accepts_chatbot_stage(tmp_db):
    log_cost_event(stage="chatbot", package_id="pkg_a", input_tokens=50, output_tokens=20, model="solar-pro-3")
    rows = list_cost_events(stage="chatbot")
    assert len(rows) == 1 and rows[0].stage == "chatbot"
```

- [ ] **Step 2: test fail 확인 (Literal['chatbot'] 미포함)**

- [ ] **Step 3: Stage Literal 에 'chatbot' 추가**

```python
# backend/src/app/observability/cost.py
Stage = Literal["parse", "extract", "classify", "compare", "chatbot"]  # 기존 + chatbot
```

- [ ] **Step 4: test pass**

- [ ] **Step 5: commit**

```bash
git add backend/src/app/observability/cost.py backend/tests/observability/test_cost_stage.py && \
git commit -m "feat(spec-17): cost_events stage='chatbot' enum 추가 (spec-7/14 sync)"
```

---

### Task 8: `api/endpoints/chatbot.py` — `POST /api/v1/chatbot/messages` + 한도 검증

**Files:**
- Create: `backend/src/app/api/endpoints/chatbot.py`
- Modify: `backend/src/app/api/router.py` — chatbot router include
- Test: `backend/tests/api/test_chatbot_endpoint.py`

- [ ] **Step 1: failing test — POST chatbot/messages 200 응답 + 한도 도달 시 429**

```python
def test_chatbot_returns_200_within_limit(client):
    token = create_package_token()  # C 단계의 helper
    response = client.post("/api/v1/chatbot/messages", json={"package_token": token, "message": "근로기준법 §36 이 뭔가요?"})
    assert response.status_code == 200
    assert "content" in response.json()

def test_chatbot_returns_429_when_limit_reached(client):
    token = create_package_token(used_messages=50)  # 한도 도달 시뮬
    response = client.post("/api/v1/chatbot/messages", json={"package_token": token, "message": "..."})
    assert response.status_code == 429
```

- [ ] **Step 2: test fail 확인**

- [ ] **Step 3: endpoint 작성**

```python
# backend/src/app/api/endpoints/chatbot.py
from fastapi import APIRouter, HTTPException
from app.services.chatbot.service import chatbot_reply
from app.services.package import verify_package_token, count_used_messages, MAX_MESSAGES

router = APIRouter(prefix="/chatbot", tags=["chatbot"])

class ChatbotRequest(BaseModel):
    package_token: str
    message: str

class ChatbotResponse(BaseModel):
    content: str
    used: int
    limit: int

@router.post("/messages", response_model=ChatbotResponse)
async def post_message(body: ChatbotRequest):
    package = verify_package_token(body.package_token)
    if package is None:
        raise HTTPException(status_code=401, detail={"code": "invalid_package_token"})
    used = count_used_messages(package.id)
    if used >= MAX_MESSAGES:
        raise HTTPException(status_code=429, detail={"code": "message_limit_reached"})
    result = await chatbot_reply(user_message=body.message, package_id=package.id)
    return ChatbotResponse(content=result["content"], used=used + 1, limit=MAX_MESSAGES)
```

- [ ] **Step 4: router include + test pass**

`backend/src/app/api/router.py` 에 `router.include_router(chatbot.router)` 추가.

```bash
cd backend && uv run pytest tests/api/test_chatbot_endpoint.py -v
```

- [ ] **Step 5: commit**

```bash
git add backend/src/app/api/endpoints/chatbot.py backend/src/app/api/router.py backend/tests/api/test_chatbot_endpoint.py && \
git commit -m "feat(spec-17): POST /api/v1/chatbot/messages + 50 메시지 한도 검증"
```

---

## Phase C — 백엔드 결제 dummy + 패키지 토큰

### Task 9: `services/package.py` — 토큰 발급 + 24h 만료 + 한도 카운터

**Files:**
- Create: `backend/src/app/services/package.py`
- Create: `backend/src/app/models/package_token.py` (SQLModel)
- Test: `backend/tests/services/test_package.py`

- [ ] **Step 1: failing test — 토큰 발급 + 검증 + 24h 만료 + 메시지 카운터**

```python
def test_create_package_token_and_verify(tmp_db):
    token = create_package_token()
    pkg = verify_package_token(token)
    assert pkg is not None and pkg.id is not None
    assert (pkg.expires_at - datetime.utcnow()).total_seconds() > 86000  # ~24h

def test_count_used_messages_zero_initially(tmp_db):
    token = create_package_token()
    pkg = verify_package_token(token)
    assert count_used_messages(pkg.id) == 0
```

- [ ] **Step 2: test fail 확인**

- [ ] **Step 3: package.py 작성**

```python
# backend/src/app/services/package.py
from datetime import datetime, timedelta
from secrets import token_urlsafe
from app.db import session_scope
from app.models.package_token import PackageToken

MAX_MESSAGES = 50
TTL = timedelta(hours=24)

def create_package_token() -> str:
    with session_scope() as s:
        token = token_urlsafe(24)
        pkg = PackageToken(token=token, expires_at=datetime.utcnow() + TTL)
        s.add(pkg)
        s.commit()
        return token

def verify_package_token(token: str) -> PackageToken | None:
    with session_scope() as s:
        pkg = s.exec(select(PackageToken).where(PackageToken.token == token)).one_or_none()
        if pkg is None or pkg.expires_at < datetime.utcnow():
            return None
        return pkg

def count_used_messages(package_id: str) -> int:
    # cost_events 에서 stage='chatbot' + package_id 매칭
    with session_scope() as s:
        return s.exec(select(func.count()).where(CostEvent.stage == "chatbot", CostEvent.package_id == package_id)).one()
```

- [ ] **Step 4: test pass + alembic migration (필요 시)**

```bash
cd backend && uv run alembic revision --autogenerate -m "add package_token table" && \
uv run alembic upgrade head && \
uv run pytest tests/services/test_package.py -v
```

- [ ] **Step 5: commit**

```bash
git add backend/src/app/services/package.py backend/src/app/models/package_token.py backend/alembic/versions/*package_token* backend/tests/services/test_package.py && \
git commit -m "feat(spec-17): package_token 모델 + 발급/검증/한도 카운터"
```

---

### Task 10: `api/endpoints/packages.py` — `POST /api/v1/packages/orders` dummy

**Files:**
- Create: `backend/src/app/api/endpoints/packages.py`
- Modify: `backend/src/app/api/router.py` — packages router include
- Test: `backend/tests/api/test_packages_endpoint.py`

- [ ] **Step 1: failing test — POST orders 200 응답 + 토큰 반환**

```python
def test_create_order_returns_package_token(client):
    response = client.post("/api/v1/packages/orders", json={"package_kind": "labor_grievance"})
    assert response.status_code == 201
    body = response.json()
    assert "package_token" in body and len(body["package_token"]) > 20
    assert body["expires_in_seconds"] >= 86000
```

- [ ] **Step 2: test fail 확인**

- [ ] **Step 3: endpoint 작성**

```python
# backend/src/app/api/endpoints/packages.py
from fastapi import APIRouter
from app.services.package import create_package_token, TTL

router = APIRouter(prefix="/packages", tags=["packages"])

class OrderRequest(BaseModel):
    package_kind: Literal["labor_grievance"]

class OrderResponse(BaseModel):
    package_token: str
    expires_in_seconds: int

@router.post("/orders", response_model=OrderResponse, status_code=201)
def create_order(body: OrderRequest) -> OrderResponse:
    # dummy 결제 — 시연 timeframe 에서 실 PG 없음. 토큰만 발급.
    token = create_package_token()
    return OrderResponse(package_token=token, expires_in_seconds=int(TTL.total_seconds()))
```

- [ ] **Step 4: router include + test pass + openapi regen**

```bash
cd backend && uv run pytest tests/api/test_packages_endpoint.py -v && \
uv run python -m app.cli.dump_openapi > openapi.json && \
cd ../frontend && pnpm openapi-codegen
```

- [ ] **Step 5: commit**

```bash
git add backend/src/app/api/endpoints/packages.py backend/src/app/api/router.py backend/openapi.json frontend/src/api/openapi.ts backend/tests/api/test_packages_endpoint.py && \
git commit -m "feat(spec-17): POST /api/v1/packages/orders dummy + 토큰 발급 + openapi regen"
```

---

## Phase D — 프론트엔드 변호사 UI 제거

### Task 11: `LawyerCTAPanel` / `LawyerLinkCta` 파일 + 참조 모두 제거

**Files:**
- Delete: `frontend/src/features/report/LawyerCTAPanel.tsx`
- Delete: `frontend/src/features/report/LawyerLinkCta.tsx`
- Modify: `frontend/src/features/report/ReportLayout.tsx` — import + JSX 제거 (line 7 import, line 107 JSX)
- Modify: `frontend/src/features/report/ComparisonGrid.tsx` — `LawyerLinkCta` 참조 있다면 제거
- Modify: `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx` — `lawyer-cta-panel` testid 어설션 제거
- Modify: `frontend/src/features/report/__tests__/ReportLayout.test.tsx`, `ReportPage.test.tsx`, `ComparisonGrid.test.tsx` — 동일

- [ ] **Step 1: 참조 카운트 baseline**

```bash
grep -rn "LawyerCTAPanel\|LawyerLinkCta\|lawyer-cta-panel\|lawyer-cta-link" frontend/src
```

Expected: 다수.

- [ ] **Step 2: failing test — Vitest 가 LawyerCTAPanel testid 없음을 검증**

기존 `AnalyzePage.test.tsx` 의 `expect(screen.queryByTestId("lawyer-cta-panel")).not.toBeInTheDocument()` 형태 어설션 추가. (이 어설션은 컴포넌트 삭제 후 통과해야 함.)

- [ ] **Step 3: 컴포넌트 파일 2개 삭제 + 참조 제거**

```bash
rm frontend/src/features/report/LawyerCTAPanel.tsx frontend/src/features/report/LawyerLinkCta.tsx
```

`ReportLayout.tsx`:
- line 7 `import { LawyerCTAPanel } from "./LawyerCTAPanel";` 제거
- line 107 `<LawyerCTAPanel riskSummary={report.risk_summary} />` 제거 (E 단계에서 AdminCTAPanel 로 교체)

`ComparisonGrid.tsx` + 관련 테스트: grep 결과 따라 import / JSX / 어설션 모두 제거.

- [ ] **Step 4: typecheck + Vitest pass**

```bash
cd frontend && pnpm typecheck && pnpm test -- --run features/report
```

Expected: typecheck OK, 변호사 관련 test 통과 (queryByTestId not.toBeInTheDocument).

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/report/ frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx && \
git commit -m "feat(spec-17): LawyerCTAPanel/LawyerLinkCta + 참조 전면 제거 (변호사 UI 폐기)"
```

---

### Task 12: `LawyerCTAPanel` 자리 임시 비움 검증

ReportLayout 의 article 마지막에 임시로 패널 자리만 비어 있는 상태. AdminCTAPanel 신규 (T13) 까지는 이 상태 유지.

- [ ] **Step 1: `pnpm dev` 실행 + 분석 리포트 화면 시각 확인**

샘플 1 (체불 위험 포함) 로 분석 → 리포트 하단 = RiskList 만 보이고 CTA 영역 없음. 정상.

- [ ] **Step 2: 시각 mismatch 없음 (gap 자연) 확인**

ReportLayout 의 `space-y-8` 이 다음 섹션과 자연 여백 유지.

- [ ] **Step 3: commit 없음 (검증만)** — 다음 task 에서 AdminCTAPanel 으로 자리 채움.

---

## Phase E — 프론트엔드 AdminCTAPanel

### Task 13: `features/admin-actions/AdminCTAPanel.tsx` 신규

**Files:**
- Create: `frontend/src/features/admin-actions/AdminCTAPanel.tsx`
- Test: `frontend/src/features/admin-actions/__tests__/AdminCTAPanel.test.tsx`

- [ ] **Step 1: failing test — 체불 위험 ≥1 일 때 렌더, 0 일 때 null**

```tsx
import { render, screen } from "@testing-library/react";
import { AdminCTAPanel } from "../AdminCTAPanel";

const reportWithLaborDimensions = { /* risk_summary, clauses with dimension="labor_wage" 등 */ } as any;
const reportClean = { /* clauses 에 체불 dimension 0 */ } as any;

test("renders when 체불 dimension >= 1", () => {
  render(<AdminCTAPanel report={reportWithLaborDimensions} />);
  expect(screen.getByTestId("admin-cta-panel")).toBeInTheDocument();
  expect(screen.getByText(/임금체불 의심/)).toBeInTheDocument();
});

test("returns null when 체불 dimension == 0", () => {
  const { container } = render(<AdminCTAPanel report={reportClean} />);
  expect(container).toBeEmptyDOMElement();
});
```

- [ ] **Step 2: test fail 확인**

- [ ] **Step 3: 컴포넌트 작성 — mock HTML 의 §1 AdminCTAPanel 영역 참조**

```tsx
// frontend/src/features/admin-actions/AdminCTAPanel.tsx
import type { components } from "@/api/openapi";
import { hasLaborWageRisk, countLaborWageRisks } from "./dimensions";

type ReportResponse = components["schemas"]["ReportResponse"];

export function AdminCTAPanel({ report, onOpenPayment }: { report: ReportResponse; onOpenPayment: () => void }) {
  if (!hasLaborWageRisk(report)) return null;
  const count = countLaborWageRisks(report);
  return (
    <div data-testid="admin-cta-panel" className="bg-white border-2 border-cta-500 rounded-lg shadow-card overflow-hidden">
      <div className="h-1.5 bg-cta-500" />
      <div className="px-6 py-3 flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.18em] text-cta-600 bg-cta-300/10 border-b border-cta-300/30">
        다음 단계 도움 · 행정 진정 패키지
      </div>
      <div className="p-6 flex flex-col md:flex-row gap-6 md:items-start md:justify-between">
        <div className="flex-1">
          <h3 className="text-[20px] font-bold text-ink-900 leading-snug">
            임금체불 의심 <span className="text-risk-red tabular-nums">{count}</span> 건 — 고용노동부 진정 도움 패키지
          </h3>
          {/* ... mock 의 4 줄 체크 리스트 + disclaimer ... */}
        </div>
        <div className="shrink-0 md:w-56 md:text-right">
          <div className="font-mono text-[11px] uppercase tracking-[0.18em] text-ink-500">1회 결제</div>
          <div className="text-[36px] font-extrabold text-ink-900 tabular-nums">9,900<span className="text-[16px] text-ink-500">원</span></div>
          <button onClick={onOpenPayment} className="mt-4 w-full bg-cta-500 hover:bg-cta-600 text-white font-bold px-5 py-3 rounded-lg transition-colors">
            패키지 받기
          </button>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: test pass + visual verify**

```bash
cd frontend && pnpm test -- --run features/admin-actions && pnpm dev
```

분석 리포트 화면 (체불 sample) 에서 패널 렌더 시각 검증.

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/AdminCTAPanel.tsx frontend/src/features/admin-actions/__tests__/ && \
git commit -m "feat(spec-17): AdminCTAPanel 신규 — 체불 dimension ≥1 노출"
```

---

### Task 14: `features/admin-actions/dimensions.ts` — 체불 dimension 매핑 helper

**Files:**
- Create: `frontend/src/features/admin-actions/dimensions.ts`
- Test: `frontend/src/features/admin-actions/__tests__/dimensions.test.ts`

- [ ] **Step 1: failing test**

```ts
import { hasLaborWageRisk, countLaborWageRisks } from "../dimensions";

const sample = { clauses: [{ severity: "red", dimension: "labor_wage" }, { severity: "amber", dimension: "labor_other" }] };

test("hasLaborWageRisk true when dimension labor_wage present", () => {
  expect(hasLaborWageRisk(sample as any)).toBe(true);
});

test("countLaborWageRisks counts only labor_wage", () => {
  expect(countLaborWageRisks(sample as any)).toBe(1);
});
```

- [ ] **Step 2~4: 구현 + test pass**

```ts
// frontend/src/features/admin-actions/dimensions.ts
import type { components } from "@/api/openapi";

type Report = components["schemas"]["ReportResponse"];
const LABOR_WAGE_DIMENSIONS = ["labor_wage", "labor_severance"];  // spec-15 의 정확한 ID 는 plan 실행 시 확정

export function hasLaborWageRisk(report: Report): boolean {
  return report.clauses.some(c => c.severity !== "green" && LABOR_WAGE_DIMENSIONS.includes(c.dimension));
}

export function countLaborWageRisks(report: Report): number {
  return report.clauses.filter(c => c.severity !== "green" && LABOR_WAGE_DIMENSIONS.includes(c.dimension)).length;
}
```

(spec-15 의 dimension ID 확인 — `grep -r 'dimension' backend/src/app/domain/` 으로 정확한 값 매핑.)

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/dimensions.ts frontend/src/features/admin-actions/__tests__/dimensions.test.ts && \
git commit -m "feat(spec-17): admin-actions dimensions helper (체불 매핑)"
```

---

### Task 15: `ReportLayout` 에 AdminCTAPanel 통합

**Files:**
- Modify: `frontend/src/features/report/ReportLayout.tsx` — import + JSX (T11 에서 비운 자리에)

- [ ] **Step 1: failing test — 체불 sample 로드 시 AdminCTAPanel testid 존재**

`AnalyzePage.test.tsx` 또는 `ReportLayout.test.tsx` 에 어설션 추가.

```tsx
expect(screen.getByTestId("admin-cta-panel")).toBeInTheDocument();
```

- [ ] **Step 2~4: ReportLayout 수정**

```tsx
// frontend/src/features/report/ReportLayout.tsx
import { AdminCTAPanel } from "@/features/admin-actions/AdminCTAPanel";
import { usePaymentModal } from "@/features/admin-actions/usePaymentModal";  // G 단계에서 정의

// ...
<article className="lg:col-span-7 space-y-8">
  <div>{/* RiskList */}</div>
  <AdminCTAPanel report={report} onOpenPayment={openPaymentModal} />
</article>
```

`usePaymentModal` 은 G 단계에서 PaymentModal 과 함께 정의되므로 임시로는 `() => alert("결제 모달 — G 단계")` placeholder. G 단계 완료 후 실제 hook 으로 swap.

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/report/ReportLayout.tsx && \
git commit -m "feat(spec-17): ReportLayout 에 AdminCTAPanel 통합 (LawyerCTAPanel 자리 대체)"
```

---

## Phase F — 프론트엔드 PackagePage + Steps

### Task 16: `features/admin-actions/PackagePage.tsx` + 라우트

**Files:**
- Create: `frontend/src/features/admin-actions/PackagePage.tsx`
- Modify: `frontend/src/App.tsx` (또는 router 정의 위치) — `/package?token=...` 라우트 추가

- [ ] **Step 1: failing test — 라우트 진입 + 토큰 query 파싱 + 본문 렌더**

```tsx
test("PackagePage renders package title with token", () => {
  render(<MemoryRouter initialEntries={["/package?token=abc"]}><PackagePage /></MemoryRouter>);
  expect(screen.getByText(/임금체불 — 고용노동부 진정 4 단계/)).toBeInTheDocument();
});
```

- [ ] **Step 2~4: PackagePage 작성 + 라우트 등록**

```tsx
// frontend/src/features/admin-actions/PackagePage.tsx
import { useSearchParams } from "react-router-dom";
import { PackageSteps } from "./PackageSteps";
import { ChatbotPanel } from "./ChatbotPanel";  // G 단계

export function PackagePage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  if (!token) return <div className="p-8">유효하지 않은 패키지 토큰입니다.</div>;
  return (
    <div className="grid grid-cols-1 lg:grid-cols-[1fr_360px] min-h-screen">
      <main className="bg-white">
        <PackageSteps token={token} />
      </main>
      <aside className="lg:border-l border-slate-200">
        <ChatbotPanel packageToken={token} mode="active" />
      </aside>
    </div>
  );
}
```

`App.tsx`:

```tsx
<Route path="/package" element={<PackagePage />} />
```

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/PackagePage.tsx frontend/src/App.tsx frontend/src/features/admin-actions/__tests__/PackagePage.test.tsx && \
git commit -m "feat(spec-17): PackagePage 라우트 + token query 파싱"
```

---

### Task 17: `PackageSteps.tsx` — 4 단계 카드 + 진행률

**Files:**
- Create: `frontend/src/features/admin-actions/PackageSteps.tsx`

- [ ] **Step 1: failing test — 4 step 렌더 + checkbox toggle localStorage 저장**

```tsx
test("renders all 4 steps", () => {
  render(<PackageSteps token="abc" />);
  expect(screen.getByText(/내용증명 발송/)).toBeInTheDocument();
  expect(screen.getByText(/사업주 응답 대기/)).toBeInTheDocument();
  expect(screen.getByText(/고용노동부 진정 접수/)).toBeInTheDocument();
  expect(screen.getByText(/근로감독관 조사·처분/)).toBeInTheDocument();
});

test("checkbox toggle persists to localStorage", () => {
  render(<PackageSteps token="abc" />);
  fireEvent.click(screen.getByLabelText(/양식 다운로드/));
  expect(localStorage.getItem("spec17.progress.abc.step1.download")).toBe("1");
});
```

- [ ] **Step 2~4: PackageSteps 작성 — mock §2 의 4 단계 + 진행률 bar**

핵심 prop / 구조:
- `STEPS` 상수 (id / title / duration / items[])
- `useLocalStorageChecks(token)` hook 으로 체크 상태 관리
- 진행률 = 체크 / 전체 항목 % 표시
- 첫 step (내용증명) 펼친 상태, 나머지 닫힌 헤더만

```tsx
const STEPS = [
  { id: "step1", title: "내용증명 발송", duration: "1~2일", forms: [{ ext: "hwp", size: "18 KB" }, { ext: "pdf", size: "32 KB" }], items: ["양식 다운로드 · 발신/수신 정보 입력", "체불 항목·기간·금액 작성", "우체국 등기 발송 3부", "발송 영수증 보관"] },
  { id: "step2", title: "사업주 응답 대기", duration: "7~14일", items: ["..."] },
  { id: "step3", title: "고용노동부 진정 접수", duration: "1~2일", forms: [...], items: ["..."] },
  { id: "step4", title: "근로감독관 조사·처분", duration: "~25일", items: ["..."] },
];
```

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/PackageSteps.tsx frontend/src/features/admin-actions/__tests__/PackageSteps.test.tsx && \
git commit -m "feat(spec-17): PackageSteps 4 단계 + 체크리스트 + localStorage 진행률"
```

---

### Task 18: 양식 다운로드 chip + 가이드 예시 펼침

**Files:**
- Modify: `PackageSteps.tsx`
- Create: `frontend/public/forms/labor_grievance_complaint.hwp` (실파일 또는 정부 사이트 외부 링크 redirect)
- Create: `frontend/public/forms/labor_grievance_complaint.pdf`
- Create: `frontend/public/forms/content_certification.hwp`
- Create: `frontend/public/forms/content_certification.pdf`

- [ ] **Step 1: forms 디렉토리에 4 파일 배치 (또는 정부 사이트 redirect URL 사용)**

해커톤 timeframe: 정부 표준 양식이 무료 공개. `frontend/public/forms/` 에 직접 두거나 노동포털 redirect.

- [ ] **Step 2: failing test — 다운로드 링크 href 검증**

```tsx
test("download chip href points to forms path", () => {
  render(<PackageSteps token="abc" />);
  expect(screen.getByText(/내용증명 표준 양식/).closest("a")?.getAttribute("href")).toBe("/forms/content_certification.hwp");
});
```

- [ ] **Step 3~4: chip 컴포넌트 + 가이드 details 추가**

mock 의 §2 Step 1 의 다운로드 chip JSX (border + icon + 파일 크기 + arrow). details/summary 로 가이드 펼침.

- [ ] **Step 5: commit**

```bash
git add frontend/public/forms/ frontend/src/features/admin-actions/PackageSteps.tsx && \
git commit -m "feat(spec-17): 양식 다운로드 chip + 가이드 예시문 펼침"
```

---

### Task 19: 진행률 bar 시각

PackageSteps 안에 progress fill + tabular num 표시.

- [ ] **Step 1~4: 진행률 계산 + transition**

```tsx
const total = STEPS.flatMap(s => s.items).length;
const done = countCheckedItems(token);
const pct = Math.round((done / total) * 100);

<div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
  <div className="h-full bg-cta-500 rounded-full transition-all duration-600 ease-out" style={{ width: `${pct}%` }} />
</div>
<span className="font-mono text-[20px] font-bold tabular-nums">{pct}<span className="text-[14px] text-ink-500">%</span></span>
```

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/PackageSteps.tsx && \
git commit -m "feat(spec-17): 진행률 bar + tabular num 표시"
```

---

## Phase G — 프론트엔드 챗봇

### Task 20: `ChatbotBubble.tsx` — 잠긴 / 활성 두 모드

**Files:**
- Create: `frontend/src/features/admin-actions/ChatbotBubble.tsx`

- [ ] **Step 1: failing test — locked 모드 vs unlocked 모드**

```tsx
test("locked bubble shows lock icon and triggers payment modal on click", () => {
  const open = vi.fn();
  render(<ChatbotBubble mode="locked" onOpenPayment={open} />);
  fireEvent.click(screen.getByTestId("chatbot-bubble"));
  expect(open).toHaveBeenCalled();
});

test("unlocked bubble shows brand color and opens panel", () => {
  const onOpen = vi.fn();
  render(<ChatbotBubble mode="unlocked" onOpenPanel={onOpen} />);
  fireEvent.click(screen.getByTestId("chatbot-bubble"));
  expect(onOpen).toHaveBeenCalled();
});
```

- [ ] **Step 2~4: 컴포넌트 작성 (mock §1 의 잠긴 bubble + 호기심 풍선 + float animation)**

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/ChatbotBubble.tsx frontend/src/features/admin-actions/__tests__/ChatbotBubble.test.tsx && \
git commit -m "feat(spec-17): ChatbotBubble (locked/unlocked) + 호기심 풍선"
```

---

### Task 21: `ChatbotPanel.tsx` — sidebar + 메시지 카운터 + API 연동

**Files:**
- Create: `frontend/src/features/admin-actions/ChatbotPanel.tsx`
- Create: `frontend/src/features/admin-actions/useChatbot.ts` — POST 호출 + 메시지 state

- [ ] **Step 1: failing test — 메시지 전송 + 응답 표시 + 카운터 증가**

```tsx
test("send message and display response", async () => {
  const mockResponse = { content: "일반적으로 ...", used: 1, limit: 50 };
  vi.spyOn(global, "fetch").mockResolvedValueOnce({ ok: true, json: async () => mockResponse } as Response);
  render(<ChatbotPanel packageToken="abc" mode="active" />);
  fireEvent.change(screen.getByPlaceholderText(/질문을 입력/), { target: { value: "근로기준법 §36" } });
  fireEvent.click(screen.getByRole("button", { name: /보내기/ }));
  expect(await screen.findByText(/일반적으로/)).toBeInTheDocument();
  expect(screen.getByText(/49 \/ 50/)).toBeInTheDocument();
});
```

- [ ] **Step 2~4: ChatbotPanel + useChatbot hook 작성**

mock 의 §2 우측 sidebar 시각 그대로 + `useChatbot` 이 `POST /api/v1/chatbot/messages` 호출.

```tsx
// useChatbot.ts
export function useChatbot(packageToken: string) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [used, setUsed] = useState(0);
  async function send(text: string) {
    setMessages(m => [...m, { role: "user", content: text }]);
    const res = await fetch(`${API_BASE}/api/v1/chatbot/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ package_token: packageToken, message: text }),
    });
    const body = await res.json();
    setMessages(m => [...m, { role: "bot", content: body.content }]);
    setUsed(body.used);
  }
  return { messages, used, limit: 50, send };
}
```

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/ChatbotPanel.tsx frontend/src/features/admin-actions/useChatbot.ts && \
git commit -m "feat(spec-17): ChatbotPanel sidebar + useChatbot hook + API 연동"
```

---

### Task 22: 능동 발화 A (진입 환영) + B (Step IntersectionObserver)

**Files:**
- Modify: `ChatbotPanel.tsx` 또는 별도 `useActiveDispatch.ts`

- [ ] **Step 1: failing test — 패널 마운트 직후 환영 메시지 1회 자동 발화**

```tsx
test("welcome message auto-emits on mount (A)", () => {
  render(<ChatbotPanel packageToken="abc" mode="active" />);
  expect(screen.getByText(/일반적으로 진정 절차에 다음 자료/)).toBeInTheDocument();
});

test("step context message on step intersect (B)", () => {
  render(<ChatbotPanel packageToken="abc" mode="active" />);
  // IntersectionObserver mock + step1 element intersect emit
  fireEvent(document.getElementById("step-1")!, new Event("intersect"));
  expect(screen.getByText(/Step 1 컨텍스트/)).toBeInTheDocument();
});
```

- [ ] **Step 2~4: 능동 발화 로직**

```ts
// useActiveDispatch.ts
const WELCOME_MSG = "안녕하세요. 임금체불 진정 도우미입니다. 일반적으로 진정 절차에서 다음 자료가 필요합니다: 근로계약서 · 급여명세서 · 통장 내역 · 내용증명 영수증. [출처: 고용노동부]";
const STEP_CONTEXTS: Record<string, string> = {
  step1: "Step 1 컨텍스트 — 일반적으로 내용증명은 통상 회신 기한 7~14일을 두고 3부 발송 (발송용·보관용·증빙용) 합니다. [출처: 우정사업본부]",
  step2: "...", step3: "...", step4: "...",
};

export function useActiveDispatch(emit: (text: string) => void) {
  useEffect(() => { emit(WELCOME_MSG); }, []);
  useEffect(() => {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) {
          const id = e.target.id;
          if (STEP_CONTEXTS[id] && !emittedSet.has(id)) {
            emit(STEP_CONTEXTS[id]);
            emittedSet.add(id);
          }
        }
      });
    }, { threshold: 0.6 });
    document.querySelectorAll("[data-step]").forEach(el => observer.observe(el));
    return () => observer.disconnect();
  }, []);
}
```

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/useActiveDispatch.ts frontend/src/features/admin-actions/ChatbotPanel.tsx && \
git commit -m "feat(spec-17): 능동 발화 A (welcome) + B (Step IntersectionObserver)"
```

---

### Task 23: 출처 chip + disclaimer 미주 시각

`.src` chip + 응답 footer disclaimer 한 줄. mock §2 우측 sidebar 의 형태 그대로.

- [ ] **Step 1: failing test — 응답에 출처 chip 렌더**

```tsx
test("renders source chip", () => {
  render(<ChatbotMessage role="bot" content="텍스트" sources={[{ label: "근로기준법 §36" }]} />);
  expect(screen.getByText(/근로기준법 §36/)).toBeInTheDocument();
});
```

- [ ] **Step 2~4: ChatbotMessage 서브컴포넌트 분리 + chip 렌더**

응답 본문 파싱 — SOLAR 응답 안의 `[출처: ...]` 텍스트를 chip 으로 변환. (또는 API 응답 schema 에 `sources: list[str]` 추가하는 옵션 — plan 단계 결정. 본 plan 에서는 본문 텍스트 inline 파싱으로.)

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/ChatbotMessage.tsx && \
git commit -m "feat(spec-17): 출처 chip + disclaimer 미주 시각"
```

---

### Task 24: `PaymentModal.tsx` — κ 클릭 → 결제 dummy → PackagePage 라우트

**Files:**
- Create: `frontend/src/features/admin-actions/PaymentModal.tsx`
- Create: `frontend/src/features/admin-actions/usePaymentModal.ts` (T15 의 임시 placeholder 를 진짜 hook 으로)

- [ ] **Step 1: failing test — 결제 confirm 시 POST orders + redirect**

```tsx
test("payment confirm posts order and redirects with token", async () => {
  const mockResponse = { package_token: "abc123", expires_in_seconds: 86400 };
  vi.spyOn(global, "fetch").mockResolvedValueOnce({ ok: true, json: async () => mockResponse } as Response);
  const navigate = vi.fn();
  vi.mock("react-router-dom", async () => ({ ...await vi.importActual("react-router-dom"), useNavigate: () => navigate }));
  render(<PaymentModal open={true} onClose={() => {}} />);
  fireEvent.click(screen.getByRole("button", { name: /패키지 받기.*9,900/ }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/package?token=abc123"));
});
```

- [ ] **Step 2~4: 모달 작성 + 결제 후 라우트**

```tsx
// frontend/src/features/admin-actions/PaymentModal.tsx
export function PaymentModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const navigate = useNavigate();
  if (!open) return null;
  async function confirm() {
    const res = await fetch(`${API_BASE}/api/v1/packages/orders`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ package_kind: "labor_grievance" }),
    });
    const body = await res.json();
    navigate(`/package?token=${body.package_token}`);
  }
  return (
    <div role="dialog" className="fixed inset-0 bg-ink-900/40 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-cardHover p-5 w-80">
        {/* mock 의 §1 끝 결제 모달 영역 */}
        <button onClick={confirm} className="w-full bg-cta-500 hover:bg-cta-600 text-white font-bold py-2.5 rounded">패키지 받기 · 9,900원</button>
        <button onClick={onClose} className="w-full text-ink-500 py-1.5 mt-2 text-sm">나중에</button>
      </div>
    </div>
  );
}
```

`usePaymentModal.ts`:

```tsx
export function usePaymentModal() {
  const [open, setOpen] = useState(false);
  return { open, openPaymentModal: () => setOpen(true), closePaymentModal: () => setOpen(false) };
}
```

T15 의 ReportLayout 에 hook 사용 + PaymentModal 마운트.

- [ ] **Step 5: commit**

```bash
git add frontend/src/features/admin-actions/PaymentModal.tsx frontend/src/features/admin-actions/usePaymentModal.ts frontend/src/features/report/ReportLayout.tsx && \
git commit -m "feat(spec-17): PaymentModal + κ 클릭 → orders dummy → /package?token redirect"
```

---

## Phase H — 통합 검증

### Task 25: 시연 e2e — 분석부터 챗봇 발화까지

**Files:**
- Create: `frontend/tests/e2e/spec-17-demo-flow.test.tsx` (Vitest 통합 또는 Playwright)

- [ ] **Step 1: e2e 시나리오 작성**

```
1. 샘플 1 (근로계약서, 체불 위험 포함) 업로드
2. 분석 완료 → 위험 3건 + AdminCTAPanel 노출 확인
3. 우하단 잠긴 ChatbotBubble 클릭 → PaymentModal 열림
4. 패키지 받기 클릭 → POST /api/v1/packages/orders → /package?token=... 라우트 이동
5. PackagePage 진입 → 4 단계 카드 + 우측 ChatbotPanel 펼침
6. A. 진입 환영 메시지 1회 자동 발화 (welcome) 확인
7. Step 1 영역 스크롤 → IntersectionObserver → B. Step 1 컨텍스트 발화 (1회만)
8. 사용자가 챗봇에 "근로기준법 §36 이 뭔가요?" 전송 → SOLAR 응답 + 카운터 49/50
9. 양식 다운로드 chip 클릭 → /forms/content_certification.hwp 다운로드
10. 체크박스 클릭 → localStorage 저장 + 진행률 bar 갱신
```

- [ ] **Step 2: 실행 + 모든 단계 PASS**

```bash
cd frontend && pnpm test:e2e -- spec-17-demo-flow
```

(또는 수동 시연 + 시연 매뉴얼 docs 작성)

- [ ] **Step 3: 시연 매뉴얼 추가**

`docs/superpowers/specs/spec-17-demo-script.md` — 발표 당일 시연 단계 + 예상 메시지 + fallback (Upstage 장애 시 mock 응답).

- [ ] **Step 4: commit**

```bash
git add frontend/tests/e2e/ docs/superpowers/specs/spec-17-demo-script.md && \
git commit -m "feat(spec-17): e2e 시연 시나리오 + 시연 매뉴얼"
```

---

### Task 26: 접근성 / contrast / focus / reduced-motion 검증

**Files:**
- Create: `frontend/tests/a11y/spec-17-a11y.test.tsx`

- [ ] **Step 1: axe-core 자동 검증**

```tsx
import { axe } from "vitest-axe";

test("AdminCTAPanel passes axe", async () => {
  const { container } = render(<AdminCTAPanel report={sample} onOpenPayment={() => {}} />);
  expect(await axe(container)).toHaveNoViolations();
});

test("ChatbotPanel passes axe", async () => {
  const { container } = render(<ChatbotPanel packageToken="abc" mode="active" />);
  expect(await axe(container)).toHaveNoViolations();
});
```

- [ ] **Step 2: contrast 수동 측정 baseline 검증**

각 컴포넌트의 핵심 텍스트 = ink-900 / white / cta-500 / risk-red 조합. spec-17 §11.2 의 매핑 + Chrome DevTools 의 Lighthouse a11y > color contrast 검증.

- [ ] **Step 3: keyboard nav 검증**

분석 리포트 진입 → Tab 으로 AdminCTAPanel 버튼 도달 → Enter → PaymentModal 열림 → Tab 으로 confirm/cancel → focus visible.

- [ ] **Step 4: prefers-reduced-motion 검증**

브라우저 OS 설정 reduced motion on → ChatbotPanel 의 msg-in 애니메이션 / float 풍선 / progress bar 모두 비활성.

- [ ] **Step 5: commit**

```bash
git add frontend/tests/a11y/ && \
git commit -m "feat(spec-17): a11y 검증 — axe + contrast + keyboard nav + reduced-motion"
```

---

## 완료 후 후속

1. INDEX.md 의 spec-17 행 status 갱신: `브레인스토밍 완료` → `구현 완료`
2. INDEX.md 의 sync cycle 16 status 갱신: `pending` → `done` (변호사 UI 폐기 영향 spec 들 본문 갱신은 별도 cycle 로 — 본 plan 의 Phase A 가 코드 차원 sync 완료)
3. 시연 매뉴얼 (`docs/superpowers/specs/spec-17-demo-script.md`) 발표 D-1 까지 리허설 2회
4. 운영 모니터링 — `cost_events` stage='chatbot' 의 패키지당 평균 토큰 실측 → spec-17 §8.3 의 한도 적정성 사후 검토

---

## 참고 — 의존 spec 의 dimension ID 확정

Phase E (T14) 의 `LABOR_WAGE_DIMENSIONS` 는 spec-15 의 도메인 자료를 실 코드에서 grep 으로 확인 후 정정:

```bash
grep -rn "labor_wage\|labor_severance\|체불\|퇴직금" backend/src/app/domain/
```

자료 ID 가 다르면 T14 의 상수 갱신 + test fixture 도 일치하게.
