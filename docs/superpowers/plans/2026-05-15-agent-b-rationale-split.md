# Agent B rationale 분리 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Agent B 의 단일 `rationale` 출력을 `stat_rationale` + `precedent_rationale` 두 필드로 분리 — 시장 통계 박스 / 판례 박스 본문의 cross-pollution 해결.

**Architecture:** AnalyzerBOut schema 두 필드로 분리 + SYSTEM_PROMPT_B markdown 분리 룰 + ANALYZER_B_PHASES compose/conclude manual 분리 지시 + JUDGE_PHASES review_b 필드 명세 갱신 + legacy_adapter 분리 매핑. LLM 호출 수 변동 없음 (Agent B 1회 유지).

**Tech Stack:** Python 3.12 + uv + Pydantic v2 + pytest. 한국어 SYSTEM_PROMPT_B (textwrap.dedent + markdown)

---

## Task 0: 환경 정리

**Files:** 확인만

- [ ] **Step 1: working tree clean 확인**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git status -s
```

Expected: auto-generated (`sse_schema.json`, `events.ts`, `uv.lock`) + untracked 외 변경 없음. M 파일 있으면 stash 또는 보고.

- [ ] **Step 2: 캐시 비우기 (호환성 — 옛 schema 의 prebake/cached report Pydantic validation 실패 방지)**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && sqlite3 data/contract.db "DELETE FROM cache_entries; DELETE FROM reports; DELETE FROM jobs;"
sqlite3 data/contract.db "SELECT 'cache:'||(SELECT COUNT(*) FROM cache_entries), 'reports:'||(SELECT COUNT(*) FROM reports);"
```

Expected: `cache:0|reports:0`

---

## Task 1: AnalyzerBOut schema 분리

**Files:**
- Modify: `backend/src/app/services/multiagent/schemas.py:22-27`
- Test: `backend/tests/services/multiagent/test_analyzer_b_schema.py` (신규)

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_analyzer_b_schema.py
import pytest
from pydantic import ValidationError

from app.services.multiagent.schemas import AnalyzerBOut, CaseLawCite


def test_analyzer_b_out_requires_two_rationales():
    out = AnalyzerBOut(
        sample_size=10,
        sample_match_pct=11.8,
        cited_cases=[CaseLawCite(case_no="2024다123", relevance="해고예고 면제 무효")],
        stat_rationale="시장의 11.8% 만 즉시 해지 약정. 시장 분포 하위 군.",
        precedent_rationale="대법원 2024다123 은 해고예고 면제 약정을 무효로 판시.",
    )
    assert out.stat_rationale.startswith("시장")
    assert out.precedent_rationale.startswith("대법원")


def test_analyzer_b_out_rejects_legacy_rationale_field():
    with pytest.raises(ValidationError):
        AnalyzerBOut(
            sample_size=10,
            sample_match_pct=11.8,
            cited_cases=[],
            rationale="legacy 단일 필드",  # extra="forbid" 라 거부
        )


def test_analyzer_b_out_requires_both_rationales():
    with pytest.raises(ValidationError):
        AnalyzerBOut(
            sample_size=10,
            sample_match_pct=11.8,
            cited_cases=[],
            stat_rationale="only stat",
            # precedent_rationale 누락
        )


def test_analyzer_b_out_empty_cited_cases_default():
    out = AnalyzerBOut(
        sample_size=0,
        sample_match_pct=0.0,
        stat_rationale="통계 자료 부족",
        precedent_rationale="관련 판례 없음",
    )
    assert out.cited_cases == []
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_analyzer_b_schema.py -v
```

Expected: FAIL — `rationale` 필드 검증 또는 `stat_rationale` 미정의

- [ ] **Step 3: schema 변경**

`backend/src/app/services/multiagent/schemas.py` 의 `AnalyzerBOut` 변경:

```python
class AnalyzerBOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_size: int
    sample_match_pct: float
    cited_cases: list[CaseLawCite] = Field(default_factory=list)
    stat_rationale: str
    precedent_rationale: str
