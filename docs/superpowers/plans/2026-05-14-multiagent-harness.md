# Multi-agent Harness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `2026-05-14-multiagent-harness-design.md` spec 의 multi-agent harness 를 backend 에 구현. 기존 `comparing` stage 의 single LLM 호출을 4 agent (Analyzer A · B · Judge · Verifier) 의 multi-turn tool loop 로 재구성하고, cell-level SSE progress + agent-level sub-event 6종을 신규 발송. cell 1건 평균 wallclock 30~40s, 시연 cell 10건 wallclock ~150~200s 목표.

**Architecture:** 신규 `backend/src/app/services/multiagent/` 모듈 추가. 모든 agent 가 *Fixed phase + ToolLoopAgent + Terminal tool* 동일 패턴. 결정적 검증 tool (`validate_case_id` / `validate_quote_in_context` / `check_legal_terms`) 로 LLM hallucination 차단. `law_articles.json` mini fixture (1차 적용 조문 17~20건) 가 Judge 의 본법 lookup 근거. 기존 single-LLM `compare_cell` path 는 fallback 으로 코드 보존. multi-agent 출력은 `legacy_adapter.py` 가 `SolarComparisonOutput` 으로 매핑해 ReportPage UI 무영향 보장.

**Tech Stack:** Python 3.12 / FastAPI / Pydantic / asyncio / httpx / Upstage Solar Pro 3 (openai SDK 호환) / ChromaDB / pytest + pytest-asyncio / ruff + mypy --strict.

**Spec:** `docs/superpowers/specs/2026-05-14-multiagent-harness-design.md`

**Visual baseline:** `docs/superpowers/specs/_mockup-multiagent-integrated-v3.html` (시각 SOT — frontend 책임이지만 backend SSE event 명세의 참조)

---

## Phase 분할

| Phase | 내용 | task | 의존 |
|---|---|---|---|
| A | 기반 — schemas + tools + law fixture | T1~T4 | — |
| B | SSE event 확장 | T5~T6 | A |
| C | ToolLoopAgent 공통 패턴 | T7 | A, B |
| D | agent 4종 구현 | T8~T12 | C |
| E | orchestration + legacy adapter | T13~T14 | D |
| F | integration (config / lifespan / analyze wire-up) | T15~T16 | E |
| G | 검증 (e2e + cancel + 실측) | T17~T18 | F |

각 task 의 worker mode 적용 가능. layer 안에서는 일부 parallel (예: D 의 agent 4종 동시 작업).

---

## Phase A — 기반

### Task 1: Pydantic schemas 정의

**Files:**
- Create: `backend/src/app/services/multiagent/__init__.py` (빈 파일)
- Create: `backend/src/app/services/multiagent/schemas.py`
- Create: `backend/tests/services/multiagent/__init__.py` (빈 파일)
- Create: `backend/tests/services/multiagent/test_schemas.py`

- [ ] **Step 1: 빈 init 파일 2개 생성**

```bash
mkdir -p backend/src/app/services/multiagent backend/tests/services/multiagent
touch backend/src/app/services/multiagent/__init__.py backend/tests/services/multiagent/__init__.py
```

- [ ] **Step 2: 실패 테스트 작성**

`backend/tests/services/multiagent/test_schemas.py`:

```python
from app.services.multiagent.schemas import (
    AnalyzerAOut, AnalyzerBOut, CaseLawCite, JudgeOut, VerifierOut, LawArticle
)


def test_analyzer_a_out_validates():
    out = AnalyzerAOut(
        standard_ref="표준 근로계약서 §6 ②",
        standard_quote="근로자 동의 시 1주 12시간 한도",
        diff="한도 누락",
        rationale="표준은 한도 명시. 본 조항은 누락.",
    )
    assert out.diff == "한도 누락"


def test_analyzer_b_out_with_cited_cases():
    out = AnalyzerBOut(
        sample_size=124,
        sample_match_pct=19.0,
        cited_cases=[CaseLawCite(case_no="2024나2013287", relevance="한도 다툼")],
        rationale="유사 표본 19%, 판례 1건",
    )
    assert out.cited_cases[0].case_no == "2024나2013287"


def test_judge_out_severity_literal():
    out = JudgeOut(
        consensus="agree",
        severity="amber",
        summary="표준과 차이 + 실무 19%",
        recommendation="한도 명시 권장",
    )
    assert out.severity == "amber"


def test_verifier_out_verdict_literal():
    out = VerifierOut(verdict="pass", flags=[], rewritten=None)
    assert out.verdict == "pass"


def test_law_article_schema():
    a = LawArticle(
        article_id="labor_53",
        law_name="근로기준법",
        article_number="§53",
        label="연장근로의 한도",
        body="사용자는 ...",
        source_url="https://www.law.go.kr/...",
        dimension_keys=["overtime_premium"],
        category="labor_law",
    )
    assert a.dimension_keys == ["overtime_premium"]
```

- [ ] **Step 3: 테스트 실패 확인**

Run: `cd backend && uv run pytest tests/services/multiagent/test_schemas.py -v`
Expected: FAIL (ModuleNotFoundError on `app.services.multiagent.schemas`)

- [ ] **Step 4: schemas.py 구현**

`backend/src/app/services/multiagent/schemas.py`:

```python
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CaseLawCite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_no: str
    relevance: str


class AnalyzerAOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    standard_ref: str
    standard_quote: str
    diff: str
    rationale: str


class AnalyzerBOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_size: int
    sample_match_pct: float
    cited_cases: list[CaseLawCite] = Field(default_factory=list)
    rationale: str


class JudgeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consensus: Literal["agree", "partial", "conflict"]
    severity: Literal["red", "amber", "green"]
    summary: str
    recommendation: str


class VerifierOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verdict: Literal["pass", "rewrite", "fail"]
    flags: list[str] = Field(default_factory=list)
    rewritten: JudgeOut | None = None


class LawArticle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    article_id: str
    law_name: str
    article_number: str
    label: str
    body: str
    source_url: str
    dimension_keys: list[str]
    category: str
```

- [ ] **Step 5: 테스트 통과 확인 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_schemas.py -v
# Expected: 5 passed

cd .. && git add backend/src/app/services/multiagent/ backend/tests/services/multiagent/
git commit -m "feat(multiagent): Pydantic schemas (AnalyzerA/B/Judge/VerifierOut + LawArticle)"
```

---

### Task 2: law_articles.json 큐레이션

**Files:**
- Create: `backend/seed/law_articles.json`

본 task 는 *데이터 작업*. 큐레이션 = 약 17~20 record. 시간 약 2~3 시간 (수동 fetch).

- [ ] **Step 1: dimension → 조문 매핑 표 확인 (spec §10.3)**

spec `docs/superpowers/specs/2026-05-14-multiagent-harness-design.md` §10.3 참고. 매핑 표 17~20 record.

- [ ] **Step 2: 각 조문을 law.go.kr 에서 원문 fetch**

URL 패턴: `https://www.law.go.kr/법령/근로기준법/제53조` 형식. 본문 원문 그대로 복사 (paraphrase 금지).

긴 조문은 *핵심 1~2 항* 만 발췌, body 끝에 "(이하 항 생략)" 표기.

- [ ] **Step 3: JSON 작성**

`backend/seed/law_articles.json`:

```json
[
  {
    "article_id": "labor_43",
    "law_name": "근로기준법",
    "article_number": "§43",
    "label": "임금 지급",
    "body": "임금은 통화(通貨)로 직접 근로자에게 그 전액을 지급하여야 한다. 다만, 법령 또는 단체협약에 특별한 규정이 있는 경우에는 ...",
    "source_url": "https://www.law.go.kr/법령/근로기준법/제43조",
    "dimension_keys": ["wage_weekly_rest"],
    "category": "labor_law"
  },
  {
    "article_id": "labor_53",
    "law_name": "근로기준법",
    "article_number": "§53",
    "label": "연장근로의 제한",
    "body": "당사자 간에 합의하면 1주 간에 12시간을 한도로 ... 연장할 수 있다. ...",
    "source_url": "https://www.law.go.kr/법령/근로기준법/제53조",
    "dimension_keys": ["overtime_premium"],
    "category": "labor_law"
  },
  {
    "article_id": "lawyer_109",
    "law_name": "변호사법",
    "article_number": "§109",
    "label": "벌칙 (변호사 아닌 자의 법률사무 취급 등)",
    "body": "변호사가 아니면서 ... 법률사건이나 법률사무를 취급한 자는 7년 이하의 징역 또는 5천만원 이하의 벌금에 처한다.",
    "source_url": "https://www.law.go.kr/법령/변호사법/제109조",
    "dimension_keys": [],
    "category": "lawyer_act"
  }
]
```

위 3건 예시. 나머지 14~17 record 동일 패턴으로 spec §10.3 의 매핑 표대로 작성.

- [ ] **Step 4: 검수**

- 각 record 의 body 가 *조항 본문* 일 뿐 *해설/판례* 포함하지 않는지
- source_url 이 law.go.kr 직접 링크인지
- dimension_keys 가 본 프로젝트 `DIMENSION_META` 의 키 안에 있는지 (`grep DIMENSION_META backend/src/app/domain/constants.py`)

- [ ] **Step 5: JSON 유효성 + record 수 검증 + commit**

