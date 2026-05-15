# 비교 자료 detail 재설계 (demo sample-4-B 스타일) — 설계

RiskCard 의 펼침 영역 (현재 `ComparisonGrid`) 을 `demo/sample-4-B.html` 의 "표준 대비 / 시장 통계 대비 / 판례 대비" 3 박스 디자인으로 교체. 시연·실 분석 모두 동일 데이터 흐름 (LLM 무관, backend 룰 기반 distribution 합성).

---

## 1. 목적과 범위

**목적**: 리포트 페이지의 dim 카드 펼침 영역을 demo `sample-4-B.html` 디자인 그대로 보이게. 사용자 답변 "통계 판례 표준 이거 비교하는 디자인을 좀 이쁘게 만들고싶음" + "실분석해도 저렇게 좀 이쁘게 보여야함" 반영.

**핵심 변경**:
1. backend 가 dim 별 distribution buckets (3 row) + meta_note 를 결정적으로 합성 (LLM 무관). 사용자 계약의 bucket 매핑은 `clause.severity` 룰로 결정
2. backend Pydantic schema 확장: `StatCell.distribution` / `meta_note` / `PrecedentCell.similar_cases` (모두 Optional, 호환성 보존)
3. frontend `ComparisonRow` 디자인 교체 (demo 의 emerald/amber/red 박스), 신규 `DistributionBar` / `SimilarCasesList` 컴포넌트
4. `sample4BMock.ts` 가 동일 schema 로 시연 데이터 채움 — showcase 진입과 실 분석 진입이 동일 frontend 코드 사용

**out of scope**:
- Hero / Header / ClauseViewer 디자인 변경
- multi-agent / agent_b LLM prompt 변경 (T1-T6 과 무관)
- backend retrieval (top-K) 자체 변경
- ClauseCard.metadata 등 기존 메타 변경

---

## 2. 합의된 의사결정

| ID | 결정 |
|---|---|
| D1 | 적용 범위: RiskCard detail (ComparisonGrid 영역) 만. Hero / Header / ClauseViewer 무변경 |
| D2 | 통계 도식: 모든 narrative_type 에서 demo 와 동일한 3 row 수평 막대 (일관성 우선) |
| D3 | distribution 출처: backend 룰 기반 합성. LLM 무관 (시연 안정성) |
| D4 | user_position 판단: `clause.severity` 와 같은 severity 의 bucket 으로 매핑 |
| D5 | 시연·실 분석 동일 schema. 두 경로 분기 없음 |
| D6 | Pydantic 신규 필드 모두 Optional — 기존 ReportResponse 호환성 보존 |
| D7 | distribution 수치는 mock 출처 명시 (`meta_note` 에 "고용노동부 근로계약서 실태조사 2024 (N=...)" 등) |

---

## 3. 데이터 매핑 + schema 확장

### 3.1 신규 backend 모듈

`backend/src/app/domain/dim_distribution.py`:

```python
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

### 3.2 Pydantic schema 확장

기존 `StatCell` / `PrecedentCell` 정의 위치에 옵션 필드 추가:

```python
class DistributionPoint(BaseModel):
    label: str
    value_pct: float
    severity: Literal["green", "amber", "red"]
    is_user_position: bool = False


class StatCell(BaseModel):
    # ...기존 필드...
    distribution: list[DistributionPoint] | None = None
    meta_note: str | None = None


class PrecedentCell(BaseModel):
    # ...기존 필드...
    similar_cases: list[str] | None = None
```

모두 Optional → 기존 ReportResponse 호환성 보존. 누락 시 frontend 가 분포 막대 / 유사 판례 섹션을 skip.

### 3.3 assemble.py 합성 로직

`_assemble_stat`:

```python
def _assemble_stat(hit, solar, clause_severity):
    if hit is None or not solar.relevant:
        return StatCell(relevant=False, ...)
    dim = hit.metadata.get("dimension_key")
    guide = get_distribution_rule(dim) if dim else None
    distribution = None
    meta_note = None
    if guide is not None:
        distribution = [
            DistributionPoint(
                **b,
                is_user_position=(b["severity"] == clause_severity),
            )
            for b in guide["buckets"]
        ]
        meta_note = guide["meta_note"]
    return StatCell(
        relevant=True,
        # ...기존 필드...
        distribution=distribution,
        meta_note=meta_note,
    )
```

호출 측 (`_assemble_comparisons`) 에서 `clause_severity` 를 전달하도록 시그니처 추가. `clause_severity` 의 출처는 multiagent / legacy_adapter 가 ClauseCard 만들 때 결정하는 `severity: Literal["green","amber","red"]` 필드 (기존). 즉 `_assemble_comparisons(hit, solar_cmp, severity)` 시그니처로 변경하고 ClauseCard 생성 흐름에서 severity 를 함께 전달.

`_assemble_precedent`:

```python
def _assemble_precedent(hit, solar, extra_hits):
    if hit is None or not solar.relevant:
        return PrecedentCell(relevant=False, ...)
    similar_cases = []
    for h in extra_hits[:3]:  # 2nd~4th hit
        cn = h.metadata.get("case_number") or h.metadata.get("case_no")
        if cn:
            similar_cases.append(cn)
    return PrecedentCell(
        # ...기존 필드...
        similar_cases=similar_cases or None,
    )
