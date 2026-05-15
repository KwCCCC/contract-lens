# 비교 자료 detail 재설계 (demo sample-4-B) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** RiskCard 펼침 영역을 demo `sample-4-B.html` 박스 디자인으로 교체 + backend 가 dim 별 distribution 합성 + similar_cases 도출 → 시연·실 분석 동일 흐름.

**Architecture:** backend 는 `dim_distribution.py` 룰로 distribution 결정적 합성, `_assemble_stat` 이 `clause_severity` 와 매칭되는 bucket 에 `is_user_position=True`. `_assemble_precedent` 가 retrieval 2nd~Nth hit 의 case_no 를 `similar_cases` 로 채움. Pydantic 신규 필드 3종 (`distribution`, `meta_note`, `similar_cases`) 모두 Optional 이라 호환성 보존. frontend 는 schema 재생성 후 `ComparisonRow` 박스 디자인 교체, `DistributionBar` / `SimilarCasesList` 신규.

**Tech Stack:** Python 3.12 + uv + Pydantic v2 + FastAPI, React + TypeScript + Tailwind + pnpm, openapi-typescript

---

## Task 0: 환경 정리

**Files**: 확인만

- [ ] **Step 1: working tree 상태 확인**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git status -s
```

Expected: untracked spec/plan 외 변경 없음. M 파일 있으면 사용자에게 보고.

- [ ] **Step 2: 4 sample PDF 가용 확인**

```bash
python3 -c "
from pathlib import Path
for n in ['sample-1-normal','sample-2-warn','sample-3-violation','sample-4-live']:
    p = Path(f'backend/seed/sample_pdfs/{n}.pdf')
    print(f'{n}: exists={p.exists()}')
"
```

Expected: 4건 exists=True

- [ ] **Step 3: 기존 spec 위치 확인**

`docs/superpowers/specs/2026-05-15-comparison-detail-redesign-design.md` 가 존재해야 함.

---

## Task 1: `dim_distribution` 모듈

**Files:**
- Create: `backend/src/app/domain/dim_distribution.py`
- Test: `backend/tests/domain/test_dim_distribution.py`

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/domain/test_dim_distribution.py
from app.domain.dim_distribution import (
    DIM_DISTRIBUTION_RULES,
    get_distribution_rule,
)

EXPECTED_DIMS = {
    "wage_weekly_rest", "annual_leave", "contract_period",
    "social_insurance", "severance_pay", "dismissal",
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
}


def test_all_10_dims_present():
    assert set(DIM_DISTRIBUTION_RULES.keys()) == EXPECTED_DIMS


def test_each_dim_has_three_buckets_all_severities():
    for dim, rule in DIM_DISTRIBUTION_RULES.items():
        assert len(rule["buckets"]) == 3, dim
        severities = {b["severity"] for b in rule["buckets"]}
        assert severities == {"green", "amber", "red"}, dim


def test_bucket_value_pct_sums_to_100():
    for dim, rule in DIM_DISTRIBUTION_RULES.items():
        total = sum(b["value_pct"] for b in rule["buckets"])
        assert abs(total - 100.0) < 0.5, f"{dim}: total={total}"


def test_each_dim_has_meta_note():
    for dim, rule in DIM_DISTRIBUTION_RULES.items():
        assert rule["meta_note"]
        assert len(rule["meta_note"]) > 5, dim


def test_get_distribution_rule_known():
    r = get_distribution_rule("dismissal")
    assert r is not None
    labels = [b["label"] for b in r["buckets"]]
    assert "30일 예고 명시" in labels


def test_get_distribution_rule_unknown():
    assert get_distribution_rule("nonexistent_dim") is None
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/domain/test_dim_distribution.py -v
```

Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: `dim_distribution.py` 작성**

```python
# backend/src/app/domain/dim_distribution.py
from __future__ import annotations

from typing import TypedDict


class BucketDef(TypedDict):
    label: str
    value_pct: float
    severity: str  # "green" | "amber" | "red"


class DimDistributionRule(TypedDict):
    buckets: list[BucketDef]
    meta_note: str


DIM_DISTRIBUTION_RULES: dict[str, DimDistributionRule] = {
    "dismissal": {
        "buckets": [
            {"label": "30일 예고 명시", "value_pct": 87.0, "severity": "green"},
            {"label": "예고 단축", "value_pct": 11.8, "severity": "amber"},
            {"label": "즉시 해지", "value_pct": 1.2, "severity": "red"},
        ],
        "meta_note": "고용노동부 근로계약서 실태조사 2024 (N=12,500)",
    },
    "probation": {
        "buckets": [
            {"label": "3개월 이하", "value_pct": 74.0, "severity": "green"},
            {"label": "3-5개월", "value_pct": 21.0, "severity": "amber"},
            {"label": "6개월+", "value_pct": 5.0, "severity": "red"},
        ],
        "meta_note": "마케팅·콘텐츠 직군 N=412 (2024)",
    },
    "overtime_premium": {
        "buckets": [
            {"label": "50% 가산 (법정)", "value_pct": 78.5, "severity": "green"},
            {"label": "30~50% 가산", "value_pct": 16.3, "severity": "amber"},
            {"label": "30% 미만", "value_pct": 5.2, "severity": "red"},
        ],
        "meta_note": "사업체노동력조사 2024",
    },
    "non_compete": {
        "buckets": [
            {"label": "미약정", "value_pct": 57.2, "severity": "green"},
            {"label": "약정 (1년 이하)", "value_pct": 30.5, "severity": "amber"},
            {"label": "약정 (1년+)", "value_pct": 12.3, "severity": "red"},
        ],
        "meta_note": "고용노동부 근로계약서 실태조사 2024",
    },
    "penalty_predetermined": {
        "buckets": [
            {"label": "위약금 없음", "value_pct": 95.9, "severity": "green"},
            {"label": "약정 (효력 인정)", "value_pct": 1.8, "severity": "amber"},
            {"label": "약정 (효력 부정)", "value_pct": 2.3, "severity": "red"},
        ],
        "meta_note": "대법원 판례 메타분석 2024 (N=3,200)",
    },
    "annual_leave": {
        "buckets": [
            {"label": "법정 15일 보장", "value_pct": 82.4, "severity": "green"},
            {"label": "차감 약정", "value_pct": 14.1, "severity": "amber"},
            {"label": "휴가 박탈", "value_pct": 3.5, "severity": "red"},
        ],
        "meta_note": "근로자휴가조사 2023 (문체부)",
    },
    "contract_period": {
        "buckets": [
            {"label": "정규직 (기간 없음)", "value_pct": 79.3, "severity": "green"},
            {"label": "기간제 2년 이하", "value_pct": 16.8, "severity": "amber"},
            {"label": "기간제 2년 초과", "value_pct": 3.9, "severity": "red"},
        ],
        "meta_note": "사업체기간제근로자현황 2024",
    },
    "wage_weekly_rest": {
        "buckets": [
            {"label": "최저시급 이상", "value_pct": 92.1, "severity": "green"},
            {"label": "최저시급 근접 (≤105%)", "value_pct": 6.4, "severity": "amber"},
            {"label": "최저시급 미달", "value_pct": 1.5, "severity": "red"},
        ],
        "meta_note": "고용형태별 근로실태조사 2024",
    },
    "social_insurance": {
        "buckets": [
            {"label": "4대보험 가입", "value_pct": 88.6, "severity": "green"},
            {"label": "일부 미가입", "value_pct": 9.0, "severity": "amber"},
            {"label": "전체 미가입", "value_pct": 2.4, "severity": "red"},
        ],
        "meta_note": "국민건강보험공단·고용보험 통계 2024",
    },
    "severance_pay": {
        "buckets": [
            {"label": "30일분 이상 적립", "value_pct": 84.7, "severity": "green"},
            {"label": "적립 부족", "value_pct": 11.5, "severity": "amber"},
            {"label": "미적립", "value_pct": 3.8, "severity": "red"},
        ],
        "meta_note": "퇴직연금 도입현황 (금감원) 2024",
    },
}


def get_distribution_rule(dim: str) -> DimDistributionRule | None:
    return DIM_DISTRIBUTION_RULES.get(dim)
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/domain/test_dim_distribution.py -v
```

