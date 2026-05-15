# 계약돋보기 — 도메인 자료 가이드

근로계약서 분석에 쓰일 *reference 자료* 3종 (표준조항 / 판례 / 통계) 의 데이터 형식·출처·DoD. 사회초년생 근로계약서 wedge 기준.

자료 적재 (SQLite / Chroma) 는 prebake 스크립트가 처리. 본 디렉토리의 파일들은 그 입력.

---

## 1. 한 줄 요약

| 자료 | 산출 파일 | DoD row | 현 row | 출처 |
|---|---|---|---|---|
| 표준조항 | `backend/seed/standard.json` | ≥ 18 | 30 (실 18 + mock 12) | 고용노동부 표준근로계약서 (정규직/기간제/단시간) + 합성 mock |
| 판례 | `backend/seed/precedents.json` | ≥ 25 | 121 (실 55 + mock 66) | 법제처 LawSearch (`law.go.kr`) + 합성 mock |
| 통계 | `backend/seed/stat.json` | ≥ 14 | 84 (실 14 + mock 70) | 고용노동통계 / 4대보험 / 통계청 (`*.go.kr` / `*.or.kr`) + 합성 mock |

3 파일 모두 *JSON array* (top-level `[ {...}, {...}, ... ]`).

부속:
- `backend/seed/samples.yaml` + `backend/seed/samples/*.html` + `backend/seed/sample_pdfs/*.pdf` — 시연용 sample 계약서 3건 (§10)
- `scripts/fetch_precedents.py` — 판례 자동 수집 스크립트 (§8.1)

---

## 2. 공통 룰

### 2.1 출처 — 공식 기관만

URL 의 host 가 `.go.kr` 또는 `.or.kr` suffix 로 끝나야 함. 학술 논문 / 블로그 / 뉴스 / 외부 service 인용 차단.

### 2.2 출처 메타 — 단일 `source` 필드 NOT NULL

모든 row 는 단일 `source` 필드 (원본 dataset / 조항 / 사건의 영구 URL, §2.1 host suffix 검증 통과) 를 가진다. 별도 메타 (제목·날짜·locator) 는 현 schema 미사용.

### 2.3 검수 게이트 — 다음 5룰 위반 row 는 제외

1. 출처 URL 부재 또는 깨진 링크
2. dimension 매핑 모호 (어느 dimension 인지 판단 불가 — 표준조항은 다중 매핑 허용이라 *모든 dimension 모호* 인 경우만 제외)
3. 판례의 *현행법 미반영* (구법 사건)
4. 통계의 dataset 출처가 *공공기관 외*
5. 표준조항의 *임의 수정* (고용노동부 원본 텍스트 외 어떤 변형도 금지)

### 2.4 id 규약

| 자료 | prefix | 예시 |
|---|---|---|
| 표준조항 | `std-` | `"std-labor_regular-wage-001"` |
| 판례 | `case_` | `"case_616255"` (법제처 일련번호 기반) |
| 통계 | `stat-` | `"stat-probation-2024"` |

prefix 형식이 자료별로 다르다 (standard / stat 은 dash, precedents 는 underscore). 자료 안에서 id 중복 금지.

---

## 3. 10 dimension

근로계약서 분석은 다음 10 영역 기준. 각 row 의 `dimension_key(s)` 필드가 이 키 중 하나(또는 표준조항은 다중) 와 매핑.

| # | dimension_key | 한국어 라벨 | risk-critical | 비고 |
|---|---|---|---|---|
| 1 | `wage_weekly_rest` | 임금·주휴수당 | | 최저임금 / 주휴수당 |
| 2 | `annual_leave` | 연차유급휴가 | | |
| 3 | `probation` | 수습기간 | | 수습 감액률 |
| 4 | `penalty_predetermined` | 위약금·손해배상 예정 | 위험★ | 근기법 §20 |
| 5 | `dismissal` | 해고예고·해고사유 | 위험★ | 30일 전 예고 등 |
| 6 | `contract_period` | 계약기간·갱신 | | |
| 7 | `non_compete` | 경업금지 | 위험★ | 표준조항 1 row |
| 8 | `overtime_premium` | 가산수당 | | 연장/야간/휴일 50% |
| 9 | `social_insurance` | 4대보험 | | |
| 10 | `severance_pay` | 퇴직금 | | 1년 이상 근속 |