```

(`rationale: str` 제거, `stat_rationale: str` + `precedent_rationale: str` 추가)

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_analyzer_b_schema.py -v
```

Expected: 4 passed

- [ ] **Step 5: 기존 multiagent 테스트 회귀 (schema 변경 영향 확인)**

```bash
cd backend && uv run pytest tests/services/multiagent/ -q 2>&1 | tail -15
```

Expected: 기존 테스트 중 `rationale=` 사용 케이스 fail. 다음 Task 들에서 갱신.

- [ ] **Step 6: ruff·mypy**

```bash
cd backend && uv run ruff check src/app/services/multiagent/schemas.py tests/services/multiagent/test_analyzer_b_schema.py && uv run mypy --strict src/app/services/multiagent/schemas.py
```

- [ ] **Step 7: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/multiagent/schemas.py backend/tests/services/multiagent/test_analyzer_b_schema.py
git commit -m "feat(multiagent): AnalyzerBOut.rationale 제거 → stat_rationale + precedent_rationale"
```

---

## Task 2: SYSTEM_PROMPT_B markdown 형식 + 분리 룰

**Files:**
- Modify: `backend/src/app/services/multiagent/agent_b.py:12-24`
- Modify: `backend/tests/services/multiagent/test_agent_b_system_prompt.py` (확장)

- [ ] **Step 1: failing test 갱신**

`test_agent_b_system_prompt.py` 의 기존 3 테스트 + 신규 6 테스트로 교체:

```python
# backend/tests/services/multiagent/test_agent_b_system_prompt.py
from app.services.multiagent.agent_b import SYSTEM_PROMPT_B


def test_system_prompt_uses_markdown_headings():
    assert "# Agent B 시스템 프롬프트" in SYSTEM_PROMPT_B
    assert "## 절대 금지" in SYSTEM_PROMPT_B
    assert "## 출력 분리" in SYSTEM_PROMPT_B
    assert "### stat_rationale" in SYSTEM_PROMPT_B
    assert "### precedent_rationale" in SYSTEM_PROMPT_B
    assert "## 자기 검증" in SYSTEM_PROMPT_B


def test_system_prompt_mentions_narrative_types():
    assert "distribution" in SYSTEM_PROMPT_B
    assert "prevalence" in SYSTEM_PROMPT_B
    assert "risk" in SYSTEM_PROMPT_B


def test_system_prompt_forbids_placeholder():
    assert "X%" in SYSTEM_PROMPT_B
    assert "placeholder" in SYSTEM_PROMPT_B


def test_system_prompt_fallback_text():
    assert "통계 자료 부족" in SYSTEM_PROMPT_B


def test_system_prompt_forbids_cross_pollution():
    # stat 에 case_no 금지
    assert "case_no" in SYSTEM_PROMPT_B
    assert "절대 언급 금지" in SYSTEM_PROMPT_B
    # precedent 에 % 금지
    assert "%" in SYSTEM_PROMPT_B


def test_system_prompt_self_verification_rule():
    assert "자기 검증" in SYSTEM_PROMPT_B
    assert "submit 전" in SYSTEM_PROMPT_B or "다시 작성" in SYSTEM_PROMPT_B
```

- [ ] **Step 2: 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_system_prompt.py -v
```

Expected: 일부 fail (markdown heading 없음 등)

- [ ] **Step 3: SYSTEM_PROMPT_B 변경**

`backend/src/app/services/multiagent/agent_b.py` 상단에 `import textwrap` 추가 후 `SYSTEM_PROMPT_B` 교체:

```python
import textwrap

SYSTEM_PROMPT_B = textwrap.dedent("""\
    # Agent B 시스템 프롬프트

    당신은 한국 근로계약서 조항을 **실무 통계 + 판례** 시각에서 분석하는 도우미입니다.

    ## 절대 금지

    - 위법 / 무효 / 처벌 / 불법 단어 사용
    - placeholder (X%, N건, ?% 등). 인용할 수치 없으면 `sample_match_pct=0` + `stat_rationale='통계 자료 부족'`
    - cited_cases 의 case_no 추측·생성 (fixture 값만 사용)

    ## 출력 분리 (핵심)

    `stat_rationale` 와 `precedent_rationale` 은 서로 독립. 같은 내용 복붙 금지.

    ### stat_rationale (통계 시각)

    - 시장 분포·채택률·표본 N 수치 중심
    - `dim_guides` 의 `narrative_type` 에 맞춰 서술 각도 분기:
      - `distribution` → "시장 중앙값 60일 대비 30일 길음"
      - `prevalence`  → "전체 근로자의 11.8% 만 이 조항을 채택"
      - `risk`        → "위약금 약정의 78.5% 가 법원에서 효력 인정 받지 못함"
    - `sample_size`, `sample_match_pct` 는 prompt 또는 tool 결과 그대로 인용
    - case_no / 판결 결론 절대 언급 금지
    - 150자 이내

    ### precedent_rationale (판례 시각)

    - `cited_cases` 의 사건 (법원·case_no·판결 결론) 중심
    - 통계 수치 (%·N=·표본 등) 절대 언급 금지
    - 150자 이내
    - `cited_cases` 최대 3건, fixture 의 case_no 만

    ## 자기 검증 (submit 전)

    - `stat_rationale` 에 case_no 토큰 (`다`, `구합`, `나` 등) 포함 → 다시 작성
    - `precedent_rationale` 에 통계 토큰 (`%`, `N=`, `n=`) 포함 → 다시 작성
    - 두 rationale 의 의미 중복 (60% 이상 같은 내용) → 다시 작성
""")
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_agent_b_system_prompt.py -v
```

Expected: 6 passed

- [ ] **Step 5: ruff·mypy**

```bash
cd backend && uv run ruff check src/app/services/multiagent/agent_b.py tests/services/multiagent/test_agent_b_system_prompt.py && uv run mypy --strict src/app/services/multiagent/agent_b.py
```

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/multiagent/agent_b.py backend/tests/services/multiagent/test_agent_b_system_prompt.py
git commit -m "feat(agent_b): SYSTEM_PROMPT_B markdown 형식 + stat/precedent rationale 분리 룰 + 자기 검증"
```

---

## Task 3: ANALYZER_B_PHASES compose / conclude manual 변경

**Files:**
- Modify: `backend/src/app/services/multiagent/phases.py:81-105`
- Test: `backend/tests/services/multiagent/test_analyzer_b_phases.py` (신규)

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_analyzer_b_phases.py
from app.services.multiagent.phases import ANALYZER_B_PHASES


def _phase(phase_id: str):
    return next(p for p in ANALYZER_B_PHASES if p.id == phase_id)


def test_compose_phase_mentions_two_rationales():
    manual = _phase("compose").manual
    assert "stat_rationale" in manual
    assert "precedent_rationale" in manual
    assert "독립" in manual


def test_compose_phase_forbids_cross_pollution():
    manual = _phase("compose").manual
    assert "case_no, 판결 결론 언급 금지" in manual
    assert "통계 수치 (%, N) 언급 금지" in manual


def test_conclude_phase_lists_two_rationale_args():
    manual = _phase("conclude").manual
    assert "stat_rationale" in manual
    assert "precedent_rationale" in manual
    assert "submit_analyzer_b" in manual
    assert "1회 호출" in manual


def test_conclude_phase_references_self_verification():
    manual = _phase("conclude").manual
    assert "자기 검증" in manual
```

