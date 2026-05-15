# stat narrative 재설계 + 시드 mock 빵빵 보강 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 4 sample PDF 시연 결과에서 stat 카드 placeholder `X%` 제거 + dim 별 narrative 차별화. 동시에 시드 자료 3종 mock 보강 (stat ~500 / precedents ~300 / standard ~105).

**Architecture:** stat row schema 무변경. `DIM_STAT_GUIDE` 매핑 모듈 신규 작성 후 `multiagent/agent_b.py` 의 `_format_cell_prompt()` · `lookup_statistics()` · `SYSTEM_PROMPT_B` 에 가이드 주입. indexer.py 의 stat document_text 도 primary_key 노출. mock 합성은 결정적 (seed 사용) 스크립트로 자료별 1개씩 작성.

**Tech Stack:** Python 3.12 + uv, Pydantic v2, pytest, Chroma, BM25, FastAPI (touch 안 함)

**Spec 정정 사항** (plan 작성 중 발견):
- spec §4 "assemble.py 의 stat prompt 조립" → 실제 위치: `backend/src/app/services/multiagent/agent_b.py`
- spec §1 "assemble.py prompt 가이드 기반 재작성" → 실제 변경 대상: `agent_b.py` + `indexer.py` + `SYSTEM_PROMPT_B`
- `assemble.py` 는 LLM 결과를 받아 StatCell 로 조립하는 곳 (LLM 입력 prompt 와 무관) — 변경 안 함

이 plan 은 정정된 경로 기준으로 작성됨.

---

## Mock 합성 공통 원칙 (Task 7/8/9/10 모두 적용)

**원칙: 실데이터 패턴 모방.**

각 mock 합성 task 의 첫 step 으로 다음을 반드시 수행한다:

1. **실데이터 sampling 분석** — 합성 직전, 같은 자료의 실데이터 row 를 최소 10건 직접 읽고 다음 5가지 패턴 추출:
   - `value` dict 의 키 명명 컨벤션 (예: `hourly_krw`, `fixed_term_ratio_pct`)
   - `value` 수치 범위·단위·소수 자릿수 (예: 시급은 4-5자리 정수, 비율은 한 자리 소수)
   - `industry` 표기 패턴 (예: `전산업` vs `전체`)
   - `source` host 분포 (예: `laborstat.moel.go.kr`, `nhis.or.kr`)
   - `decided_at` 또는 `year` 의 분포 (실데이터의 연도 범위 안에서 mock 도 생성)

2. **합성 수치 범위는 실데이터 범위 안** — random 범위는 실데이터의 min/max 를 ±10% 안으로. 실데이터에 없는 극단치 (예: 시급 1000원 / 100만원) 금지.

3. **value 키는 실데이터에서 자주 등장하는 키 사용** — primary_key 외 추가 키도 실데이터의 키 풀에서 선택. 임의 키 (예: `incident_rate_pct` 같이 실데이터에 없는 키) 추가 금지.

4. **source URL 은 실데이터 host 와 일치** — mock 의 source 가 실데이터의 host (예: `laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=...`) 패턴을 따라야 함. 임의 URL 금지.

5. **precedents 의 summary 는 실데이터 summary 의 문장 구조 모방** — 실 row 의 summary 가 "법원이 ... 라고 판시하였다" 형태면 mock 도 같은 종결. 길이도 비슷 (1-3 문장).

6. **standard 의 text 는 실 standard text 의 조문 인용 패턴 모방** — "근로기준법 제N조" 의 인용 형식, 조문 발췌 길이.

각 합성 스크립트의 첫 step 은 따라서:
- "Step 0: 실데이터 패턴 분석 — `python3 -c "import json; rows = json.load(open('backend/seed/<자료>.json')); ..."` 같은 oneliner 로 실 row 10건 출력 + 패턴 5가지 메모. **memo 는 합성 스크립트 의 docstring 에 박는다.**"

이 원칙은 시연 임팩트의 핵심: mock 이 실 row 옆에 섞여있어도 구분 안 되는 수준.

---

## Task 0: 작업 시작 환경 정리

**Files:**
- 확인: `git status` 의 unstaged (`backend/src/app/domain/indexer.py`, `backend/src/app/services/assemble.py`, `uv.lock`)
- 확인: 4 sample PDF 의 분석 가능성

- [ ] **Step 1: 현 unstaged 변경분 내용 확인**

```bash
git diff --stat
git diff backend/src/app/domain/indexer.py
git diff backend/src/app/services/assemble.py
git diff uv.lock
```

Expected: 각 파일의 변경 내역 출력. 변경분이 본 plan 의 작업 (indexer.py 의 stat document_text 형식 변경) 과 겹치는지 판단.

- [ ] **Step 2: 변경분 처리 결정 (사용자 확인 필요)**

옵션 A: 별도 커밋 (`fix(indexer): <변경 내용>` 등) → 본 plan 시작 전 commit
옵션 B: stash 보류 → 본 plan 의 해당 task 와 합쳐서 진행
옵션 C: revert → 본 plan 으로 재구현

사용자에게 묻고 결정. **답변 없으면 stash 로 보류 (옵션 B), 본 plan Task 3 에서 합류 시도**.

- [ ] **Step 3: 4 sample PDF 분석 가능성 확인**

```bash
cd backend && uv run python -c "
from pathlib import Path
for n in ['sample-1-normal','sample-2-warn','sample-3-violation','sample-4-live']:
    p = Path(f'seed/sample_pdfs/{n}.pdf')
    print(f'{n}: exists={p.exists()} size={p.stat().st_size if p.exists() else 0}')
"
```

Expected: 4 PDF 전부 exists=True, size > 0.

- [ ] **Step 4: 시작 commit (선택)**

```bash
git status   # working tree clean 확인
```

stash/commit 결정에 따라 working tree clean 또는 stash 보류 상태로 정리 후 Task 1 진입.

---

## Task 1: `DIM_STAT_GUIDE` 모듈 작성

**Files:**
- Create: `backend/src/app/domain/dim_stat_guide.py`
- Test: `backend/tests/domain/test_dim_stat_guide.py`

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/domain/test_dim_stat_guide.py
import pytest
from app.domain.dim_stat_guide import DIM_STAT_GUIDE, get_guide

EXPECTED_DIMS = {
    "wage_weekly_rest", "annual_leave", "contract_period",
    "social_insurance", "severance_pay", "dismissal",
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
}

EXPECTED_NARRATIVE_TYPES = {"distribution", "prevalence", "risk"}


def test_dim_stat_guide_covers_all_10_dims():
    assert set(DIM_STAT_GUIDE.keys()) == EXPECTED_DIMS


def test_each_entry_has_required_fields():
    for dim, entry in DIM_STAT_GUIDE.items():
        assert "primary_key" in entry, dim
        assert "label" in entry, dim
        assert "unit" in entry, dim
        assert "narrative_type" in entry, dim
        assert entry["narrative_type"] in EXPECTED_NARRATIVE_TYPES, dim


def test_get_guide_returns_entry():
    g = get_guide("probation")
    assert g["primary_key"] == "median_days"
    assert g["narrative_type"] == "distribution"


def test_get_guide_unknown_dim_returns_none():
    assert get_guide("nonexistent_dim") is None


def test_specific_dim_mappings():
    assert DIM_STAT_GUIDE["wage_weekly_rest"]["primary_key"] == "hourly_krw"
    assert DIM_STAT_GUIDE["penalty_predetermined"]["narrative_type"] == "risk"
    assert DIM_STAT_GUIDE["non_compete"]["narrative_type"] == "prevalence"
    assert DIM_STAT_GUIDE["overtime_premium"]["unit"] == "원"
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

```bash
cd backend && uv run pytest tests/domain/test_dim_stat_guide.py -v
```

Expected: FAIL with ModuleNotFoundError: app.domain.dim_stat_guide

- [ ] **Step 3: 모듈 구현**

```python
# backend/src/app/domain/dim_stat_guide.py
from __future__ import annotations

from typing import TypedDict


class DimStatGuide(TypedDict):
    primary_key: str
    label: str
    unit: str
    narrative_type: str  # "distribution" | "prevalence" | "risk"


DIM_STAT_GUIDE: dict[str, DimStatGuide] = {
    "wage_weekly_rest": {
        "primary_key": "hourly_krw",
        "label": "최저시급",
        "unit": "원",
        "narrative_type": "distribution",
    },
    "annual_leave": {
        "primary_key": "avg_used_days",
        "label": "연차 사용일수 평균",
        "unit": "일",
        "narrative_type": "distribution",
    },
    "contract_period": {
        "primary_key": "fixed_term_ratio_pct",
        "label": "기간제 근로자 비율",
        "unit": "%",
        "narrative_type": "prevalence",
    },
    "social_insurance": {
        "primary_key": "workplace_general_thousands",
        "label": "직장가입자 수",
        "unit": "천명",
        "narrative_type": "prevalence",
    },
    "severance_pay": {
        "primary_key": "total_assets_trillion_krw",
        "label": "퇴직연금 적립금",
        "unit": "조원",
        "narrative_type": "prevalence",
    },
    "dismissal": {
        "primary_key": "affected_workers",
        "label": "임금체불 피해 근로자",
        "unit": "명",
        "narrative_type": "risk",
    },
    "probation": {
        "primary_key": "median_days",
        "label": "수습기간 중앙값",
        "unit": "일",
        "narrative_type": "distribution",
    },
    "penalty_predetermined": {
        "primary_key": "nullified_pct",
        "label": "법원 무효 판정률",
        "unit": "%",
        "narrative_type": "risk",
    },
    "non_compete": {
        "primary_key": "agreement_pct",
        "label": "경업금지 약정 채택률",
        "unit": "%",
        "narrative_type": "prevalence",
    },
    "overtime_premium": {
        "primary_key": "hourly_krw",
        "label": "연장근로 평균 시급",
        "unit": "원",
        "narrative_type": "distribution",
    },
}


def get_guide(dim: str) -> DimStatGuide | None:
    return DIM_STAT_GUIDE.get(dim)
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/domain/test_dim_stat_guide.py -v
```

Expected: 5 passed

- [ ] **Step 5: lint·type**