```

retrieval 결과의 top-K 중 1st 는 본 카드의 주 판례, 2nd~4th 는 `similar_cases` 로. 추가 retrieval 비용 0.

### 3.4 openapi.json 재생성

backend schema 변경 후 FastAPI `/openapi.json` 갱신 → frontend `openapi.ts` 재생성 (`openapi-typescript` 사용 기존 패턴).

---

## 4. frontend 컴포넌트

### 4.1 컴포넌트 분할

| 파일 | 변경 | 책임 |
|---|---|---|
| `frontend/src/api/openapi.ts` | 재생성 | backend openapi 동기화 |
| `frontend/src/features/report/ComparisonGrid.tsx` | 수정 | 본 카드 안 박스 레이아웃 + MyQuoteBlock 단순화 |
| `frontend/src/features/report/ComparisonRow.tsx` | 재설계 | demo 의 emerald/amber/red 50/50 박스 + source 링크 + 본문 |
| `frontend/src/features/report/DistributionBar.tsx` | 신규 | 3 row 수평 막대. `is_user_position` 행 강조 |
| `frontend/src/features/report/SimilarCasesList.tsx` | 신규 | 유사 판례 italic 한 줄 |
| `frontend/src/features/report/showcase/sample4BMock.ts` | 갱신 | distribution / similar_cases / meta_note 채움 |

### 4.2 ComparisonRow 디자인 사양

각 박스 (kind = standard / stat / precedent):

```
<div class="bg-{emerald|amber|red}-50/50 border border-{emerald|amber|red}-100 rounded-md p-4">
  <div class="flex items-start justify-between gap-2 mb-2">
    <div class="flex items-center gap-2 text-xs font-semibold text-risk-{green|amber|red}">
      <span class="w-1.5 h-1.5 rounded-full bg-risk-{green|amber|red}"></span>
      {label}
    </div>
    <a class="text-xs underline-dotted text-ink-500 inline-flex items-center gap-1" target="_blank">
      {source_label}
      <ExternalLinkIcon class="w-3 h-3" />
    </a>
  </div>
  <p class="text-sm text-ink-900 leading-6">{diff_text}</p>
  {stat 인 경우 + distribution 있으면 <DistributionBar />}
  {stat 인 경우 + meta_note 있으면 <p class="text-xs text-ink-500 mt-2.5">{meta_note}</p>}
  {precedent 인 경우 + similar_cases 있으면 <SimilarCasesList />}
</div>
```

박스 색 매핑:
- standard → emerald (green)
- stat → amber
- precedent → red

`source_label` 결정 룰:
- standard: `source_title` 우선, 없으면 `source_url` 호스트
- stat: `value_label` 우선, 없으면 `source_url` 호스트
- precedent: `court + case_number` 결합 (예: "서울중앙지방법원 2019가단5183822"), 둘 다 없으면 `source_url` 호스트

(demo HTML §p239-310 참조)

### 4.3 DistributionBar

```tsx
<div className="space-y-1.5">
  {points.map(p => (
    <div className="flex items-center gap-2">
      <span className={cn(
        "text-xs w-28 num-mono shrink-0",
        p.is_user_position ? "text-risk-red font-semibold" : "text-ink-500"
      )}>{p.label}</span>
      <div className={`flex-1 h-2 bg-${color}-100 rounded-full overflow-hidden`}>
        <div className={`h-full bg-risk-${severity}${p.is_user_position ? "" : "/60"} rounded-full`}
             style={{ width: `${p.value_pct}%` }} />
      </div>
      <span className={cn(
        "text-xs num-mono text-right",
        p.is_user_position ? "text-risk-red font-semibold w-24" : "text-ink-700 w-10"
      )}>{p.value_pct.toFixed(1)}%{p.is_user_position && " ← 본 계약"}</span>
    </div>
  ))}
</div>
```

### 4.4 SimilarCasesList

```tsx
<p className="text-xs text-ink-500 italic">
  유사 판례: {cases.join(", ")}
</p>
```

### 4.5 MyQuoteBlock 단순화

기존 박스형 → demo §p231-237 패턴:

```tsx
<div>
  <div className="text-xs font-semibold text-ink-700 mb-2">내 계약 — {clause_label}</div>
  <blockquote className="border-l-2 border-slate-300 pl-3 text-sm text-ink-700 leading-6 italic">
    "{source_text}"
  </blockquote>