키는 영문 snake_case 그대로 사용.

### 3.1 dimension × 자료 매트릭스 (현 row 기준)

| dimension | 표준 | 판례 | 통계 |
|---|---|---|---|
| 임금·주휴 | O (5) | O (13) | O (9) |
| 연차 | O (5) | O (7) | O (8) |
| 수습 | O (3) | O (16) | O (8) |
| 위약★ | O (1) | O (13) | O (9) |
| 해고★ | O (2) | O (15) | O (8) |
| 계약기간 | O (6) | O (12) | O (9) |
| 경업금지★ | O (1) | O (8) | O (8) |
| 가산수당 | O (3) | O (13) | O (9) |
| 4대보험 | O (3) | O (14) | O (9) |
| 퇴직금 | O (1) | O (10) | O (7) |

10 dim 전부 3 자료에서 row 보유. probation / penalty_predetermined / non_compete / overtime_premium 의 공식 통계 부재 분은 합성 mock 으로 보강 (§6.3 의 historical 결손은 mock 시드 확장 작업으로 해소).

---

## 4. 표준조항

### 4.1 산출 파일

`backend/seed/standard.json`. 현재 18 row.

### 4.2 출처

고용노동부 표준근로계약서 3종 (정규직 / 기간제 / 단시간) 의 핵심 조항을 사람이 발췌·축약하여 row 화. `source` URL 은 고용노동부 공시 페이지.

수집·재추출 pipeline (HWP parse 등) 은 현 코드에 없음. 추가 row 가 필요하면 사람이 해당 조항 텍스트 발췌 후 row 추가.

### 4.3 row 형식 (`backend/seed/standard.json[0]` 실값)

```json
{
  "id": "std-labor_regular-wage-001",
  "base_id": "std-labor_regular-wage",
  "contract_type": "labor_regular",
  "dimension_keys": ["wage_weekly_rest"],
  "title": "임금 (정규직 표준근로계약서 제4조)",
  "text": "사용자는 근로자에게 매월 정해진 임금을 통화로 직접 지급하며, 매주 1일의 유급주휴일을 부여한다. 임금 구성 항목과 계산 방법은 별지로 명시한다.",
  "source": "https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013"
}
```

### 4.4 필드

| 필드 | 타입 | NOT NULL | 비고 |
|---|---|---|---|
| `id` | 문자열 | NOT NULL | prefix `std-`. 형식 `std-<contract_type>-<topic>-<seq>` |
| `base_id` | 문자열 | NOT NULL | id 의 seq 제외 base |
| `contract_type` | 문자열 | NOT NULL | `"labor_regular"` / `"labor_fixed_term"` / `"labor_part_time"` 중 하나 |
| `dimension_keys` | list[문자열] | NOT NULL, ≥1 | §3 의 10 키 중 하나 이상 (다중 매핑 허용) |
| `title` | 문자열 | NOT NULL | 사람 친화 제목 |
| `text` | 문자열 | NOT NULL | 조항 본문 (현 row 들은 원문 발췌가 아닌 축약형) |
| `source` | 문자열 | NOT NULL | `.go.kr` / `.or.kr` suffix |

### 4.5 분량 (현 row 기준)

| contract_type | row 수 |
|---|---|
| `labor_regular` | 10 |
| `labor_fixed_term` | 4 |
| `labor_part_time` | 4 |
| 합계 | 18 |

DoD ≥ 18. 현 18/18.

---

## 5. 판례

### 5.1 산출 파일

`backend/seed/precedents.json`. 현재 55 row.

### 5.2 수집 절차 — `scripts/fetch_precedents.py`

법제처 LawSearch OpenAPI 로 dimension 별 후보를 자동 수집. 환경변수 `LAWSEARCH_API_KEY` 필요.

```bash
export LAWSEARCH_API_KEY=<your_key>
python3 scripts/fetch_precedents.py --per-keyword 3
```

수집 정책 (스크립트 내장):
- 본문 검색 (`search=2`)
- 참조조문 필터 — 응답 `참조조문` 에 `근로기준법` / `근로자퇴직급여` / `최저임금법` / `고용보험법` / `산업안전보건법` / `기간제 및 단시간근로자` / `남녀고용평등` / `노동조합` / `근로자참여` 중 하나 포함된 row 만 통과
- 빈 판결요지 row 제외
- 전역 case_no dedupe