```bash
cd backend && uv run ruff check src/app/domain/dim_stat_guide.py && uv run mypy --strict src/app/domain/dim_stat_guide.py
```

Expected: All checks passed / Success

- [ ] **Step 6: commit**

```bash
git add backend/src/app/domain/dim_stat_guide.py backend/tests/domain/test_dim_stat_guide.py
git commit -m "feat(domain): DIM_STAT_GUIDE 10 dim 매핑 모듈 (narrative_type 3종)"
```

---

## Task 2: indexer.py stat document_text 에 primary_key 노출

**Files:**
- Modify: `backend/src/app/domain/indexer.py:89-110` (`index_stats_to_chroma`)
- Test: `backend/tests/domain/test_indexer_stat_doctext.py` (신규)

**Context:** 현재 stat document_text 는 `f"{r.dimension_key} {r.value} {r.industry or '전체'} ({r.year})"` 형식. LLM 이 어떤 키가 primary 인지 모름. primary_key + 그 값을 명시적으로 prompt 친화 형식으로 박는다.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/domain/test_indexer_stat_doctext.py
from __future__ import annotations

from app.domain.indexer import _format_stat_document_text
from app.domain.seed_schemas import StatSeed


def test_doc_text_contains_primary_key_label_and_value():
    row = StatSeed(
        id="stat-fixed_term_ratio-2024",
        dimension_key="contract_period",
        industry="전산업",
        year=2024,
        value={"total_workers": 15979175, "fixed_term_workers": 1878085, "fixed_term_ratio_pct": 11.8},
        source="https://example.go.kr/x",
    )
    text = _format_stat_document_text(row)
    assert "contract_period" in text
    assert "기간제 근로자 비율" in text
    assert "11.8" in text
    assert "%" in text


def test_doc_text_fallback_when_primary_key_missing():
    row = StatSeed(
        id="stat-x-2024",
        dimension_key="contract_period",
        industry="전산업",
        year=2024,
        value={"total_workers": 15979175},
        source="https://example.go.kr/x",
    )
    text = _format_stat_document_text(row)
    assert "통계 자료 부족" in text or "primary_key 없음" in text


def test_doc_text_unknown_dim_falls_back_to_legacy_format():
    row = StatSeed(
        id="stat-unknown-2024",
        dimension_key="unknown_dim",
        industry="전산업",
        year=2024,
        value={"x": 1},
        source="https://example.go.kr/x",
    )
    text = _format_stat_document_text(row)
    assert "unknown_dim" in text
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/domain/test_indexer_stat_doctext.py -v
```

Expected: FAIL with ImportError: cannot import name `_format_stat_document_text`

- [ ] **Step 3: `_format_stat_document_text` 헬퍼 작성**

`backend/src/app/domain/indexer.py` 의 `index_stats_to_chroma` 함수 위에 신규 헬퍼:

```python
# 기존 import 영역에 추가
from app.domain.dim_stat_guide import get_guide

# index_stats_to_chroma 위에 추가
def _format_stat_document_text(r: "StatSeed") -> str:
    guide = get_guide(r.dimension_key)
    industry = r.industry or "전체"
    if guide is None:
        return f"{r.dimension_key} {r.value} {industry} ({r.year})"
    primary_key = guide["primary_key"]
    if primary_key not in r.value:
        return f"{r.dimension_key} 통계 자료 부족 (primary_key={primary_key} 없음) {industry} ({r.year})"
    primary_val = r.value[primary_key]
    return (
        f"{r.dimension_key} | {guide['label']}={primary_val}{guide['unit']} "
        f"| narrative_type={guide['narrative_type']} | {industry} ({r.year})"
    )
```

- [ ] **Step 4: `index_stats_to_chroma` 안에서 사용**

기존 (예시):
```python
documents.append(f"{r.dimension_key} {r.value} {r.industry or '전체'} ({r.year})")
```

변경 후:
```python
documents.append(_format_stat_document_text(r))
```

(현 코드의 정확한 라인은 indexer.py:89-110 안에서 식별. 변경 위치는 stat document_text 생성 라인 한 곳)

- [ ] **Step 5: 테스트 통과**

```bash
cd backend && uv run pytest tests/domain/test_indexer_stat_doctext.py -v
```

Expected: 3 passed

- [ ] **Step 6: 기존 stat indexer 테스트 회귀**

```bash
cd backend && uv run pytest tests/domain/ -v -k "stat or indexer"
```

Expected: 기존 테스트 + 신규 3개 통과. fail 시 indexer 의 다른 호출처 영향 확인.

- [ ] **Step 7: lint·type**

```bash
cd backend && uv run ruff check src/app/domain/indexer.py && uv run mypy --strict src/app/domain/indexer.py
```

- [ ] **Step 8: commit**

```bash
git add backend/src/app/domain/indexer.py backend/tests/domain/test_indexer_stat_doctext.py
git commit -m "feat(indexer): stat document_text 에 primary_key 명시 노출 (DIM_STAT_GUIDE 활용)"
```

---

## Task 3: `_format_cell_prompt` 가이드 주입

**Files:**
- Modify: `backend/src/app/services/multiagent/agent_b.py:67-73`
- Test: `backend/tests/services/multiagent/test_agent_b_prompt.py` (신규)

**Context:** 현재 `_format_cell_prompt` 는 `stats_seed` 를 `document_text` 리스트로 JSON 박음. dim guide 가 없어 LLM 이 어떤 수치를 인용할지 모름. dim_keys 와 매칭되는 dim guide 를 prompt 에 명시 첨부.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_agent_b_prompt.py
from __future__ import annotations

import json

from app.services.multiagent.agent_b import _format_cell_prompt


def test_prompt_includes_dim_guide_for_known_dim():
    cell = {"clause_text": "수습기간 90일", "dimension_keys": ["probation"]}
    context = {"stats": [{"document_text": "probation | 수습기간 중앙값=60일 | narrative_type=distribution | IT (2024)"}], "precedents": []}
    out = _format_cell_prompt(cell, context)
    payload = json.loads(out)
    assert "dim_guides" in payload
    assert "probation" in payload["dim_guides"]
    g = payload["dim_guides"]["probation"]
    assert g["primary_key"] == "median_days"
    assert g["narrative_type"] == "distribution"
    assert g["label"] == "수습기간 중앙값"


def test_prompt_omits_dim_guide_for_unknown_dim():
    cell = {"clause_text": "x", "dimension_keys": ["unknown_dim"]}
    context = {"stats": [], "precedents": []}
    out = _format_cell_prompt(cell, context)
    payload = json.loads(out)
    assert payload.get("dim_guides", {}) == {}


def test_prompt_keeps_existing_fields():
    cell = {"clause_text": "수습 6개월", "dimension_keys": ["probation"]}
    context = {
        "stats": [{"document_text": "stat-doc-1"}],
        "precedents": [{"document_text": "case-doc-1"}],
    }
    out = _format_cell_prompt(cell, context)
    payload = json.loads(out)
    assert payload["cell"]["clause_text"] == "수습 6개월"
    assert payload["stats_seed"] == ["stat-doc-1"]
    assert payload["precedents_seed"] == ["case-doc-1"]
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_prompt.py -v
```

Expected: FAIL (dim_guides key 없음)

- [ ] **Step 3: `_format_cell_prompt` 가이드 주입**

```python
# backend/src/app/services/multiagent/agent_b.py
def _format_cell_prompt(cell: dict[str, Any], context: dict[str, Any]) -> str:
    import json
    from app.domain.dim_stat_guide import get_guide

    dim_guides: dict[str, dict[str, Any]] = {}
    for dim in cell.get("dimension_keys", []):
        g = get_guide(dim)
        if g is not None:
            dim_guides[dim] = dict(g)

    return json.dumps({
        "cell": {"clause_text": cell["clause_text"], "dimension_keys": cell["dimension_keys"]},
        "dim_guides": dim_guides,
        "stats_seed": [s.get("document_text", "") for s in context.get("stats", [])],
        "precedents_seed": [p.get("document_text", "") for p in context.get("precedents", [])],
    }, ensure_ascii=False)
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_prompt.py -v
```

Expected: 3 passed

- [ ] **Step 5: 기존 agent_b 테스트 회귀**

```bash
cd backend && uv run pytest tests/services/multiagent/ -v
```

Expected: 기존 통과 유지 + 신규 3개.

- [ ] **Step 6: commit**

```bash
git add backend/src/app/services/multiagent/agent_b.py backend/tests/services/multiagent/test_agent_b_prompt.py
git commit -m "feat(agent_b): _format_cell_prompt 에 dim_guides 주입 (DIM_STAT_GUIDE 활용)"
```

---

## Task 4: `SYSTEM_PROMPT_B` narrative_type 룰 보강

**Files:**
- Modify: `backend/src/app/services/multiagent/agent_b.py:12-19` (`SYSTEM_PROMPT_B`)
- Test: `backend/tests/services/multiagent/test_agent_b_system_prompt.py` (신규)

**Context:** 현 system prompt 는 "sample_match_pct 는 그대로 인용" 만 있고 narrative_type 분기 없음. LLM 이 placeholder X% 남기는 원인 중 하나. narrative_type 별 표현 형식 룰을 박는다.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_agent_b_system_prompt.py
from app.services.multiagent.agent_b import SYSTEM_PROMPT_B


def test_system_prompt_mentions_narrative_types():
    assert "distribution" in SYSTEM_PROMPT_B
    assert "prevalence" in SYSTEM_PROMPT_B
    assert "risk" in SYSTEM_PROMPT_B


def test_system_prompt_forbids_placeholder():
    assert "X%" in SYSTEM_PROMPT_B  # 룰에 X% 금지 명시
    assert "placeholder" in SYSTEM_PROMPT_B or "그대로" in SYSTEM_PROMPT_B


