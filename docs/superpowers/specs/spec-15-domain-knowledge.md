# spec-15 — domain-knowledge

계약돋보기의 *reference 자료* (표준조항 / 판례 / 통계 / Sample 계약서) 를 *해커톤 시연 가능한 분량* 으로 수집·가공·산출하는 spec. 산출물은 `backend/seed/` 하위 JSON + PDF 로, spec-1 §9 prebake 스크립트가 DB (`samples` / `aggregated_stats` / Chroma) + reports 테이블 (sample reports) 로 적재한다. spec-15 의 책임은 *raw 도메인 자료를 seed JSON 으로 변환* + *sample reports 의 narrative profile 보장* 까지이며 그 *이후* (DB 적재 / RAG 알고리즘 / 4단 비교 패널 렌더) 는 다른 spec 영역.

의존: spec-1 (system-architecture), spec-3 (data-model), spec-5 (pii-masking, sample 인적 정보 마스킹 정합), spec-6 (domain-schema, 미생성 — 본 spec 의 dimension 집합 + 매트릭스가 입력으로 들어감), spec-9 (comparison-engine, 미생성 — 본 spec 의 자료를 소비 + 본 spec §10.5 narrative verify 의 알고리즘 제공).

wedge = 사회초년생 근로계약서. dimension·sample narrative 모두 이 wedge 기준.

## 1. Decision log

| ID | 주제 | 결정 |
|---|---|---|
| D-1 | 가공 파이프라인 모델 | **자료별 혼합 (4종 sub-pipeline)**. 표준조항 = Upstage Document Parse + Information Extract 자동 변환 후 사람 검수 / 판례 = 법제처 OpenAPI 또는 공식 웹사이트 수기 입력 (둘 다 허용) / 통계 = 사람 수작업 (공식 dataset 의 수치 직접 입력) / Sample = 사람이 HTML 작성 후 Playwright headless Chromium 으로 PDF 변환. 100% 수작업·100% 자동 모두 기각 (전자 = 5/15 timeframe 위협, 후자 = 통계 dimension 불가 + reference 자료 신뢰도 직격) |
| D-2 | 분석 dimension 세트 | **10 dimension**. (1) 임금+주휴 / (2) 연차 / (3) 수습 / (4) 위약★ / (5) 해고★ / (6) 계약기간 / (7) 경업금지★ / (8) 가산수당 / (9) 4대보험 / (10) 퇴직금. ★ = 변호사법 §109 회피 narrative 의 risk-critical dimension (사회초년생 wedge 의 3대 위험). 4단 비교 패널의 카드 단위 = 사용자 계약서 *조항 단위*, dimension 은 카드의 *metadata 태그* (다중 매핑 가능) |
| D-3 | 미가용 셀 정책 | 10 dimension × 3 자료 = 30 셀 중 *수집할 raw 데이터 자체가 없는 셀* 은 row 자체 부재 (seed JSON 에 entry 없음) + 한국어 라벨 노출 ("수집된 표준조항 없음" / "관련 판례 없음" / "통계 미수집"). 사실성 우선 — 자의적 유사 자료 인용 금지. dimension 자체 제외 (옵션 C) 도 기각 — 경업금지★ 가 판례만 가용해도 4단 패널의 "판례만 비교" 모드로 시연 가능 |
| D-4 | 출처 신뢰성 + 인용 정책 | **공식 출처만 (.go.kr / .or.kr 도메인)**. 표준 = 고용노동부 / 판례 = 법제처 / 통계 = KOSIS·고용노동통계·국세청·국민연금공단·건강보험공단 등 공공기관. 학술 논문 / 외부 service / 자체 측정 (spec-5 §8) 모두 시연 시점 미사용. 모든 row 의 출처 메타 (URL / 발행일 / locator) **강제 (NOT NULL)** + 4단 비교 패널에서 셀 클릭 시 *원본 URL 새 탭 오픈* |
| D-5 | Sample 계약서 3건 + 생성 방법 | **risk tier 3단** (정상 IT 신입 / 주의 카페 단시간 / 위법 의심 IT 외주). 모두 사회초년생 wedge 안. 생성 = HTML 작성 후 **Playwright headless Chromium** 으로 PDF 변환 (재현 가능, narrative 변경 용이, Document Parse 안정 처리). Sample reports = **실제 분석 파이프라인 거친 결과** (prebake 가 sample PDF 를 spec-9 의 RAG/Solar 로 1회 실행 → reports 테이블 적재). narrative profile 보장 책임은 *sample HTML 측* (algorithm 결과에 맞춰 HTML 조항 텍스트 iterative 미세조정, 최대 3 iteration) |

각 결정의 옵션 비교와 기각 이유는 brainstorming + grill-me 10라운드 기록에 보존. 본 문서는 결과만.

## 2. Scope

### 2.1 포함

- 4종 reference 자료의 *seed JSON 산출물* 정의 (스키마, row 분량, 출처 정책)
- 10 dimension 의 키·라벨·설명 (한국어) 표
- 4단 비교 패널 *카드 단위 룰* (카드 = 사용자 조항, dimension = metadata)
- dimension × 자료 가용성 매트릭스 (30 셀 중 어떤 셀이 채워지는가)
- 미가용 셀의 영속·노출 정책 (row 부재 + 한국어 라벨)
- Sample 계약서 3건의 narrative + HTML 템플릿 윤곽 + 인적 정보 가공 룰
- Sample reports 의 narrative profile 보장 절차 (단계 2 iterative)
- 자료별 큐레이션 절차 (사람 검수 게이트 위치)
- seed JSON 파일 구조 + 검증 룰 (spec-1 §9 prebake 가 검사)
- spec-15 완료 정의 (Definition of Done, 두 단계 분리)