산출: `backend/seed/_raw/precedents_raw.json` (raw 후보, gitignore). 이후 사람 검수 통과 후 `backend/seed/precedents.json` 으로 정제 이관.

### 5.3 dimension 별 키워드 (`scripts/fetch_precedents.py` 의 `DIMENSION_KEYWORDS`)

| dimension | 키워드 |
|---|---|
| `penalty_predetermined` | `근로기준법 제20조`, `위약 예정` |
| `dismissal` | `근로기준법 제26조 해고예고`, `부당해고 구제` |
| `non_compete` | `근로자 경업금지`, `퇴직 후 경업금지` |
| `probation` | `수습근로자 최저임금`, `수습기간 임금` |
| `annual_leave` | `근로기준법 제60조 연차` |
| `wage_weekly_rest` | `최저임금법 위반`, `근로기준법 제55조 주휴` |
| `contract_period` | `기간제 및 단시간근로자 갱신`, `갱신기대권` |
| `overtime_premium` | `근로기준법 제56조 가산임금`, `연장근로 가산수당` |
| `social_insurance` | `근로자 4대보험 가입`, `고용보험 사업주 신고` |
| `severance_pay` | `근로자퇴직급여 보장법 미지급`, `퇴직금 산정` |

### 5.4 row 형식 (`backend/seed/precedents.json[0]` 실값)

```json
{
  "id": "case_616255",
  "dimension_key": "penalty_predetermined",
  "court": "서울고등법원",
  "decided_at": "2025-12-12",
  "case_no": "2024나2013287",
  "summary": "甲 등이 종합 뉴스프로그램 방송사인 乙 주식회사에 기간제근로자인 계약직 그래픽 디자이너로 채용되어 ... (이하 생략)",
  "source": "https://www.law.go.kr/LSW/precInfoP.do?precSeq=616255"
}
```

`id` 는 `case_<판례일련번호>` 형식. `source` 는 법제처 일반 판례 URL (`/LSW/precInfoP.do?precSeq=<일련번호>`).

### 5.5 필드

| 필드 | 타입 | NOT NULL | 비고 |
|---|---|---|---|
| `id` | 문자열 | NOT NULL | prefix `case_` (underscore). 형식 `case_<일련번호>` |
| `dimension_key` | 문자열 | NOT NULL | 단수 (1 판례 = 1 핵심 dimension) |
| `court` | 문자열 | NOT NULL | 법원명 |
| `decided_at` | 문자열 (ISO 날짜) | NOT NULL | 선고일 |
| `case_no` | 문자열 | NOT NULL | 사건번호 (예: `"2020도1234"`) |
| `summary` | 문자열 | NOT NULL | 사실관계 / 판시 요약 |
| `source` | 문자열 | NOT NULL | `law.go.kr` URL |

### 5.6 분량

DoD ≥ 25. 현 55/25 (초과).

dimension 별 분포 (현 기준): 수습 10 / 4대보험 9 / 해고 7 / 가산수당 6 / 임금 5 / 계약기간 5 / 위약 4 / 퇴직 4 / 연차 3 / 경업금지 2.

법원 분포 (현 기준): 대법원 43 / 서울행정 3 / 서울중앙 2 / 기타 (서울고등·대전고등·대구고등·제주지방·대구지방·서울행정) 7.

---

## 6. 통계

### 6.1 산출 파일

`backend/seed/stat.json`. 현재 14 row.

### 6.2 수집 절차

1. 사람이 공공기관 dataset URL 을 직접 연다 (`.go.kr` / `.or.kr` suffix)
2. 해당 수치를 *그대로* 옮겨 적는다 — 가공·평균·percentile 계산 금지
3. `source` 는 *해당 dataset* 의 영구 URL
4. 검수 게이트 5룰 통과 row 만 commit (특히 룰 4 — 공공기관 외 출처 차단)
5. 발표 시점 기준 *3년 이내* 가능하면 우선

### 6.3 dataset URL 참조표 (외부 가이드 — 추가 row 수집 시 참조)

본 표는 코드와 무관한 *수집 가이드*. 현 stat.json 의 row 들이 모두 이 표의 URL 을 쓰는 것은 아님. 가용 7 dimension / 미가용 3 dimension (probation / penalty_predetermined / non_compete 은 공식 통계 부재 — row 자체 부재가 정답).