def test_system_prompt_fallback_text():
    assert "통계 자료 부족" in SYSTEM_PROMPT_B
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_system_prompt.py -v
```

Expected: FAIL (현 system prompt 에 위 토큰 부재)

- [ ] **Step 3: `SYSTEM_PROMPT_B` 갱신**

```python
SYSTEM_PROMPT_B = (
    "당신은 한국 근로계약서 조항을 *실무 통계 + 판례* 시각에서 분석하는 도우미입니다.\n"
    "- 위법 / 무효 / 처벌 / 불법 단어 사용 금지.\n"
    "- 통계 수치 (sample_size, sample_match_pct) 는 prompt 또는 tool 결과 그대로 인용.\n"
    "- placeholder (예: X%, N건, ?% 등) 절대 금지. 인용할 수치가 없으면 sample_match_pct=0 + diff_text='통계 자료 부족' 으로 반환.\n"
    "- dim_guides 의 narrative_type 에 따라 서술 각도를 분기:\n"
    "  * distribution → 사용자 계약 수치 vs 시장 분포 (예: '시장 중앙값 60일 대비 30일 길음')\n"
    "  * prevalence  → 조항의 보편/예외 (예: '전체 근로자의 11.8% 만 이 조항을 채택')\n"
    "  * risk        → 조항이 만든 위험 (예: '위약금 약정의 78.5% 가 법원에서 무효')\n"
    "- cited_cases 의 case_no 는 fixture 에 있는 값만 사용. 추측 금지.\n"
    "- rationale 은 150자 이내로 간결하게.\n"
    "- cited_cases 는 최대 3건.\n"
)
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_system_prompt.py -v
```

Expected: 3 passed

- [ ] **Step 5: commit**

```bash
git add backend/src/app/services/multiagent/agent_b.py backend/tests/services/multiagent/test_agent_b_system_prompt.py
git commit -m "feat(agent_b): SYSTEM_PROMPT_B 에 narrative_type 분기 룰 + placeholder 금지 명시"
```

---

## Task 5: `lookup_statistics` 도구 결과에 가이드 첨부

**Files:**
- Modify: `backend/src/app/services/multiagent/agent_b.py:81-88` (`lookup_statistics`)
- Test: `backend/tests/services/multiagent/test_agent_b_lookup_stats.py` (신규)

**Context:** `lookup_statistics` 도구가 raw `document_text` 를 join 만 함. document_text 는 Task 2 에서 이미 가이드 노출 형식이지만, 도구 결과 헤더에 한 번 더 dim guide 안내 텍스트를 박아 LLM 이 narrative_type 을 놓치지 않게 한다.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_agent_b_lookup_stats.py
from __future__ import annotations

import pytest

from app.services.multiagent.agent_b import _build_tool_registry


@pytest.mark.asyncio
async def test_lookup_statistics_includes_guide_header():
    context = {
        "stats": [{"document_text": "probation | 수습기간 중앙값=60일 | narrative_type=distribution | IT (2024)"}],
        "precedents": [],
        "dimension_keys_focus": ["probation"],
    }
    registry = _build_tool_registry(context, chroma=None)
    out = await registry["lookup_statistics"]("수습기간", 3)
    assert "narrative_type" in out
    assert "distribution" in out
    assert "수습기간 중앙값" in out
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_lookup_stats.py -v
```

Expected: FAIL (guide header 없음)

- [ ] **Step 3: `lookup_statistics` 변경**

`agent_b.py` 의 `_build_tool_registry` 안 `lookup_statistics` 를 변경:

```python
async def lookup_statistics(query: str, limit: int = 3) -> str:
    from app.domain.dim_stat_guide import get_guide

    seed_docs = [s.get("document_text", "") for s in context.get("stats", [])]
    if chroma is None or chroma.stats is None:
        body = "\n---\n".join(seed_docs)
    else:
        hits = await query_collection(chroma.stats, query, top_k=max(1, min(limit, 5)))
        if not hits:
            body = "\n---\n".join(seed_docs)
        else:
            body = "\n---\n".join(h["document_text"] for h in hits)

    focus_dims = context.get("dimension_keys_focus") or []
    guide_lines: list[str] = []
    for dim in focus_dims:
        g = get_guide(dim)
        if g is not None:
            guide_lines.append(
                f"[dim={dim}] narrative_type={g['narrative_type']} "
                f"primary={g['label']}({g['primary_key']}) 단위={g['unit']}"
            )
    if guide_lines:
        return "[GUIDE]\n" + "\n".join(guide_lines) + "\n[DATA]\n" + body
    return body
```

- [ ] **Step 4: `context["dimension_keys_focus"]` 채우기**

`run_agent_b` 호출 측 (또는 _build_tool_registry 호출 측) 에서 cell 의 dimension_keys 를 context 에 박는다. agent_b.py 안에서 _build_tool_registry 호출은 `run_agent_b` 함수 내. cell 을 알고 있으니 context 복사 후 추가:

```python
# run_agent_b 안에서:
tool_context = {**context, "dimension_keys_focus": cell.get("dimension_keys", [])}
tool_registry = _build_tool_registry(tool_context, chroma)
```

기존 라인 `tool_registry = _build_tool_registry(context, chroma)` 교체.

- [ ] **Step 5: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_lookup_stats.py -v
```

Expected: 1 passed

- [ ] **Step 6: agent_b 기존 회귀**

```bash
cd backend && uv run pytest tests/services/multiagent/ -v
```

Expected: 전체 통과.

- [ ] **Step 7: commit**

```bash
git add backend/src/app/services/multiagent/agent_b.py backend/tests/services/multiagent/test_agent_b_lookup_stats.py
git commit -m "feat(agent_b): lookup_statistics 결과에 dim guide 헤더 첨부 + focus_dims context 주입"
```

---

## Task 6: `verify_seed.py` 9번째 룰 — stat primary_key 보장

**Files:**
- Modify: `scripts/seed_collect/verify_seed.py`
- Test: `backend/tests/scripts/test_verify_seed.py` (확장)

- [ ] **Step 1: failing test 작성 (test_verify_seed.py 에 추가)**

```python
# backend/tests/scripts/test_verify_seed.py 안에 추가
def test_stat_primary_key_rule_rejects_missing_primary_key(tmp_path):
    from scripts.seed_collect.verify_seed import check_stat_primary_key

    rows = [
        {"id": "stat-x-2024", "dimension_key": "contract_period", "industry": "전산업",
         "year": 2024, "value": {"total_workers": 100}, "source": "https://x.go.kr"},
    ]
    # contract_period 의 primary_key 는 fixed_term_ratio_pct → 누락
    errors = check_stat_primary_key(rows)
    assert len(errors) == 1
    assert "fixed_term_ratio_pct" in errors[0]


def test_stat_primary_key_rule_passes_when_present():
    from scripts.seed_collect.verify_seed import check_stat_primary_key

    rows = [
        {"id": "stat-x-2024", "dimension_key": "contract_period", "industry": "전산업",
         "year": 2024, "value": {"fixed_term_ratio_pct": 11.8}, "source": "https://x.go.kr"},
    ]
    errors = check_stat_primary_key(rows)
    assert errors == []


def test_stat_primary_key_rule_skips_unknown_dim():
    from scripts.seed_collect.verify_seed import check_stat_primary_key

    rows = [
        {"id": "stat-x-2024", "dimension_key": "unknown_dim", "industry": "전산업",
         "year": 2024, "value": {"x": 1}, "source": "https://x.go.kr"},
    ]
    errors = check_stat_primary_key(rows)
    assert errors == []  # unknown dim 은 skip
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_verify_seed.py -v -k "primary_key"
```

Expected: FAIL with ImportError: cannot import name `check_stat_primary_key`

- [ ] **Step 3: `check_stat_primary_key` 추가**

`scripts/seed_collect/verify_seed.py` 에 함수 추가:

```python
def check_stat_primary_key(rows: list[dict]) -> list[str]:
    """Rule 9: stat row 는 DIM_STAT_GUIDE[dim].primary_key 를 value 에 포함해야 함."""
    from app.domain.dim_stat_guide import get_guide

    errors: list[str] = []
    for r in rows:
        dim = r.get("dimension_key")
        guide = get_guide(dim) if dim else None
        if guide is None:
            continue  # unknown dim 은 다른 룰에서 처리
        pk = guide["primary_key"]
        value = r.get("value", {})
        if pk not in value:
            errors.append(
                f"id={r.get('id')} dim={dim} 의 primary_key={pk} 가 value 에 없음"
            )
    return errors
```

`run_all_checks` (또는 main 게이트 함수) 에 9번째 룰 호출 추가:

```python
# 기존 8개 룰 호출 다음에:
err9 = check_stat_primary_key(stat_rows)
if err9:
    print(f"Rule 9 (stat primary_key) 위반 {len(err9)}건:")
    for e in err9:
        print(f"  - {e}")
    failed = True
```

(정확한 위치는 verify_seed.py 의 main 함수 구조 확인 후)

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/scripts/test_verify_seed.py -v -k "primary_key"
```

Expected: 3 passed

- [ ] **Step 5: 전수 회귀**

```bash
cd backend && uv run pytest tests/scripts/ -v
```

- [ ] **Step 6: commit**

```bash
git add scripts/seed_collect/verify_seed.py backend/tests/scripts/test_verify_seed.py
git commit -m "feat(verify_seed): 9번째 룰 — stat row 의 primary_key 보장 (DIM_STAT_GUIDE 활용)"
```

---

## Task 7: stat 부재 4 dim mock 합성 스크립트

**Files:**
- Create: `scripts/seed_collect/synth_stats_missing4.py`
- Test: `backend/tests/scripts/test_synth_stats_missing4.py`

**Context:** D3.1 부재 4 dim (`probation` / `penalty_predetermined` / `non_compete` / `overtime_premium`) 을 dim 당 50 row 까지 mock 합성. 결정적 (seed=42), industry 6종 × year 8년 → 48 row + α. spec §5 의 value 형식 사용. source URL 교체.

**Mock 합성 공통 원칙 (위 섹션 참조)**: 실데이터 패턴 모방. Step 0 으로 실데이터 sampling.

- [ ] **Step 0: 실데이터 패턴 분석**

```bash
python3 -c "
import json
rows = json.load(open('backend/seed/stat.json'))
# 가용 6 dim 의 실 row 10건 출력
real = [r for r in rows if not r['id'].startswith('stat-synth-')][:10]
import pprint; pprint.pprint(real)
print('---source hosts---')
print({r['source'].split('/')[2] for r in real})
print('---value keys 분포---')
from collections import Counter
print(Counter(k for r in real for k in r['value'].keys()))
"
```