### 2.2 제외 (다른 spec 또는 운영 시점으로 위임)

- 도메인 *schema* 정의 (Pydantic 모델 / SQLModel / Chroma collection) → spec-6
- seed JSON 의 DB 적재 스크립트 (`scripts/seed_reference.py`) → spec-1 §9
- 4단 비교 패널 렌더 / 카드 UI / 미가용 셀 시각 디자인 → spec-13 (ui-interactions)
- 4단 비교 패널의 빈 셀 한국어 라벨 *문구 톤* → spec-13 (본 spec 은 라벨 *발생 조건* 만)
- BM25 + Dense + RRF + Reranker 알고리즘 → spec-9 (comparison-engine)
- dimension 별 risk weight → spec-9
- aggregated_stats 의 *운영 시점 자체 측정* (spec-5 §8) — 시연 시점 seed JSON 미산출
- 법제처 OpenAPI 인증·rate limit·실패 처리 — spec-15 산출 *시점* 의 사람 큐레이션 절차 안에서 끝남 (런타임 호출 없음)
- 판례·통계의 *분기별 갱신* 자동화 — 해커톤 후 운영 시점

## 3. 가공 파이프라인 모델 (D-1)

4종 sub-pipeline 각각의 입력·자동 단계·검수 게이트·출력.

### 3.1 표준조항 sub-pipeline

```
입력 (raw)                     자동                            검수                 출력
──────────────                 ────                            ────                 ────
고용노동부 표준    →   Upstage Document Parse  →   Information Extract  →   사람 검수   →   backend/seed/
근로계약서 PDF 3종      (HTML 변환 + 표 보존)        (조항·항목 단위 추출)     (dim 매핑)         standard_clauses.json
(정규직/기간제/단시간)
```

표준계약서 종류 = **3종** (정규직 / 기간제 / 단시간). 외국인·청소년은 wedge 와 거리. 5종 (spec-1 line 529 원안) 은 본 spec 에서 3종으로 좁힘 — spec-1 §9 / line 529 보정 trigger.

분리 입도 = **조항 또는 번호 항목 단위** (제1조·제2조... 형식 또는 1./2./3.... 번호 항목 — 실제 PDF 구조에 따라 작업 단계 결정).

수집 대상: 고용노동부 표준근로계약서 (정규직 / 기간제 / 단시간 — 각 8-12 항목 *추정*, 작업 단계 실측 후 갱신). dimension 매핑 row 수 = 항목별 1-2 dimension → **추정 25-40 row** (실측 후 보정).

### 3.2 판례 sub-pipeline

```
입력 (raw)                  자동                              검수                  출력
──────────────              ────                              ────                  ────
법제처 OpenAPI    →   메타 추출 (사건번호/날짜/  →   사람 큐레이션 (관련성  →  backend/seed/
(또는 공식 웹사이트)    법원/요지/판결문 URL)         높은 N건 dimension 매핑)    precedents.json
```

§8.3 의 두 경로 (OpenAPI vs 웹사이트 수기) 중 인증키 보유 여부에 따라 선택.

대상 검색 키워드 (dimension 별):
- 위약 / 손해배상 예정 → "근로기준법 제20조"
- 해고예고 → "해고예고 / 해고무효"
- 경업금지 → "경업금지 약정 효력"
- 수습 → "수습기간 임금"
- 연차 → "연차유급휴가"
- 기타 dimension 은 사람이 키워드 선정

수집 N건 = **30건** (dimension 평균 3건). 큐레이션 절차 = 자동 추출된 메타 리스트에서 사람이 "사회초년생 wedge 의 risk 카드 narrative 와 부합하는가" 기준으로 골라 dimension 매핑.

### 3.3 통계 sub-pipeline

```
입력 (raw)                          자동              검수·입력             출력
──────────────                       ────              ────────              ────
KOSIS / 고용노동통계 /    →   (자동 없음)     →   사람이 수치 직접  →  backend/seed/
국세청 / 국민연금공단 등                              입력 (dimension·연도   stats.json
공공기관 .go.kr / .or.kr                                ·dataset URL 명시)
```

사람이 공식 dataset URL 을 열고 *해당 수치* 만 옮겨 적음. 가공·평균·percentile 계산 금지 (원본 dataset 의 *공식 발표 수치* 만).

dataset 예시:
- 임금+주휴: 고용노동부 "고용형태별근로실태조사" → 평균 시간당 임금
- 연차: 동 조사 → 평균 연차일수
- 4대보험: 국민연금공단 (`nps.or.kr`) 가입률
- 계약기간: 고용형태별근로실태조사 → 평균 계약기간

수집 row 수 = **dimension 별 1-2 row** (연도별 분기 가능). 다중 dataset 평균은 *자의적 가공* 으로 간주 금지.

### 3.4 Sample 계약서 sub-pipeline

```
입력 (raw)                  자동                              검수             출력
──────────────              ────                              ────             ────
3건 narrative 시나리오  →   HTML 템플릿 작성 +    →   사람이 PDF       →  backend/seed/
(정상/주의/위법)             Playwright headless                내용 검토 +        sample_pdfs/*.pdf
                              Chromium PDF 변환                   인적 정보 가공     + samples.yaml
```

§10 에 narrative · HTML 골격 · 인적 정보 룰 · narrative verify 절차 명시.

### 3.5 검수 게이트 룰

모든 sub-pipeline 의 *사람 검수* 단계에서 다음 5 룰 위반 시 row 제거 (= seed 미포함):