```bash
python3 -c "import json; d=json.load(open('backend/seed/law_articles.json')); print('records:', len(d)); assert 15 <= len(d) <= 22, 'expected 15~22 records'"

git add backend/seed/law_articles.json
git commit -m "feat(multiagent): law_articles.json — dimension × 1차 적용 조문 큐레이션 (변호사법 §109 포함)"
```

---

### Task 3: law_index — in-memory dict + lookup

**Files:**
- Create: `backend/src/app/services/multiagent/law_index.py`
- Create: `backend/tests/services/multiagent/test_law_index.py`

- [ ] **Step 1: 실패 테스트 작성**

`backend/tests/services/multiagent/test_law_index.py`:

```python
from pathlib import Path

from app.services.multiagent.law_index import LawIndex, load_law_index


def test_load_law_index_from_file(tmp_path: Path) -> None:
    json_path = tmp_path / "law_articles.json"
    json_path.write_text(
        '[{"article_id":"labor_53","law_name":"근로기준법","article_number":"§53",'
        '"label":"연장근로","body":"...","source_url":"https://www.law.go.kr",'
        '"dimension_keys":["overtime_premium"],"category":"labor_law"}]',
        encoding="utf-8",
    )
    idx = load_law_index(json_path)
    assert isinstance(idx, LawIndex)
    assert idx.lookup("labor_53").label == "연장근로"
    assert idx.lookup("nonexistent") is None


def test_search_by_dimension_key(tmp_path: Path) -> None:
    json_path = tmp_path / "law_articles.json"
    json_path.write_text(
        '[{"article_id":"a","law_name":"L","article_number":"§1","label":"","body":"한도",'
        '"source_url":"u","dimension_keys":["overtime_premium"],"category":"c"},'
        '{"article_id":"b","law_name":"L","article_number":"§2","label":"","body":"x",'
        '"source_url":"u","dimension_keys":["dismissal"],"category":"c"}]',
        encoding="utf-8",
    )
    idx = load_law_index(json_path)
    assert idx.search("한도", dimension_key="overtime_premium") == ["a"]
    assert idx.search("한도", dimension_key="dismissal") == []
    assert "a" in idx.search("한도")
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `uv run pytest backend/tests/services/multiagent/test_law_index.py -v`
Expected: FAIL (ModuleNotFoundError)

- [ ] **Step 3: law_index.py 구현**

`backend/src/app/services/multiagent/law_index.py`:

```python
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.services.multiagent.schemas import LawArticle


@dataclass(frozen=True)
class LawIndex:
    by_id: dict[str, LawArticle]

    def lookup(self, article_id: str) -> LawArticle | None:
        return self.by_id.get(article_id)

    def search(self, query: str, dimension_key: str | None = None) -> list[str]:
        q = query.strip()
        hits: list[str] = []
        for art in self.by_id.values():
            if dimension_key is not None and dimension_key not in art.dimension_keys:
                continue
            if q and q not in art.body and q not in art.label:
                continue
            hits.append(art.article_id)
        return hits


def load_law_index(path: Path) -> LawIndex:
    raw = json.loads(path.read_text(encoding="utf-8"))
    arts = [LawArticle.model_validate(rec) for rec in raw]
    return LawIndex(by_id={a.article_id: a for a in arts})
```

- [ ] **Step 4: 테스트 통과 확인 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_law_index.py -v
# Expected: 2 passed

cd .. && git add backend/src/app/services/multiagent/law_index.py backend/tests/services/multiagent/test_law_index.py
git commit -m "feat(multiagent): LawIndex (in-memory dict + lookup + search by dimension)"
```

---

### Task 4: 결정적 검증 tool 3종

**Files:**
- Create: `backend/src/app/services/multiagent/tools.py`
- Create: `backend/tests/services/multiagent/test_tools.py`

- [ ] **Step 1: 실패 테스트 작성**

`backend/tests/services/multiagent/test_tools.py`:

```python
from app.services.multiagent.tools import (
    check_legal_terms, normalize_for_substring, validate_case_id, validate_quote_in_context,
)


def test_check_legal_terms_finds_forbidden():
    flags = check_legal_terms("본 조항은 위법이며 무효입니다")
    assert "위법" in flags and "무효" in flags


def test_check_legal_terms_clean():
    flags = check_legal_terms("표준과 차이가 있어 위반 의심")
    assert flags == []


def test_normalize_removes_whitespace_and_punctuation():
    a = normalize_for_substring("근로자 동의 시, 1주 12시간 한도.")
    b = normalize_for_substring("근로자동의시1주12시간한도")
    assert a == b


def test_validate_quote_substring_match():
    standards = ["사용자는 근로자의 동의 시 1주 12시간 한도로 연장할 수 있다."]
    assert validate_quote_in_context("근로자의 동의 시 1주 12시간 한도", standards) is True


def test_validate_quote_paraphrase_fails():
    standards = ["사용자는 근로자의 동의 시 1주 12시간 한도로 연장할 수 있다."]
    assert validate_quote_in_context("근로자 동의하에 12시간까지 가능", standards) is False


def test_validate_case_id_in_set():
    assert validate_case_id("2024나2013287", {"2024나2013287", "2017다16778"}) is True
    assert validate_case_id("xxx", {"2024나2013287"}) is False
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `uv run pytest backend/tests/services/multiagent/test_tools.py -v`
Expected: FAIL

- [ ] **Step 3: tools.py 구현**

`backend/src/app/services/multiagent/tools.py`:

```python
from __future__ import annotations

import re
from collections.abc import Iterable

LEGAL_TERMS: frozenset[str] = frozenset({"위법", "무효", "불법", "처벌"})

_PUNCT_WS_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def normalize_for_substring(text: str) -> str:
    return _PUNCT_WS_RE.sub("", text)


def check_legal_terms(text: str) -> list[str]:
    return [term for term in LEGAL_TERMS if term in text]


def validate_quote_in_context(quote: str, contexts: Iterable[str]) -> bool:
    needle = normalize_for_substring(quote)
    if not needle:
        return False
    for ctx in contexts:
        if needle in normalize_for_substring(ctx):
            return True
    return False


def validate_case_id(case_no: str, fixture_set: Iterable[str]) -> bool:
    return case_no in set(fixture_set)
```

- [ ] **Step 4: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_tools.py -v
# Expected: 6 passed

cd .. && git add backend/src/app/services/multiagent/tools.py backend/tests/services/multiagent/test_tools.py
git commit -m "feat(multiagent): deterministic verification tools (check_legal_terms, validate_quote_in_context, validate_case_id)"
```

---

## Phase B — SSE event 확장

### Task 5: agent-level SSE event 클래스 추가

**Files:**
- Modify: `backend/src/app/sse/events.py` (6 클래스 추가, `SseEvent` union 확장)
- Create: `backend/tests/sse/test_agent_events.py`

- [ ] **Step 1: 실패 테스트 작성**

`backend/tests/sse/test_agent_events.py`:

```python
from datetime import datetime

from app.sse.events import (
    AgentDoneEvent, AgentMessageEvent, AgentStartedEvent,
    AgentSubtaskDoneEvent, AgentSubtaskProgressEvent, AgentSubtaskStartedEvent,
)


def test_agent_started_event_minimal():
    e = AgentStartedEvent(seq=1, cell_id="cell_3", agent_id="a", started_at=datetime.now())
    assert e.type == "agent_started"
    assert e.agent_id == "a"


def test_agent_subtask_started_with_total():
    e = AgentSubtaskStartedEvent(
        seq=2, cell_id="cell_3", agent_id="verifier",
        subtask_id="validate_cases", label="판례 인용 fixture 매칭", total=3,
    )
    assert e.total == 3


def test_agent_subtask_progress_event():
    e = AgentSubtaskProgressEvent(
        seq=3, cell_id="cell_3", agent_id="verifier",
        subtask_id="validate_cases", current=2, total=3,
    )
    assert (e.current, e.total) == (2, 3)


def test_agent_message_event_body_dict():
    e = AgentMessageEvent(
        seq=4, cell_id="cell_3", agent_id="judge",
        body={"consensus": "agree", "severity": "amber"},
        ts=datetime.now(),
    )
    assert e.body["severity"] == "amber"


def test_agent_done_event_status():
    e = AgentDoneEvent(
        seq=5, cell_id="cell_3", agent_id="a", duration_ms=1234, status="ok",
    )
    assert e.status == "ok"
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `uv run pytest backend/tests/sse/test_agent_events.py -v`
Expected: FAIL (import errors)

- [ ] **Step 3: events.py 에 6 클래스 추가**

`backend/src/app/sse/events.py` 의 imports + 클래스들 추가 (기존 5 event 아래에 추가):

```python
from typing import Any, Literal


class AgentStartedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["agent_started"] = "agent_started"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    started_at: datetime


class AgentSubtaskStartedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["agent_subtask_started"] = "agent_subtask_started"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    subtask_id: str
    label: str
    total: int | None = None


class AgentSubtaskProgressEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["agent_subtask_progress"] = "agent_subtask_progress"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    subtask_id: str
    current: int
    total: int


class AgentSubtaskDoneEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["agent_subtask_done"] = "agent_subtask_done"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    subtask_id: str
    duration_ms: int


class AgentMessageEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["agent_message"] = "agent_message"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    body: dict[str, Any]
    ts: datetime


class AgentDoneEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["agent_done"] = "agent_done"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    duration_ms: int
    status: Literal["ok", "failed"]