실 row 의 value 키 빈도·단위·소수 자릿수·source host·year 분포를 메모. 합성 스크립트의 모듈 docstring 에 박는다.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/scripts/test_synth_stats_missing4.py
from __future__ import annotations

from scripts.seed_collect.synth_stats_missing4 import synth_dim, MISSING_DIMS


def test_synth_dim_count():
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        assert len(rows) >= 50, f"{dim}: {len(rows)}"


def test_synth_dim_primary_key_present():
    from app.domain.dim_stat_guide import get_guide
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        pk = get_guide(dim)["primary_key"]
        for r in rows:
            assert pk in r["value"], f"{dim} row {r['id']} 의 value 에 {pk} 없음"


def test_synth_dim_source_url_correct_host():
    expected_hosts = {
        "probation": "moel.go.kr",
        "penalty_predetermined": "scourt.go.kr",
        "non_compete": ("moel.go.kr", "data.go.kr"),  # nlrc.go.kr 회피
        "overtime_premium": "laborstat.moel.go.kr",
    }
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        eh = expected_hosts[dim]
        if isinstance(eh, tuple):
            for r in rows:
                assert any(h in r["source"] for h in eh), f"{dim}: {r['source']}"
        else:
            for r in rows:
                assert eh in r["source"], f"{dim}: {r['source']}"


def test_synth_dim_industry_distribution():
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        industries = {r["industry"] for r in rows}
        assert industries == {"전산업", "IT", "외식", "제조", "도소매", "서비스"}


def test_synth_dim_deterministic():
    rows1 = synth_dim("probation", target=50, seed=42)
    rows2 = synth_dim("probation", target=50, seed=42)
    assert rows1 == rows2
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_synth_stats_missing4.py -v
```

Expected: FAIL (모듈 없음)

- [ ] **Step 3: `synth_stats_missing4.py` 작성**

```python
# scripts/seed_collect/synth_stats_missing4.py
from __future__ import annotations

import random
from typing import Any

from app.domain.dim_stat_guide import get_guide

MISSING_DIMS = ["probation", "penalty_predetermined", "non_compete", "overtime_premium"]

INDUSTRIES = ["전산업", "IT", "외식", "제조", "도소매", "서비스"]
YEARS = list(range(2017, 2026))  # 9년

SOURCE_URLS = {
    "probation": "https://www.moel.go.kr/info/lawinfo/instruction/probation.do",
    "penalty_predetermined": "https://glaw.scourt.go.kr/wsjo/intesrch/sjo010.do",
    "non_compete": "https://www.moel.go.kr/policy/policydata/list.do?bbs_seq=non_compete",
    "overtime_premium": "https://laborstat.moel.go.kr/lsm/bbs/selectBbsList.do?bbsId=overtime",
}


def _value_for(dim: str, industry: str, year: int, rng: random.Random) -> dict[str, Any]:
    if dim == "probation":
        base = {"전산업": 75, "IT": 60, "외식": 90, "제조": 80, "도소매": 85, "서비스": 75}[industry]
        median = base + rng.randint(-10, 10)
        return {
            "median_days": median,
            "p25_days": max(30, median - rng.randint(15, 30)),
            "p75_days": min(180, median + rng.randint(15, 30)),
            "max_days_legal": 90,
        }
    if dim == "penalty_predetermined":
        nullified = round(rng.uniform(60.0, 90.0), 1)
        return {
            "nullified_pct": nullified,
            "total_cases": rng.randint(800, 4500),
            "avg_resolution_days": rng.randint(60, 150),
        }
    if dim == "non_compete":
        adoption = {"IT": 42.8, "제조": 22.7, "도소매": 18.4, "외식": 14.2, "서비스": 20.1, "전산업": 25.0}[industry]
        agreement = round(adoption + rng.uniform(-5.0, 5.0), 1)
        return {
            "agreement_pct": agreement,
            "dispute_pct": round(agreement * rng.uniform(0.2, 0.35), 1),
            "nullified_pct": round(rng.uniform(15.0, 35.0), 1),
        }
    if dim == "overtime_premium":
        base = {"IT": 20580, "전산업": 14430, "제조": 17850, "외식": 14430, "도소매": 15045, "서비스": 13740}[industry]
        # 연도별 인상 반영
        rate = 1.0 + (year - 2017) * 0.025
        hourly = int(base * rate)
        return {
            "hourly_krw": hourly,
            "monthly_209hr_krw": hourly * 209,
            "yoy_change_pct": round(rng.uniform(1.5, 5.0), 1),
        }
    raise ValueError(f"unknown dim: {dim}")


def synth_dim(dim: str, target: int = 50, seed: int = 42) -> list[dict[str, Any]]:
    if dim not in MISSING_DIMS:
        raise ValueError(f"dim {dim} not in MISSING_DIMS")
    assert get_guide(dim) is not None, f"dim {dim} 가 DIM_STAT_GUIDE 에 없음"

    rng = random.Random(f"{seed}:{dim}")
    rows: list[dict[str, Any]] = []
    # industry 6 × year 9 = 54 조합. target 50 보다 큼.
    combinations = [(i, y) for i in INDUSTRIES for y in YEARS]
    rng.shuffle(combinations)
    combinations = combinations[:target]

    for industry, year in combinations:
        rows.append({
            "id": f"stat-synth-{dim}-{industry}-{year}",
            "dimension_key": dim,
            "industry": industry,
            "year": year,
            "value": _value_for(dim, industry, year, rng),
            "source": SOURCE_URLS[dim],
        })
    return rows


def main() -> None:
    """CLI: 4 dim 각 50 row 합성 후 backend/seed/stat.json 에 union."""
    import json
    from pathlib import Path

    path = Path("backend/seed/stat.json")
    rows = json.loads(path.read_text(encoding="utf-8"))
    existing_ids = {r["id"] for r in rows}

    new_rows: list[dict] = []
    for dim in MISSING_DIMS:
        synth = synth_dim(dim, target=50, seed=42)
        for r in synth:
            if r["id"] in existing_ids:
                # in-place 교체
                for i, e in enumerate(rows):
                    if e["id"] == r["id"]:
                        rows[i] = r
                        break
            else:
                rows.append(r)
                new_rows.append(r)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"stat.json: {len(rows)} rows total, {len(new_rows)} newly added")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/scripts/test_synth_stats_missing4.py -v
```

Expected: 5 passed

- [ ] **Step 5: 스크립트 실행**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && uv run python -m scripts.seed_collect.synth_stats_missing4
```

Expected: `stat.json: ~300 rows total, ~170 newly added` (기존 108 + 신규 ~170 = ~280-300)

- [ ] **Step 6: 부재 4 dim 카운트 확인**

```bash
python3 -c "
import json
from collections import Counter
rows = json.load(open('backend/seed/stat.json'))
c = Counter(r['dimension_key'] for r in rows)
for d in ['probation','penalty_predetermined','non_compete','overtime_premium']:
    print(f'{d}: {c[d]}')
"
```

Expected: 4 dim 각 ≥ 50

- [ ] **Step 7: verify_seed 게이트 (부분 — stat 만)**

```bash
cd backend && uv run python -m scripts.seed_collect.verify_seed --only stat
```

(--only 옵션이 없으면 전수 실행)
Expected: 부재 4 dim row 가 9번째 룰 통과 (primary_key 보장)

- [ ] **Step 8: commit**

```bash
git add scripts/seed_collect/synth_stats_missing4.py backend/tests/scripts/test_synth_stats_missing4.py backend/seed/stat.json
git commit -m "feat(seed): stat 부재 4 dim mock 50 row 씩 합성 (총 200, primary_key 보장)"
```

---

## Task 8: stat 가용 6 dim primary_key 보강 + mock 추가

**Files:**
- Create: `scripts/seed_collect/synth_stats_available6.py`
- Test: `backend/tests/scripts/test_synth_stats_available6.py`

**Context:** D3.1 가용 6 dim 의 실데이터는 keep 하되, primary_key 가 없는 row 는 (a) 동등 의미 수치를 primary_key 키로 추가 또는 (b) reject. 그 다음 mock 추가로 dim 당 ~50 row 까지 채움.

**Mock 합성 공통 원칙 (위 섹션 참조)**: 실데이터 패턴 모방. Step 0 으로 실데이터 sampling.

- [ ] **Step 0: 실데이터 패턴 분석**

```bash
python3 -c "
import json
from collections import Counter
rows = json.load(open('backend/seed/stat.json'))
for dim in ['wage_weekly_rest','annual_leave','contract_period','social_insurance','severance_pay','dismissal']:
    real = [r for r in rows if r['dimension_key']==dim and not r['id'].startswith('stat-synth-')]
    print(f'=== {dim}: {len(real)} real ===')
    if real:
        print('  키:', sorted({k for r in real for k in r['value'].keys()}))
        print('  source host:', {r['source'].split('/')[2] for r in real})
        print('  year range:', min(r['year'] for r in real), '-', max(r['year'] for r in real))
"
```

dim 별 실 row 의 value 키·host·year 메모. 합성 스크립트의 `_value_for(dim, ...)` 함수에서 이 키 풀만 사용.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/scripts/test_synth_stats_available6.py
from __future__ import annotations

from scripts.seed_collect.synth_stats_available6 import (
    AVAILABLE_DIMS, augment_real_row, synth_dim,
)


def test_augment_adds_primary_key_when_equivalent_exists():
    # wage_weekly_rest primary_key=hourly_krw. 동등 의미 키 = hourly_minimum_krw
    row = {
        "id": "stat-x", "dimension_key": "wage_weekly_rest", "industry": "전산업", "year": 2024,
        "value": {"hourly_minimum_krw": 9860}, "source": "https://x.go.kr",
    }
    augmented = augment_real_row(row)
    assert augmented["value"]["hourly_krw"] == 9860


def test_augment_keeps_existing_primary_key():
    row = {
        "id": "stat-y", "dimension_key": "wage_weekly_rest", "industry": "전산업", "year": 2024,
        "value": {"hourly_krw": 10320, "extra": 1}, "source": "https://x.go.kr",
    }
    out = augment_real_row(row)
    assert out["value"]["hourly_krw"] == 10320
    assert out["value"]["extra"] == 1