1. 출처 URL 부재 또는 깨진 링크
2. dimension 매핑 모호 (2개 이상 dimension 에 걸침, 어느 쪽인지 판단 불가 — standard 자료는 다중 매핑 허용이라 *모든 dimension 모호* 인 경우만 제외)
3. 판례의 *현행법 미반영* (구법 사건, 현행 근기법과 정합 안 함)
4. 통계의 dataset 출처가 *공공기관 외* (`.go.kr` / `.or.kr` 도메인 외 블로그·뉴스·논문 인용 차단)
5. 표준조항의 *임의 수정* (고용노동부 원본 외 어떤 변형도)

### 3.6 작업 ordering (두 단계 분리)

D-5 의 sample reports = 실제 분석 채택 + narrative 보장 책임 = sample HTML 측 iterative 조정 결정으로 spec-15 작업이 두 단계로 분리.

| 단계 | 입력 | 산출 | 완료 조건 | spec-9 의존 |
|---|---|---|---|---|
| (1) | dimension 집합 (§4) + 매트릭스 (§5) + 출처 정책 (§6) | 4종 seed JSON 파일 + sample PDF 초안 3건 + `samples.yaml` | DoD 1-4 + §11.3 검증 통과 row 만 | 없음 (spec-9 와 병행 시작 가능) |
| (2) | 단계 (1) 산출물 + spec-9 완료 알고리즘 | sample reports 영속 (reports 테이블 row 3개) + sample PDF 최종본 | DoD 5-7 + sample reports 의 실제 risk profile 이 §10.2 narrative table 의 tier 와 일치 | 완료 필수 |

**iterative 회로** (단계 2): prebake 실행 → reports.json 출력 → §10.2 narrative table 과 대조 → 불일치 시 sample PDF 의 조항 텍스트 미세조정 → 재 prebake. 최대 3 iteration 안에서 수렴 목표. 4 iteration 도달 시 narrative table 자체 조정 (red 5-6 → red 3-4 등 현실적 tier 로 후퇴).

## 4. 분석 dimension 세트 (D-2)

| # | dimension_key | label (한국어) | risk-critical | 비고 |
|---|---|---|---|---|
| 1 | `wage_weekly_rest` | 임금·주휴수당 | | 최저임금 위반 자체 탐지 필요 |
| 2 | `annual_leave` | 연차유급휴가 | | |
| 3 | `probation` | 수습기간 | | 수습 감액률 (최저임금의 90% 미만 = 위반) |
| 4 | `penalty_predetermined` | 위약금·손해배상 예정 | ★ | 근기법 §20 위반 의심 카드 |
| 5 | `dismissal` | 해고예고·해고사유 | ★ | 30일 미만 통보 / 사유 모호 |
| 6 | `contract_period` | 계약기간·갱신 | | |
| 7 | `non_compete` | 경업금지 | ★ | 표준조항 없음 (D-3 미가용 셀 발생) |
| 8 | `overtime_premium` | 가산수당 (연장/야간/휴일) | | |
| 9 | `social_insurance` | 4대보험 | | 통계 source = 국민연금공단 / 건강보험공단 |
| 10 | `severance_pay` | 퇴직금 | | |

`dimension_key` 는 snake_case 영문. seed JSON / DB / Chroma collection / spec-9 의 prompt 변수 모두 이 키 사용. label 한국어는 4단 비교 패널 헤더에만.

**4단 비교 패널 카드 단위 룰** (spec-9 D-1 으로 닫힘):

- *카드 단위 = 사용자 계약서의 조항 중 **dimension 매핑된 조항만*** (1 매핑 조항 → 1 카드). 사실 기술 조항 (제1조 계약당사자, 제2조 계약기간 시작일 같은 dimension 무관 조항) 은 카드 미생성
- *dimension 은 카드의 metadata 태그* — 1 카드에 dimension 다중 매핑 가능 (예: 사용자가 *임금·복지* 한 조항으로 묶어 작성한 경우). 다중 매핑 카드의 risk-critical 우선 후처리는 spec-9 §4.5
- 4단 패널의 *비교 셀* (표준·판례·통계) 은 *그 카드의 dimension(s) 에 해당하는 자료* 를 검색·인용
- 매핑 통과 카드가 0개인 경우 spec-9 는 `NoClausesError` 로 분석 fail (RFC 7807 `analysis_no_clauses`)

dimension 의 *risk weight* (각 dimension 이 risk score 에 얼마나 기여하는가) 는 spec-9 영역, 본 spec 미정.

## 5. dimension × 자료 가용성 매트릭스 (D-3)

| # | dimension | 표준조항 | 판례 | 통계 | 가용 셀 수 |
|---|---|---|---|---|---|
| 1 | 임금·주휴 | O | O | O | 3 |
| 2 | 연차 | O | O | O | 3 |
| 3 | 수습 | O | O | △ (미가용 가능) | 2-3 |
| 4 | 위약★ | O (§20 금지) | O | X (공식 통계 부재) | 2 |
| 5 | 해고★ | O | O | △ | 2-3 |
| 6 | 계약기간 | O | O | O | 3 |
| 7 | 경업금지★ | X (표준 미포함) | O | X | 1 |
| 8 | 가산수당 | O | O | O | 3 |
| 9 | 4대보험 | O | △ | O (`.or.kr` 공공기관) | 2-3 |
| 10 | 퇴직금 | O | O | O | 3 |

`O` = 본 spec 산출 row 존재, `△` = 사람 큐레이션 결과에 따라 결정 (검수 게이트 통과 시 채움), `X` = 미가용 셀 확정 (한국어 라벨 노출).

매트릭스 *총 가용 셀* 예상 = **23-26 / 30**. 미가용 셀은 4-7개. 4단 비교 패널에서 4-7개 카드의 *일부 영역* 이 미가용 라벨로 표시됨.