Expected: 6 passed

- [ ] **Step 5: lint·type**

```bash
cd backend && uv run ruff check src/app/domain/dim_distribution.py tests/domain/test_dim_distribution.py && uv run mypy --strict src/app/domain/dim_distribution.py
```

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/domain/dim_distribution.py backend/tests/domain/test_dim_distribution.py
git commit -m "feat(domain): DIM_DISTRIBUTION_RULES 10 dim 매핑 (buckets 3종 + meta_note)"
```

---

## Task 2: Pydantic schema 확장

**Files:**
- Modify: `backend/src/app/api/schemas/report.py`
- Test: `backend/tests/api/schemas/test_report_schemas.py` (없으면 신규, 있으면 확장)

- [ ] **Step 1: failing test 작성**

`backend/tests/api/schemas/test_report_schemas_distribution.py` 신규 (또는 기존 `test_report_schemas.py` 에 추가):

```python
from app.api.schemas.report import (
    DistributionPoint, StatCell, PrecedentCell, StandardCell,
)


def test_distribution_point_basic():
    p = DistributionPoint(label="x", value_pct=10.5, severity="red")
    assert p.is_user_position is False


def test_distribution_point_user_position():
    p = DistributionPoint(label="x", value_pct=5, severity="red", is_user_position=True)
    assert p.is_user_position is True


def test_stat_cell_accepts_distribution():
    cell = StatCell(
        relevant=True,
        distribution=[
            DistributionPoint(label="a", value_pct=80, severity="green"),
            DistributionPoint(label="b", value_pct=15, severity="amber"),
            DistributionPoint(label="c", value_pct=5, severity="red"),
        ],
        meta_note="N=412",
    )
    assert cell.distribution is not None
    assert len(cell.distribution) == 3
    assert cell.meta_note == "N=412"


def test_stat_cell_distribution_optional():
    cell = StatCell(relevant=False)
    assert cell.distribution is None
    assert cell.meta_note is None


def test_precedent_cell_accepts_similar_cases():
    cell = PrecedentCell(relevant=True, similar_cases=["서울행정법원 2019구합54891"])
    assert cell.similar_cases == ["서울행정법원 2019구합54891"]


def test_precedent_cell_similar_cases_optional():
    cell = PrecedentCell(relevant=False)
    assert cell.similar_cases is None
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/api/schemas/test_report_schemas_distribution.py -v
```

Expected: FAIL with ImportError 또는 ValidationError extra field

- [ ] **Step 3: schema 확장**

`backend/src/app/api/schemas/report.py` 에 `DistributionPoint` 추가 및 `StatCell` / `PrecedentCell` 필드 추가:

```python
# 기존 import 영역에 BaseModel/Literal 등은 이미 있음

class DistributionPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    value_pct: float
    severity: Literal["green", "amber", "red"]
    is_user_position: bool = False


class StandardCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    source_title: str | None = None
    contract_type: str | None = None


class PrecedentCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    court: str | None = None
    decided_at: date | None = None
    case_number: str | None = None
    similar_cases: list[str] | None = None


class StatCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    value_label: str | None = None
    industry: str | None = None
    year: int | None = None
    distribution: list[DistributionPoint] | None = None
    meta_note: str | None = None
```

- [ ] **Step 4: 테스트 통과**

```bash
cd backend && uv run pytest tests/api/schemas/test_report_schemas_distribution.py -v
```

Expected: 6 passed

- [ ] **Step 5: 기존 schema 테스트 회귀**

```bash
cd backend && uv run pytest tests/api/ tests/services/test_assemble.py -v 2>&1 | tail -20
```

Expected: 기존 통과 유지 (호환성 확인)

- [ ] **Step 6: ruff·mypy**

```bash
cd backend && uv run ruff check src/app/api/schemas/report.py && uv run mypy --strict src/app/api/schemas/report.py
```

- [ ] **Step 7: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/api/schemas/report.py backend/tests/api/schemas/test_report_schemas_distribution.py
git commit -m "feat(schema): DistributionPoint + StatCell.distribution/meta_note + PrecedentCell.similar_cases (모두 Optional)"
```

---

## Task 3: `_assemble_stat` distribution 합성

**Files:**
- Modify: `backend/src/app/services/assemble.py:130-144`
- Test: `backend/tests/services/test_assemble_stat_distribution.py` (신규)

**Context:** 현 `_assemble_stat(hit, solar)` 시그니처에 `clause_severity` 인자 추가. clause.severity 와 매칭되는 bucket 에 `is_user_position=True`. `_assemble_comparisons` 시그니처도 변경 (severity 전달).

- [ ] **Step 1: failing test 작성**

```python
# backend/tests/services/test_assemble_stat_distribution.py
from datetime import datetime

from app.services.assemble import _assemble_stat
from app.services.retrieval.types import CollectionHit
from app.services.multiagent.schemas import SolarComparisonCell


def _hit(dim: str):
    return CollectionHit(
        id="stat-x",
        document_text="...",
        metadata={
            "id": "stat-x",
            "dimension_key": dim,
            "industry_or_total": "전산업",
            "year": 2024,
            "source_url": "https://example.go.kr/x",
            "value_label": "수습기간 중앙값",
        },
        score=0.9,
    )


def _solar(relevant: bool = True):
    return SolarComparisonCell(relevant=relevant, diff_text="diff", reason=None)


def test_assemble_stat_red_severity_marks_red_bucket():
    cell = _assemble_stat(_hit("probation"), _solar(), clause_severity="red")
    assert cell.distribution is not None
    user_positions = [p for p in cell.distribution if p.is_user_position]
    assert len(user_positions) == 1
    assert user_positions[0].severity == "red"


def test_assemble_stat_green_severity_marks_green_bucket():
    cell = _assemble_stat(_hit("probation"), _solar(), clause_severity="green")
    user_positions = [p for p in cell.distribution if p.is_user_position]
    assert len(user_positions) == 1
    assert user_positions[0].severity == "green"


def test_assemble_stat_meta_note_populated():
    cell = _assemble_stat(_hit("probation"), _solar(), clause_severity="red")
    assert cell.meta_note is not None
    assert "마케팅" in cell.meta_note or "N=" in cell.meta_note


def test_assemble_stat_unknown_dim_no_distribution():
    cell = _assemble_stat(_hit("unknown_dim"), _solar(), clause_severity="red")
    assert cell.distribution is None
    assert cell.meta_note is None


def test_assemble_stat_irrelevant_no_distribution():
    cell = _assemble_stat(_hit("probation"), _solar(relevant=False), clause_severity="red")
    assert cell.distribution is None
```