def test_augment_returns_none_when_no_equivalent():
    row = {
        "id": "stat-z", "dimension_key": "wage_weekly_rest", "industry": "전산업", "year": 2024,
        "value": {"unrelated": 42}, "source": "https://x.go.kr",
    }
    assert augment_real_row(row) is None  # reject signal


def test_synth_dim_count_target_50():
    for dim in AVAILABLE_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        assert len(rows) >= 50, f"{dim}: {len(rows)}"


def test_synth_dim_primary_key_present():
    from app.domain.dim_stat_guide import get_guide
    for dim in AVAILABLE_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        pk = get_guide(dim)["primary_key"]
        for r in rows:
            assert pk in r["value"]
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_synth_stats_available6.py -v
```

Expected: FAIL (모듈 없음)

- [ ] **Step 3: `synth_stats_available6.py` 작성**

```python
# scripts/seed_collect/synth_stats_available6.py
from __future__ import annotations

import random
from typing import Any

from app.domain.dim_stat_guide import get_guide

AVAILABLE_DIMS = [
    "wage_weekly_rest", "annual_leave", "contract_period",
    "social_insurance", "severance_pay", "dismissal",
]

INDUSTRIES = ["전산업", "IT", "외식", "제조", "도소매", "서비스"]
YEARS = list(range(2017, 2026))

# dim 별 동등 의미 키 (primary_key 누락 시 fallback 매핑)
EQUIVALENT_KEYS: dict[str, list[str]] = {
    "hourly_krw": ["hourly_minimum_krw", "minimum_wage_krw", "hourly_pay_krw"],
    "avg_used_days": ["used_days", "annual_leave_used_avg"],
    "fixed_term_ratio_pct": ["fixed_term_pct", "non_regular_pct"],
    "workplace_general_thousands": ["workplace_total_thousands", "subscribers_thousands"],
    "total_assets_trillion_krw": ["retirement_assets_trillion", "pension_assets_trillion_krw"],
    "affected_workers": ["arrears_workers", "victim_workers"],
}

SOURCE_URLS = {
    "wage_weekly_rest": "https://www.minimumwage.go.kr/minWage/policy/decisionMain.do",
    "annual_leave": "https://www.mcst.go.kr/kor/s_policy/dept/deptView.jsp?pSeq=2061",
    "contract_period": "https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do",
    "social_insurance": "https://www.nhis.or.kr/announce/wbhaec11401m01.do",
    "severance_pay": "https://www.fss.or.kr/fss/lifeplan/statsSvings/list.do",
    "dismissal": "https://labor.moel.go.kr/arrstat/arrstat_list.do",
}


def augment_real_row(row: dict[str, Any]) -> dict[str, Any] | None:
    """primary_key 가 없으면 동등 의미 키에서 복사. 동등도 없으면 None 반환 (reject signal)."""
    dim = row["dimension_key"]
    guide = get_guide(dim)
    if guide is None:
        return row  # unknown dim 은 패스
    pk = guide["primary_key"]
    value = row["value"]
    if pk in value:
        return row
    for alt in EQUIVALENT_KEYS.get(pk, []):
        if alt in value:
            new_value = dict(value)
            new_value[pk] = value[alt]
            return {**row, "value": new_value}
    return None


def _value_for(dim: str, industry: str, year: int, rng: random.Random) -> dict[str, Any]:
    if dim == "wage_weekly_rest":
        base_2017 = 6470
        rate = 1.0 + (year - 2017) * 0.045
        hourly = int(base_2017 * rate)
        return {"hourly_krw": hourly, "monthly_209hr_krw": hourly * 209}
    if dim == "annual_leave":
        base = {"전산업": 13.1, "IT": 14.0, "외식": 9.5, "제조": 13.5, "도소매": 11.0, "서비스": 12.0}[industry]
        used = round(base + rng.uniform(-1.5, 1.5), 1)
        return {"avg_used_days": used, "autonomy_pct": round(rng.uniform(70.0, 88.0), 1)}
    if dim == "contract_period":
        base = {"전산업": 11.8, "IT": 18.0, "외식": 28.0, "제조": 8.5, "도소매": 22.0, "서비스": 16.0}[industry]
        ratio = round(base + rng.uniform(-2.0, 2.0), 1)
        return {"fixed_term_ratio_pct": ratio, "total_workers": rng.randint(500000, 16000000)}
    if dim == "social_insurance":
        # 천명 단위
        general = rng.randint(20000, 35000)
        return {"workplace_general_thousands": general, "regional_thousands": rng.randint(10000, 18000)}
    if dim == "severance_pay":
        # 조원
        rate = 1.0 + (year - 2017) * 0.13
        assets = round(150 * rate, 1)
        return {"total_assets_trillion_krw": assets, "share_of_private_pension_pct": round(rng.uniform(18.0, 25.0), 1)}
    if dim == "dismissal":
        return {
            "affected_workers": rng.randint(150000, 320000),
            "total_arrears_100m_krw": rng.randint(12000, 25000),
            "resolution_rate_pct": round(rng.uniform(82.0, 93.0), 1),
        }
    raise ValueError(f"unknown dim: {dim}")


def synth_dim(dim: str, target: int = 50, seed: int = 42) -> list[dict[str, Any]]:
    if dim not in AVAILABLE_DIMS:
        raise ValueError(dim)
    rng = random.Random(f"{seed}:{dim}")
    combinations = [(i, y) for i in INDUSTRIES for y in YEARS]
    rng.shuffle(combinations)
    combinations = combinations[:target]

    rows: list[dict[str, Any]] = []
    for industry, year in combinations:
        rows.append({
            "id": f"stat-synth-{dim}-{industry}-{year}",
            "dimension_key": dim,
            "industry": industry,
            "year": year,
            "value": _value_for(dim, industry, year, rng),
            "source": SOURCE_URLS[dim],
        })
    return rows