### 5.1 미가용 셀의 영속

`backend/seed/*.json` 에는 미가용 셀에 대한 row 가 *없음* (= 단순히 부재). spec-9 가 4단 비교 패널 조립 시 *해당 dimension × 자료 셀이 비어 있음* 을 감지하면 한국어 라벨 노출 (라벨 문구는 spec-13).

### 5.2 미가용 라벨 문구 (잠정, spec-13 에 최종 위임)

| 자료 | 미가용 라벨 (한국어) |
|---|---|
| 표준조항 | "표준근로계약서에 해당 조항이 없습니다" |
| 판례 | "관련 판례가 수집되지 않았습니다" |
| 통계 | "공식 통계가 수집되지 않았습니다" |

문구 톤 (단호 vs 부드러움 / 보충 안내 추가 여부) 은 spec-13 영역.

## 6. 자료 출처 + 인용 정책 (D-4)

### 6.1 공식 출처만 (.go.kr / .or.kr)

| 자료 | 공식 출처 예시 |
|---|---|
| 표준조항 | 고용노동부 (www.moel.go.kr) |
| 판례 | 법제처 LawSearch OpenAPI 또는 웹사이트 (www.law.go.kr) |
| 통계 | KOSIS (kosis.kr) · 고용노동통계 (laborstat.moel.go.kr) · e-나라지표 (index.go.kr) · 국세청 (nts.go.kr) · 국민연금공단 (nps.or.kr) · 건강보험공단 (nhis.or.kr) |

학술 논문 / 외부 service / 자체 측정 모두 시연 시점 미사용.

### 6.2 출처 메타 강제 (NOT NULL)

모든 자료 row 는 다음 4 필드를 *반드시* 포함:

| 필드 | 예시 |
|---|---|
| `source_type` | `standard` / `case` / `stat` |
| `source_url` | `https://www.law.go.kr/판례/대법원-2020도1234` |
| `source_title` | "대법원 2020도1234 판결 (경업금지 약정의 효력)" |
| `source_published_at` | ISO8601 날짜 (`2020-05-14`) |
| `source_locator` | 조항번호 (`제20조`) / 사건번호 (`2020도1234`) / dataset 인덱스 (`KOSIS-117-2023`) |

검수 게이트 (§3.5 룰 1) 에서 부재·깨진 row 제거.

### 6.3 클릭 가능 인용

4단 비교 패널의 각 셀이 *해당 row* 의 `source_url` 을 a tag 로 노출 (새 탭 `target="_blank" rel="noopener"`). 시연 효과: 평가단이 "이거 어디서 가져왔어?" 묻기 전에 *직접 클릭* 가능. "사실만 제공" narrative 의 demo 핵심 액션.

## 7. 표준조항 자료 spec

### 7.1 산출 파일

`backend/seed/standard_clauses.json`

```json
[
  {
    "id": "std_regular_05",
    "contract_type": "regular",
    "clause_number": "제5조",
    "clause_title": "임금",
    "clause_text": "1. 임금: 월 ____원\n2. 임금지급일: 매월 ____일\n...",
    "dimension_keys": ["wage_weekly_rest"],
    "source_type": "standard",
    "source_url": "https://www.moel.go.kr/...",
    "source_title": "표준근로계약서 (정규직)",
    "source_published_at": "2023-01-01",
    "source_locator": "제5조"
  }
]
```

**핵심**: `dimension_keys` 는 *list* (NOT NULL, 최소 1 element). 한 조항이 여러 dimension 에 걸치는 경우 list 에 다중 element. Chroma 인덱싱은 *조항 단위 1 vector* (중복 없음), dimension 매칭은 metadata filter 로.

### 7.2 row 분량

| contract_type | 항목 수 (추정) | dimension 매핑 row 수 (추정) |
|---|---|---|
| `regular` (정규직) | ≈8-12 | ≈8 |
| `fixed_term` (기간제) | ≈8-12 | ≈8 |
| `part_time` (단시간) | ≈8-12 | ≈8 |
| 합계 | ≈25-35 | ≈24 |

*추정치*, 작업 단계 실측 후 갱신. DoD 1 의 "row ≥ 18" 은 *최소 안전 마진*. 실측 결과 미달 시 항목 입도 세분화 또는 `dimension_keys` 다중 element 부여로 충족.

### 7.3 절차

1. 고용노동부 표준근로계약서 PDF 3종 다운로드 (`docs/legacy/` 외 별도 폴더, gitignore 또는 commit 결정은 작업 단계)
2. Upstage Document Parse 호출 → HTML 변환 (조항·항목 단위 헤딩 보존)
3. Information Extract 호출 → 조항·항목 단위 JSON 추출 (사용자 정의 스키마)
4. 사람이 결과 검토 + `dimension_keys` list 수기 입력
5. 검수 게이트 5 룰 통과 row 만 commit

## 8. 판례 자료 spec

### 8.1 산출 파일

`backend/seed/precedents.json`

```json
[
  {
    "id": "case_2020_do_1234",
    "case_number": "대법원 2020도1234",
    "court": "대법원",
    "decided_at": "2020-05-14",
    "title": "경업금지 약정의 효력 한계",
    "summary": "사회초년생 IT 직군의 24개월 경업금지 약정이 직업선택의 자유를 과도하게 제한한 것으로 무효 판단된 사례",
    "key_holding": "경업금지 약정의 유효성은 기간·지역·대상직무·근로자 지위·대가 등을 종합적으로 고려하여 판단",
    "dimension_key": "non_compete",
    "source_type": "case",
    "source_url": "https://www.law.go.kr/판례/...",
    "source_title": "대법원 2020도1234 판결",
    "source_published_at": "2020-05-14",
    "source_locator": "2020도1234"
  }
]
```