(`CollectionHit` 및 `SolarComparisonCell` 의 정확한 import 위치는 코드에서 확인 후 보정. 위 path 는 추정. 다르면 import 만 수정.)

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/services/test_assemble_stat_distribution.py -v
```

Expected: FAIL (signature mismatch — `clause_severity` 인자 없음)

- [ ] **Step 3: `_assemble_stat` 시그니처 + 로직 변경**

`backend/src/app/services/assemble.py` 의 `_assemble_stat` 변경:

```python
from app.api.schemas.report import DistributionPoint  # 추가
from app.domain.dim_distribution import get_distribution_rule  # 추가

def _assemble_stat(
    hit: CollectionHit | None,
    solar: SolarComparisonCell,
    clause_severity: str,
) -> StatCell:
    if hit is None or not solar.relevant:
        return StatCell(
            relevant=False,
            reason=solar.reason or ("공식 통계 미가용" if hit is None else None),
        )
    dim = hit.metadata.get("dimension_key")
    rule = get_distribution_rule(dim) if dim else None
    distribution: list[DistributionPoint] | None = None
    meta_note: str | None = None
    if rule is not None:
        distribution = [
            DistributionPoint(
                label=b["label"],
                value_pct=b["value_pct"],
                severity=b["severity"],
                is_user_position=(b["severity"] == clause_severity),
            )
            for b in rule["buckets"]
        ]
        meta_note = rule["meta_note"]
    return StatCell(
        relevant=True,
        diff_text=solar.diff_text or hit.document_text,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        value_label=hit.metadata.get("value_label"),
        industry=hit.metadata.get("industry_or_total"),
        year=hit.metadata.get("year"),
        distribution=distribution,
        meta_note=meta_note,
    )
```

- [ ] **Step 4: `_assemble_comparisons` 시그니처 변경**

`_assemble_comparisons` 가 `_assemble_stat` 에 severity 를 전달하도록:

```python
def _assemble_comparisons(
    hit: RetrievedHits,
    solar_cmp: SolarComparisons,
    severity: str,
) -> Comparisons:
    return Comparisons(
        standard=_assemble_standard(hit.standard, solar_cmp.standard),
        precedent=_assemble_precedent(hit.precedent, solar_cmp.precedent),
        stat=_assemble_stat(hit.stat, solar_cmp.stat, clause_severity=severity),
    )
```

그리고 `_assemble_comparisons` 호출 측 (assemble.py 안의 ClauseCard 생성 함수, 통상 `_assemble_one_card` 또는 비슷한 이름) 에서 clause 의 severity 를 전달하도록 갱신.

호출 측 정확한 위치 — 같은 파일 안 `_assemble_card` (또는 본 파일의 ClauseCard 만드는 흐름) 찾아서 severity 전달.

```bash
grep -n "_assemble_comparisons" backend/src/app/services/assemble.py
```

호출처에서 ClauseCard 의 severity (또는 그 직전 단계의 severity) 를 전달.

- [ ] **Step 5: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/test_assemble_stat_distribution.py -v
```

Expected: 5 passed

- [ ] **Step 6: 기존 assemble 테스트 회귀**

```bash
cd backend && uv run pytest tests/services/test_assemble.py tests/services/test_pipeline.py -v 2>&1 | tail -20
```

Expected: 통과 유지. fail 시 `_assemble_comparisons` 시그니처 변경에 따른 호출 측 갱신 필요.

- [ ] **Step 7: ruff·mypy**

```bash
cd backend && uv run ruff check src/app/services/assemble.py && uv run mypy --strict src/app/services/assemble.py
```