def main() -> None:
    import json
    from pathlib import Path

    path = Path("backend/seed/stat.json")
    rows = json.loads(path.read_text(encoding="utf-8"))

    # 1) 실데이터 augment
    augmented: list[dict] = []
    rejected: list[str] = []
    for r in rows:
        if r["dimension_key"] not in AVAILABLE_DIMS:
            augmented.append(r)
            continue
        out = augment_real_row(r)
        if out is None:
            rejected.append(r["id"])
        else:
            augmented.append(out)

    # 2) mock 추가
    existing_ids = {r["id"] for r in augmented}
    for dim in AVAILABLE_DIMS:
        synth = synth_dim(dim, target=50, seed=42)
        for r in synth:
            if r["id"] in existing_ids:
                continue
            augmented.append(r)

    path.write_text(json.dumps(augmented, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"stat.json: {len(augmented)} rows, rejected {len(rejected)} (primary_key 누락+동등 부재): {rejected}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/scripts/test_synth_stats_available6.py -v
```

Expected: 5 passed

- [ ] **Step 5: 스크립트 실행**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && uv run python -m scripts.seed_collect.synth_stats_available6
```

Expected: `stat.json: ~480-520 rows, rejected N (primary_key 누락+동등 부재): [...]`

- [ ] **Step 6: 전체 stat 카운트 확인**

```bash
python3 -c "
import json
from collections import Counter
rows = json.load(open('backend/seed/stat.json'))
c = Counter(r['dimension_key'] for r in rows)
total = 0
for d in sorted(c):
    print(f'{d}: {c[d]}')
    total += c[d]
print(f'TOTAL: {total}')
"
```

Expected: 10 dim 각 ≥ 50, TOTAL ≥ 500

- [ ] **Step 7: verify_seed 게이트 (stat)**

```bash
cd backend && uv run python -m scripts.seed_collect.verify_seed
```

Expected: 9 룰 모두 통과. reject row 가 있으면 보고.

- [ ] **Step 8: commit**

```bash
git add scripts/seed_collect/synth_stats_available6.py backend/tests/scripts/test_synth_stats_available6.py backend/seed/stat.json
git commit -m "feat(seed): stat 가용 6 dim primary_key 보강 + mock 보강 (총 ~500 row)"
```

---

## Task 9: precedents mock 합성 (~119 신규)

**Files:**
- Create: `scripts/seed_collect/synth_precedents_mock.py`
- Test: `backend/tests/scripts/test_synth_precedents_mock.py`

**Context:** D3.2. 각 dim ≥ 30 row 목표. 신규 ~119 row. 기존 `case_synth_*` 컨벤션 reuse. summary 는 dim 별 시나리오 풀에서 변형.

**Mock 합성 공통 원칙 (위 섹션 참조)**: 실 판례의 summary 문장 구조·길이·종결 모방.

- [ ] **Step 0: 실 판례 패턴 분석**

```bash
python3 -c "
import json
rows = json.load(open('backend/seed/precedents.json'))
# 실 row (case_synth_ 아닌) 12건
real = [r for r in rows if not r['id'].startswith('case_synth_')][:12]
for r in real:
    print(f\"[{r['court']} {r['decided_at']} {r['case_no']}]\")
    print(f\"  summary: {r['summary'][:200]}\")
    print()
print('---court 분포---')
print({r['court'] for r in real})
print('---case_no 형식 예시---')
print([r['case_no'] for r in real[:8]])
"
```

실 판례의 summary 가 어떤 문장 구조 (예: "법원은 ... 라고 판시하였다", "원고의 청구를 ... 한다")·길이·종결을 쓰는지 메모. 합성 SCENARIOS 풀의 표현이 실 row 와 섞여도 어색하지 않게 작성.

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/scripts/test_synth_precedents_mock.py
from __future__ import annotations

from scripts.seed_collect.synth_precedents_mock import (
    synth_dim, TARGETS, DIMS,
)


def test_synth_dim_meets_target():
    for dim in DIMS:
        rows = synth_dim(dim, count=TARGETS[dim], seed=42)
        assert len(rows) == TARGETS[dim], f"{dim}: {len(rows)} vs target {TARGETS[dim]}"


def test_synth_row_id_format():
    rows = synth_dim("non_compete", count=22, seed=42)
    for r in rows:
        assert r["id"].startswith("case_synth_non_compete_")


def test_synth_row_required_fields():
    rows = synth_dim("dismissal", count=7, seed=42)
    for r in rows:
        for f in ["id", "dimension_key", "court", "decided_at", "case_no", "summary", "source"]:
            assert f in r, f"{r['id']}: missing {f}"


def test_synth_row_source_url_law_go_kr():
    rows = synth_dim("annual_leave", count=19, seed=42)
    for r in rows:
        assert "law.go.kr/LSW/precInfoP.do" in r["source"]


def test_synth_dim_deterministic():
    a = synth_dim("probation", count=8, seed=42)
    b = synth_dim("probation", count=8, seed=42)
    assert a == b
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_synth_precedents_mock.py -v
```

Expected: FAIL (모듈 없음)

- [ ] **Step 3: `synth_precedents_mock.py` 작성**

```python
# scripts/seed_collect/synth_precedents_mock.py
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

DIMS = [
    "annual_leave", "contract_period", "dismissal", "non_compete", "overtime_premium",
    "penalty_predetermined", "probation", "severance_pay", "social_insurance", "wage_weekly_rest",
]

# spec §6A.2 의 신규 mock 수
TARGETS = {
    "annual_leave": 19, "contract_period": 8, "dismissal": 7, "non_compete": 22,
    "overtime_premium": 7, "penalty_predetermined": 14, "probation": 8,
    "severance_pay": 14, "social_insurance": 7, "wage_weekly_rest": 13,
}

COURTS = ["대법원", "서울고등법원", "서울중앙지법", "부산고등법원", "광주지법"]

# dim 별 summary scenario 풀 (각 3개 이상)
SCENARIOS: dict[str, list[str]] = {
    "annual_leave": [
        "사용자가 연차휴가 사용을 거부하여 근로기준법 제60조 위반이 인정된 사례.",
        "연차 미사용 수당 지급 의무 불이행으로 임금체불에 해당한다고 본 사례.",
        "포괄임금제로 연차수당이 사전 포함되었다는 주장을 배척한 사례.",
    ],
    "contract_period": [
        "기간제 근로자의 갱신기대권을 인정하여 부당해고로 본 사례.",
        "2년 초과 사용 시 무기계약 전환 효과를 인정한 사례.",
        "사업의 완료 또는 특정 업무 완성을 이유로 한 기간제 계약의 유효성을 판단한 사례.",
    ],
    "dismissal": [
        "해고예고 없이 즉시해고하여 해고예고수당 지급의무가 발생한 사례.",
        "징계해고의 정당사유 부재로 부당해고로 본 사례.",
        "통상해고 사유의 객관성·합리성을 인정하지 않은 사례.",
    ],
    "non_compete": [
        "경업금지 약정의 기간·지역·대가가 불공정해 약정 무효로 본 사례.",
        "퇴직 후 영업비밀 보호의 필요성이 인정되어 경업금지 의무가 유효하다고 본 사례.",
        "보상조치 없는 경업금지가 헌법상 직업선택의 자유를 과도하게 제한한다고 본 사례.",
    ],
    "overtime_premium": [
        "포괄임금에 연장근로수당이 포함된다는 주장을 배척하고 추가 지급을 명한 사례.",
        "고정 OT 수당의 실제 시간 산정이 불명확하여 무효로 본 사례.",
        "휴일근로와 연장근로의 중복할증을 인정한 사례.",
    ],
    "penalty_predetermined": [
        "근로기준법 제20조 위약 예정 금지에 위반된 손해배상 약정을 무효로 본 사례.",
        "교육비 반환 약정의 실질이 위약금에 해당하여 무효로 본 사례.",
        "최저복무기간 미충족 시 보너스 반환 약정을 위약금으로 보아 무효 처리한 사례.",
    ],
    "probation": [
        "수습기간 중 해고도 사회통념상 상당성이 필요하다고 본 사례.",
        "수습기간 만료 후 본 채용 거부의 정당성을 부정한 사례.",
        "수습근로자에 대한 최저임금 감액 90% 적용의 한계를 판단한 사례.",
    ],
    "severance_pay": [
        "1년 이상 근속 시 퇴직금 지급의무가 발생함을 확인한 사례.",
        "퇴직금 분할 지급 약정을 무효로 본 사례.",
        "계속근로기간 산정에서 수습·휴직 기간 포함 여부를 다룬 사례.",
    ],
    "social_insurance": [
        "사용자가 4대보험 가입 의무를 회피하여 손해배상 책임이 인정된 사례.",
        "고용보험·산재보험 미가입 상태의 산재 발생에 대한 사용자 책임을 인정한 사례.",
        "위장 도급으로 사회보험을 회피한 사용자의 책임을 인정한 사례.",
    ],
    "wage_weekly_rest": [
        "주휴수당 미지급으로 임금체불죄가 성립한 사례.",
        "단시간 근로자의 주휴일 발생 요건을 판단한 사례.",
        "최저임금 위반과 주휴수당 미지급이 결합된 사례.",
    ],
}


def _case_no(rng: random.Random, year: int) -> str:
    suffix_pool = ["다", "나", "구", "도", "두"]
    return f"{year}{rng.choice(suffix_pool)}{rng.randint(1000, 99999)}"


def synth_dim(dim: str, count: int, seed: int = 42) -> list[dict[str, Any]]:
    if dim not in DIMS:
        raise ValueError(dim)
    rng = random.Random(f"{seed}:precedents:{dim}")
    rows: list[dict[str, Any]] = []
    scenarios = SCENARIOS[dim]
    for i in range(count):
        year = rng.randint(2015, 2024)
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        prec_seq = rng.randint(100000, 999999)
        scenario = scenarios[i % len(scenarios)]
        # 동일 dim 안에서 시나리오 미세 변형
        suffix = rng.choice(["", " (확정)", " (파기환송)", " (상고기각)"])
        rows.append({
            "id": f"case_synth_{dim}_{i+1:03d}",
            "dimension_key": dim,
            "court": rng.choice(COURTS),
            "decided_at": f"{year}-{month:02d}-{day:02d}",
            "case_no": _case_no(rng, year),
            "summary": scenario + suffix,
            "source": f"https://www.law.go.kr/LSW/precInfoP.do?precSeq={prec_seq}",
        })
    return rows


def main() -> None:
    path = Path("backend/seed/precedents.json")
    rows = json.loads(path.read_text(encoding="utf-8"))
    existing_ids = {r["id"] for r in rows}
    added = 0
    for dim in DIMS:
        synth = synth_dim(dim, count=TARGETS[dim], seed=42)
        for r in synth:
            if r["id"] in existing_ids:
                # 충돌 시 신규 seq 재배정
                seq = TARGETS[dim] + 1
                while f"case_synth_{dim}_{seq:03d}" in existing_ids:
                    seq += 1
                r["id"] = f"case_synth_{dim}_{seq:03d}"
            rows.append(r)
            existing_ids.add(r["id"])
            added += 1
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"precedents.json: {len(rows)} rows total, {added} added")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/scripts/test_synth_precedents_mock.py -v
```

Expected: 5 passed

- [ ] **Step 5: 스크립트 실행**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && uv run python -m scripts.seed_collect.synth_precedents_mock
```

Expected: `precedents.json: ~300 rows total, 119 added`

- [ ] **Step 6: dim 별 카운트 확인**

```bash
python3 -c "
import json
from collections import Counter
rows = json.load(open('backend/seed/precedents.json'))
c = Counter(r['dimension_key'] for r in rows)
for d in sorted(c):
    assert c[d] >= 30, f'{d} only {c[d]}'
    print(f'{d}: {c[d]}')
"
```

Expected: 모든 dim ≥ 30

- [ ] **Step 7: verify_seed 게이트**

```bash
cd backend && uv run python -m scripts.seed_collect.verify_seed
```

Expected: 9 룰 통과 (URL liveness 도 LSW GET fallback 으로 통과)

- [ ] **Step 8: commit**

```bash
git add scripts/seed_collect/synth_precedents_mock.py backend/tests/scripts/test_synth_precedents_mock.py backend/seed/precedents.json
git commit -m "feat(seed): precedents mock 119 row 합성 (각 dim ≥ 30, 총 ~300)"
```

---

## Task 10: standard mock 합성 (62 신규, 7 contract_type)

**Files:**
- Create: `scripts/seed_collect/synth_standards_mock.py`
- Test: `backend/tests/scripts/test_synth_standards_mock.py`

**Context:** D3.3. contract_type 7종 × ~15 row. 신규 2종 (`labor_minor` / `labor_simple_labor`) 은 근로기준법 조문 직인용. 기존 5종 보강 row 도 추가.

**Mock 합성 공통 원칙 (위 섹션 참조)**: 실 standard text 의 조문 인용 패턴·길이 모방.

먼저 신규 contract_type 2종이 Pydantic schema 의 `ContractTypeLiteral` 에 등록돼있는지 확인 (seed_schemas.py).

- [ ] **Step 0: 실 standard 패턴 분석**

```bash
python3 -c "
import json
rows = json.load(open('backend/seed/standard.json'))
real = [r for r in rows if '-mock-' not in r.get('base_id','')][:10]
for r in real:
    print(f\"[{r['contract_type']} / {r['dimension_key']}] {r['title']}\")
    print(f\"  text: {r['text'][:250]}\")
    print(f\"  source: {r['source']}\")
    print()
"
```

실 standard 의 text 가 "사용자는 근로기준법 제N조에 따라 ..." 패턴인지, 조문 발췌 길이는 어느 정도인지 메모. mock 의 text 도 같은 패턴.

- [ ] **Step 1: ContractTypeLiteral 확인**

```bash
grep -n "ContractTypeLiteral\|labor_minor\|labor_simple_labor" backend/src/app/domain/seed_schemas.py
```

Expected: 두 type 이 모두 Literal 안에 정의됨. 누락 시 spec 의 D3.3 가 schema 정합 필요 — Task 0 에 추가하거나 본 task 안에 schema 추가.

- [ ] **Step 2: failing test 작성**

```python
# backend/tests/scripts/test_synth_standards_mock.py
from __future__ import annotations

from scripts.seed_collect.synth_standards_mock import (
    CONTRACT_TYPES, TARGETS, synth_contract_type,
)


def test_synth_meets_target_per_type():
    for ct in CONTRACT_TYPES:
        rows = synth_contract_type(ct, count=TARGETS[ct], seed=42)
        assert len(rows) == TARGETS[ct], f"{ct}: {len(rows)}"


def test_synth_row_required_fields():
    rows = synth_contract_type("labor_minor", count=15, seed=42)
    for r in rows:
        for f in ["id", "contract_type", "dimension_key", "base_id", "title", "text", "source"]:
            assert f in r, f"{r['id']}: missing {f}"
        assert r["contract_type"] == "labor_minor"


def test_synth_base_id_mock_infix():
    rows = synth_contract_type("labor_simple_labor", count=15, seed=42)
    for r in rows:
        assert "-mock-" in r["base_id"]


def test_synth_source_go_kr():
    rows = synth_contract_type("labor_regular", count=5, seed=42)
    for r in rows:
        assert ".go.kr" in r["source"] or ".or.kr" in r["source"]


def test_synth_deterministic():
    a = synth_contract_type("labor_construction_daily", count=8, seed=42)
    b = synth_contract_type("labor_construction_daily", count=8, seed=42)
    assert a == b
```

- [ ] **Step 3: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_synth_standards_mock.py -v
```

Expected: FAIL (모듈 없음)

- [ ] **Step 4: `synth_standards_mock.py` 작성**

```python
# scripts/seed_collect/synth_standards_mock.py
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

CONTRACT_TYPES = [
    "labor_regular", "labor_fixed_term", "labor_part_time",
    "labor_foreign_worker", "labor_construction_daily",
    "labor_minor", "labor_simple_labor",
]

TARGETS = {
    "labor_regular": 5,
    "labor_fixed_term": 5,
    "labor_part_time": 5,
    "labor_foreign_worker": 9,
    "labor_construction_daily": 8,
    "labor_minor": 15,
    "labor_simple_labor": 15,
}

DIMS = [
    "wage_weekly_rest", "annual_leave", "contract_period", "social_insurance",
    "severance_pay", "dismissal", "probation", "penalty_predetermined",
    "non_compete", "overtime_premium",
]

SOURCE_URLS = {
    "labor_regular": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=labor_regular",
    "labor_fixed_term": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=labor_fixed_term",
    "labor_part_time": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=labor_part_time",
    "labor_foreign_worker": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=foreign",
    "labor_construction_daily": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=construction",
    "labor_minor": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=minor",
    "labor_simple_labor": "https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=simple_labor",
}

# contract_type × dim 별 조문 발췌 풀
TEXT_POOLS: dict[tuple[str, str], list[str]] = {
    ("labor_minor", "wage_weekly_rest"): [
        "사용자는 18세 미만인 자에 대하여 최저임금법 제5조에 따른 최저임금을 지급한다.",
        "근로기준법 제64조에 따라 15세 미만은 원칙적으로 근로자로 사용할 수 없다.",
    ],
    ("labor_minor", "annual_leave"): [
        "사용자는 연소근로자에게 근로기준법 제60조에 따른 연차유급휴가를 부여한다.",
    ],
    ("labor_minor", "contract_period"): [
        "연소근로자의 근로계약은 근로기준법 제67조에 따라 친권자·후견인의 동의를 받아 본인이 체결한다.",
    ],
    ("labor_minor", "dismissal"): [
        "친권자·후견인은 근로계약이 미성년자에게 불리하다고 인정하는 경우 해지할 수 있다 (근로기준법 §67②).",
    ],
    ("labor_minor", "overtime_premium"): [
        "사용자는 15세 이상 18세 미만인 자의 근로시간은 1일 7시간, 1주 35시간을 초과하지 못한다 (근로기준법 §69).",
    ],
    ("labor_minor", "probation"): [
        "수습기간이 있는 경우에도 연소근로자의 근로조건은 본 채용 근로조건과 동일하게 명시한다.",
    ],
    ("labor_minor", "severance_pay"): [
        "1년 이상 계속근로한 연소근로자에게도 근로자퇴직급여 보장법에 따른 퇴직급여가 지급된다.",
    ],
    ("labor_minor", "social_insurance"): [
        "연소근로자에 대하여도 4대보험(국민연금·건강보험·고용보험·산재보험) 적용이 의무이다.",
    ],
    ("labor_minor", "non_compete"): [
        "연소근로자에 대한 경업금지 약정은 직업선택의 자유 제한 한계 내에서 신중히 적용된다.",
    ],
    ("labor_minor", "penalty_predetermined"): [
        "근로기준법 제20조에 따라 위약금 또는 손해배상액을 미리 정하는 계약은 무효이다 (연소근로자에 동일 적용).",
    ],
    ("labor_simple_labor", "wage_weekly_rest"): [
        "단순노무 종사자에 대해서도 최저임금법 제5조의 최저임금 이상을 시간급으로 지급한다.",
        "1주 소정근로시간이 15시간 이상인 경우 근로기준법 제55조의 주휴수당이 발생한다.",
    ],
    ("labor_simple_labor", "annual_leave"): [
        "근로기준법 제60조에 따라 1년 이상 계속근로 시 15일의 연차유급휴가가 발생한다.",
    ],
    ("labor_simple_labor", "contract_period"): [
        "근로기준법 제17조에 따라 임금·소정근로시간·휴일·연차휴가 등 근로조건은 서면으로 명시한다.",
    ],
    ("labor_simple_labor", "dismissal"): [
        "사용자는 근로기준법 제26조에 따라 30일 전 해고예고 또는 30일분 통상임금 이상의 해고예고수당을 지급한다.",
    ],
    ("labor_simple_labor", "overtime_premium"): [
        "연장·야간·휴일 근로에 대하여 근로기준법 제56조에 따라 통상임금의 50% 이상을 가산 지급한다.",
    ],
    ("labor_simple_labor", "probation"): [
        "수습기간이 있는 경우 그 기간을 본 계약에 명시하고 근로조건을 동일 수준으로 보장한다.",
    ],
    ("labor_simple_labor", "severance_pay"): [
        "1년 이상 계속근로한 단순노무 종사자에게 근로자퇴직급여 보장법에 따른 퇴직급여를 지급한다.",
    ],
    ("labor_simple_labor", "social_insurance"): [
        "사용자는 단순노무 종사자에 대해서도 4대보험 적용을 의무로 한다 (월 60시간 미만 단시간 예외 별도).",
    ],
    ("labor_simple_labor", "non_compete"): [
        "단순노무 근로자에 대한 경업금지 약정은 영업비밀 보호 필요성이 인정되는 범위에서 제한적으로 유효하다.",
    ],
    ("labor_simple_labor", "penalty_predetermined"): [
        "근로기준법 제20조에 따라 단순노무 근로자에 대해서도 위약금·손해배상 예정 약정은 무효이다.",
    ],
}

GENERIC_TEXT = {
    "wage_weekly_rest": "사용자는 근로기준법 제55조의 주휴일 및 최저임금법에 따른 시간급을 보장한다.",
    "annual_leave": "근로기준법 제60조에 따라 1년 이상 계속근로 시 15일의 연차유급휴가가 발생한다.",
    "contract_period": "근로계약의 기간은 본 계약서에 명시하며, 기간제 및 단시간근로자 보호 등에 관한 법률을 따른다.",
    "social_insurance": "사용자는 4대보험(국민연금·건강보험·고용보험·산재보험) 가입 의무를 진다.",
    "severance_pay": "1년 이상 계속근로 시 근로자퇴직급여 보장법에 따른 퇴직급여를 지급한다.",
    "dismissal": "사용자는 근로기준법 제26조에 따라 30일 전 해고예고 또는 해고예고수당을 지급한다.",
    "probation": "수습기간을 두는 경우 본 계약에 명시하며 본 채용과 동일한 근로조건을 적용한다.",
    "penalty_predetermined": "근로기준법 제20조에 따라 위약금·손해배상 예정 약정은 무효이다.",
    "non_compete": "경업금지 약정은 기간·지역·대가가 합리적인 범위 내에서만 유효하다.",
    "overtime_premium": "연장·야간·휴일근로에 대하여 근로기준법 제56조의 가산임금을 지급한다.",
}

TITLES = {
    "labor_regular": "정규직 표준근로계약서",
    "labor_fixed_term": "기간제 표준근로계약서",
    "labor_part_time": "단시간 표준근로계약서",
    "labor_foreign_worker": "외국인근로자 표준근로계약서",
    "labor_construction_daily": "건설일용 표준근로계약서",
    "labor_minor": "연소근로자 표준근로계약서",
    "labor_simple_labor": "단순노무 표준근로계약서",
}


def synth_contract_type(ct: str, count: int, seed: int = 42) -> list[dict[str, Any]]:
    if ct not in CONTRACT_TYPES:
        raise ValueError(ct)
    rng = random.Random(f"{seed}:standards:{ct}")
    rows: list[dict[str, Any]] = []
    for i in range(count):
        dim = DIMS[i % len(DIMS)]
        pool = TEXT_POOLS.get((ct, dim), [GENERIC_TEXT[dim]])
        text = pool[i % len(pool)]
        seq = i + 1
        rows.append({
            "id": f"std-{ct}-{dim}-{seq:03d}",
            "contract_type": ct,
            "dimension_key": dim,
            "base_id": f"std-{ct}-mock-{seq:03d}",
            "title": f"{TITLES[ct]} — {dim}",
            "text": text,
            "source": SOURCE_URLS[ct],
        })
    return rows


def main() -> None:
    path = Path("backend/seed/standard.json")
    rows = json.loads(path.read_text(encoding="utf-8"))
    existing = {(r["contract_type"], r["base_id"]) for r in rows}
    added = 0
    for ct in CONTRACT_TYPES:
        synth = synth_contract_type(ct, count=TARGETS[ct], seed=42)
        for r in synth:
            key = (r["contract_type"], r["base_id"])
            if key in existing:
                # base_id seq 증분
                seq = TARGETS[ct] + 1
                while (ct, f"std-{ct}-mock-{seq:03d}") in existing:
                    seq += 1
                r["base_id"] = f"std-{ct}-mock-{seq:03d}"
                r["id"] = f"std-{ct}-{r['dimension_key']}-{seq:03d}"
            rows.append(r)
            existing.add((r["contract_type"], r["base_id"]))
            added += 1
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"standard.json: {len(rows)} rows total, {added} added")


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: ContractTypeLiteral 추가 (필요시)**