판례는 `dimension_key` 단수 (한 판례 = 핵심 dimension 1개). `key_holding` (판시사항) 은 spec-9 의 Solar 비교 prompt 에 들어가는 *비교 근거 텍스트* — 길이 제한 200자 권장.

### 8.2 row 분량

총 ≈30건. dimension 별 평균 3건 (경업금지 / 위약 / 해고 = 4-5건씩, 통계 가용 dimension = 2건씩).

### 8.3 절차 (두 경로 허용)

인증키 보유 여부에 따라 선택 가능. 둘 다 동일 검수 게이트 통과 후 commit.

**경로 A (인증키 보유)**:

1. 법제처 LawSearch OpenAPI 인증키는 환경변수 `LAWSEARCH_API_KEY` 로 주입 (값은 `.env`, git 미포함)
2. dimension 별 키워드로 검색 호출 (수동, 1회성)
3. 응답 JSON 의 *메타* (사건번호 / 날짜 / 법원 / 판시사항 / URL) 만 추출
4. 사람이 사회초년생 wedge 와 부합도 평가 후 N건 선택
5. `summary` / `key_holding` 은 사람이 *판시사항 텍스트 발췌* (자의적 요약 금지)
6. 검수 게이트 5 룰 통과 row 만 commit

**경로 B (인증키 미보유 또는 시간 부족)**:

1. 법제처 공식 웹사이트 (www.law.go.kr) 에서 dimension 별 키워드 검색
2. 검색 결과 화면에서 사회초년생 wedge 부합 케이스 N건 선택
3. 각 케이스의 사건번호 / 날짜 / 법원 / 판시사항 / URL 을 사람이 수기 입력
4. 이하 경로 A 의 5-6 단계 동일

두 경로 모두 출처 URL 의 host suffix 가 `.go.kr` 또는 `.or.kr` 통과 (§11.3 룰 5).

## 9. 통계 자료 spec

### 9.1 산출 파일

`backend/seed/stats.json`

```json
[
  {
    "id": "stat_wage_2023",
    "dimension_key": "wage_weekly_rest",
    "metric_name": "임금근로자 평균 시간당 임금",
    "value_numeric": 22748,
    "value_unit": "원/시간",
    "value_label": "22,748원 (2023년 6월 기준)",
    "industry": null,
    "year": 2023,
    "source_type": "stat",
    "source_url": "https://kosis.kr/statHtml/...",
    "source_title": "고용형태별근로실태조사 (시간당 임금)",
    "source_published_at": "2024-03-15",
    "source_locator": "KOSIS-117-2023"
  }
]
```

통계도 `dimension_key` 단수. `value_label` 은 4단 비교 패널에 그대로 노출되는 *사람 친화 문자열*. `value_numeric` + `value_unit` 은 spec-9 가 사용자 계약서 수치와 *비교 연산* 할 때 사용. `industry` NULL 허용 (= 전 업종 평균).

### 9.2 row 분량

dimension 별 1-2 row (연도별 분기 가능). 총 ≈14-20 row. 미가용 dimension (위약 / 경업금지) 은 *row 자체 없음*.

### 9.3 절차

1. 사람이 공공기관 dataset URL 을 *직접* 연다 (`.go.kr` / `.or.kr` suffix)
2. 해당 수치를 *그대로* 옮겨 적는다 (가공·평균·percentile 계산 금지)
3. `source_url` 은 *해당 dataset* 의 영구 URL (dataset ID 명시)
4. 검수 게이트 5 룰 통과 row 만 commit (특히 룰 4 — 공공기관 외 출처 차단)
5. dataset 의 *발표 시점* (`source_published_at`) 이 *시연 시점 기준 3년 이내* — 더 오래된 경우 더 최신 발표가 있는지 확인

## 10. Sample 계약서 자료 spec (D-5)

### 10.1 산출 파일

```
backend/seed/sample_pdfs/
├── sample-1-normal.pdf       # 정상 IT 신입
├── sample-2-warn.pdf         # 주의 카페 단시간
├── sample-3-violation.pdf    # 위법 의심 IT 외주
backend/seed/samples.yaml      # 메타
backend/seed/samples/
├── sample-1-normal.html      # HTML 원본 (build_samples 입력)
├── sample-2-warn.html
└── sample-3-violation.html
```

id 는 risk profile 친화 식별자 (`sample-1-normal` / `sample-2-warn` / `sample-3-violation`). risk tier·narrative 는 `samples.yaml` 의 별도 필드로 (id 와 무관).

### 10.2 narrative (목표 risk profile)

본 표는 prebake 실행 후 실제 reports 의 risk profile 이 *일치해야 할 목표*. 일치 보장 책임은 sample HTML 측 (§10.5 iterative 회로).

| Sample | 직군 / 형태 | risk profile (목표) | 시연 효과 |
|---|---|---|---|
| 1. 정상 IT 신입 | 스타트업 백엔드 정규직 | 위반 0 (red/amber 0건). dimension 매핑 5-6건 모두 green → spec-9 옵션 Q drop → 시각 카드 0건 | summary 라인 "총 N 조항 검토 / 위반 0 / 부합 5~6" 강조 + RiskList 빈 영역 안내 ("표준에 부합하는 계약입니다") = "내 계약은 표준에 부합" 안심 시연. 단 sample 1 의 *최소 1개 amber* 가 시각적 데모 다양성 유지에 유리하면 §10.5 iterative 회로에서 HTML 미세 조정으로 amber 1건 (예: 연차 산정 불명확) 확보 권장 |
| 2. 주의 카페 알바 | 단시간 근로 (주 15시간) | 수습 70% / 주휴 명시 약함 / 연차 누락 / 위약 모호 | 카드 amber 3-4건 = "이런 항목은 표준보다 불리, 검토 권장" |
| 3. 위법 의심 IT 외주 | 형식상 프리랜서 / 실질 근로 | 경업금지 24개월★ / 위약 200만원★ / 해고예고 미명시★ / 수습 50% | 카드 red 5-6건 + "변호사 상담 연결" CTA = "이건 변호사 상담 적극 권장" |