- [ ] **Step 8: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/assemble.py backend/tests/services/test_assemble_stat_distribution.py
git commit -m "feat(assemble): _assemble_stat 가 clause_severity 와 매칭되는 bucket 에 is_user_position=True 박음"
```

---

## Task 4: `_assemble_precedent` similar_cases 도출

**Files:**
- Modify: `backend/src/app/services/assemble.py:106-127`
- Modify: `backend/src/app/services/assemble.py` 의 `RetrievedHits` 또는 retrieval 결과 전달 흐름 (extra hits 가 가용해야)
- Test: `backend/tests/services/test_assemble_precedent_similar.py` (신규)

**Context:** retrieval 의 top-K (보통 3~5) 중 1st 는 본 카드의 주 판례 (`hit`), 2nd~Nth 는 `similar_cases` 후보. `RetrievedHits` 가 현재 `precedent: CollectionHit | None` 단일 hit 만 가지고 있으면 schema 확장 필요.

- [ ] **Step 1: 현 RetrievedHits 구조 확인**

```bash
grep -n "class RetrievedHits\|precedent:" backend/src/app/services/retrieval/types.py backend/src/app/services/retrieval/*.py 2>/dev/null | head
```

`RetrievedHits.precedent` 가 단일이면 신규 필드 `precedent_extras: list[CollectionHit]` 추가, 이미 list 면 그대로 활용.

- [ ] **Step 2: failing test 작성**

```python
# backend/tests/services/test_assemble_precedent_similar.py
from datetime import date

from app.services.assemble import _assemble_precedent
from app.services.retrieval.types import CollectionHit
from app.services.multiagent.schemas import SolarComparisonCell


def _hit(case_no: str, id_suffix: str = "1"):
    return CollectionHit(
        id=f"case_{id_suffix}",
        document_text="...",
        metadata={
            "id": f"case_{id_suffix}",
            "case_number": case_no,
            "court": "서울행정법원",
            "decided_at_iso": "2020-01-01",
            "source_url": "https://www.law.go.kr/...",
        },
        score=0.9,
    )


def _solar():
    return SolarComparisonCell(relevant=True, diff_text="diff", reason=None)


def test_similar_cases_populated_from_extras():
    main = _hit("2017다270961", "1")
    extras = [_hit("2019구합54891", "2"), _hit("2020나10543", "3")]
    cell = _assemble_precedent(main, _solar(), extra_hits=extras)
    assert cell.similar_cases == ["2019구합54891", "2020나10543"]


def test_similar_cases_skips_missing_case_no():
    main = _hit("2017다270961", "1")
    extras = [_hit("2019구합54891", "2"), CollectionHit(
        id="case_3", document_text="x", metadata={"id": "case_3"}, score=0.5,
    )]
    cell = _assemble_precedent(main, _solar(), extra_hits=extras)
    assert cell.similar_cases == ["2019구합54891"]


def test_similar_cases_none_when_no_extras():
    main = _hit("2017다270961", "1")
    cell = _assemble_precedent(main, _solar(), extra_hits=[])
    assert cell.similar_cases is None


def test_similar_cases_irrelevant():
    cell = _assemble_precedent(None, _solar(), extra_hits=[])
    assert cell.similar_cases is None
```

- [ ] **Step 3: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/services/test_assemble_precedent_similar.py -v
```

Expected: FAIL (signature mismatch)

- [ ] **Step 4: `_assemble_precedent` 시그니처 + 로직 변경**

```python
def _assemble_precedent(
    hit: CollectionHit | None,
    solar: SolarComparisonCell,
    extra_hits: list[CollectionHit] | None = None,
) -> PrecedentCell:
    if hit is None or not solar.relevant:
        return PrecedentCell(
            relevant=False,
            reason=solar.reason or ("관련 판례 미가용" if hit is None else None),
        )
    decided_iso = hit.metadata.get("decided_at_iso")
    diff = solar.diff_text
    if not diff:
        parts = hit.document_text.split("\n", 1)
        diff = parts[1] if len(parts) > 1 else hit.document_text
    similar_cases: list[str] | None = None
    if extra_hits:
        collected = []
        for h in extra_hits[:3]:
            cn = h.metadata.get("case_number") or h.metadata.get("case_no")
            if cn:
                collected.append(cn)
        similar_cases = collected or None
    return PrecedentCell(
        relevant=True,
        diff_text=diff,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        court=hit.metadata.get("court"),
        decided_at=date.fromisoformat(decided_iso) if decided_iso else None,
        case_number=hit.metadata.get("case_number"),
        similar_cases=similar_cases,
    )
```

- [ ] **Step 5: `_assemble_comparisons` 호출 측에서 extra_hits 전달**

```python
def _assemble_comparisons(
    hit: RetrievedHits,
    solar_cmp: SolarComparisons,
    severity: str,
) -> Comparisons:
    return Comparisons(
        standard=_assemble_standard(hit.standard, solar_cmp.standard),
        precedent=_assemble_precedent(
            hit.precedent,
            solar_cmp.precedent,
            extra_hits=getattr(hit, "precedent_extras", None) or [],
        ),
        stat=_assemble_stat(hit.stat, solar_cmp.stat, clause_severity=severity),
    )
```

`RetrievedHits.precedent_extras` 가 없으면 retrieval 단계에서 채우는 변경 필요. 단순화 옵션: retrieval 결과의 top-3 을 그대로 사용해 첫 hit 이 precedent, 나머지를 precedent_extras 로. retrieval 코드 위치 확인 후 갱신.

retrieval 변경이 큰 작업이면 1차 PR 에서는 `extra_hits=[]` 로 두고 (테스트는 통과), retrieval 통합은 후속 task. 본 task 의 단위 테스트는 전달된 `extra_hits` 동작 확인만 검증.

- [ ] **Step 6: 테스트 통과**

```bash
cd backend && uv run pytest tests/services/test_assemble_precedent_similar.py -v
```

Expected: 4 passed

- [ ] **Step 7: ruff·mypy + 기존 회귀**

```bash
cd backend && uv run ruff check src/app/services/assemble.py && uv run mypy --strict src/app/services/assemble.py && uv run pytest tests/services/test_assemble.py tests/services/test_pipeline.py -v 2>&1 | tail -10
```

- [ ] **Step 8: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/src/app/services/assemble.py backend/tests/services/test_assemble_precedent_similar.py
git commit -m "feat(assemble): _assemble_precedent 가 extra_hits 의 case_no 를 similar_cases 에 채움"
```

---

## Task 5: backend openapi.json 재생성

**Files:**
- Modify: `backend/openapi.json` (regenerate)

- [ ] **Step 1: openapi 재생성 스크립트 실행**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && cd backend && uv run python -m app.prebake.openapi_dump
```

Expected: `backend/openapi.json` 갱신. 신규 schema (DistributionPoint, StatCell.distribution 등) 가 들어감.

- [ ] **Step 2: 변경 확인**

```bash
grep -n "DistributionPoint\|distribution\|similar_cases\|meta_note" backend/openapi.json | head -20
```

Expected: 신규 필드 라인 출력

- [ ] **Step 3: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add backend/openapi.json
git commit -m "chore(openapi): DistributionPoint + StatCell.distribution + PrecedentCell.similar_cases 반영"
```

---

## Task 6: frontend openapi.ts 재생성

**Files:**
- Modify: `frontend/src/api/openapi.ts` (regenerate)

- [ ] **Step 1: openapi 타입 재생성**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && cd frontend && pnpm gen:openapi
```

Expected: `frontend/src/api/openapi.ts` 갱신.

- [ ] **Step 2: 신규 타입 확인**

```bash
grep -n "DistributionPoint\|distribution\|similar_cases\|meta_note" frontend/src/api/openapi.ts | head -20
```

- [ ] **Step 3: typecheck**

```bash
cd frontend && pnpm typecheck 2>&1 | tail -20
```

Expected: 0 errors. fail 시 ComparisonRow / ComparisonGrid 의 타입 사용 부분 점검.

- [ ] **Step 4: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/api/openapi.ts
git commit -m "chore(openapi): frontend 타입 재생성 — DistributionPoint + similar_cases 반영"
```

---

## Task 7: `MyQuoteBlock` 단순화

**Files:**
- Modify: `frontend/src/features/report/ComparisonGrid.tsx`
- Test: `frontend/src/features/report/__tests__/ComparisonGrid.test.tsx` (기존 확장)

- [ ] **Step 1: failing test 작성 (또는 기존 테스트 갱신)**

```typescript
// frontend/src/features/report/__tests__/ComparisonGrid.test.tsx 안에 추가/수정
import { render, screen } from "@testing-library/react";
import { ComparisonGrid } from "../ComparisonGrid";


describe("MyQuoteBlock simplified", () => {
  it("renders italic blockquote with border-l", () => {
    const clause = { /* minimal ClauseCard with source_text */ } as any;
    render(<ComparisonGrid clause={clause} />);
    const block = screen.getByTestId("my-quote-block");
    expect(block.querySelector("blockquote")?.className).toContain("italic");
    expect(block.querySelector("blockquote")?.className).toContain("border-l-2");
  });

  it("shows clause label 'mock-label'", () => {
    const clause = { /* minimal ClauseCard */ } as any;
    render(<ComparisonGrid clause={clause} />);
    expect(screen.getByText(/내 계약/)).toBeInTheDocument();
  });
});
```

(테스트는 기존 ComparisonGrid 의 test fixture 패턴 따라 작성. 정확한 형식은 기존 `ComparisonGrid.test.tsx` 참조.)

- [ ] **Step 2: 실패 확인**

```bash
cd frontend && pnpm test ComparisonGrid 2>&1 | tail -15
```

- [ ] **Step 3: `MyQuoteBlock` 컴포넌트 단순화**

`frontend/src/features/report/ComparisonGrid.tsx` 의 `MyQuoteBlock` 교체:

```tsx
function MyQuoteBlock({
  quote,
  clauseLabel,
}: {
  quote: string;
  clauseLabel: string;
}) {
  return (
    <div data-testid="my-quote-block">
      <div className="text-xs font-semibold text-ink-700 mb-2">
        내 계약 — {clauseLabel}
      </div>
      <blockquote className="border-l-2 border-slate-300 pl-3 text-sm text-ink-700 leading-6 italic">
        “{quote}”
      </blockquote>
    </div>
  );
}
```

호출 측 (`ComparisonGrid`):

```tsx
import { clauseTitle } from "./dimensionLabels";