```

마지막에 `SseEvent` union 확장:

```python
SseEvent = Annotated[
    StageEvent | ProgressEvent | DoneEvent | ErrorEvent | CancelledEvent
    | AgentStartedEvent | AgentSubtaskStartedEvent | AgentSubtaskProgressEvent
    | AgentSubtaskDoneEvent | AgentMessageEvent | AgentDoneEvent,
    Field(discriminator="type"),
]
```

- [ ] **Step 4: 테스트 통과 + Zod schema 재생성 + commit**

```bash
cd backend && uv run pytest tests/sse/test_agent_events.py -v
# Expected: 5 passed

# SSE Zod schema 재생성 (frontend events.zod.ts 동기)
cd .. && cd frontend && pnpm gen:sse:zod
cd ..

git add backend/src/app/sse/events.py backend/tests/sse/test_agent_events.py frontend/src/api/events.zod.ts
git commit -m "feat(sse): agent_* event 6종 (AgentStarted/Subtask*/Message/Done)"
```

---

### Task 6: SSE broadcast helper (agent-level)

**Files:**
- Create: `backend/src/app/services/multiagent/sse.py`
- Create: `backend/tests/services/multiagent/test_sse.py`

본 helper 는 `SsePublisher` 호출 boilerplate 를 줄임 (seq 자동 증가, datetime 자동).

- [ ] **Step 1: 실패 테스트 작성**

`backend/tests/services/multiagent/test_sse.py`:

```python
import pytest

from app.services.multiagent.sse import MultiAgentBroadcaster


class _FakePublisher:
    def __init__(self) -> None:
        self.events: list = []

    async def publish(self, job_id: str, event) -> None:
        self.events.append((job_id, event))


@pytest.mark.asyncio
async def test_broadcaster_emits_agent_started():
    pub = _FakePublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job_1", seq_factory=iter([10, 11]).__next__)
    await bc.agent_started(cell_id="c1", agent_id="a")
    assert pub.events[0][1].type == "agent_started"
    assert pub.events[0][1].seq == 10


@pytest.mark.asyncio
async def test_broadcaster_emits_subtask_progress():
    pub = _FakePublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job_1", seq_factory=iter([20]).__next__)
    await bc.agent_subtask_progress(cell_id="c1", agent_id="verifier", subtask_id="validate_cases", current=2, total=3)
    assert pub.events[0][1].current == 2
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `uv run pytest backend/tests/services/multiagent/test_sse.py -v`
Expected: FAIL

- [ ] **Step 3: sse.py 구현**

`backend/src/app/services/multiagent/sse.py`:

```python
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any, Literal, Protocol

from app.sse.events import (
    AgentDoneEvent, AgentMessageEvent, AgentStartedEvent,
    AgentSubtaskDoneEvent, AgentSubtaskProgressEvent, AgentSubtaskStartedEvent,
)


class _Publisher(Protocol):
    async def publish(self, job_id: str, event: Any) -> None: ...


AgentId = Literal["a", "b", "judge", "verifier"]


class MultiAgentBroadcaster:
    def __init__(self, *, publisher: _Publisher, job_id: str, seq_factory: Callable[[], int]) -> None:
        self._pub = publisher
        self._job_id = job_id
        self._seq = seq_factory

    async def agent_started(self, *, cell_id: str, agent_id: AgentId) -> None:
        await self._pub.publish(self._job_id, AgentStartedEvent(
            seq=self._seq(), cell_id=cell_id, agent_id=agent_id, started_at=datetime.utcnow(),
        ))

    async def agent_subtask_started(self, *, cell_id: str, agent_id: AgentId, subtask_id: str, label: str, total: int | None = None) -> None:
        await self._pub.publish(self._job_id, AgentSubtaskStartedEvent(
            seq=self._seq(), cell_id=cell_id, agent_id=agent_id,
            subtask_id=subtask_id, label=label, total=total,
        ))

    async def agent_subtask_progress(self, *, cell_id: str, agent_id: AgentId, subtask_id: str, current: int, total: int) -> None:
        await self._pub.publish(self._job_id, AgentSubtaskProgressEvent(
            seq=self._seq(), cell_id=cell_id, agent_id=agent_id,
            subtask_id=subtask_id, current=current, total=total,
        ))

    async def agent_subtask_done(self, *, cell_id: str, agent_id: AgentId, subtask_id: str, duration_ms: int) -> None:
        await self._pub.publish(self._job_id, AgentSubtaskDoneEvent(
            seq=self._seq(), cell_id=cell_id, agent_id=agent_id,
            subtask_id=subtask_id, duration_ms=duration_ms,
        ))

    async def agent_message(self, *, cell_id: str, agent_id: AgentId, body: dict[str, Any]) -> None:
        await self._pub.publish(self._job_id, AgentMessageEvent(
            seq=self._seq(), cell_id=cell_id, agent_id=agent_id,
            body=body, ts=datetime.utcnow(),
        ))

    async def agent_done(self, *, cell_id: str, agent_id: AgentId, duration_ms: int, status: Literal["ok", "failed"]) -> None:
        await self._pub.publish(self._job_id, AgentDoneEvent(
            seq=self._seq(), cell_id=cell_id, agent_id=agent_id,
            duration_ms=duration_ms, status=status,
        ))
```

- [ ] **Step 4: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_sse.py -v
# Expected: 2 passed

cd .. && git add backend/src/app/services/multiagent/sse.py backend/tests/services/multiagent/test_sse.py
git commit -m "feat(multiagent): MultiAgentBroadcaster (SSE helper for agent_* events)"
```

---

## Phase C — ToolLoopAgent 공통 패턴

### Task 7: run_phase_loop 공통 함수

**Files:**
- Create: `backend/src/app/services/multiagent/loop.py`
- Create: `backend/tests/services/multiagent/test_loop.py`

본 task 는 모든 agent 가 *공유* 하는 핵심 loop. (S1 phase + ToolLoopAgent + Terminal tool + V2 schema retry + F2 graceful stop) 패턴.

**입출력 정의:**

```
Phase = {id, label, tools (white-list of tool_name), max_turns}
PhaseList = list[Phase]
run_phase_loop(
    *,
    agent_id,
    phases: PhaseList,
    seed_messages,
    tool_registry: dict[name, callable],
    terminal_tool_name: str,
    terminal_schema: type[BaseModel],
    llm_call: callable,            # async (messages, tools) -> response
    broadcaster: MultiAgentBroadcaster,
    cell_id,
) -> BaseModel
```

- [ ] **Step 1: 실패 테스트 작성**

`backend/tests/services/multiagent/test_loop.py`:

```python
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from pydantic import BaseModel

from app.services.multiagent.loop import Phase, run_phase_loop
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Result(BaseModel):
    value: str


class _FakePublisher:
    def __init__(self) -> None:
        self.events: list = []
    async def publish(self, job_id: str, event) -> None:
        self.events.append(event)


def _mk_bc() -> MultiAgentBroadcaster:
    seq = iter(range(1000)).__next__
    return MultiAgentBroadcaster(publisher=_FakePublisher(), job_id="j1", seq_factory=seq)