모두 사회초년생 narrative.

### 10.3 samples.yaml 메타

```yaml
samples:
  - id: sample-1-normal
    title: "스타트업 백엔드 정규직 (정상)"
    industry: "IT"
    contract_type: "regular"
    description: "표준에 부합하는 정규직 계약서 예시"
    prebaked_report_id: "rpt_sample-1-normal"
    risk_tier: "low"

  - id: sample-2-warn
    title: "카페 단시간 (주의)"
    industry: "외식"
    contract_type: "part_time"
    description: "수습·주휴·연차 등 표준과 차이가 있는 사례"
    prebaked_report_id: "rpt_sample-2-warn"
    risk_tier: "medium"

  - id: sample-3-violation
    title: "IT 외주 (위법 의심)"
    industry: "IT"
    contract_type: "fixed_term"
    description: "경업금지·위약 등 법령 위반 의심 조항 포함 사례"
    prebaked_report_id: "rpt_sample-3-violation"
    risk_tier: "high"
```

`prebaked_report_id` 는 spec-1 §9 prebake 가 *단계 (2)* 에서 sample PDF 를 실제 파이프라인으로 1회 분석 후 reports 테이블에 insert 한 row 의 id. Mode A 진입 시 GET /api/v1/reports/{prebaked_report_id} 응답이 곧 4단 비교 패널 데이터.

### 10.4 HTML → PDF 변환 절차

**도구**: Playwright headless Chromium (단일 선택). weasyprint 는 CSS 호환 한계로 기각.

절차:

1. `backend/seed/samples/sample-{1-normal,2-warn,3-violation}.html` 에 sample 3건 HTML 작성 (Tailwind / 단순 CSS)
2. `backend/scripts/build_samples.py` 가 Playwright headless Chromium 실행 → 각 HTML → PDF. dual mode: `--build` (Playwright 실 빌드) / `--use-existing` (기존 PDF 위치에서 복사). default = `--use-existing`
3. PDF 가 Document Parse 가 안정 처리하는 *정형 구조* 인지 사람이 검토 (헤딩·표 보존)
4. 검토 통과 시 `backend/seed/sample_pdfs/` commit

`pyproject.toml` 의 dev dependency 에 `playwright` 추가 (production 미포함, 작업 시점 도구).

HTML 템플릿 골격 (sample 1 예시):

```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: 'Noto Sans KR', sans-serif; padding: 40px; line-height: 1.6; }
    h1 { text-align: center; }
    .clause { margin-top: 24px; }
    .clause-title { font-weight: bold; }
  </style>
</head>
<body>
  <h1>근로계약서</h1>
  <p>사용자 (이하 "갑") 주식회사 테크스타트와 근로자 (이하 "을") 김민수는 다음과 같이 근로계약을 체결한다.</p>

  <div class="clause">
    <div class="clause-title">제1조 (계약기간)</div>
    <p>2026년 6월 1일부터 기간의 정함 없는 정규직으로 한다.</p>
  </div>

  <!-- 임금 / 근로시간 / 휴게 / 연차 / 4대보험 / 퇴직금 등 -->
</body>
</html>
```

전체 HTML 은 spec-15 *작업 시점* 에 작성 — 본 spec 은 골격만.

### 10.5 Sample 인적 정보 가공 + narrative verify

#### 10.5.1 인적 정보 가공 룰

각 sample PDF 의 인적 정보는 *현실적 가공 이름* (실재 인물·기업과 우연 일치 회피 가능한 조합). spec-5 PII 마스킹 발동 그대로 — sample reports 의 인적 정보 영역이 마스킹된 상태로 4단 비교 패널 표시.

| Sample | 회사명 (가공) | 근로자명 (가공) | 주소 (가공) | 사업자번호 (가공 10자리) |
|---|---|---|---|---|
| 1 | 주식회사 테크스타트 | 김민수 | 서울특별시 종로구 세종대로 1 | 123-45-67890 |
| 2 | 카페 모닝브루 | 박지영 | 서울특별시 마포구 와우산로 50 | 234-56-78901 |
| 3 | 주식회사 IT파트너스 | 이도현 | 경기도 성남시 분당구 정자일로 100 | 345-67-89012 |

위 값은 *명백히 가공* 된 조합. spec-5 의 B 집합 (강 식별자 — 실명·사업자번호·주소·연락처) 패턴에 정상 발동.

#### 10.5.2 narrative verify (단계 2 iterative)

prebake 실행 후 실제 reports 의 risk profile 이 §10.2 의 목표와 일치하는지 검증.

절차:

1. 단계 (1) 의 sample PDF 초안 commit
2. spec-9 완료 후 prebake 스크립트가 sample 3건을 실제 파이프라인으로 분석
3. 출력 reports row 의 카드 색 분포 (녹/amber/red 카드 수) 를 §10.2 와 대조
4. 불일치 시:
   - sample 1 (정상) 인데 red/amber 잡힘 → 해당 카드의 근거 조항을 sample 1 HTML 에서 *더 표준에 가깝게* 수정 (예: 수습 조항 모호하면 명확하게 또는 제거)
   - sample 3 (위법) 인데 red 부족 → 위법 조항을 *더 명백하게* 강화 (예: 위약 100만원 → 200만원, 경업금지 12개월 → 24개월)