Step 1 에서 `labor_minor` / `labor_simple_labor` 가 누락이면 `backend/src/app/domain/seed_schemas.py` 의 `ContractTypeLiteral` 에 추가:

```python
ContractTypeLiteral = Literal[
    "labor_regular",
    "labor_fixed_term",
    "labor_part_time",
    "labor_foreign_worker",
    "labor_construction_daily",
    "labor_minor",
    "labor_simple_labor",
]
```

- [ ] **Step 6: 테스트 통과**

```bash
cd backend && uv run pytest tests/scripts/test_synth_standards_mock.py -v
```

Expected: 5 passed

- [ ] **Step 7: 스크립트 실행**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && uv run python -m scripts.seed_collect.synth_standards_mock
```

Expected: `standard.json: ~105 rows total, 62 added`

- [ ] **Step 8: contract_type 카운트 확인**

```bash
python3 -c "
import json
from collections import Counter
rows = json.load(open('backend/seed/standard.json'))
c = Counter(r['contract_type'] for r in rows)
for k in sorted(c):
    assert c[k] >= 15, f'{k}={c[k]}'
    print(f'{k}: {c[k]}')
"
```

Expected: 7 contract_type 각 ≥ 15

- [ ] **Step 9: verify_seed 게이트**

```bash
cd backend && uv run python -m scripts.seed_collect.verify_seed
```

Expected: 9 룰 통과 (3 자료 전수)

- [ ] **Step 10: commit**

```bash
git add scripts/seed_collect/synth_standards_mock.py backend/tests/scripts/test_synth_standards_mock.py backend/seed/standard.json backend/src/app/domain/seed_schemas.py
git commit -m "feat(seed): standard mock 62 row 합성 (contract_type 7종 × ~15)"
```

---

## Task 11: 인덱스 재빌드 + retrieval dryrun

**Files:**
- Run: `scripts/init-db.sh`
- Run: `backend/scripts/retrieval_dryrun.py`

- [ ] **Step 1: 인덱스 재빌드**

```bash
bash scripts/init-db.sh
```

Expected: alembic migration up-to-date / Chroma 3 collection 재생성 / `data/contract.db` + `data/chroma/` 갱신.

- [ ] **Step 2: count_seed 확인**

```bash
cd backend && uv run python scripts/count_seed.py
```

Expected: dim×자료 매트릭스에서 stat 각 dim ≥ 50 / precedents 각 dim ≥ 30 / standard contract_type 7종 각 ≥ 15.

- [ ] **Step 3: retrieval_dryrun**

```bash
cd backend && uv run python scripts/retrieval_dryrun.py
```

Expected: 
- `standard_hit_rate`: 1.0
- `precedent_hit_rate`: 1.0
- `stat_hit_rate`: 1.0
- `min_hit_rate`: 1.0

미달 시 mock 의 summary/text 표현 분산 부족 가능 → Task 9/10 의 SCENARIOS·TEXT_POOLS 다양화 후 재실행.

- [ ] **Step 4: 실데이터 top-3 비율 확인 (R3 mitigation)**

```bash
cd backend && uv run python scripts/retrieval_dryrun.py --check-real-ratio
```

(옵션 없으면 결과 JSON 에서 top-3 중 `case_synth_` / `stat-synth-` / `-mock-` 포함 row 비율을 수동 점검)

Expected: 각 dim 의 top-3 중 ≥ 1 row 가 비-mock (실데이터). 미달 시 R3 활성 — mock keyword 분산 보강.

- [ ] **Step 5: commit (인덱스 재빌드는 코드 변경 없음)**

만약 retrieval_dryrun.py 가 --check-real-ratio 옵션을 새로 추가했다면:

```bash
git add backend/scripts/retrieval_dryrun.py
git commit -m "feat(retrieval_dryrun): top-3 중 비-mock 실데이터 비율 점검 옵션 추가"
```

옵션 추가 안 했으면 skip.

---

## Task 12: 4 sample PDF 회귀 + 보고

**Files:**
- Run: `backend/scripts/analyze_sample.py` (있으면) 또는 frontend `/analyze` 페이지
- Create: `docs/seed-mock-bingbing-report.md` (회귀 결과)

- [ ] **Step 1: analyze 스크립트 존재 확인**

```bash
ls backend/scripts/analyze_sample.py 2>/dev/null || ls backend/scripts/build_samples.py
```

`analyze_sample.py` 가 없으면 `build_samples.py` 활용 또는 frontend `/analyze` 페이지 사용.

- [ ] **Step 2: 4 PDF 분석 실행**

```bash
# 옵션 A — backend/scripts/build_samples.py (prebake 경로)
cd backend && uv run python scripts/build_samples.py --pdfs sample-1-normal,sample-2-warn,sample-3-violation,sample-4-live
```

또는 frontend dev server 켜고 4 PDF 업로드:
```bash
cd backend && uv run uvicorn app.main:app --reload &
cd frontend && pnpm dev
# 브라우저에서 /analyze 페이지 → 4 PDF 업로드
```

- [ ] **Step 3: 결과 점검**

각 PDF 의 dim 카드별 stat narrative 점검:
- placeholder `X%` `N건` `?%` 등 미존재
- `primary_key` 의 실제 수치 본문에 등장 (예: "11.8%", "60일")
- narrative_type 별 표현 분기 확인:
  - `distribution` dim → "시장 분포 대비 ..." 톤
  - `prevalence` dim → "전체 ... 의 N% 만 ..." 톤
  - `risk` dim → "N% 가 분쟁/체불/무효" 톤

- [ ] **Step 4: 회귀 보고서 작성**

`docs/seed-mock-bingbing-report.md` 신규:

```markdown
# 시드 mock 빵빵 보강 + stat narrative 재설계 회귀