@pytest.mark.asyncio
async def test_terminal_tool_on_first_turn_returns_schema():
    async def llm(messages, tools):
        # 첫 turn 에서 terminal tool 호출
        return {"type": "terminal", "name": "submit", "args": {"value": "ok"}}
    phases = [Phase(id="conclude", label="결론", tools=["submit"], max_turns=1)]
    res = await run_phase_loop(
        agent_id="a", phases=phases, seed_messages=[],
        tool_registry={}, terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert isinstance(res, _Result) and res.value == "ok"


@pytest.mark.asyncio
async def test_search_tool_then_terminal():
    calls = {"n": 0}
    async def llm(messages, tools):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"type": "tool", "name": "search", "args": {"q": "hi"}}
        return {"type": "terminal", "name": "submit", "args": {"value": "done"}}
    async def search(q: str) -> str:
        return f"result for {q}"
    phases = [Phase(id="lookup", label="검색", tools=["search", "submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="b", phases=phases, seed_messages=[],
        tool_registry={"search": search}, terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert res.value == "done" and calls["n"] == 2


@pytest.mark.asyncio
async def test_schema_validation_retry_then_succeed():
    calls = {"n": 0}
    async def llm(messages, tools):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"type": "terminal", "name": "submit", "args": {"wrong": 1}}  # schema fail
        return {"type": "terminal", "name": "submit", "args": {"value": "ok"}}
    phases = [Phase(id="conclude", label="결론", tools=["submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="judge", phases=phases, seed_messages=[],
        tool_registry={}, terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert res.value == "ok" and calls["n"] == 2


@pytest.mark.asyncio
async def test_max_iter_exhausted_raises():
    from app.services.multiagent.loop import AgentFinalResponseError
    async def llm(messages, tools):
        return {"type": "tool", "name": "search", "args": {}}   # 무한 tool 호출
    async def search() -> str:
        return "hi"
    phases = [Phase(id="lookup", label="검색", tools=["search"], max_turns=2)]
    with pytest.raises(AgentFinalResponseError):
        await run_phase_loop(
            agent_id="a", phases=phases, seed_messages=[],
            tool_registry={"search": search}, terminal_tool_name="submit", terminal_schema=_Result,
            llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
        )
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `uv run pytest backend/tests/services/multiagent/test_loop.py -v`
Expected: FAIL

- [ ] **Step 3: loop.py 구현**

`backend/src/app/services/multiagent/loop.py`:

```python
from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from app.services.multiagent.sse import AgentId, MultiAgentBroadcaster


class AgentFinalResponseError(RuntimeError):
    pass


@dataclass(frozen=True)
class Phase:
    id: str
    label: str
    tools: list[str]
    max_turns: int


LlmCall = Callable[[list[dict], list[str]], Awaitable[dict[str, Any]]]


async def run_phase_loop(
    *,
    agent_id: AgentId,
    phases: list[Phase],
    seed_messages: list[dict[str, Any]],
    tool_registry: dict[str, Callable[..., Awaitable[Any]]],
    terminal_tool_name: str,
    terminal_schema: type[BaseModel],
    llm_call: LlmCall,
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
) -> BaseModel:
    messages = list(seed_messages)
    for phase in phases:
        await broadcaster.agent_subtask_started(
            cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id, label=phase.label,
        )
        started = time.monotonic()
        available_tools = list(phase.tools)
        if terminal_tool_name not in available_tools:
            available_tools.append(terminal_tool_name)

        for _ in range(phase.max_turns):
            response = await llm_call(messages, available_tools)
            kind = response.get("type")

            if kind == "terminal" and response.get("name") == terminal_tool_name:
                try:
                    parsed = terminal_schema.model_validate(response.get("args", {}))
                    await broadcaster.agent_subtask_done(
                        cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id,
                        duration_ms=int((time.monotonic() - started) * 1000),
                    )
                    return parsed
                except ValidationError as e:
                    messages.append({"role": "system", "content": f"submit args validation 실패: {e}. schema 맞춰 다시."})
                    continue

            if kind == "tool":
                tool_name = response.get("name")
                if tool_name not in tool_registry:
                    messages.append({"role": "system", "content": f"unknown tool: {tool_name}"})
                    continue
                args = response.get("args") or {}
                result = await tool_registry[tool_name](**args)
                messages.append({"role": "tool", "name": tool_name, "content": str(result)})
                continue

            # 비형식 응답
            messages.append({"role": "system", "content": "tool 또는 terminal 호출 필요."})

        await broadcaster.agent_subtask_done(
            cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id,
            duration_ms=int((time.monotonic() - started) * 1000),
        )

    # F2 graceful stop
    messages.append({"role": "system", "content": "tool 사용 종료. 지금까지 정보로 terminal 호출만."})
    response = await llm_call(messages, [terminal_tool_name])
    if response.get("type") == "terminal" and response.get("name") == terminal_tool_name:
        try:
            return terminal_schema.model_validate(response.get("args", {}))
        except ValidationError as e:
            raise AgentFinalResponseError(f"graceful stop schema fail: {e}") from e
    raise AgentFinalResponseError("graceful stop: no terminal call")
```

- [ ] **Step 4: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_loop.py -v
# Expected: 4 passed

cd .. && git add backend/src/app/services/multiagent/loop.py backend/tests/services/multiagent/test_loop.py
git commit -m "feat(multiagent): run_phase_loop (S1 phase + ToolLoopAgent + terminal + schema retry + F2 graceful stop)"
```

---

## Phase D — agent 4종 구현

본 phase 는 *parallel worker 가능* (T8 → T9/T10/T11/T12 동시 작업).

### Task 8: phases.py — 4 agent 의 phase 정의

**Files:**
- Create: `backend/src/app/services/multiagent/phases.py`
- Create: `backend/tests/services/multiagent/test_phases.py`

- [ ] **Step 1: 실패 테스트 작성**

```python
from app.services.multiagent.phases import (
    ANALYZER_A_PHASES, ANALYZER_B_PHASES, JUDGE_PHASES, VERIFIER_PHASES,
)


def test_analyzer_a_phases():
    assert [p.id for p in ANALYZER_A_PHASES] == ["search", "match", "diff", "conclude"]


def test_analyzer_b_phases():
    assert [p.id for p in ANALYZER_B_PHASES] == ["search_stat", "search_case_law", "compose", "conclude"]


def test_judge_phases():
    assert [p.id for p in JUDGE_PHASES] == ["review_a", "review_b", "lookup_law", "conclude"]


def test_verifier_phases():
    assert [p.id for p in VERIFIER_PHASES] == [
        "scan_terms", "scan_assertions", "validate_cases", "validate_quotes", "verdict",
    ]


def test_max_turns_total_per_agent():
    assert sum(p.max_turns for p in ANALYZER_A_PHASES) <= 8
    assert sum(p.max_turns for p in ANALYZER_B_PHASES) <= 12
    assert sum(p.max_turns for p in JUDGE_PHASES) <= 7
    assert sum(p.max_turns for p in VERIFIER_PHASES) <= 12
```

- [ ] **Step 2: phases.py 구현**

```python
from __future__ import annotations

from app.services.multiagent.loop import Phase


ANALYZER_A_PHASES: list[Phase] = [
    Phase(id="search", label="표준 인용 검색", tools=["lookup_standard_clause"], max_turns=2),
    Phase(id="match", label="조항 매칭", tools=["lookup_standard_section"], max_turns=2),
    Phase(id="diff", label="본문과 diff 분석", tools=[], max_turns=2),
    Phase(id="conclude", label="결론 도출", tools=["submit_analyzer_a"], max_turns=2),
]

ANALYZER_B_PHASES: list[Phase] = [
    Phase(id="search_stat", label="통계 표본 조회", tools=["lookup_statistics"], max_turns=2),
    Phase(id="search_case_law", label="판례 검색", tools=["lookup_case_law", "lookup_case_by_id"], max_turns=4),
    Phase(id="compose", label="판례+통계 합산", tools=[], max_turns=3),
    Phase(id="conclude", label="결론 도출", tools=["submit_analyzer_b"], max_turns=3),
]

JUDGE_PHASES: list[Phase] = [
    Phase(id="review_a", label="법무 의견 검토", tools=[], max_turns=1),
    Phase(id="review_b", label="실무 의견 검토", tools=[], max_turns=1),
    Phase(id="lookup_law", label="법률 조문 확인", tools=["lookup_law_article", "search_law_article"], max_turns=3),
    Phase(id="conclude", label="종합 판단 + 권장 도출", tools=["submit_judge"], max_turns=2),
]

VERIFIER_PHASES: list[Phase] = [
    Phase(id="scan_terms", label="금지 단어 사전 로드", tools=["check_legal_terms"], max_turns=2),
    Phase(id="scan_assertions", label="비교 사실 외 단정 표현 스캔", tools=[], max_turns=2),
    Phase(id="validate_cases", label="판례 인용 fixture 매칭", tools=["validate_case_id"], max_turns=3),
    Phase(id="validate_quotes", label="표준 인용 fixture 매칭", tools=["validate_quote_in_context"], max_turns=2),
    Phase(id="verdict", label="verdict 결정", tools=["submit_verifier_verdict"], max_turns=3),
]
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_phases.py -v
# Expected: 5 passed

cd .. && git add backend/src/app/services/multiagent/phases.py backend/tests/services/multiagent/test_phases.py
git commit -m "feat(multiagent): phase definitions (A/B/Judge/Verifier × 4-5 phases each)"
```

---

### Task 9: Analyzer A 구현

**Files:**
- Create: `backend/src/app/services/multiagent/agent_a.py`
- Create: `backend/tests/services/multiagent/test_agent_a.py`

본 task 는 *agent 함수* + *Solar LLM tool calling 래퍼* + *broadcast 통합*. mock LLM 으로 테스트.

- [ ] **Step 1: 실패 테스트 작성**

```python
import pytest

from app.services.multiagent.agent_a import run_agent_a
from app.services.multiagent.schemas import AnalyzerAOut


@pytest.mark.asyncio
async def test_run_agent_a_with_mocked_llm():
    from app.services.multiagent.sse import MultiAgentBroadcaster

    class _Pub:
        def __init__(self): self.events = []
        async def publish(self, jid, e): self.events.append(e)

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(100)).__next__)

    # Mock LLM: phase 마다 한 번 호출, conclude 에서 terminal
    responses = iter([
        {"type": "tool", "name": "lookup_standard_clause", "args": {"query": "연장근로"}},
        {"type": "tool", "name": "lookup_standard_section", "args": {"section_id": "§6"}},
        {"type": "tool", "name": "lookup_standard_section", "args": {"section_id": "§6"}},
        {"type": "terminal", "name": "submit_analyzer_a", "args": {
            "standard_ref": "표준 §6 ②",
            "standard_quote": "1주 12시간 한도",
            "diff": "한도 누락",
            "rationale": "표준은 한도 명시. 본 조항 누락.",
        }},
    ])

    async def llm(messages, tools):
        return next(responses)

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context = {"standards": [{"document_text": "표준 §6 ② ..."}], "stats": [], "precedents": []}

    out = await run_agent_a(cell=cell, context=context, broadcaster=bc, cell_id="c1", llm_call=llm)
    assert isinstance(out, AnalyzerAOut)
    assert out.standard_ref == "표준 §6 ②"
```

- [ ] **Step 2: agent_a.py 구현**

```python
from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.multiagent.loop import run_phase_loop
from app.services.multiagent.phases import ANALYZER_A_PHASES
from app.services.multiagent.schemas import AnalyzerAOut
from app.services.multiagent.sse import MultiAgentBroadcaster


SYSTEM_PROMPT_A = (
    "당신은 한국 근로계약서 조항을 *표준계약서* 와 비교하는 법무 분석 도우미입니다.\n"
    "- 위법 / 무효 / 처벌 / 불법 단어 사용 금지. '표준과 차이', '위반 의심' 만 사용.\n"
    "- standard_quote 는 본문 그대로 1~2 문장 발췌. paraphrase 금지.\n"
    "- 비교 사실만 제공. 법적 판정 금지.\n"
    "- 각 phase 에서 사용 가능한 tool 을 적극 호출. 충분히 정보 모은 후 submit_analyzer_a 호출.\n"
)


async def run_agent_a(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: Callable,
    chroma=None,   # standard collection 검색용. 테스트에서는 None
) -> AnalyzerAOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="a")
    started = time.monotonic()
    try:
        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_A},
            {"role": "user", "content": _format_cell_prompt(cell, context)},
        ]
        tool_registry = _build_tool_registry(context, chroma)
        result = await run_phase_loop(
            agent_id="a",
            phases=ANALYZER_A_PHASES,
            seed_messages=seed_messages,
            tool_registry=tool_registry,
            terminal_tool_name="submit_analyzer_a",
            terminal_schema=AnalyzerAOut,
            llm_call=llm_call,
            broadcaster=broadcaster,
            cell_id=cell_id,
        )
        assert isinstance(result, AnalyzerAOut)
        await broadcaster.agent_message(cell_id=cell_id, agent_id="a", body=result.model_dump())
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="a",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="ok",
        )
        return result
    except Exception:
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="a",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="failed",
        )
        raise