- [ ] **Step 2: 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_analyzer_b_phases.py -v
```

Expected: FAIL (현 manual 은 단일 rationale 만)

- [ ] **Step 3: phases.py 변경**

`backend/src/app/services/multiagent/phases.py` 상단에 `import textwrap` 확인 (없으면 추가). compose / conclude phase 교체:

```python
Phase(
    id="compose",
    label="통계·판례 시각 분리 초안",
    tools=[],
    max_turns=3,
    manual=textwrap.dedent("""\
        이번 phase 목표: 앞 2개 phase 결과를 *두 개의 독립 초안* 으로 분리.

        - stat_rationale 초안 (통계 시각만, 150자 이내):
          * lookup_statistics 결과의 dim 분포·채택률·표본 N
          * '시장의 N%가 ...' / '시장 중앙값 X 대비 ...' / 'N% 분쟁·체불·무효' 같은 표현
          * case_no, 판결 결론 언급 금지
        - precedent_rationale 초안 (판례 시각만, 150자 이내):
          * lookup_case_law 결과의 cited_cases (court, case_no, 판결 요약)
          * '대법원 NNNN다NNN 은 ... 라고 판시' 같은 표현
          * 통계 수치 (%, N) 언급 금지
        - 두 초안은 서로 다른 내용. 같은 문장 복붙 금지.
        - 단정 표현 금지. submit_analyzer_b 호출 금지.
    """),
),
Phase(
    id="conclude",
    label="결론 도출",
    tools=["submit_analyzer_b"],
    max_turns=5,
    manual=textwrap.dedent("""\
        이번 phase 목표: submit_analyzer_b 를 *반드시* 1회 호출.

        - 인자:
          * sample_size (정수)
          * sample_match_pct (실수 0~100)
          * cited_cases (object 배열, 각 원소 = {case_no, relevance}. 최대 3건. 다른 필드 금지)
          * stat_rationale (150자 이내, 통계 시각만)
          * precedent_rationale (150자 이내, 판례 시각만)
        - cited_cases 안에 sample_size 같은 다른 필드 끼워넣기 금지
        - args 를 다른 객체로 wrapping 금지
        - 시스템 프롬프트 의 자기 검증 룰 (case_no 토큰 / 통계 토큰 / 중복) 통과 확인 후 호출
    """),
),
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_analyzer_b_phases.py -v
```

Expected: 4 passed

- [ ] **Step 5: 회귀**

```bash
cd backend && uv run pytest tests/services/multiagent/ -q 2>&1 | tail -10
```

Expected: 기존 test 중 `rationale` 단일 필드 의존 테스트 fail. Task 4-5 에서 해결.

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/multiagent/phases.py backend/tests/services/multiagent/test_analyzer_b_phases.py
git commit -m "feat(phases): ANALYZER_B compose/conclude manual 분리 — 두 rationale 초안 작성 의도"
```

---

## Task 4: JUDGE_PHASES review_b manual 변경

**Files:**
- Modify: `backend/src/app/services/multiagent/phases.py:122-132` (review_b phase)
- Test: `backend/tests/services/multiagent/test_judge_phases_review_b.py` (신규)

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_judge_phases_review_b.py
from app.services.multiagent.phases import JUDGE_PHASES


def test_review_b_manual_lists_two_rationales():
    review_b = next(p for p in JUDGE_PHASES if p.id == "review_b")
    assert "stat_rationale" in review_b.manual
    assert "precedent_rationale" in review_b.manual


def test_review_b_manual_checks_cross_pollution():
    review_b = next(p for p in JUDGE_PHASES if p.id == "review_b")
    assert "cross-pollution" in review_b.manual or "case_no" in review_b.manual
    assert "rewrite" in review_b.manual
```

- [ ] **Step 2: 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_judge_phases_review_b.py -v
```

Expected: FAIL

- [ ] **Step 3: review_b phase 변경**

`backend/src/app/services/multiagent/phases.py` 의 `review_b` phase 교체:

```python
Phase(
    id="review_b",
    label="실무 의견 검토",
    tools=[],
    max_turns=2,
    manual=textwrap.dedent("""\
        이번 phase 목표: Analyzer B 의 출력 (sample_size, sample_match_pct, cited_cases, stat_rationale, precedent_rationale) 을 검토.
        - 통계 수치와 판례가 본문 조항의 dimension 과 일관성 있는지 확인.
        - stat_rationale 에 case_no, precedent_rationale 에 % / N= 같은 cross-pollution 이 있으면 rewrite 권고.
        - submit_judge 호출 금지.
    """),
),
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_judge_phases_review_b.py -v
```

Expected: 2 passed

- [ ] **Step 5: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/multiagent/phases.py backend/tests/services/multiagent/test_judge_phases_review_b.py
git commit -m "feat(phases): JUDGE review_b manual 에 stat/precedent rationale 필드 + cross-pollution 점검"
```

---

## Task 5: legacy_adapter 분리 매핑

**Files:**
- Modify: `backend/src/app/services/multiagent/legacy_adapter.py`
- Test: `backend/tests/services/multiagent/test_legacy_adapter_split.py` (신규)

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/multiagent/test_legacy_adapter_split.py
from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.schemas import (
    AnalyzerAOut, AnalyzerBOut, CaseLawCite, JudgeOut,
)


def _judge():
    return JudgeOut(
        consensus="agree", severity="red",
        summary="요약", recommendation="권고", highlights=[],
    )


def _a():
    return AnalyzerAOut(
        standard_ref="x", standard_quote="y", diff="d", rationale="A rationale",
    )


def _b(*, sample_size=10, cited=None, stat_rationale="시장의 11.8% 만 채택.", precedent_rationale="대법원 2024다123 판시."):
    return AnalyzerBOut(
        sample_size=sample_size,
        sample_match_pct=11.8,
        cited_cases=cited or [CaseLawCite(case_no="2024다123", relevance="해고예고 면제 무효")],
        stat_rationale=stat_rationale,
        precedent_rationale=precedent_rationale,
    )


def test_stat_reason_uses_stat_rationale():
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=_b())
    assert out["comparisons"]["stat"]["reason"] == "시장의 11.8% 만 채택."


def test_precedent_reason_includes_cited_cases_prefix_and_precedent_rationale():
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=_b())
    assert out["comparisons"]["precedent"]["reason"] == "2024다123 - 대법원 2024다123 판시."


def test_stat_relevant_false_when_sample_size_zero():
    b = _b(sample_size=0, cited=[], stat_rationale="통계 자료 부족", precedent_rationale="관련 판례 없음")
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=b)
    assert out["comparisons"]["stat"]["relevant"] is False


def test_precedent_reason_without_cited_falls_back_to_rationale_only():
    b = _b(cited=[], precedent_rationale="판례 시각 본문")
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=b)
    assert out["comparisons"]["precedent"]["reason"] == "판례 시각 본문"
    assert out["comparisons"]["precedent"]["relevant"] is False


def test_stat_and_precedent_reasons_differ():
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=_b())
    assert out["comparisons"]["stat"]["reason"] != out["comparisons"]["precedent"]["reason"]
```

- [ ] **Step 2: 실패 확인**

```bash
cd backend && uv run pytest tests/services/multiagent/test_legacy_adapter_split.py -v
```

Expected: FAIL — 기존 legacy_adapter 가 b_out.rationale 사용

- [ ] **Step 3: legacy_adapter 변경**