| dimension | dataset 이름 | URL |
|---|---|---|
| `wage_weekly_rest` | 고용형태별근로실태조사 (시간당 임금) | `https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1295` |
| `annual_leave` | 근로자휴가조사 (문체부) | `https://www.mcst.go.kr/site/s_policy/dept/deptView.jsp?pSeq=2061&pDataCD=0417000000&pType=02` |
| `contract_period` | 사업체기간제근로자현황조사 | `https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1296` |
| `overtime_premium` | 사업체노동력조사 (월별 초과근로) | `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1485` |
| `social_insurance` | 고용보험 피보험자 / 국민연금 / 건강보험 | `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1506` 등 |
| `severance_pay` | 퇴직연금 도입 현황 + 임금체불 | `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1769` 등 |
| `dismissal` | 임금체불 + 중앙노동위원회 부당해고 구제신청 | `https://labor.moel.go.kr/arrstat/arrstat_list.do` 등 |

`kosis.kr` (`.kr` suffix) 은 §2.1 검증 미통과. 같은 통계가 `kosis.go.kr` / `kostat.go.kr` / `laborstat.moel.go.kr` 에 있으면 그쪽 우선 — 현 stat.json 의 row 들 일부는 `kosis.go.kr` 사용 (suffix 통과).

### 6.4 row 형식 (`backend/seed/stat.json[0]` 실값)

```json
{
  "id": "stat-dismissal_arrears-2025",
  "dimension_key": "dismissal",
  "industry": "전산업",
  "year": 2025,
  "value": {
    "total_arrears_100m_krw": 20679,
    "affected_workers": 262304,
    "resolution_rate_pct": 90.2,
    "unresolved_100m_krw": 2035,
    "yoy_change_pct": 1.1
  },
  "source": "https://labor.moel.go.kr/arrstat/arrstat_list.do"
}
```

### 6.5 필드

| 필드 | 타입 | NOT NULL | 비고 |
|---|---|---|---|
| `id` | 문자열 | NOT NULL | prefix `stat-`. 형식 `stat-<dimension>-<year>` |
| `dimension_key` | 문자열 | NOT NULL | 단수 |
| `industry` | 문자열 | NOT NULL | 업종명 또는 `"전산업"` |
| `year` | 정수 | NOT NULL | dataset 발표 연도 |
| `value` | object | NOT NULL | dataset 별로 key 가 다른 dict (아래 6.5.1) |
| `source` | 문자열 | NOT NULL | dataset 영구 URL |

#### 6.5.1 `value` dict 의 key (현 row union)

| key | 단위 | 사용 dimension 예 |
|---|---|---|
| `total_arrears_100m_krw` / `unresolved_100m_krw` | 억원 | dismissal (체불) |
| `affected_workers` | 명 | dismissal |
| `resolution_rate_pct` / `yoy_change_pct` | % | dismissal |
| `workplace_*_thousands` / `regional_thousands` / `total_thousands` | 천명 | social_insurance (건강보험) |
| `workplace_subscribers` / `regional_subscribers` / `voluntary_subscribers` / `total_subscribers` | 명 | social_insurance (국민연금) |
| `nonregular_total_coverage_pct` / `nonregular_eligible_coverage_pct` | % | social_insurance (고용보험) |
| `hourly_krw` / `daily_8hr_krw` / `monthly_209hr_krw` | 원 | wage_weekly_rest (최저임금) |
| `increase_pct` | % | wage_weekly_rest |
| `nonregular_relative_wage_pct` / `monthly_wage_gap_10k_krw` / `relative_wage_trend` | % / 만원 / 추이 | wage_weekly_rest (비정규직 임금) |
| `total_workers` / `fixed_term_workers` / `fixed_term_ratio_pct` | 명 / % | contract_period (기간제 비율) |
| `size_5_299_ratio_pct` / `size_300plus_ratio_pct` / `size_*_workers` | % / 명 | contract_period (사업체 규모별) |
| `avg_tenure_months` / `voluntary_choice_pct` / `written_contract_rate_pct` | 개월 / % | contract_period (비정규직 근속) |
| `avg_used_days` / `avg_special_leave_days` / `size_*_days` | 일 | annual_leave |
| `autonomy_pct` / `unused_compensated_pct` / `fully_compensated_pct` / `partially_compensated_pct` / `unpaid_pct` | % | annual_leave |
| `avg_leisure_cost_10k_krw` | 만원 | annual_leave |
| `total_assets_trillion_krw` / `share_of_private_pension_pct` / `assets_trend_year_end` | 조원 / % / 추이 | severance_pay (퇴직연금) |
| `reference_month` | YYYY-MM | (기간제 등 기준 시점 명시용) |