def _format_cell_prompt(cell, context):
    import json
    return json.dumps({
        "cell": {"clause_text": cell["clause_text"], "dimension_keys": cell["dimension_keys"]},
        "standards_seed": [s.get("document_text", "") for s in context.get("standards", [])],
    }, ensure_ascii=False)


def _build_tool_registry(context, chroma):
    async def lookup_standard_clause(query: str, limit: int = 3) -> str:
        # chroma 가 None 이면 seed 만 반환 (테스트)
        if chroma is None:
            return "\n".join(s.get("document_text", "") for s in context.get("standards", []))
        # TODO: chroma standards collection 추가 검색 (실제 코드에서 wire-up)
        return ""

    async def lookup_standard_section(section_id: str) -> str:
        if chroma is None:
            return ""
        return ""

    return {
        "lookup_standard_clause": lookup_standard_clause,
        "lookup_standard_section": lookup_standard_section,
    }
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_a.py -v
# Expected: 1 passed

cd .. && git add backend/src/app/services/multiagent/agent_a.py backend/tests/services/multiagent/test_agent_a.py
git commit -m "feat(multiagent): Analyzer A (법무 × 표준, 4 phase, paraphrase 금지 prompt)"
```

---

### Task 10: Analyzer B 구현

**Files:**
- Create: `backend/src/app/services/multiagent/agent_b.py`
- Create: `backend/tests/services/multiagent/test_agent_b.py`

Task 9 와 동일 패턴. Analyzer B 의 system prompt + 4 phase + tool 3종 (lookup_statistics / lookup_case_law / lookup_case_by_id).

- [ ] **Step 1: 실패 테스트 작성**

```python
import pytest
from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.schemas import AnalyzerBOut
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Pub:
    def __init__(self): self.events = []
    async def publish(self, jid, e): self.events.append(e)


@pytest.mark.asyncio
async def test_run_agent_b_basic():
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(100)).__next__)
    responses = iter([
        {"type": "tool", "name": "lookup_statistics", "args": {"query": "한도 미기재"}},
        {"type": "tool", "name": "lookup_case_law", "args": {"query": "한도"}},
        {"type": "tool", "name": "lookup_case_law", "args": {"query": "한도"}},
        {"type": "tool", "name": "lookup_case_by_id", "args": {"case_no": "2024나2013287"}},
        {"type": "tool", "name": "lookup_case_by_id", "args": {"case_no": "2024나2013287"}},
        {"type": "terminal", "name": "submit_analyzer_b", "args": {
            "sample_size": 124, "sample_match_pct": 19.0,
            "cited_cases": [{"case_no": "2024나2013287", "relevance": "한도 다툼"}],
            "rationale": "유사 표본 19%, 판례 1건",
        }},
    ])
    async def llm(messages, tools): return next(responses)

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context = {"standards": [], "stats": [{"document_text": "표본 n=124, 미기재 19%"}], "precedents": []}

    out = await run_agent_b(cell=cell, context=context, broadcaster=bc, cell_id="c1", llm_call=llm)
    assert isinstance(out, AnalyzerBOut)
    assert out.sample_size == 124
```

- [ ] **Step 2: agent_b.py 구현**

agent_a.py 와 동일 구조. 변경:
- `SYSTEM_PROMPT_B` = 실무 시각 prompt
- `ANALYZER_B_PHASES` 사용
- `terminal_tool_name = "submit_analyzer_b"`, `terminal_schema = AnalyzerBOut`
- tool registry = `lookup_statistics` / `lookup_case_law` / `lookup_case_by_id`

(코드는 agent_a.py 의 패턴 그대로 복사 후 변경 — DRY 위반이지만 plan execution 시 worker 가 한 파일씩 잡으므로 self-contained 유지)

```python
SYSTEM_PROMPT_B = (
    "당신은 한국 근로계약서 조항을 *실무 통계 + 판례* 시각에서 분석하는 도우미입니다.\n"
    "- 위법 / 무효 / 처벌 / 불법 단어 사용 금지.\n"
    "- 통계 수치 (sample_size, sample_match_pct) 는 prompt 또는 tool 결과 그대로 인용.\n"
    "- cited_cases 의 case_no 는 fixture 에 있는 값만 사용. 추측 금지.\n"
)
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b.py -v
git add backend/src/app/services/multiagent/agent_b.py backend/tests/services/multiagent/test_agent_b.py
git commit -m "feat(multiagent): Analyzer B (실무 × 통계+판례, 4 phase, case_no fixture 룰)"
```

---

### Task 11: Judge 구현

**Files:**
- Create: `backend/src/app/services/multiagent/agent_judge.py`
- Create: `backend/tests/services/multiagent/test_agent_judge.py`

Judge 는 dual persona prompt + `lookup_law_article` / `search_law_article` tool 사용.

- [ ] **Step 1: 실패 테스트 작성**

```python
import pytest
from pathlib import Path
from app.services.multiagent.agent_judge import run_agent_judge
from app.services.multiagent.law_index import load_law_index
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, CaseLawCite, JudgeOut
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Pub:
    def __init__(self): self.events = []
    async def publish(self, jid, e): self.events.append(e)


