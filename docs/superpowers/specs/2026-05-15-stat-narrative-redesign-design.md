# stat 자료 narrative 재설계 — 설계

브레인스토밍 결과 합의된 설계. 4 sample PDF 시연 결과에서 "통계" 카드의 어색한 placeholder (`X%`) 와 자료 간 동일 문장 반복을 제거한다. schema 무변경 (C 접근법) 으로 dim×stat_key 핵심 지표 매핑 + LLM prompt 강화 + 부재 4 dim mock 보강.

---

## 1. 목적과 범위

**목적**: 4 sample PDF (sample-1-normal / sample-2-warn / sample-3-violation / sample-4-live) 시연 결과에서 통계 카드가 dim 별로 다른 narrative 를 자연스럽게 출력한다.

**현 문제** (사용자 보고 텍스트 기반):
- LLM 출력 카드에 placeholder `X%` 가 채워지지 않음 (예: "최신 통계 자료에서 해당 조항의 적용 사례가 전체 계약 종료 사건 중 약 X%에 불과했으며")
- 판례 카드와 통계 카드의 narrative 가 거의 동일 (양쪽 모두 "X 건의 사례 / X% 분쟁" 톤으로 수렴)
- stat row 의 `value` 가 free-form dict 라 LLM 이 어떤 키를 인용해야 할지 모름

**핵심 작업**:
1. dim×stat_key 핵심 지표 매핑 (`DIM_STAT_GUIDE`) 도입
2. `backend/src/app/services/assemble.py` 의 stat 섹션 prompt 가이드 기반 재작성
3. 통계 부재 4 dim (`probation` / `penalty_predetermined` / `non_compete` / `overtime_premium`) 의 mock row 재작성 (in-place, id 무변경, source URL 교체)
4. 가용 6 dim 실데이터의 `primary_key` 보장 (키 정합성, schema 무변경)

**out of scope**:
- precedents · standard 자료 보강
- stat row 의 Pydantic schema 변경
- UI 카드 시각 컴포넌트 변경 (`frontend/` 무변경)
- 새 sample PDF 추가
- 통계 LLM 검수 sub-agent
- backup_mock.py 트리거 (실데이터·mock union 유지)

---

## 2. 합의된 의사결정

| ID | 결정 |
|---|---|
| D1 | C 접근법 채택: stat row schema 무변경, prompt 강화 + dim 매핑 도입 |
| D2 | mock·실데이터 union 유지. 데모 목적이므로 정직성 라벨링 (mock prefix, UI 뱃지) 비강제 |
| D3 | 보강 범위: stat 만. precedents/standard 손 안 댐 |
| D4 | 통계 부재 4 dim 의 mock 은 in-place 수정 (id 무변경) + source URL 교체 |
| D5 | 가용 6 dim 실데이터는 keep, `primary_key` 누락 row 는 reject |
| D6 | LLM 이 핵심 수치 인용 못 했을 때 fallback = 카드 "통계 자료 부족" 표시 (생략 X, 일관성 유지) |
| D7 | narrative_type 3종 (`distribution` / `prevalence` / `risk`) 으로 dim 별 메시지 각도 차별화 |

---

## 3. 핵심 구조 — `DIM_STAT_GUIDE`

stat row 의 `value` 는 free-form dict 로 유지. dim 별 LLM 인용 핵심 키 + 메시지 type 을 코드 모듈에 정의.

```python
# backend/src/app/domain/dim_stat_guide.py (신규)

DIM_STAT_GUIDE: dict[str, dict] = {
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
```

**narrative_type 3종**:

| type | 의도 | 예시 문장 |
|---|---|---|
| `distribution` | 사용자 계약 수치 vs 시장 분포 | "당신 수습기간 90일 — 시장 중앙값 60일 대비 30일 길음" |
| `prevalence` | 조항의 보편 vs 예외 | "전체 근로자의 11.8% 만 기간제로 일함" |
| `risk` | 조항이 만든 위험 (분쟁/체불/무효) | "위약금 약정의 78.5% 가 법원에서 무효 판정" |

---

## 4. assemble.py prompt 변경

### 4.1 변경 위치

- `backend/src/app/services/assemble.py` 의 stat 자료 prompt 조립 함수 (예: `_format_stat_section` 또는 가장 가까운 헬퍼)
- `DIM_STAT_GUIDE` 는 `backend/src/app/domain/dim_stat_guide.py` 신규 모듈로 분리

### 4.2 변경 전 (추정)

```
[통계 자료]
- id: stat-fixed_term_ratio-2024
- industry: 전산업
- value: {"total_workers": 15979175, "fixed_term_workers": 1878085, "fixed_term_ratio_pct": 11.8, ...}
- source: https://...
```

### 4.3 변경 후