**작업 일시**: 2026-05-15
**spec**: `docs/superpowers/specs/2026-05-15-stat-narrative-redesign-design.md`
**plan**: `docs/superpowers/plans/2026-05-15-stat-narrative-redesign.md`

## 1. 자료 row 수

| 자료 | row | 신규 mock |
|---|---|---|
| precedents.json | <자동 카운트> | +119 |
| stat.json | <자동 카운트> | +<augment+synth 합산> |
| standard.json | <자동 카운트> | +62 |

## 2. dim × stat 매트릭스
<count_seed 출력 첨부>

## 3. 4 PDF 회귀
| PDF | dim 카드 수 | placeholder 0건 | narrative_type 분기 정상 |
|---|---|---|---|
| sample-1-normal | ? | OK / FAIL | OK / FAIL |
| sample-2-warn | ? | OK / FAIL | OK / FAIL |
| sample-3-violation | ? | OK / FAIL | OK / FAIL |
| sample-4-live | ? | OK / FAIL | OK / FAIL |

## 4. retrieval_dryrun
- standard_hit_rate / precedent_hit_rate / stat_hit_rate: <값>
- top-3 중 실데이터 비율: <값>

## 5. 한계·후속
- R2 (LLM 가이드 무시) 발생 여부
- R3 (mock 비중 과다) top-3 중 실데이터 비율 평가
- R4 (`labor_minor`/`labor_simple_labor` 조문 직인용) 시연 임팩트
```

- [ ] **Step 5: 보고서 commit**

```bash
git add docs/seed-mock-bingbing-report.md
git commit -m "docs(seed): mock 빵빵 보강 + stat narrative 재설계 회귀 보고서"
```

- [ ] **Step 6: 최종 push**

```bash
git push origin main
```

(force push 절대 금지. fast-forward push.)

---

## Self-Review (writing-plans 의 한 단계)

**1. Spec coverage:**

| Spec 섹션 | Plan task |
|---|---|
| §3 DIM_STAT_GUIDE | Task 1 |
| §4.1 assemble.py 변경 | **정정** → Task 3 (agent_b.py 의 `_format_cell_prompt`) |
| §4.3 변경 후 형식 | Task 2 (indexer.py document_text) + Task 3 (prompt dim_guides) |
| §4.4 LLM 시스템 지시 룰 | Task 4 (SYSTEM_PROMPT_B) |
| §4.5 Fallback | Task 4 (system prompt 룰) + Task 2 (doc_text fallback) |
| §5 부재 4 dim mock 재작성 | Task 7 |
| §6 가용 6 dim primary_key 보강 | Task 8 |
| §6A precedents mock 보강 | Task 9 |
| §6B standard mock 보강 + 신규 2종 | Task 10 |
| §7.1 verify_seed 9번째 룰 | Task 6 |
| §7.2 단위 테스트 4건 | Task 1/2/3/4 의 테스트가 합산 ≥ 4건 (실제로 더 많음) |
| §7.3 4 PDF 회귀 | Task 12 |
| §8 DoD | Task 7/8/9/10/11/12 합산 |

**2. Placeholder scan:** 없음 — 각 task 의 모든 step 에 실제 코드/명령/예상 출력 포함.

**3. Type consistency:** 
- `DimStatGuide` TypedDict 정의 → 모든 사용처 일관 (Task 1/2/3/5/6)
- `synth_dim` 시그니처 일관 (Task 7/8/9 의 자료별 모듈에서 동일 패턴)
- `MISSING_DIMS` vs `AVAILABLE_DIMS` 분리 명확

**4. 추가 메모:**
- Task 0 의 working tree unstaged 변경분 (indexer.py / assemble.py / uv.lock) 가 Task 2/3 와 충돌 시 사용자 결정 필요. plan 의 Task 0 step 2 가 이를 명시.
- Task 10 의 `ContractTypeLiteral` 누락 시 추가 — schema 정합성 별도 보장.
- Task 12 의 회귀가 실 Upstage API key 의존 — key 없으면 retrieval_dryrun 결과 + 단위 테스트로 대체 (spec §9.1 전제).

---

## Execution Handoff

Plan 완료. 실행 옵션 두 가지:

1. **Subagent-Driven (권장)** — fresh subagent 가 task 별로 실행, 각 task 사이 검토. 빠른 iteration.
2. **Inline Execution** — 본 세션에서 executing-plans 으로 batch 실행, 체크포인트 검토.

어느 쪽으로 진행할지 알려주세요.