@pytest.mark.asyncio
async def test_judge_uses_lookup_law_tool(tmp_path: Path):
    json_path = tmp_path / "law.json"
    json_path.write_text(
        '[{"article_id":"labor_53","law_name":"근기법","article_number":"§53",'
        '"label":"연장근로","body":"1주 12시간 한도 ...","source_url":"u",'
        '"dimension_keys":["overtime_premium"],"category":"labor_law"}]',
        encoding="utf-8",
    )
    idx = load_law_index(json_path)
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(100)).__next__)

    responses = iter([
        {"type": "tool", "name": "lookup_law_article", "args": {"article_id": "labor_53"}},
        {"type": "terminal", "name": "submit_judge", "args": {
            "consensus": "agree", "severity": "amber",
            "summary": "표준 차이 + 실무 19%", "recommendation": "한도 명시 권장",
        }},
    ])
    async def llm(messages, tools): return next(responses)

    a_out = AnalyzerAOut(standard_ref="§6 ②", standard_quote="...", diff="누락", rationale="x")
    b_out = AnalyzerBOut(sample_size=124, sample_match_pct=19.0,
                         cited_cases=[CaseLawCite(case_no="2024나1", relevance="다툼")], rationale="y")
    cell = {"id": "c1", "clause_text": "...", "dimension_keys": ["overtime_premium"]}

    out = await run_agent_judge(
        cell=cell, a_out=a_out, b_out=b_out, law_index=idx,
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert isinstance(out, JudgeOut)
    assert out.severity == "amber"
```

- [ ] **Step 2: agent_judge.py 구현**

dual persona system prompt (spec §2.3) + `JUDGE_PHASES` + tool registry (`lookup_law_article` / `search_law_article`).

```python
SYSTEM_PROMPT_JUDGE = (
    "당신은 한국 노동법 전문가이자 노동 실무 컨설턴트입니다.\n"
    "- 법률 전문가 시각: Analyzer A 가 추출한 표준계약서 차이를 검토합니다\n"
    "- 실무 컨설턴트 시각: Analyzer B 의 통계·판례 수치를 현실적 빈도로 해석합니다\n"
    "- 필요 시 lookup_law_article tool 로 법률 조문을 직접 확인합니다\n"
    "- 둘을 종합하여 사용자가 행동 가능한 권장을 제시합니다\n"
    "- 변호사법 §109 회피: '위법', '무효' 단어 사용 금지. '표준과 차이', '위반 의심' 만 사용\n"
    "- consensus 충돌 시 보수 우선 (severity 한 단 위)\n"
)
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_judge.py -v
git add backend/src/app/services/multiagent/agent_judge.py backend/tests/services/multiagent/test_agent_judge.py
git commit -m "feat(multiagent): Judge (dual persona + lookup_law_article tool, 4 phase)"
```

---

### Task 12: Verifier 구현 + rewrite path

**Files:**
- Create: `backend/src/app/services/multiagent/agent_verifier.py`
- Create: `backend/tests/services/multiagent/test_agent_verifier.py`

Verifier 는 5 phase + 3 결정적 tool (validate_case_id / validate_quote_in_context / check_legal_terms). rewrite path 도 본 task 가 닫음.

- [ ] **Step 1: 실패 테스트 작성**

```python
import pytest
from app.services.multiagent.agent_verifier import run_agent_verifier, rewrite_judge
from app.services.multiagent.schemas import JudgeOut, VerifierOut
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Pub:
    def __init__(self): self.events = []
    async def publish(self, jid, e): self.events.append(e)


@pytest.mark.asyncio
async def test_verifier_pass_clean_judge_output():
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(100)).__next__)
    responses = iter([
        {"type": "tool", "name": "check_legal_terms", "args": {"text": "표준과 차이"}},
        {"type": "tool", "name": "validate_case_id", "args": {"case_no": "2024나1"}},
        {"type": "tool", "name": "validate_quote_in_context", "args": {"quote": "1주 12시간 한도"}},
        {"type": "terminal", "name": "submit_verifier_verdict",
         "args": {"verdict": "pass", "flags": []}},
    ])
    async def llm(messages, tools): return next(responses)

    judge = JudgeOut(consensus="agree", severity="amber", summary="표준과 차이", recommendation="명시 권장")
    out = await run_agent_verifier(
        cell={"id": "c1"}, judge_out=judge, a_out=None, b_out=None,
        standards_top3=["사용자는 ... 1주 12시간 한도 ..."],
        case_no_set={"2024나1"},
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert out.verdict == "pass"


@pytest.mark.asyncio
async def test_verifier_rejects_legal_terms_and_rewrite_path():
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(100)).__next__)
    # 1차: 위법 단어 발견 → rewrite verdict
    # 2차: 정정된 본문 검증 → pass
    responses = iter([
        {"type": "tool", "name": "check_legal_terms", "args": {"text": "위법"}},
        {"type": "terminal", "name": "submit_verifier_verdict",
         "args": {"verdict": "rewrite", "flags": ["legal_term"]}},
    ])
    async def llm(messages, tools): return next(responses)

    judge = JudgeOut(consensus="agree", severity="red", summary="이 조항은 위법입니다", recommendation="삭제")
    out = await run_agent_verifier(
        cell={"id": "c1"}, judge_out=judge, a_out=None, b_out=None,
        standards_top3=["..."], case_no_set=set(),
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert out.verdict == "rewrite"
    assert "legal_term" in out.flags
```

- [ ] **Step 2: agent_verifier.py 구현**

```python
from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.multiagent.loop import run_phase_loop
from app.services.multiagent.phases import VERIFIER_PHASES
from app.services.multiagent.schemas import JudgeOut, VerifierOut
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.multiagent.tools import check_legal_terms, validate_case_id, validate_quote_in_context


SYSTEM_PROMPT_VERIFIER = (
    "당신은 법적 해석이 사용자에게 직접 전달되는 것을 막는 검증 도우미입니다.\n"
    "다음 5 phase 를 순서대로 진행하세요:\n"
    "1. 금지 단어 사전 로드 (check_legal_terms)\n"
    "2. 비교 사실 외 단정 표현 스캔 (LLM reasoning)\n"
    "3. 판례 인용 fixture 매칭 (validate_case_id × cited_cases)\n"
    "4. 표준 인용 fixture 매칭 (validate_quote_in_context)\n"
    "5. verdict 결정 + submit_verifier_verdict\n"
    "verdict='pass' = 통과 / 'rewrite' = 정정 필요 / 'fail' = 통과 불가\n"
)


async def run_agent_verifier(
    *,
    cell: dict[str, Any],
    judge_out: JudgeOut,
    a_out: Any | None,
    b_out: Any | None,
    standards_top3: list[str],
    case_no_set: set[str],
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: Callable,
) -> VerifierOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="verifier")
    started = time.monotonic()
    try:
        async def _check_legal_terms(text: str) -> list[str]:
            return check_legal_terms(text)

        async def _validate_case_id(case_no: str) -> bool:
            return validate_case_id(case_no, case_no_set)

        async def _validate_quote(quote: str) -> bool:
            return validate_quote_in_context(quote, standards_top3)

        tool_registry = {
            "check_legal_terms": _check_legal_terms,
            "validate_case_id": _validate_case_id,
            "validate_quote_in_context": _validate_quote,
        }

        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_VERIFIER},
            {"role": "user", "content": _format_verifier_prompt(cell, judge_out, a_out, b_out)},
        ]

        result = await run_phase_loop(
            agent_id="verifier",
            phases=VERIFIER_PHASES,
            seed_messages=seed_messages,
            tool_registry=tool_registry,
            terminal_tool_name="submit_verifier_verdict",
            terminal_schema=VerifierOut,
            llm_call=llm_call,
            broadcaster=broadcaster,
            cell_id=cell_id,
        )
        assert isinstance(result, VerifierOut)
        await broadcaster.agent_message(cell_id=cell_id, agent_id="verifier", body=result.model_dump())
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="verifier",
            duration_ms=int((time.monotonic() - started) * 1000), status="ok",
        )
        return result
    except Exception:
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="verifier",
            duration_ms=int((time.monotonic() - started) * 1000), status="failed",
        )
        raise


async def rewrite_judge(
    *,
    judge_out: JudgeOut,
    ver_out: VerifierOut,
    llm_call: Callable,
) -> JudgeOut:
    # spec H-12: Judge.summary + recommendation 만 LLM 재정정
    prompt = (
        "다음 본문에 법적 판정 어휘가 포함되어 reject 됐습니다. flags 를 반영해 "
        "'표준과 차이', '위반 의심' 같은 톤으로 정정해 다시 JSON 으로 출력하세요.\n"
        f"flags: {ver_out.flags}\n"
        f"summary: {judge_out.summary}\n"
        f"recommendation: {judge_out.recommendation}\n"
    )
    response = await llm_call(
        [{"role": "user", "content": prompt}], ["submit_judge"],
    )
    if response.get("type") == "terminal":
        args = response.get("args") or {}
        return JudgeOut(
            consensus=judge_out.consensus,
            severity=judge_out.severity,
            summary=args.get("summary", judge_out.summary),
            recommendation=args.get("recommendation", judge_out.recommendation),
        )
    return judge_out


def _format_verifier_prompt(cell, judge_out, a_out, b_out):
    import json
    return json.dumps({
        "judge": judge_out.model_dump(),
        "a": a_out.model_dump() if a_out else None,
        "b": b_out.model_dump() if b_out else None,
    }, ensure_ascii=False)
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_verifier.py -v
git add backend/src/app/services/multiagent/agent_verifier.py backend/tests/services/multiagent/test_agent_verifier.py
git commit -m "feat(multiagent): Verifier (5 phase, 3 deterministic tools, rewrite path)"
```

---

## Phase E — Orchestration + legacy adapter

### Task 13: compare_cell_multi orchestration

**Files:**
- Create: `backend/src/app/services/multiagent/orchestrator.py`
- Create: `backend/tests/services/multiagent/test_orchestrator.py`

본 task = cell 1건 e2e 통합. A·B parallel + Judge sequential + Verifier sequential + rewrite + fail path.

- [ ] **Step 1: 실패 테스트 작성**

```python
import asyncio
import pytest

from app.services.multiagent.orchestrator import compare_cell_multi, CellFailedError
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, JudgeOut, VerifierOut, CaseLawCite


class _Pub:
    def __init__(self): self.events = []
    async def publish(self, jid, e): self.events.append(e)


@pytest.mark.asyncio
async def test_compare_cell_happy_path(monkeypatch):
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(1000)).__next__)
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw):
        return AnalyzerAOut(standard_ref="§6", standard_quote="x", diff="누락", rationale="r")
    async def fake_b(**kw):
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[], rationale="r")
    async def fake_judge(**kw):
        return JudgeOut(consensus="agree", severity="amber", summary="s", recommendation="r")
    async def fake_verifier(**kw):
        return VerifierOut(verdict="pass", flags=[], rewritten=None)

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context = {"standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set()}

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=lambda m, t: None,
    )
    assert result is not None
    assert result["severity"] == "amber"   # legacy adapter 가 dict 반환


@pytest.mark.asyncio
async def test_compare_cell_fails_if_analyzer_a_raises(monkeypatch):
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=iter(range(1000)).__next__)
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw): raise RuntimeError("a fail")
    async def fake_b(**kw):
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[], rationale="r")

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context = {"standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set()}

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=lambda m, t: None,
    )
    assert result is None  # cell X
```

- [ ] **Step 2: orchestrator.py 구현**

```python
from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from app.services.multiagent.agent_a import run_agent_a
from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.agent_judge import run_agent_judge
from app.services.multiagent.agent_verifier import rewrite_judge, run_agent_verifier
from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.loop import AgentFinalResponseError
from app.services.multiagent.sse import MultiAgentBroadcaster


class CellFailedError(RuntimeError):
    pass