5. HTML 수정 후 build_samples.py 재실행 → 단계 (2) 재진입
6. 최대 3 iteration 안에서 §10.2 와 일치 → 단계 (2) 완료
7. 4 iteration 도달 시 §10.2 narrative table 자체 조정 (현실 가능한 tier 로 후퇴)

iteration 비용은 *Upstage 호출 비용 × 3 sample × N iteration*. 작업자가 비용 모니터링 (spec-14 admin 대시보드 활용).

## 11. seed JSON 스키마 윤곽

본 spec 은 *어떤 필드가 NOT NULL 인지* + *어떤 row 가 검수 게이트를 통과해야 하는지* 만 정한다. Pydantic 모델 / 정확한 type / DB 적재 컬럼은 spec-6 영역.

### 11.1 공통 필드 (모든 자료)

| 필드 | NULL | 비고 |
|---|---|---|
| `id` | NOT NULL | string, 자료별 prefix (`std_` / `case_` / `stat_`) |
| `source_type` | NOT NULL | `standard` / `case` / `stat` |
| `source_url` | NOT NULL | URL 형식 검증 (spec-1 §9 prebake) |
| `source_title` | NOT NULL | 사람 친화 |
| `source_published_at` | NOT NULL | ISO8601 날짜 |
| `source_locator` | NOT NULL | 조항번호 / 사건번호 / dataset ID |

### 11.2 자료별 고유 필드

| 자료 | 필드 | dimension 매핑 |
|---|---|---|
| standard | `contract_type` / `clause_number` / `clause_title` / `clause_text` | `dimension_keys: list[str]` (NOT NULL, ≥1) |
| case | `case_number` / `court` / `decided_at` / `title` / `summary` / `key_holding` | `dimension_key: str` (NOT NULL) |
| stat | `metric_name` / `value_numeric` / `value_unit` / `value_label` / `industry` (NULL) / `year` | `dimension_key: str` (NOT NULL) |

### 11.3 검증 룰 (spec-1 §9 prebake 가 실행)

prebake 진입 시:

1. JSON parse 성공 — 실패 시 prebake abort, 에러 stdout
2. 공통 필드 NOT NULL 검증 — 1개라도 누락 시 row 제외 + WARN log
3. dimension 매핑 검증 — `dimension_keys` (standard) 의 모든 element 또는 `dimension_key` (case/stat) 가 §4 의 10 dimension 안에 있는지
4. `source_type` 이 `standard` / `case` / `stat` 셋 중 하나인지
5. `source_url` 의 host suffix 가 `.go.kr` 또는 `.or.kr` 인지 (`host.endswith('.go.kr') or host.endswith('.or.kr') or host in {'go.kr', 'or.kr'}`). 미통과 시 row 제외 + WARN log
6. `source_published_at` 가 ISO8601 파싱 가능한지

5번이 §3.5 검수 게이트 룰 4 (공공기관 외 출처 차단) 의 *자동화 backstop*.

## 12. spec-15 완료 정의 (DoD)

DoD 가 두 단계로 분류. 단계 (1) 의 1-4 충족 + 단계 (2) 의 5-7 충족 시 spec-15 완료.

### 12.1 단계 (1) — spec-9 무관

1. `backend/seed/standard_clauses.json` 존재, row ≥ 18 (3종 × 6 dimension 평균), §11.3 검증 통과
2. `backend/seed/precedents.json` 존재, row ≥ 25, §11.3 검증 통과
3. `backend/seed/stats.json` 존재, row ≥ 14 (통계 가용 7-8 dimension × 1-2 row), §11.3 검증 통과
4. `backend/seed/sample_pdfs/` 에 3 PDF + `samples.yaml` 존재, PDF 각각 Document Parse 통과 (수동 1회 검증)

### 12.2 단계 (2) — spec-9 완료 의존

5. spec-1 §9 prebake 스크립트가 *오류 없이* 모든 seed JSON 적재 (검증 통과 row 만) + sample 3건 분석 후 reports row 3개 영속
6. dimension × 자료 가용성 매트릭스 (§5) 의 *예상 가용 셀* 23개 이상 실제 채워짐
7. sample reports 의 실제 risk profile 이 §10.2 narrative table 의 tier 와 일치 (정상=녹 다수 / 주의=amber 2-4 / 위법=red 4-6) — §10.5.2 iterative 회로 수렴

## 13. 위임 (다른 spec 영역)