`backend/src/app/services/multiagent/legacy_adapter.py` 전체 교체:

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
                "reason": (
                    f"{cited_str} - {b_out.precedent_rationale}"
                    if cited_str
                    else b_out.precedent_rationale
                ),
            },
            "stat": {
                "relevant": b_out.sample_size > 0,
                "diff_text": f"{b_out.sample_match_pct:.0f}% (n={b_out.sample_size})",
                "reason": b_out.stat_rationale,
            },
        },
        "highlights": [h.model_dump() for h in judge_out.highlights],
    }
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/multiagent/test_legacy_adapter_split.py -v
```

Expected: 5 passed

- [ ] **Step 5: ruff·mypy**

```bash
cd backend && uv run ruff check src/app/services/multiagent/legacy_adapter.py tests/services/multiagent/test_legacy_adapter_split.py && uv run mypy --strict src/app/services/multiagent/legacy_adapter.py
```

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/multiagent/legacy_adapter.py backend/tests/services/multiagent/test_legacy_adapter_split.py
git commit -m "feat(legacy_adapter): stat.reason ← stat_rationale / precedent.reason ← precedent_rationale 분리 매핑"
```

---

## Task 6: 기존 테스트 회귀 정리 (rationale → 두 필드)

**Files:**
- Modify: `backend/tests/services/multiagent/test_agent_b_prompt.py` (있는 경우)
- Modify: 기타 multiagent / pipeline 테스트 중 `AnalyzerBOut(rationale=...)` 사용 케이스

- [ ] **Step 1: 영향받는 테스트 식별**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && grep -rln "AnalyzerBOut\|b_out\.rationale\|rationale=" backend/tests/services/multiagent/ backend/tests/services/test_pipeline.py 2>/dev/null | head
```

Expected: 영향받는 파일 리스트 출력

- [ ] **Step 2: 각 파일의 AnalyzerBOut 픽스처 갱신**

각 `AnalyzerBOut(rationale="...")` 호출을 `AnalyzerBOut(stat_rationale="...", precedent_rationale="...")` 로 변경.

기존 `rationale` 텍스트는 두 필드 중 적절한 곳에 배치 (대부분 통합 분석이라 `stat_rationale` 에 통계 부분 / `precedent_rationale` 에 판례 부분으로 분리. 간단히 두 필드 동일 값으로 두어도 schema 통과).

예시 (test_pipeline.py 등):

```python
# 변경 전
AnalyzerBOut(sample_size=10, sample_match_pct=11.8, cited_cases=[], rationale="통합 분석")
# 변경 후
AnalyzerBOut(
    sample_size=10, sample_match_pct=11.8, cited_cases=[],
    stat_rationale="통계 분석", precedent_rationale="판례 분석",
)
```

- [ ] **Step 3: 전체 multiagent + pipeline 테스트 회귀**

```bash
cd backend && uv run pytest tests/services/multiagent/ tests/services/test_pipeline.py tests/services/test_assemble.py -q 2>&1 | tail -10
```

Expected: 전체 통과. fail 시 fail 파일별 추가 갱신.

- [ ] **Step 4: ruff·mypy**

```bash
cd backend && uv run ruff check tests/services/multiagent/ && uv run mypy --strict tests/services/multiagent/
```

- [ ] **Step 5: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/tests/
git commit -m "test(multiagent): AnalyzerBOut(rationale) 픽스처 두 필드 분리로 갱신"
```

---

## Task 7: openapi.json 재생성 (필요 시)

**Files:**
- Modify: `backend/openapi.json` (regenerate)

**Context:** AnalyzerBOut 은 내부 multiagent schema 라 OpenAPI 노출 안 될 가능성. 단 prebake / dump 영향 확인.

- [ ] **Step 1: openapi 재생성 + diff 확인**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && cd backend && uv run python -m app.prebake.openapi_dump
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git diff --stat backend/openapi.json
```

Expected: AnalyzerBOut 은 internal schema 라 openapi.json 변화 없을 수 있음. 변화 있으면 commit.

- [ ] **Step 2: 변화 있으면 commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git diff --quiet backend/openapi.json && echo "no change" || (git add backend/openapi.json && git commit -m "chore(openapi): AnalyzerBOut 분리 반영")
```

Expected: 변화 있으면 commit, 없으면 "no change".

---

## Task 8: 시연 회귀 (4 sample PDF)