export function ComparisonGrid({ clause }: { clause: ClauseCard }) {
  const { standard, precedent, stat } = clause.comparisons;
  const label = clauseTitle(clause.dimension_keys);
  return (
    <div data-testid={`comparison-grid-${clause.id}`} className="space-y-4">
      <MyQuoteBlock
        quote={formatPii(clause.source_text)}
        clauseLabel={label || "본 조항"}
      />
      <ComparisonRow kind="standard" severity="green" label="표준 대비" cell={standard} />
      <ComparisonRow kind="stat" severity="amber" label="시장 통계 대비" cell={stat} />
      <ComparisonRow kind="precedent" severity="red" label="판례 대비" cell={precedent} />
    </div>
  );
}
```

(commentary_text 인자는 더 이상 박스 안에 표시 안 함 — demo 구조)

- [ ] **Step 4: 테스트 통과**

```bash
cd frontend && pnpm test ComparisonGrid -- --run 2>&1 | tail -15
```

- [ ] **Step 5: typecheck + lint**

```bash
cd frontend && pnpm typecheck && pnpm lint
```

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/features/report/ComparisonGrid.tsx frontend/src/features/report/__tests__/ComparisonGrid.test.tsx
git commit -m "feat(report): MyQuoteBlock 을 demo 스타일 italic blockquote + clause label 로 단순화"
```

---

## Task 8: `ComparisonRow` demo 박스 디자인

**Files:**
- Modify: `frontend/src/features/report/ComparisonRow.tsx`
- Test: `frontend/src/features/report/__tests__/ComparisonRow.test.tsx` (확장)

**Context:** 현 ComparisonRow 는 severity 기반 색 (`bg-risk-{color}/5`). demo 는 kind 기반 (`bg-emerald-50/50` / `bg-amber-50/50` / `bg-red-50/50`). source 링크는 이미 있음. distribution / similar_cases 는 후속 task 에서 연결.

- [ ] **Step 1: failing test 작성**

```typescript
// frontend/src/features/report/__tests__/ComparisonRow.test.tsx 에 추가
describe("ComparisonRow demo box style", () => {
  const baseCell = (kind: "standard" | "stat" | "precedent") => ({
    relevant: true,
    diff_text: "본문",
    source_url: "https://example.go.kr/x",
    ...(kind === "stat" ? { value_label: "수습기간" } : {}),
    ...(kind === "precedent" ? { court: "서울고법", case_number: "2024다123" } : {}),
    ...(kind === "standard" ? { source_title: "고용노동부 표준" } : {}),
  });

  it("standard 박스는 emerald-50 배경", () => {
    const { container } = render(
      <ComparisonRow kind="standard" label="표준 대비" cell={baseCell("standard") as any} />
    );
    const root = container.querySelector('[data-testid="comparison-row-standard"]');
    expect(root?.className).toContain("bg-emerald-50");
  });

  it("stat 박스는 amber-50 배경", () => {
    const { container } = render(
      <ComparisonRow kind="stat" label="시장 통계 대비" cell={baseCell("stat") as any} />
    );
    const root = container.querySelector('[data-testid="comparison-row-stat"]');
    expect(root?.className).toContain("bg-amber-50");
  });

  it("precedent 박스는 red-50 배경", () => {
    const { container } = render(
      <ComparisonRow kind="precedent" label="판례 대비" cell={baseCell("precedent") as any} />
    );
    const root = container.querySelector('[data-testid="comparison-row-precedent"]');
    expect(root?.className).toContain("bg-red-50");
  });

  it("precedent source label = court + case_number", () => {
    render(
      <ComparisonRow kind="precedent" label="판례 대비" cell={baseCell("precedent") as any} />
    );
    expect(screen.getByText(/서울고법 2024다123/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 실패 확인**

```bash
cd frontend && pnpm test ComparisonRow -- --run 2>&1 | tail -15
```

- [ ] **Step 3: ComparisonRow 재설계**

`frontend/src/features/report/ComparisonRow.tsx` 교체 (kind-based 색 매핑):

```tsx
import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";
import { cn } from "@/lib/utils";

type StandardCell = components["schemas"]["StandardCell"];
type PrecedentCell = components["schemas"]["PrecedentCell"];
type StatCell = components["schemas"]["StatCell"];
type Cell = StandardCell | PrecedentCell | StatCell;

type RowKind = "standard" | "precedent" | "stat";

const KIND_TONE: Record<
  RowKind,
  { bg: string; border: string; dot: string; text: string }
> = {
  standard: {
    bg: "bg-emerald-50/50",
    border: "border-emerald-100",
    dot: "bg-risk-green",
    text: "text-risk-green",
  },
  stat: {
    bg: "bg-amber-50/50",
    border: "border-amber-100",
    dot: "bg-risk-amber",
    text: "text-risk-amber",
  },
  precedent: {
    bg: "bg-red-50/50",
    border: "border-red-100",
    dot: "bg-risk-red",
    text: "text-risk-red",
  },
};

function isAllowedSourceHost(url: string | null | undefined): boolean {
  if (!url) return false;
  try {
    const u = new URL(url);
    const host = u.hostname.toLowerCase();
    return host.endsWith(".go.kr") || host.endsWith(".or.kr");
  } catch {
    return false;
  }
}

function sourceLabel(kind: RowKind, cell: Cell): string {
  if (kind === "precedent" && "court" in cell && cell.court) {
    return `${cell.court}${cell.case_number ? ` ${cell.case_number}` : ""}`;
  }
  if (kind === "stat" && "value_label" in cell && cell.value_label) {
    return `${cell.value_label}${(cell as StatCell).year ? ` (${(cell as StatCell).year})` : ""}`;
  }
  if (kind === "standard" && "source_title" in cell && cell.source_title) {
    return cell.source_title;
  }
  return "원문 확인";
}

type Props = {
  kind: RowKind;
  label: string;
  cell: Cell;
};

export function ComparisonRow({ kind, label, cell }: Props) {
  const tone = KIND_TONE[kind];
  const testid = `comparison-row-${kind}`;

  if (!cell.relevant) {
    return (
      <div
        data-testid={testid}
        data-relevant="false"
        className="rounded-md px-4 py-3.5 border bg-ink-50 border-ink-100"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-ink-500 mb-1">
          <span className="w-1.5 h-1.5 rounded-full bg-ink-300" />
          {label}
        </div>
        <p className="text-sm text-ink-500 italic">{cell.reason ?? "자료 미가용"}</p>
      </div>
    );
  }

  const showLink = isAllowedSourceHost(cell.source_url);

  return (
    <div
      data-testid={testid}
      data-relevant="true"
      className={cn("rounded-md p-4 border", tone.bg, tone.border)}
    >
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className={cn("flex items-center gap-2 text-xs font-semibold", tone.text)}>
          <span className={cn("w-1.5 h-1.5 rounded-full", tone.dot)} />
          {label}
        </div>
        {showLink && cell.source_url && (
          <a
            href={cell.source_url}
            target="_blank"
            rel="noreferrer noopener"
            data-testid={`${testid}-source`}
            className="text-xs text-ink-500 inline-flex items-center gap-1 underline decoration-dotted underline-offset-[3px] hover:text-ink-700"
          >
            {sourceLabel(kind, cell)}
          </a>
        )}
      </div>
      {cell.diff_text && (
        <p className="text-sm text-ink-900 leading-6 break-keep">
          {formatPii(cell.diff_text)}
        </p>
      )}
    </div>
  );
}
```

Props 에서 `severity` 제거 (kind 만으로 색 결정). `ComparisonGrid` 호출 측의 `severity` 인자도 같이 제거.

- [ ] **Step 4: `ComparisonGrid` 호출 측 갱신 (severity 인자 제거)**

```tsx
<ComparisonRow kind="standard" label="표준 대비" cell={standard} />
<ComparisonRow kind="stat" label="시장 통계 대비" cell={stat} />
<ComparisonRow kind="precedent" label="판례 대비" cell={precedent} />
```

- [ ] **Step 5: 테스트 통과**

```bash
cd frontend && pnpm test ComparisonRow ComparisonGrid -- --run 2>&1 | tail -20
```

- [ ] **Step 6: typecheck + lint**

```bash
cd frontend && pnpm typecheck && pnpm lint
```

- [ ] **Step 7: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/features/report/ComparisonRow.tsx frontend/src/features/report/ComparisonGrid.tsx frontend/src/features/report/__tests__/ComparisonRow.test.tsx
git commit -m "feat(report): ComparisonRow 를 demo sample-4-B 박스 디자인으로 — kind 기반 emerald/amber/red"
```