```
[통계 자료 — narrative_type=prevalence]
이 dim 의 핵심 지표: "기간제 근로자 비율" (단위: %)
시장 수치: 11.8 (전산업, 2024)
서술 의도: 보편/예외 판단의 근거로 사용. "전체 근로자의 N% 만 기간제로 일함" 같은 표현으로 사용자 계약의 위치를 설명.

근거 row:
- stat-fixed_term_ratio-2024 (전산업, 2024) — 핵심 수치: 11.8 %
- stat-fixed_term_ratio-2023 (전산업, 2023) — 핵심 수치: 10.9 %

source URL: https://laborstat.moel.go.kr/...
```

### 4.4 LLM 시스템 지시 룰

1. 핵심 수치를 반드시 그대로 인용 (placeholder `X%` 금지). 인용 못 하면 통계 카드 결과를 "통계 자료 부족" 으로 표시 후 보고.
2. 판례 카드와 다른 각도로 작성:
   - `distribution` → "당신 계약은 N (시장 분포 대비 ...)"
   - `prevalence` → "시장의 N% 만 이 조항을 채택 (보편/예외 판단)"
   - `risk` → "이 조항은 N건/N% 분쟁·체불·무효 사례 (위험 신호)"
3. 한 카드 안에 같은 dim 의 시계열 row 가 2개 이상이면 추세 한 줄 ("최근 3년 증가/감소") 추가. 시계열 정렬 기준은 `year` 오름차순.

### 4.5 Fallback

- `DIM_STAT_GUIDE[dim].primary_key` 가 row value 에 없음 → 해당 row 제외
- 카드 전체에서 인용 가능 row 0개 → 카드 본문 "통계 자료 부족" + 다른 자료 (판례·표준) 기반 narrative 만 작성

---

## 5. mock 보강 사양 — 부재 4 dim row 재작성

각 dim 8 row 유지 (industry 6종 × year 분산). 기존 mock row in-place 수정 (id 무변경).

### 5.1 `probation` (수습기간) — narrative_type=distribution

```json
{
  "id": "stat-synth-probation-{industry}-{year}",
  "dimension_key": "probation",
  "industry": "전산업|IT|외식|제조|도소매|서비스",
  "year": 2022~2025,
  "value": {
    "median_days": 90,
    "p25_days": 60,
    "p75_days": 120,
    "max_days_legal": 90
  },
  "source": "https://www.moel.go.kr/info/lawinfo/instruction/probation.do"
}
```

- 모든 row `median_days` 보장 (primary_key)
- source URL `labor.moel.go.kr/arrstat/...` → `moel.go.kr/info/lawinfo/...` 교체

### 5.2 `penalty_predetermined` (위약금 약정) — narrative_type=risk

```json
{
  "id": "stat-synth-penalty_predetermined-{industry}-{year}",
  "value": {
    "nullified_pct": 78.5,
    "total_cases": 1920,
    "avg_resolution_days": 95
  },
  "source": "https://glaw.scourt.go.kr/wsjo/intesrch/..."
}
```

- 모든 row `nullified_pct` 보장 (현 일부 row 는 `incident_rate_pct` 만 있음 — 추가)
- source URL 임금체불 페이지 → 대법원 종합법률정보 교체

### 5.3 `non_compete` (경업금지) — narrative_type=prevalence

```json
{
  "id": "stat-synth-non_compete-{industry}-{year}",
  "value": {
    "agreement_pct": 42.8,
    "dispute_pct": 12.3,
    "nullified_pct": 28.5
  },
  "source": "https://www.nlrc.go.kr/..."
}
```

- 모든 row `agreement_pct` 보장 (이미 보유, keep)
- source URL 교체 — 구현 시 `check_url_liveness.py` 통과 `.go.kr` / `.or.kr` host 로 선정 (`nlrc.go.kr` 은 보고서 §3.2 socket 오류 — 회피)

### 5.4 `overtime_premium` (연장근로수당) — narrative_type=distribution

```json
{
  "id": "stat-synth-overtime_premium-{industry}-{year}",
  "value": {
    "hourly_krw": 18378,
    "monthly_209hr_krw": 3841002,
    "yoy_change_pct": 2.9
  },
  "source": "https://laborstat.moel.go.kr/lsm/..."
}
```

- 모든 row `hourly_krw` 보장 (이미 보유, keep)
- source URL 임금체불 → 사업체노동력조사 교체

---

## 6. 가용 6 dim 실데이터 마이그레이션

schema 무변경 원칙. `primary_key` 가 모든 row 에 존재하도록 키 추가/rename 만.

| dim | primary_key | 조치 |
|---|---|---|
| `wage_weekly_rest` | `hourly_krw` | 일부 row 만 보유. 다른 row 에 `hourly_krw` 키 추가 (동등 의미 수치를 복사) 또는 reject |
| `annual_leave` | `avg_used_days` | `stat-annual_leave-2023` 보유. 시계열 추가 row 도 동일 키 보장 |
| `contract_period` | `fixed_term_ratio_pct` | `stat-fixed_term_ratio-2024` 보유. 시계열 row 보장 |
| `social_insurance` | `workplace_general_thousands` | row 마다 키 명 다를 수 있음 → 통일 |
| `severance_pay` | `total_assets_trillion_krw` | 시계열 row 에 보장 |
| `dismissal` | `affected_workers` | 시계열 row 에 보장. 일부 mock row 정합 |