| 영역 | 위임 spec | 본 spec 와의 인터페이스 |
|---|---|---|
| Pydantic 모델 / SQLModel / Chroma collection schema | spec-6 | 본 spec §11 의 필드 표가 입력 |
| seed JSON DB 적재 (`scripts/seed_reference.py`) | spec-1 §9 | 본 spec 의 산출물 4종이 입력 |
| Sample reports prebake (sample PDF → 실제 분석 → reports row insert) | spec-1 §9 + spec-8 | 본 spec §10.5.2 의 iterative 회로 |
| BM25 + Dense + RRF + Reranker 알고리즘 | spec-9 | 본 spec 의 seed JSON 이 retrieval 자료 |
| 4단 비교 패널 카드 단위 룰 (카드 = 사용자 조항, dimension = metadata 태그) | spec-9 | 본 spec §4 가 *미리 고정* 한 정책, spec-9 가 수용 |
| 4단 비교 패널 렌더 / 카드 UI | spec-13 | 본 spec 의 dimension 키 + 매트릭스 |
| 미가용 라벨 한국어 문구 톤 | spec-13 | 본 spec §5.2 가 *발생 조건* 만 정의 |
| 사용자 계약서 분석 시점 RAG 활용 | spec-9 | 본 spec 의 자료 *소비* |
| dimension 별 risk weight | spec-9 | 본 spec 은 dimension 집합만, weight 미정 |
| dimension 미매핑 카드 (사용자 조항이 10 dimension 어디에도 안 걸침) 처리 룰 | spec-9 | 본 spec 영역 외 |
| Sample PII 마스킹 발동 | spec-5 | 본 spec §10.5.1 의 가공 인적 정보가 spec-5 의 B 집합 패턴에 정상 발동 |
| Sample HTML 작성과 algorithm 변경의 협력 | spec-9 + spec-15 단계 (2) | spec-9 algorithm 변경 시 §10.5.2 iterative 회로 재진입 가능 |
| aggregated_stats (자체 측정) | spec-5 §8 + spec-9 | 본 spec 미산출 — 운영 시점 |
| OpenAPI 호출의 런타임 처리 (rate limit / 인증) | 없음 (런타임 호출 없음) | 본 spec 의 사람 큐레이션 단계에서 끝남 |

## 14. 확정 사항 요약 (후속 spec 의 전제)

- **dimension 집합 10개** (`wage_weekly_rest` / `annual_leave` / `probation` / `penalty_predetermined` / `dismissal` / `contract_period` / `non_compete` / `overtime_premium` / `social_insurance` / `severance_pay`) — spec-6 / spec-9 / spec-3 (`aggregated_stats.dimension_key`) 의 enum 입력
- **4단 비교 패널 카드 단위 룰**: 카드 = 사용자 조항 단위, dimension = 카드의 metadata 태그 (다중 매핑 가능) — spec-9 가 수용해야 할 정책
- **dimension × 자료 매트릭스** §5 — 미가용 셀 4-7개 발생, spec-9 의 4단 비교 패널 빈 셀 처리 룰 필수
- **자료 4종 산출 파일** `backend/seed/{standard_clauses,precedents,stats}.json` + `sample_pdfs/` — spec-1 §9 prebake 입력
- **standard 자료의 `dimension_keys` list 화** — Chroma 인덱싱은 조항 단위 1 vector, dimension 매칭은 metadata filter
- **공식 출처만 (.go.kr / .or.kr suffix)** + 출처 메타 NOT NULL — spec-1 §9 prebake 검증 룰 추가
- **Sample 3건 risk tier 3단** (정상/주의/위법) + 실제 분석 거친 reports row (prebake 단계 2) + narrative profile 보장 책임 = sample HTML 측 iterative — Mode A 시연 narrative
- **표준계약서 종류 3종** (정규직/기간제/단시간) — spec-1 line 529 의 "5종" 보정 trigger
- **dimension_key(s) 명명 규약** snake_case 영문 — spec-6 / spec-9 / spec-3 모두 이 키 사용
- **검수 게이트 5 룰** — seed 산출 시점 사람 작업 절차 (자동화 백업이 §11.3)
- **두 단계 작업 ordering** — 단계 (1) spec-9 무관 + 단계 (2) spec-9 완료 의존 (§3.6)
- **Sample PII** — 가공 인적 정보 + spec-5 마스킹 발동 그대로 (§10.5.1)
- **Sample PDF 변환 도구** — Playwright headless Chromium 단일 (§10.4)

## 15. 선행 spec 보정 필요 (본 spec 가 trigger)

후속 plan 단계 진입 시 적용:

- **spec-1 line 529**: "표준근로계약서 5종" → "표준근로계약서 3종 (정규직 / 기간제 / 단시간)". 외국인·청소년·건설일용 미수집
- **spec-1 §9 prebake 검증 룰**: §11.3 의 6 룰 추가 (특히 `.go.kr` / `.or.kr` suffix 매칭, `dimension_keys` list 검증). prebake 스크립트가 미통과 row 제외 + WARN log
- **spec-1 §9 prebake 절차**: sample reports 적재 단계 추가 — sample PDF 3건을 실제 파이프라인으로 분석 후 reports row 3개 영속 (`prebaked_report_id` 매핑)
- **spec-1 §8 환경변수 표**: `LAWSEARCH_API_KEY` 1건 추가 (작업 시점 사용, 런타임 무관)
- **spec-3 `aggregated_stats.dimension_key` enum**: §4 의 10 dimension 으로 확정
- **spec-3 reports / samples 테이블**: sample reports row 의 id 가 `prebaked_report_id` 와 매칭. 기존 spec-3 §3.4 (samples) + §3.5 (reports 단일 자원) 와 정합
- **spec-5 sample 마스킹 정합**: §10.5.1 의 가공 인적 정보가 spec-5 §4.2 prebake PII 처리 룰 (P-1~P-5) 와 정합. 마스킹 흔적이 sample reports 의 인적 정보 영역에만 노출, 핵심 dimension 카드 영역에는 노출 없음
- **spec-6 (미생성)**: 본 spec §11 의 필드 표가 Pydantic 모델 / SQLModel / Chroma collection 정의 입력. standard 자료의 `dimension_keys: list` 영속 형태
- **spec-9 (미생성)**: 4단 비교 패널의 *빈 셀 처리 룰* 필수 (본 spec §5.2 의 라벨 발생 조건) + dimension 별 risk weight + RAG 알고리즘이 본 spec 의 seed JSON 을 소비 + 카드 단위 룰 수용 (본 spec §4)
- **spec-13 (미생성)**: 미가용 라벨 한국어 문구 톤 + 4단 비교 카드 시각 디자인 (특히 risk-critical★ dimension 의 강조)