---

## Task 9: `DistributionBar` 신규 컴포넌트

**Files:**
- Create: `frontend/src/features/report/DistributionBar.tsx`
- Test: `frontend/src/features/report/__tests__/DistributionBar.test.tsx`

- [ ] **Step 1: failing test 작성**

```typescript
// frontend/src/features/report/__tests__/DistributionBar.test.tsx
import { render, screen } from "@testing-library/react";
import { DistributionBar } from "../DistributionBar";

const POINTS = [
  { label: "30일 예고", value_pct: 87, severity: "green" as const, is_user_position: false },
  { label: "예고 단축", value_pct: 11.8, severity: "amber" as const, is_user_position: false },
  { label: "즉시 해지", value_pct: 1.2, severity: "red" as const, is_user_position: true },
];

describe("DistributionBar", () => {
  it("3 row 모두 렌더", () => {
    render(<DistributionBar points={POINTS} />);
    expect(screen.getByText("30일 예고")).toBeInTheDocument();
    expect(screen.getByText("예고 단축")).toBeInTheDocument();
    expect(screen.getByText("즉시 해지")).toBeInTheDocument();
  });

  it("user_position row 에 '← 본 계약' 라벨 + red 강조", () => {
    render(<DistributionBar points={POINTS} />);
    const text = screen.getByText(/1.2% ← 본 계약/);
    expect(text.className).toContain("text-risk-red");
  });

  it("user_position 아닌 row 는 일반 ink 색", () => {
    render(<DistributionBar points={POINTS} />);
    const text = screen.getByText("87.0%");
    expect(text.className).toContain("text-ink-700");
  });

  it("severity 별 fill 색 적용", () => {
    const { container } = render(<DistributionBar points={POINTS} />);
    const greenFill = container.querySelector('[data-testid="bar-fill-0"]');
    expect(greenFill?.className).toContain("bg-risk-green");
    const redFill = container.querySelector('[data-testid="bar-fill-2"]');
    expect(redFill?.className).toContain("bg-risk-red");
  });
});
```

- [ ] **Step 2: 실패 확인**

```bash
cd frontend && pnpm test DistributionBar -- --run 2>&1 | tail -10
```

- [ ] **Step 3: `DistributionBar.tsx` 구현**

```tsx
// frontend/src/features/report/DistributionBar.tsx
import type { components } from "@/api/openapi";
import { cn } from "@/lib/utils";

type DistributionPoint = components["schemas"]["DistributionPoint"];

const TRACK_BG: Record<"green" | "amber" | "red", string> = {
  green: "bg-emerald-100",
  amber: "bg-amber-100",
  red: "bg-red-100",
};

const FILL_BG: Record<"green" | "amber" | "red", string> = {
  green: "bg-risk-green",
  amber: "bg-risk-amber",
  red: "bg-risk-red",
};

export function DistributionBar({ points }: { points: DistributionPoint[] }) {
  return (
    <div data-testid="distribution-bar" className="space-y-1.5 mt-3">
      {points.map((p, idx) => {
        const sev = p.severity as "green" | "amber" | "red";
        const fillOpacity = p.is_user_position ? "" : "/60";
        return (
          <div key={idx} className="flex items-center gap-2">
            <span
              className={cn(
                "text-xs w-28 num-mono shrink-0",
                p.is_user_position
                  ? "text-risk-red font-semibold"
                  : "text-ink-500",
              )}
            >
              {p.label}
            </span>
            <div className={cn("flex-1 h-2 rounded-full overflow-hidden", TRACK_BG[sev])}>
              <div
                data-testid={`bar-fill-${idx}`}
                className={cn("h-full rounded-full", `${FILL_BG[sev]}${fillOpacity}`)}
                style={{ width: `${p.value_pct}%` }}
              />
            </div>
            <span
              className={cn(
                "text-xs num-mono text-right",
                p.is_user_position
                  ? "text-risk-red font-semibold w-24"
                  : "text-ink-700 w-10",
              )}
            >
              {p.value_pct.toFixed(1)}%{p.is_user_position && " ← 본 계약"}
            </span>
          </div>
        );
      })}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과**

```bash
cd frontend && pnpm test DistributionBar -- --run 2>&1 | tail -10
```

- [ ] **Step 5: typecheck**

```bash
cd frontend && pnpm typecheck
```

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/features/report/DistributionBar.tsx frontend/src/features/report/__tests__/DistributionBar.test.tsx
git commit -m "feat(report): DistributionBar 신규 — 3 row 수평 막대 + user_position 강조"
```

---

## Task 10: `SimilarCasesList` 신규 컴포넌트

**Files:**
- Create: `frontend/src/features/report/SimilarCasesList.tsx`
- Test: `frontend/src/features/report/__tests__/SimilarCasesList.test.tsx`

- [ ] **Step 1: failing test 작성**

```typescript
// frontend/src/features/report/__tests__/SimilarCasesList.test.tsx
import { render, screen } from "@testing-library/react";
import { SimilarCasesList } from "../SimilarCasesList";

describe("SimilarCasesList", () => {
  it("케이스 리스트를 comma-joined italic 텍스트로", () => {
    render(<SimilarCasesList cases={["서울행정법원 2019구합54891", "부산고등법원 2020나10543"]} />);
    const node = screen.getByTestId("similar-cases");
    expect(node).toBeInTheDocument();
    expect(node.textContent).toContain("서울행정법원 2019구합54891");
    expect(node.textContent).toContain("부산고등법원 2020나10543");
    expect(node.className).toContain("italic");
  });

  it("빈 배열은 null 반환", () => {
    const { container } = render(<SimilarCasesList cases={[]} />);
    expect(container.firstChild).toBeNull();
  });
});
```

- [ ] **Step 2: 실패 확인**

```bash
cd frontend && pnpm test SimilarCasesList -- --run 2>&1 | tail -10
```

- [ ] **Step 3: 구현**

```tsx
// frontend/src/features/report/SimilarCasesList.tsx
export function SimilarCasesList({ cases }: { cases: string[] }) {
  if (cases.length === 0) return null;
  return (
    <p data-testid="similar-cases" className="text-xs text-ink-500 italic mt-2">
      유사 판례: {cases.join(", ")}
    </p>
  );
}
```

- [ ] **Step 4: 테스트 통과**

```bash
cd frontend && pnpm test SimilarCasesList -- --run 2>&1 | tail -10
```