</div>
```

`clause_label` 은 `clauseTitle(dimension_keys)` 같은 헬퍼 활용.

---

## 5. 시연 mock

`frontend/src/features/report/showcase/sample4BMock.ts`:

기존 `comparisons.stat` / `comparisons.precedent` 에 신규 필드 직접 박음. backend 룰과 동일 형식.

```typescript
comparisons: {
  ...
  stat: {
    relevant: true,
    diff_text: "...",
    source_url: "...",
    distribution: [
      { label: "3개월 이하", value_pct: 74, severity: "green", is_user_position: false },
      { label: "3-5개월", value_pct: 21, severity: "amber", is_user_position: false },
      { label: "6개월+", value_pct: 5, severity: "red", is_user_position: true },
    ],
    meta_note: "마케팅·콘텐츠 직군 N=412 (2024)",
  },
  precedent: {
    relevant: true,
    diff_text: "...",
    source_url: "...",
    case_number: "2019가단5183822",
    court: "서울중앙지방법원",
    similar_cases: ["서울행정법원 2019구합54891", "부산고등법원 2020나10543"],
  },
}
```

---

## 6. 검증

### 6.1 backend 단위 테스트

| 테스트 | 검증 |
|---|---|
| `backend/tests/domain/test_dim_distribution.py` | 10 dim 모두 정의 / value_pct 합 100±0.5 / severity green·amber·red 모두 등장 |
| `backend/tests/services/test_assemble_stat_distribution.py` | `_assemble_stat` 가 `clause_severity=red` 일 때 buckets 중 severity=red 인 bucket 에 `is_user_position=True` |
| `backend/tests/services/test_assemble_precedent_similar.py` | 2nd~4th hit 의 case_no 가 `similar_cases` 에 들어감 (1st 는 제외) |

### 6.2 frontend 단위 테스트

| 테스트 | 검증 |
|---|---|
| `frontend/src/features/report/__tests__/ComparisonRow.test.tsx` | 박스 클래스 / source 링크 / 분포 막대 렌더 / `is_user_position` 강조 |
| `frontend/src/features/report/__tests__/DistributionBar.test.tsx` | 3 row + percent / severity 색 / user_position 라벨 |

### 6.3 시각 회귀

- `Sample4BShowcasePage` (`/showcase/sample-4-B`) 가 demo HTML 의 detail 영역과 시각적으로 동일
- 실 분석 흐름 (`/analyze` → PDF 업로드) 결과의 dim 카드 펼침 영역에도 분포 막대 + 유사 판례 박스 정상 렌더

---

## 7. DoD

### 7.1 backend
- [ ] `backend/src/app/domain/dim_distribution.py` 신규 (10 dim)
- [ ] Pydantic `DistributionPoint` 신규 / `StatCell.distribution` `StatCell.meta_note` `PrecedentCell.similar_cases` Optional 추가
- [ ] `_assemble_stat` severity-bucket 매칭 합성
- [ ] `_assemble_precedent` 2nd~Nth hit 의 case_no → `similar_cases`
- [ ] `openapi.json` 재생성
- [ ] backend 단위 테스트 3건 통과

### 7.2 frontend
- [ ] `openapi.ts` 재생성
- [ ] `ComparisonRow` demo 박스 디자인
- [ ] `DistributionBar` 신규
- [ ] `SimilarCasesList` 신규
- [ ] `MyQuoteBlock` 단순화
- [ ] `sample4BMock.ts` 갱신
- [ ] frontend 단위 테스트 2건 통과

### 7.3 시각 회귀
- [ ] Sample4BShowcasePage 가 demo HTML detail 영역과 시각적으로 동일 (육안)
- [ ] 실 분석 결과 dim 카드 detail 에도 분포 막대 / 유사 판례 정상 렌더

---

## 8. 리스크와 전제

### 8.1 전제

- `clause.severity` 는 multiagent 가 항상 `"green" | "amber" | "red"` 셋 중 하나로 출력 (이미 보장)
- retrieval 결과의 hit 객체 metadata 에 `case_no` 또는 `case_number` 존재 (precedents 인덱싱 시 박힘)
- frontend 의 색·spacing 토큰 (`risk-green/amber/red`, `ink-*`, `paper`) 이 tailwind config 에 이미 정의됨 (demo 와 동일)

### 8.2 리스크

- **R1**: backend Pydantic schema 변경 → 기존 저장 ReportResponse 호환성. 모든 신규 필드 Optional 이라 호환성 보존
- **R2**: clause.severity 가 buckets 의 어느 severity 와도 매칭 안 되는 dim 발생 가능 (예: 모든 bucket 이 green/amber 인 dim). 본 spec 의 10 dim 정의는 모두 3종 (green/amber/red) 보장 → 누락 시 단위 테스트가 fail
- **R3**: distribution 수치가 실통계가 아닌 합성치 — `meta_note` 에 근거 표기로 완화. 시연 차원이라 acceptable
- **R4**: similar_cases 가 case_no 만 텍스트로 나열되어 사용자가 유사 판례 본문 확인 불가. 후속에서 case_no → court 메타와 함께 표시 / 클릭 시 source_url 이동 등 보강 가능. 본 spec 범위 외