dataset 별로 단위·key 가 다르므로 dict 표준화 없이 *원본 그대로* 저장. 후처리 (정규화·display) 는 prebake / Solar prompt 가 처리.

### 6.6 분량

DoD ≥ 14. 현 14/14 OK.

dim 별 분포: `wage_weekly_rest` 4 / `social_insurance` 3 / `contract_period` 3 / `annual_leave` 2 / `dismissal` 1 / `severance_pay` 1. probation / penalty_predetermined / non_compete 은 공식 통계 부재 (§6.3). overtime_premium 은 dataset 접근 제한으로 현 미수집 — 후속 보강 시 추가 가능.

---

## 7. 작업 흐름

추가 row 수집 시:

1. 자료 1개 골라 *1-2 row 만 우선* 작성 → 형식 OK 확인 → 본격 수집
2. dimension 별로 row 채워가면서 매트릭스 (§3.1) 의 가용 셀과 대조
3. 검수 게이트 5 룰 위반 row 는 *수집 단계에서 제외*
4. commit

---

## 8. 도구

### 8.1 `scripts/fetch_precedents.py`

판례 자동 수집 — §5.2 참고.

raw 후보를 `backend/seed/_raw/precedents_raw.json` 에 dump → 사람 검수 → `backend/seed/precedents.json` 으로 정제 이관.

### 8.2 사람 검수 책임

- 텍스트 사실 정확성 (특히 판례 `summary` 의 원문 충실도)
- 표준조항의 *임의 수정* 여부 (현 standard.json 의 `text` 가 축약형이라 *표준조항* 라벨 의미 prebake / Solar 비교 시 재확인 필요)
- dimension 매핑의 의미적 적합도
- 통계 수치의 *원본 dataset* 일치

---

## 9. 완료 기준

| 항목 | 기준 | 현 상태 |
|---|---|---|
| `standard.json` | 존재 + row ≥ 18 | 18/18 OK |
| `precedents.json` | 존재 + row ≥ 25 | 55/25 OK |
| `stat.json` | 존재 + row ≥ 14 | 14/14 OK |
| dimension × 자료 가용 셀 | 예상 23개 이상 채워짐 | §3.1 매트릭스 기준 충족 (현 24 셀 채워짐) |

overtime_premium dim 은 dataset 접근 제한으로 stat row 미보유 — DoD 외 후속 보강 대상.

---

## 10. Sample 계약서 (시연 자료)

`backend/seed/samples.yaml` 가 3 sample 메타 (id / title / industry / contract_type / risk_tier / html_path / pdf_path / prebaked_report_id / display_order). 본문은 다음 2 디렉토리에 분리 저장.

- HTML: `backend/seed/samples/sample-{1-normal,2-warn,3-violation}.html`
- PDF: `backend/seed/sample_pdfs/sample-{1-normal,2-warn,3-violation}.pdf`

| id | 제목 | risk_tier | 설명 |
|---|---|---|---|
| sample-1-normal | 스타트업 백엔드 정규직 | low | 표준 부합 |
| sample-2-warn | 카페 단시간 알바 | medium | 수습·주휴·연차 표준 차이 |
| sample-3-violation | IT 외주 계약 | high | 경업금지·위약·해고예고 등 위반 의심 |

`risk_tier` 는 `low` / `medium` / `high` 중 하나 (samples.yaml 에 명시).

samples 는 본 도메인 자료 (표준·판례·통계) 와 별개 — 시연 시 *입력* 으로 쓰이고, 표준·판례·통계는 *비교 대상*.

sample-4 (도장·사인·손글씨 혼재 — Upstage vs ChatGPT 벤치마크용) 는 본 디렉토리와 별개로 `mock_contract/` 폴더에 self-contained 로 격리. 자세한 내용은 `mock_contract/README.md` 참조.