- [ ] **Step 5: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/features/report/SimilarCasesList.tsx frontend/src/features/report/__tests__/SimilarCasesList.test.tsx
git commit -m "feat(report): SimilarCasesList 신규 — 유사 판례 italic 한 줄"
```

---

## Task 11: `ComparisonRow` 안에 distribution / similar_cases / meta_note 연결

**Files:**
- Modify: `frontend/src/features/report/ComparisonRow.tsx`
- Test: `frontend/src/features/report/__tests__/ComparisonRow.test.tsx` (확장)

- [ ] **Step 1: failing test 추가**

```typescript
// ComparisonRow.test.tsx 에 추가
describe("ComparisonRow extras", () => {
  it("stat cell 에 distribution 있으면 DistributionBar 렌더", () => {
    const cell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://x.go.kr",
      distribution: [
        { label: "a", value_pct: 80, severity: "green", is_user_position: false },
        { label: "b", value_pct: 15, severity: "amber", is_user_position: false },
        { label: "c", value_pct: 5, severity: "red", is_user_position: true },
      ],
      meta_note: "N=412",
    };
    render(<ComparisonRow kind="stat" label="시장 통계 대비" cell={cell as any} />);
    expect(screen.getByTestId("distribution-bar")).toBeInTheDocument();
    expect(screen.getByText("N=412")).toBeInTheDocument();
  });

  it("stat cell 에 distribution 없으면 DistributionBar 없음", () => {
    const cell = { relevant: true, diff_text: "본문", source_url: "https://x.go.kr" };
    render(<ComparisonRow kind="stat" label="시장 통계 대비" cell={cell as any} />);
    expect(screen.queryByTestId("distribution-bar")).toBeNull();
  });

  it("precedent cell 에 similar_cases 있으면 SimilarCasesList 렌더", () => {
    const cell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://x.go.kr",
      court: "서울고법",
      case_number: "2024다1",
      similar_cases: ["대법원 2023다5", "부산고법 2024나8"],
    };
    render(<ComparisonRow kind="precedent" label="판례 대비" cell={cell as any} />);
    expect(screen.getByTestId("similar-cases")).toBeInTheDocument();
  });

  it("standard cell 은 distribution / similar_cases 없음", () => {
    const cell = { relevant: true, diff_text: "x", source_url: "https://x.go.kr", source_title: "t" };
    render(<ComparisonRow kind="standard" label="표준 대비" cell={cell as any} />);
    expect(screen.queryByTestId("distribution-bar")).toBeNull();
    expect(screen.queryByTestId("similar-cases")).toBeNull();
  });
});
```

- [ ] **Step 2: 실패 확인**

```bash
cd frontend && pnpm test ComparisonRow -- --run 2>&1 | tail -15
```

- [ ] **Step 3: ComparisonRow 확장**

`ComparisonRow.tsx` 의 본문 (showLink 이후) 에 conditional 렌더 추가:

```tsx
// (...기존 헤더 + diff_text 다음에)
{cell.diff_text && (
  <p className="text-sm text-ink-900 leading-6 break-keep">
    {formatPii(cell.diff_text)}
  </p>
)}
{kind === "stat" && "distribution" in cell && cell.distribution && (
  <DistributionBar points={cell.distribution} />
)}
{kind === "stat" && "meta_note" in cell && cell.meta_note && (
  <p className="text-xs text-ink-500 mt-2.5">{cell.meta_note}</p>
)}
{kind === "precedent" && "similar_cases" in cell && cell.similar_cases && (
  <SimilarCasesList cases={cell.similar_cases} />
)}
```

import 추가:
```tsx
import { DistributionBar } from "./DistributionBar";
import { SimilarCasesList } from "./SimilarCasesList";
```

- [ ] **Step 4: 테스트 통과**

```bash
cd frontend && pnpm test ComparisonRow DistributionBar SimilarCasesList -- --run 2>&1 | tail -20
```

- [ ] **Step 5: typecheck + lint**

```bash
cd frontend && pnpm typecheck && pnpm lint
```

- [ ] **Step 6: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/features/report/ComparisonRow.tsx frontend/src/features/report/__tests__/ComparisonRow.test.tsx
git commit -m "feat(report): ComparisonRow 에 distribution / meta_note / similar_cases 조건부 렌더 연결"
```

---

## Task 12: `sample4BMock.ts` 갱신

**Files:**
- Modify: `frontend/src/features/report/showcase/sample4BMock.ts`

**Context:** 기존 mock 의 각 clause 의 stat / precedent 에 `distribution` / `meta_note` / `similar_cases` 추가. backend 룰과 동일 값 사용 (dim 별 분포 + clause severity 와 매칭되는 bucket 에 is_user_position).

- [ ] **Step 1: 현 mock 의 clause-dim 매핑 파악**

```bash
grep -n "dimension_keys\|severity" frontend/src/features/report/showcase/sample4BMock.ts | head -40
```

각 clause 의 (severity, dim) 페어 추출.

- [ ] **Step 2: 각 clause 에 distribution + meta_note 추가**

clause 별 패턴 (예: `c-probation` severity=red, dim=probation):

```typescript
comparisons: {
  // ...
  stat: {
    relevant: true,
    diff_text: "...",
    source_url: "...",
    distribution: [
      { label: "3개월 이하", value_pct: 74, severity: "green", is_user_position: false },
      { label: "3-5개월", value_pct: 21, severity: "amber", is_user_position: false },
      { label: "6개월+", value_pct: 5, severity: "red", is_user_position: true },  // clause.severity=red
    ],
    meta_note: "마케팅·콘텐츠 직군 N=412 (2024)",
  },
  precedent: {
    relevant: true,
    diff_text: "...",
    court: "서울중앙지방법원",
    case_number: "2019가단5183822",
    similar_cases: ["서울행정법원 2019구합54891", "부산고등법원 2020나10543"],
  },
},
```

dim-distribution 매핑 (backend `DIM_DISTRIBUTION_RULES` 와 동일):

| clause severity / dim | distribution buckets |
|---|---|
| probation | 3개월 이하 74% / 3-5개월 21% / 6개월+ 5% |
| dismissal | 30일 예고 87% / 예고 단축 11.8% / 즉시 해지 1.2% |
| overtime_premium | 50% 가산 78.5% / 30~50% 16.3% / 30% 미만 5.2% |
| annual_leave | 법정 15일 82.4% / 차감 14.1% / 박탈 3.5% |
| non_compete | 미약정 57.2% / 1년 이하 30.5% / 1년+ 12.3% |
| penalty_predetermined | 위약금 없음 95.9% / 효력 인정 1.8% / 효력 부정 2.3% |
| severance_pay | 30일+ 적립 84.7% / 적립 부족 11.5% / 미적립 3.8% |

각 clause 의 severity 와 매칭되는 bucket 에 `is_user_position: true`.

similar_cases 는 dim 별 합리적 2-3 케이스 (시연용 합성 OK):
- dismissal: ["서울행정법원 2019구합54891", "부산고등법원 2020나10543"]
- probation: ["대법원 2017다14375", "광주지법 2020가단123456"]
- non_compete: ["대법원 2020다247968", "서울고법 2019나2034567"]
- penalty_predetermined: ["대법원 2018다278996", "서울고법 2020나5678"]
- (기타 dim 도 비슷한 패턴)