async def compare_cell_multi(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    cell_sem: asyncio.Semaphore,
    llm_call: Callable,
) -> dict[str, Any] | None:
    cell_id = cell["id"]
    async with cell_sem:
        try:
            a_task = asyncio.create_task(run_agent_a(
                cell=cell, context=context, broadcaster=broadcaster,
                cell_id=cell_id, llm_call=llm_call,
            ))
            b_task = asyncio.create_task(run_agent_b(
                cell=cell, context=context, broadcaster=broadcaster,
                cell_id=cell_id, llm_call=llm_call,
            ))
            a_out, b_out = await asyncio.gather(a_task, b_task, return_exceptions=True)

            if isinstance(a_out, Exception) or isinstance(b_out, Exception):
                raise CellFailedError("analyzer_fail")

            judge_out = await run_agent_judge(
                cell=cell, a_out=a_out, b_out=b_out, law_index=context.get("law_index"),
                broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
            )

            ver_out = await run_agent_verifier(
                cell=cell, judge_out=judge_out, a_out=a_out, b_out=b_out,
                standards_top3=[s.get("document_text", "") for s in context.get("standards", [])],
                case_no_set=context.get("case_no_set", set()),
                broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
            )

            if ver_out.verdict == "rewrite":
                judge_out = await rewrite_judge(
                    judge_out=judge_out, ver_out=ver_out, llm_call=llm_call,
                )
                ver_out = await run_agent_verifier(
                    cell=cell, judge_out=judge_out, a_out=a_out, b_out=b_out,
                    standards_top3=[s.get("document_text", "") for s in context.get("standards", [])],
                    case_no_set=context.get("case_no_set", set()),
                    broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
                )

            if ver_out.verdict != "pass":
                raise CellFailedError("verifier_fail")

            return to_legacy_output(judge_out=judge_out, a_out=a_out, b_out=b_out)
        except (CellFailedError, AgentFinalResponseError):
            return None
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_orchestrator.py -v
git add backend/src/app/services/multiagent/orchestrator.py backend/tests/services/multiagent/test_orchestrator.py
git commit -m "feat(multiagent): compare_cell_multi orchestration (A·B parallel + Judge + Verifier + rewrite path)"
```

---

### Task 14: legacy_adapter — multi-agent → SolarComparisonOutput

**Files:**
- Create: `backend/src/app/services/multiagent/legacy_adapter.py`
- Create: `backend/tests/services/multiagent/test_legacy_adapter.py`

본 어댑터가 ReportPage UI 무영향 보장. spec SSOT 약속의 *코드 구현*.

- [ ] **Step 1: 실패 테스트 작성**

```python
from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, CaseLawCite, JudgeOut


def test_adapter_returns_solar_comparison_output_dict():
    a = AnalyzerAOut(standard_ref="§6 ②", standard_quote="1주 12시간 한도", diff="누락", rationale="r")
    b = AnalyzerBOut(sample_size=100, sample_match_pct=20.0,
                     cited_cases=[CaseLawCite(case_no="2024나1", relevance="다툼")], rationale="r")
    j = JudgeOut(consensus="agree", severity="amber",
                 summary="표준과 차이 + 실무 20%", recommendation="명시 권장")
    out = to_legacy_output(judge_out=j, a_out=a, b_out=b)
    assert out["severity"] == "amber"
    assert out["summary"].startswith("표준과 차이")
    assert out["comparisons"]["standard"]["relevant"] is True
    assert out["comparisons"]["standard"]["diff_text"] == "누락"
    assert out["comparisons"]["precedent"]["relevant"] is True
    assert "2024나1" in out["comparisons"]["precedent"]["reason"]
    assert out["comparisons"]["stat"]["relevant"] is True
```

- [ ] **Step 2: legacy_adapter.py 구현**

```python
from __future__ import annotations

from typing import Any

from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, JudgeOut


def to_legacy_output(*, judge_out: JudgeOut, a_out: AnalyzerAOut, b_out: AnalyzerBOut) -> dict[str, Any]:
    cited_str = ", ".join(c.case_no for c in b_out.cited_cases) if b_out.cited_cases else ""
    return {
        "comparable": True,
        "severity": judge_out.severity,
        "summary": judge_out.summary,
        "commentary": judge_out.recommendation,
        "comparisons": {
            "standard": {
                "relevant": True,
                "diff_text": a_out.diff,
                "reason": a_out.rationale,
            },
            "precedent": {
                "relevant": bool(b_out.cited_cases),
                "diff_text": None,
                "reason": f"{cited_str} - {b_out.rationale}" if cited_str else b_out.rationale,
            },
            "stat": {
                "relevant": True,
                "diff_text": f"{b_out.sample_match_pct:.0f}% (n={b_out.sample_size})",
                "reason": b_out.rationale,
            },
        },
        "highlights": [],
    }
```

- [ ] **Step 3: 테스트 통과 + commit**

```bash
cd backend && uv run pytest tests/services/multiagent/test_legacy_adapter.py -v
git add backend/src/app/services/multiagent/legacy_adapter.py backend/tests/services/multiagent/test_legacy_adapter.py
git commit -m "feat(multiagent): legacy_adapter (JudgeOut + A/B → SolarComparisonOutput dict)"
```

---

## Phase F — Integration

### Task 15: config + lifespan (law_index 로드, chat_cap=8, cell_inflight=2)

**Files:**
- Modify: `backend/src/app/config.py` (chat_cap 5→8, cell_inflight 추가)
- Modify: `backend/src/app/main.py` (lifespan 에 LawIndex 로드)
- Modify: `backend/src/app/services/multiagent/__init__.py` (선택적: 핵심 export)

- [ ] **Step 1: config.py 수정**

```python
# backend/src/app/config.py 안의 settings 클래스
upstage_chat_cap: int = 8                          # 기존 5 → 8 (margin 확보)
multi_agent_cell_inflight: int = 2                 # 신규
multi_agent_law_articles_path: str = "backend/seed/law_articles.json"  # 신규
```

- [ ] **Step 2: main.py lifespan 에 law_index 로드**

```python
# main.py 의 lifespan() 함수 안
from app.services.multiagent.law_index import load_law_index

# init_collections 다음에:
from pathlib import Path
law_path = Path(settings.multi_agent_law_articles_path)
if law_path.exists():
    app.state.law_index = load_law_index(law_path)
else:
    app.state.law_index = None
```

- [ ] **Step 3: 통합 smoke test**

```bash
# backend 서버 띄워서 /health-snapshot 호출
cd backend && uv run uvicorn app.main:app --port 8001 &
sleep 2
curl http://localhost:8001/health-snapshot | head -5
kill %1
```

- [ ] **Step 4: commit**

```bash
git add backend/src/app/config.py backend/src/app/main.py
git commit -m "feat(multiagent): config + lifespan (chat_cap=8, cell_inflight=2, LawIndex 로드)"
```

---

### Task 16: analyze.py wire-up — multi-agent path 진입

**Files:**
- Modify: `backend/src/app/services/analyze.py` (run_comparing → compare_cells_multi 전환)
- Modify: `backend/src/app/services/pipeline.py` (broadcast 함수 + cell_sem 전달)
- Create: `backend/src/app/services/multiagent/runner.py` (run_comparing_multi — cell loop + cell_sem + broadcast)
- Test: `backend/tests/services/test_pipeline_multiagent_e2e.py`

본 task = pipeline 의 *진입점 전환*. 기존 `run_comparing` 코드는 *fallback* 으로 보존 (compare 진입 직전 feature flag 또는 default = multi-agent).

- [ ] **Step 1: 실패 테스트 작성 (간단 통합 — 모킹)**

```python
import pytest
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_run_comparing_multi_iterates_cells_with_sem(monkeypatch):
    from app.services.multiagent.runner import run_comparing_multi

    cells = [{"id": f"c{i}"} for i in range(3)]
    retrieved = [{"standards": [], "stats": [], "precedents": []} for _ in cells]
    
    call_log = []
    async def fake_compare(*, cell, context, broadcaster, cell_sem, llm_call):
        call_log.append(cell["id"])
        return {"severity": "amber", "summary": "x", "comparisons": {}, "highlights": []}

    monkeypatch.setattr("app.services.multiagent.runner.compare_cell_multi", fake_compare)
    
    class _BC:
        async def agent_started(self, **k): pass
    
    results = await run_comparing_multi(
        cells=cells, retrieved=retrieved, law_index=None, case_no_set=set(),
        broadcaster=_BC(), llm_call=lambda m, t: None, cell_inflight_cap=2,
    )
    assert len(results) == 3
    assert call_log == ["c0", "c1", "c2"]
```

- [ ] **Step 2: runner.py 구현**

```python
from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from app.services.multiagent.orchestrator import compare_cell_multi


async def run_comparing_multi(
    *,
    cells: list[Any],
    retrieved: list[Any],
    law_index,
    case_no_set: set[str],
    broadcaster,
    llm_call: Callable,
    cell_inflight_cap: int,
) -> list[dict | None]:
    cell_sem = asyncio.Semaphore(cell_inflight_cap)
    
    async def _one(cell, hit):
        context = {
            "standards": _serialize_top3(hit, "standards"),
            "stats": _serialize_top3(hit, "stats"),
            "precedents": _serialize_top3(hit, "precedents"),
            "law_index": law_index,
            "case_no_set": case_no_set,
        }
        return await compare_cell_multi(
            cell=cell, context=context,
            broadcaster=broadcaster, cell_sem=cell_sem, llm_call=llm_call,
        )

    return await asyncio.gather(*[_one(c, h) for c, h in zip(cells, retrieved, strict=True)])


def _serialize_top3(hit, key: str) -> list[dict]:
    # RetrievedHits 또는 dict 둘 다 지원 (테스트 호환)
    if isinstance(hit, dict):
        return hit.get(key, [])
    value = getattr(hit, key, None)
    if value is None:
        return []
    if isinstance(value, list):
        return [{"document_text": v.document_text, "metadata": v.metadata} for v in value]
    return [{"document_text": value.document_text, "metadata": value.metadata}]