**Files:**
- Run: backend + frontend dev server
- Run: `/analyze` 페이지에서 PDF 업로드
- Create: `docs/agent-b-rationale-split-report.md`

- [ ] **Step 1: backend 단위 테스트 전수 회귀**

```bash
cd backend && uv run pytest tests/ -q 2>&1 | tail -10
```

Expected: 전체 통과.

- [ ] **Step 2: backend dev server 재시작 (--reload 자동이지만 안전 차원)**

```bash
lsof -ti:8001 2>/dev/null | xargs -r kill 2>/dev/null
sleep 3
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens/backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload &
sleep 12
curl -s http://localhost:8001/healthz
```

Expected: `{"status":"ok"}`

- [ ] **Step 3: 캐시 비우기**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && sqlite3 data/contract.db "DELETE FROM cache_entries; DELETE FROM reports; DELETE FROM jobs;"
```

- [ ] **Step 4: 사용자가 frontend `/analyze` 에서 PDF 업로드 (예: `backend/seed/sample_pdfs/sample-3-violation.pdf`)**

Expected: 5~15분 분석 (Upstage API 호출 + multiagent LLM 호출). 완료 후 report 페이지 자동 이동.

- [ ] **Step 5: report JSON 직접 추출**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && sqlite3 data/contract.db "SELECT id FROM reports ORDER BY created_at DESC LIMIT 1;"
# 위 id 로:
REPORT_ID=$(sqlite3 data/contract.db "SELECT id FROM reports ORDER BY created_at DESC LIMIT 1;")
curl -s "http://localhost:8001/api/v1/reports/$REPORT_ID" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for c in data['clauses']:
    if c['severity'] not in ('red','amber'):
        continue
    s = c['comparisons']['stat']
    p = c['comparisons']['precedent']
    s_reason = s.get('reason') or ''
    p_reason = p.get('reason') or ''
    print(f\"--- {c['id'][:8]} dim={c['dimension_keys']} sev={c['severity']} ---\")
    print(f'  stat.reason: {s_reason[:120]!r}')
    print(f'  precedent.reason: {p_reason[:120]!r}')
    same = s_reason and (s_reason == p_reason)
    print(f'  same={same}')
"
```

Expected: 각 red/amber clause 의 `stat.reason != precedent.reason`, `same=False`

- [ ] **Step 6: cross-pollution 점검**

```bash
REPORT_ID=$(sqlite3 data/contract.db "SELECT id FROM reports ORDER BY created_at DESC LIMIT 1;")
curl -s "http://localhost:8001/api/v1/reports/$REPORT_ID" | python3 -c "
import json, sys, re
data = json.load(sys.stdin)
case_no_re = re.compile(r'\d{4}[가-힣]+\d+')
stat_tokens_re = re.compile(r'%|N=|n=')
violations = []
for c in data['clauses']:
    if c['severity'] not in ('red','amber'):
        continue
    s_reason = c['comparisons']['stat'].get('reason') or ''
    p_reason = c['comparisons']['precedent'].get('reason') or ''
    if case_no_re.search(s_reason):
        violations.append((c['id'][:8], 'stat 에 case_no'))
    if stat_tokens_re.search(p_reason):
        violations.append((c['id'][:8], 'precedent 에 통계 토큰'))
print('violations:', violations)
print('OK' if not violations else 'FAIL')
"
```

Expected: `violations: []` / `OK`. fail 시 SYSTEM_PROMPT_B 또는 phase manual 추가 조정 필요 — 본 plan §10 R1 mitigation.

- [ ] **Step 7: 회귀 보고서 작성**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && cat > docs/agent-b-rationale-split-report.md <<'EOF'
# Agent B rationale 분리 회귀

**작업 일시**: 2026-05-15
**spec**: docs/superpowers/specs/2026-05-15-agent-b-rationale-split-design.md
**plan**: docs/superpowers/plans/2026-05-15-agent-b-rationale-split.md