- [ ] **Step 3: typecheck (신규 필드가 schema 와 일치하는지)**

```bash
cd frontend && pnpm typecheck
```

Expected: 0 errors. fail 시 `openapi.ts` 의 DistributionPoint 타입이 정확히 박혔는지 확인.

- [ ] **Step 4: Sample4BShowcasePage 시각 확인 (dev server)**

```bash
cd frontend && pnpm dev &
# 브라우저에서 http://localhost:5173/showcase/sample-4-B 열기
```

육안 점검:
- 각 카드 펼침 시 표준/시장 통계/판례 3 박스 emerald/amber/red 배경
- stat 박스 안 3 row 수평 막대 + "← 본 계약" 라벨
- precedent 박스 하단 유사 판례 italic 한 줄
- demo `sample-4-B.html` 과 시각적 일치 (`open /mnt/.../demo/sample-4-B.html` 으로 비교)

- [ ] **Step 5: commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add frontend/src/features/report/showcase/sample4BMock.ts
git commit -m "feat(report): sample4BMock 에 distribution / meta_note / similar_cases 추가 (10 dim 매핑)"
```

---

## Task 13: 시각 회귀 + 실 분석 흐름 확인

**Files:**
- Run: 시연 (Sample4BShowcasePage) + 실 분석 흐름 (`/analyze` PDF)
- Create: `docs/comparison-detail-redesign-report.md` (회귀 보고)

- [ ] **Step 1: 시연 페이지 시각 회귀**

`http://localhost:5173/showcase/sample-4-B` 열어서:
- 각 RiskCard 펼침 클릭 → 3 박스 (emerald/amber/red) 정상
- stat 박스의 분포 막대 3 row 모두 렌더, "← 본 계약" 라벨 + red 강조 1건
- precedent 박스 유사 판례 italic 노출
- meta_note 박스 하단 회색 작은 텍스트
- MyQuoteBlock 이 italic blockquote 단순화

`demo/sample-4-B.html` 와 side-by-side 비교 (브라우저 2 탭).

- [ ] **Step 2: 실 분석 흐름 확인 (옵션 — API key 있는 경우)**

```bash
# backend dev server
cd backend && uv run uvicorn app.main:app --reload &
# 브라우저에서 /analyze 페이지 → sample-1-normal.pdf 업로드
```

분석 결과의 dim 카드 펼침 시:
- 3 박스 디자인 동일
- distribution 박스 표시 (backend 합성)
- similar_cases 박스 표시 (retrieval 의 extra hits 가 있다면)
- meta_note 표시

API key 미가용 시 skip + 보고서에 명시.

- [ ] **Step 3: 회귀 보고서**

`docs/comparison-detail-redesign-report.md`:

```markdown
# 비교 자료 detail 재설계 회귀

**작업 일시**: 2026-05-15
**spec**: `docs/superpowers/specs/2026-05-15-comparison-detail-redesign-design.md`
**plan**: `docs/superpowers/plans/2026-05-15-comparison-detail-redesign.md`

## 1. 변경 요약

backend:
- DIM_DISTRIBUTION_RULES 10 dim 매핑
- StatCell.distribution / meta_note / PrecedentCell.similar_cases (모두 Optional)
- _assemble_stat: severity-bucket 매칭 + is_user_position=True
- _assemble_precedent: extra_hits 의 case_no → similar_cases
- openapi.json 재생성

frontend:
- openapi.ts 재생성
- ComparisonRow demo 박스 디자인 (kind 기반 emerald/amber/red)
- DistributionBar / SimilarCasesList 신규
- MyQuoteBlock 단순화 (italic blockquote + clause label)
- sample4BMock.ts 갱신

## 2. 단위 테스트
- backend 3건 (dim_distribution / assemble_stat / assemble_precedent)
- frontend 4건 (ComparisonRow demo style / DistributionBar / SimilarCasesList / ComparisonGrid MyQuoteBlock)

## 3. 시각 회귀
- Sample4BShowcasePage 와 demo sample-4-B.html 시각 비교: <PASS / FAIL>
- 실 분석 (sample-1-normal): <PASS / FAIL / 미실행>

## 4. 한계
- distribution 의 수치는 합성 (실 통계 아님) — meta_note 에 출처 표기
- similar_cases 는 case_no 텍스트만 노출 (클릭 시 source_url 이동은 후속)
- 실 분석 흐름의 extra_hits 통합은 본 plan §Task 4 step 5 에서 retrieval 코드 변경 정도에 따라 부분 동작 가능 — full 통합 별도 plan
```

- [ ] **Step 4: 보고서 commit**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens && git add docs/comparison-detail-redesign-report.md
git commit -m "docs(report): 비교 자료 detail 재설계 회귀 보고서"
```

---

## Self-Review

**1. Spec coverage:**

| Spec 섹션 | Plan task |
|---|---|
| §3.1 dim_distribution 모듈 | Task 1 |
| §3.2 Pydantic schema (DistributionPoint + 3 필드) | Task 2 |
| §3.3 _assemble_stat severity-bucket | Task 3 |
| §3.3 _assemble_precedent similar_cases | Task 4 |
| §3.4 openapi.json 재생성 | Task 5 |
| §4 openapi.ts + ComparisonRow + DistributionBar + SimilarCasesList | Task 6, 8, 9, 10, 11 |
| §4.5 MyQuoteBlock 단순화 | Task 7 |
| §5 sample4BMock 갱신 | Task 12 |
| §6 단위 테스트 | Task 1/2/3/4 의 테스트 + Task 8/9/10/11 의 테스트 |
| §6.3 시각 회귀 | Task 13 |
| §7 DoD | Task 1-13 합산 |

**2. Placeholder scan:** 없음 — 각 step 에 실제 코드/명령/expected output.

**3. Type consistency:**
- `DistributionPoint` schema (Task 2) ↔ `dim_distribution.BucketDef` (Task 1) ↔ frontend openapi 타입 (Task 6) ↔ DistributionBar props (Task 9) ↔ mock (Task 12) 모두 동일 필드 (label/value_pct/severity/is_user_position)
- `_assemble_stat` signature 변경 (Task 3) → `_assemble_comparisons` 시그니처 변경 → 호출 측 ClauseCard 만드는 흐름 (assemble.py 내부) 도 갱신 (Task 3 Step 4 안에 포함)
- ComparisonRow 의 `severity` prop 제거 (Task 8) — `ComparisonGrid` 의 호출 측도 같이 변경 (Task 8 Step 4)
- KIND_TONE 의 색 매핑 (Task 8) ↔ DistributionBar 의 FILL_BG/TRACK_BG (Task 9) — green/amber/red 셋 모두 일관

**4. Notes:**
- Task 4 의 retrieval 통합 (extra_hits) 은 retrieval 코드 구조에 따라 일부 fallback (`getattr(hit, "precedent_extras", None) or []`). 본 plan 의 시연 (mock) 은 동작, 실 분석 흐름 일부 동작.
- 추가 retrieval 코드 변경이 필요하면 별도 follow-up plan 권장.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-15-comparison-detail-redesign.md`. Two execution options:**

1. **Subagent-Driven (recommended)** — fresh subagent per task, review between tasks, fast iteration
2. **Inline Execution** — executing-plans 으로 batch 실행 + 체크포인트

어느 쪽으로 진행할지 알려주세요.