**원칙**:
- in-place 수정 (id 변경 없음)
- 수치 무손실 — primary_key 를 **추가** (rename 아님). 기존 키도 keep
- "동등 의미 수치" 정의: 단위 일치 + dim 의 핵심 지표를 가리키는 수치 (예: `hourly_minimum_krw` 와 `hourly_krw` 는 단위 `원` 동일 + 시급 의미 동일 → primary_key=`hourly_krw` 키에 같은 값 복사)
- source URL 무변경 (실데이터 keep)
- 동등 의미 수치 없는 row 는 reject (verify_seed §7.1 9번째 룰)

---

## 7. 검증

### 7.1 자동 검증

- `scripts/seed_collect/verify_seed.py` 에 9번째 룰 추가:
  > stat row 는 `DIM_STAT_GUIDE[dimension_key].primary_key` 를 value 에 포함해야 함
- `backend/scripts/retrieval_dryrun.py` 재실행 — 10 dim × 3 자료 hit rate 1.0 유지

### 7.2 단위 테스트

`backend/tests/services/test_assemble_stat.py` (신규):

1. **dim 별 가이드 주입** — `DIM_STAT_GUIDE` 의 label/unit/narrative_type 이 prompt 문자열에 박힘
2. **primary_key 수치 추출** — stat row value 에서 primary_key 가 prompt 에 노출
3. **다중 row 시계열** — 같은 dim 2개 이상 row 시 시계열 형태로 정렬
4. **primary_key 누락 row 처리** — fallback 메시지 "통계 자료 부족" 노출, placeholder `X%` 미생성

### 7.3 4 sample PDF 회귀

backend/.env 의 Upstage API key 가 살아있는 상태에서:

```
backend/scripts/analyze_sample.py sample-1-normal
backend/scripts/analyze_sample.py sample-2-warn
backend/scripts/analyze_sample.py sample-3-violation
backend/scripts/analyze_sample.py sample-4-live
```

또는 frontend `/analyze` 페이지에서 4 PDF 업로드.

dim 카드별 통계 narrative 검증:
- placeholder `X%` 미존재
- 판례 narrative 와 다른 각도 (보편률 / 분포 / 리스크 중 하나)
- `primary_key` 의 실제 수치가 본문에 노출
- "본 조항은 ... 약 X%에 불과했으며" 같은 일반 진술 미발생

---

## 8. DoD

- [ ] `backend/src/app/domain/dim_stat_guide.py` 신규 모듈, 10 dim 매핑
- [ ] `backend/src/app/services/assemble.py` stat 섹션 prompt 가이드 기반 재작성
- [ ] 부재 4 dim mock row 재작성 (in-place, id 무변경, source URL 교체, primary_key 보장)
- [ ] 가용 6 dim 실데이터 primary_key 보장 (in-place 키 추가)
- [ ] `scripts/seed_collect/verify_seed.py` 9룰 게이트 (신규 룰 추가) 통과
- [ ] `backend/scripts/retrieval_dryrun.py` hit rate 1.0
- [ ] 단위 테스트 4건 (§7.2) 통과
- [ ] 4 sample PDF 시연 결과 placeholder `X%` 0건, dim 별 narrative 차별화 육안 확인

---

## 9. 리스크와 전제

### 9.1 전제

- `backend/.env` 의 Upstage API key 가 살아있을 것 (4 PDF 시연 회귀)
- 현 working tree 의 `backend/src/app/domain/indexer.py` · `backend/src/app/services/assemble.py` unstaged 변경분이 본 작업과 충돌 가능 → 본 작업 착수 전 변경 내용 확인 후 통합 또는 별도 처리

### 9.2 리스크

- **R1**: 가용 6 dim 실데이터 row 중 `primary_key` 의 동등 의미 수치가 진짜 없는 row 가 발견되면 reject. dim 합산 ≥ 3 (D1) 위협 가능 → mock row 보강으로 대응
- **R2**: LLM 이 prompt 가이드를 무시하고 일반 진술로 회귀할 수 있음. 단위 테스트의 placeholder 검출이 안 잡으면 4 PDF 시연으로만 확인 가능 → 시연 후 재 prompt 조정

### 9.3 narrative_type 선택 근거

- `probation` → distribution (수습일수 분포 가능)
- `penalty_predetermined` → risk (위약금 무효율이 핵심 위험 신호)
- `non_compete` → prevalence (업종별 채택률이 보편/예외 판단)
- `overtime_premium` → distribution (시급/할증 분포)

후속에서 4 PDF 실 결과 보고 조정 가능.