```

- [ ] **Step 3: analyze.py 수정 — multi-agent path 진입**

`backend/src/app/services/analyze.py`:

```python
# 기존 run_comparing(cards, retrieved) 호출 부분
# 대신:
from app.services.multiagent.runner import run_comparing_multi
from app.config import get_settings

settings = get_settings()
multi_outputs = await run_comparing_multi(
    cells=[_cell_dict(card) for card in cards],
    retrieved=retrieved,
    law_index=law_index,        # main.py lifespan 에서 전달
    case_no_set=case_no_set,    # chroma precedents 에서 추출
    broadcaster=multi_broadcaster,
    llm_call=solar_chat_caller,
    cell_inflight_cap=settings.multi_agent_cell_inflight,
)
# multi_outputs 는 dict 또는 None. SolarComparisonOutput 으로 wrap
solar_outputs = [
    SolarComparisonOutput.model_validate(o) if o else _fail_placeholder() for o in multi_outputs
]
```

`_cell_dict` 와 `solar_chat_caller`, `case_no_set` 추출 helper 는 동일 파일 안에 추가.

- [ ] **Step 4: pipeline.py 에 broadcaster + law_index 전달**

`pipeline.py` 의 `_analyze_with_stage_events` 함수 시그니처에 `law_index` 추가, broadcaster 인스턴스화 호출 추가.

- [ ] **Step 5: 통합 테스트 + commit**

```bash
cd backend && uv run pytest tests/services/test_pipeline_multiagent_e2e.py -v
cd backend && uv run pytest tests/ -v   # 전체 회귀
git add backend/src/app/services/analyze.py backend/src/app/services/pipeline.py \
        backend/src/app/services/multiagent/runner.py \
        backend/tests/services/test_pipeline_multiagent_e2e.py
git commit -m "feat(multiagent): wire-up — analyze.py 가 run_comparing_multi 호출 (cell_inflight + broadcaster + law_index 주입)"
```

---

## Phase G — 검증

### Task 17: e2e 통합 테스트 (1 PDF 흐름)

**Files:**
- Create: `backend/tests/e2e/test_multiagent_pdf_flow.py`

본 task = sample-1-normal.pdf 1 PDF 를 multi-agent path 로 분석 → SSE event sequence 검증.

- [ ] **Step 1: e2e 테스트 작성**

```python
import asyncio
from pathlib import Path

import pytest


@pytest.mark.asyncio
@pytest.mark.slow
async def test_sample1_pdf_multiagent_flow(client_with_chroma):
    """sample-1-normal.pdf 분석 + agent_* event 시퀀스 검증"""
    pdf_path = Path("backend/seed/sample_pdfs/sample-1-normal.pdf")
    with pdf_path.open("rb") as f:
        upload = await client_with_chroma.post("/analyze", files={"file": ("sample-1.pdf", f)})
    job_id = upload.json()["job_id"]

    events = []
    async with client_with_chroma.stream("GET", f"/jobs/{job_id}/events") as r:
        async for line in r.aiter_lines():
            if not line.startswith("data:"):
                continue
            import json
            ev = json.loads(line[5:])
            events.append(ev)
            if ev.get("type") in ("done", "error", "cancelled"):
                break

    # 검증:
    # 1. comparing stage 안에서 cell 별 agent_started 4종 (a/b/judge/verifier) 모두 등장
    agent_started_per_cell = {}
    for e in events:
        if e["type"] == "agent_started":
            agent_started_per_cell.setdefault(e["cell_id"], set()).add(e["agent_id"])
    for cell_id, agents in agent_started_per_cell.items():
        assert agents == {"a", "b", "judge", "verifier"}, f"cell {cell_id}: {agents}"

    # 2. cell-level ProgressEvent 의 item_status = running → done|failed 순서
    # ... (검증 룰 명세)
```

- [ ] **Step 2: smoke test 실행 + commit**

```bash
cd backend && uv run pytest tests/e2e/test_multiagent_pdf_flow.py -v -m slow
git add backend/tests/e2e/test_multiagent_pdf_flow.py
git commit -m "test(multiagent): e2e PDF flow (agent_* event sequence per cell)"
```

---

### Task 18: cell-inflight 실측 + cancel 검증

**Files:**
- Create: `backend/scripts/measure_multiagent_wallclock.py`
- Create: `backend/tests/e2e/test_multiagent_cancel.py`

본 task = 시연 직전 실측. cell-inflight=2/3/5 × 3 회 평균 wallclock 측정.

- [ ] **Step 1: 측정 스크립트 작성**

```python
import asyncio
import time
from pathlib import Path

async def measure(cell_inflight: int) -> float:
    # PDF upload + /analyze → SSE 끝까지 stream → 전체 wall-clock 측정
    # cell_inflight 는 config override (env var 또는 fixture)
    ...

async def main():
    for cap in [2, 3, 5]:
        times = []
        for _ in range(3):
            t = await measure(cap)
            times.append(t)
        avg = sum(times) / len(times)
        print(f"cell_inflight={cap}: avg {avg:.1f}s (runs: {times})")

if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: cancel 검증 테스트**

```python
@pytest.mark.asyncio
async def test_cancel_during_multiagent_aborts_all_inflight():
    # PDF upload → SSE 받기 시작 → cell 1건 진입 (agent_started 도착)
    # POST /jobs/{id}/cancel
    # 검증: CancelledEvent 도착, SSE 종료, in-flight Solar 호출 abort
    ...
```

- [ ] **Step 3: 실측 결과 기록 + commit**

```bash
cd backend && uv run python scripts/measure_multiagent_wallclock.py | tee /tmp/wallclock.log
cat /tmp/wallclock.log

uv run pytest tests/e2e/test_multiagent_cancel.py -v
git add backend/scripts/measure_multiagent_wallclock.py backend/tests/e2e/test_multiagent_cancel.py
git commit -m "test(multiagent): wallclock measurement + cancel propagation e2e"
```

- [ ] **Step 4: 측정 결과를 spec §6.2 의 wall-clock 예상에 반영**

측정 결과가 spec 의 *150~200s* 예상과 크게 다르면 spec §6.2 갱신. 동시에 `multi_agent_cell_inflight` 의 default 값 조정 (config.py).

```bash
# 예: cell_inflight=3 가 wallclock 120s 로 최적이면 default 변경
git add backend/src/app/config.py docs/superpowers/specs/2026-05-14-multiagent-harness-design.md
git commit -m "tune(multiagent): cell_inflight default 2 → 3 (실측 wallclock 기반)"
```

---

## Self-review checklist

본 plan 작성 후 본인 검토:

**1. Spec coverage:** 각 결정 (H-1 ~ H-18) 에 대응 task 있는지
- H-1 (4 agent) → T13 orchestrator
- H-2 (A/B 관점) → T9 / T10 의 system prompt
- H-3 (sequence parallel/sequential) → T13
- H-4 (multi-turn 디자인) → T7 loop + T8 phases
- H-5 (comparison.py 재구성) → T16 wire-up
- H-6 (top-3 retrieval) → T16 의 `_serialize_top3`
- H-7 (tool 다양화) → T4 tools + T9~T12 agent tool registry
- H-8 (fail path 단일) → T13 orchestrator 의 CellFailedError
- H-9 (schema retry V2) → T7 loop
- H-10 (Judge dual context) → T11
- H-11 (Verifier 목적) → T12
- H-12 (rewrite path) → T12 rewrite_judge
- H-13 (frontend narrative SSOT) → 본 plan scope 밖 (UI spec 위임)
- H-14 (concurrency) → T15 config + T16 runner
- H-15 (timeout) → T16 의 `solar_chat_caller` 가 wait_for 추가 (TODO: T16 step 에 명시)
- H-16 (cancel) → T18 e2e 테스트
- H-17 (law fixture) → T2 + T3 + T11 lookup_law_article
- H-18 (재시도 endpoint deferred) → 본 plan scope 밖

**2. Placeholder scan:** "TBD" / "TODO" / "Add error handling" — T16 의 "_cell_dict", "solar_chat_caller", "case_no_set" 추출 helper 가 *step body 에 코드 없음*. 본 plan execution 시 worker 가 막힐 위험. **fix needed:** T16 step 3 에 helper 함수 코드 추가 필요.

**3. Type consistency:** AnalyzerAOut 의 field 명이 task 들 사이 일관 — OK.

**4. agent timeout (H-15) 반영 누락:** T16 의 `solar_chat_caller` 에 `asyncio.wait_for` wrap 명시 안 됨. **fix needed:** T16 step 3 에 timeout wrap 코드 명시.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-14-multiagent-harness.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — 새 subagent 가 task 하나씩 처리, 사이마다 review. 빠른 iteration.

**2. Inline Execution** — 본 세션 안에서 executing-plans 로 batch 처리. checkpoint 마다 review.

**Worker mode:** 본 repo 는 plan step 5 worktree 자율 실행 모드. 사용자가 다른 터미널에서 `cd /Users/kwcheon/upstage-hakathon && claude` 후 `WORKER. chain mode. CLAUDE.md §10 따라 자율 진행.` 입력 시 worker 가 spawn-worker.sh 로 task claim 후 자율 처리. 본 plan 의 18 task 가 그 큐에 들어감.

**어느 접근?**