## 1. 변경 요약

- AnalyzerBOut.rationale 제거 → stat_rationale + precedent_rationale
- SYSTEM_PROMPT_B markdown 형식 + 분리 룰 + 자기 검증
- ANALYZER_B_PHASES compose/conclude manual 갱신
- JUDGE_PHASES review_b manual cross-pollution 점검 추가
- legacy_adapter 매핑 분리 (stat.reason ← stat_rationale / precedent.reason ← precedent_rationale)
- stat.relevant 룰: sample_size > 0

## 2. 단위 테스트

| 영역 | 결과 |
|---|---|
| test_analyzer_b_schema (신규 4) | PASS |
| test_agent_b_system_prompt (확장 6) | PASS |
| test_analyzer_b_phases (신규 4) | PASS |
| test_judge_phases_review_b (신규 2) | PASS |
| test_legacy_adapter_split (신규 5) | PASS |
| multiagent 전체 회귀 | PASS |
| pipeline 회귀 | PASS |

## 3. 시연 회귀 (4 sample PDF)

- stat.reason ≠ precedent.reason: <건수 / 전체>
- stat 박스에 case_no 토큰 0건: <확인 / 위반 list>
- precedent 박스에 % / N= 토큰 0건: <확인 / 위반 list>

## 4. 한계

- LLM 의 cross-pollution 자기 검증 룰 신뢰도 — 시연 1회 결과 보고 prompt 추가 조정 가능 (R1)
- stat_rationale='통계 자료 부족' fallback — _assemble_stat 의 distribution 합성 path 정상 (R2)
- 옛 prebake/cached report 호환성 — 캐시 비우기로 대응 (R3)
EOF
git add docs/agent-b-rationale-split-report.md
git commit -m "docs(report): Agent B rationale 분리 회귀 보고서"
```

---

## Self-Review

**1. Spec coverage:**

| Spec 섹션 | Plan task |
|---|---|
| §3 AnalyzerBOut schema | Task 1 |
| §4 SYSTEM_PROMPT_B markdown + 분리 룰 | Task 2 |
| §5.1 compose phase | Task 3 |
| §5.2 conclude phase | Task 3 |
| §6 review_b phase | Task 4 |
| §7 legacy_adapter | Task 5 |
| §8 테스트 (기존 갱신 + 신규) | Task 1/2/3/4/5/6 |
| §8.3 시연 회귀 | Task 8 |
| §9 DoD | Task 1-8 합산 |

**2. Placeholder scan:** 없음 — 각 step 에 실제 코드/명령/expected.

**3. Type consistency:**
- `AnalyzerBOut` 의 `stat_rationale` / `precedent_rationale` 필드명 (Task 1) ↔ SYSTEM_PROMPT_B 의 토큰 (Task 2) ↔ phases manual 의 인자 (Task 3) ↔ review_b 의 필드명 (Task 4) ↔ legacy_adapter 의 b_out.stat_rationale (Task 5) 모두 일관
- `sample_size > 0` 룰 (Task 5) ↔ test_stat_relevant_false_when_sample_size_zero (Task 5)
- 한국어 markdown 패턴 일관

**4. Notes:**
- Task 6 (기존 테스트 갱신) 은 영향받는 파일이 다양하므로 step 2 에서 grep 으로 식별 후 일괄 처리
- Task 7 (openapi 재생성) 은 AnalyzerBOut 이 internal schema 라 변화 없을 가능성. 변화 있으면 commit
- Task 8 의 PDF 분석은 사용자 행위 의존 (5~15분). subagent 가 직접 실행 불가, 사용자 트리거 후 결과 검증

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-15-agent-b-rationale-split.md`. Two execution options:**

1. **Subagent-Driven (recommended)** — fresh subagent per task, review between tasks, fast iteration
2. **Inline Execution** — executing-plans 으로 batch 실행 + 체크포인트

어느 쪽으로 진행할지 알려주세요.
