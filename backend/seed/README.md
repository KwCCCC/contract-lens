# 계약돋보기 — 도메인 자료 수집 가이드

근로계약서 분석에 쓰일 *reference 자료* 3종 (표준조항 / 판례 / 통계) 을 수집·가공해서 JSON 파일로 저장하는 절차. 사회초년생 근로계약서 wedge 기준.

본 문서는 *팀원 작업 가이드*. 자료 적재 (SQLite / Chroma) 는 prebake 스크립트가 자동 처리. 팀원은 `backend/seed/` 아래 JSON 파일 작성까지만 담당.

---

## 1. 한 줄 요약

| 자료 | 산출 파일 | 목표 row 수 | 출처 |
|---|---|---|---|
| 표준조항 | `backend/seed/standard_clauses.json` | ≥ 18 | 고용노동부 표준근로계약서 3종 (정규직/기간제/단시간) |
| 판례 | `backend/seed/precedents.json` | ≥ 25 | 법제처 LawSearch (OpenAPI 또는 웹사이트) |
| 통계 | `backend/seed/stats.json` | ≥ 14 | KOSIS / 고용노동통계 / 국세청 / 국민연금공단 / 건강보험공단 |

3 파일 모두 *JSON array* (top-level `[ {...}, {...}, ... ]`).

---

## 2. 공통 룰

### 2.1 출처 — 공식 기관만

URL 의 host 가 `.go.kr` 또는 `.or.kr` suffix 로 끝나야 함. 학술 논문 / 블로그 / 뉴스 / 외부 service 인용 차단. 검증 스크립트가 자동 거른다.

### 2.2 출처 메타 — 모든 row 에 5종 NOT NULL

| 필드 | 예시 |
|---|---|
| `source_type` | `"standard"` / `"case"` / `"stat"` (자료별 고정) |
| `source_url` | 원본 URL (`.go.kr` / `.or.kr` 통과) |
| `source_title` | 사람 친화 제목 |
| `source_published_at` | ISO8601 날짜 (`"2023-01-01"`) |
| `source_locator` | 조항번호 / 사건번호 / dataset ID |

### 2.3 검수 게이트 — 다음 5룰 위반 row 는 제외

1. 출처 URL 부재 또는 깨진 링크
2. dimension 매핑 모호 (어느 dimension 인지 판단 불가 — 표준조항은 다중 매핑 허용이라 *모든 dimension 모호* 인 경우만 제외)
3. 판례의 *현행법 미반영* (구법 사건)
4. 통계의 dataset 출처가 *공공기관 외*
5. 표준조항의 *임의 수정* (고용노동부 원본 텍스트 외 어떤 변형도 금지)

### 2.4 id 규약

| 자료 | prefix | 예시 |
|---|---|---|
| 표준조항 | `std_` | `"std_regular_05"` |
| 판례 | `case_` | `"case_614479"` (법제처 일련번호 기반) |
| 통계 | `stat_` | `"stat_wage_2023"` |

자료 안에서 id 중복 금지. 중복 시 검증 스크립트가 abort.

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
| 7 | `non_compete` | 경업금지 | 위험★ | 표준조항 없음 |
| 8 | `overtime_premium` | 가산수당 | | 연장/야간/휴일 50% |
| 9 | `social_insurance` | 4대보험 | | |
| 10 | `severance_pay` | 퇴직금 | | 1년 이상 근속 |

키는 영문 snake_case 그대로 사용. 한국어 라벨은 화면 표시에만 쓰임.

### 3.1 dimension × 자료 매트릭스 (어느 셀에 row 가 채워질지 미리 가늠)

| dimension | 표준 | 판례 | 통계 |
|---|---|---|---|
| 임금·주휴 | O | O | O |
| 연차 | O | O | O |
| 수습 | O | O | X (공식 통계 부재) |
| 위약★ | O | O | X (공식 통계 부재) |
| 해고★ | O | O | △ (간접 — 체불·구제신청 통계만) |
| 계약기간 | O | O | O |
| 경업금지★ | X (표준 미포함) | △ (노동 사건 드묾) | X |
| 가산수당 | O | O | O |
| 4대보험 | O | O | O |
| 퇴직금 | O | O | O |

`X` 셀은 *row 자체 부재* (JSON 에 entry 없음) 가 정답. 비슷한 자료를 억지로 끼워 넣지 말 것 — 4단 비교 패널이 *미가용 라벨* 로 자연 노출.

---

## 4. 표준조항

### 4.1 산출 파일

`backend/seed/standard_clauses.json`

### 4.2 수집 절차

고용노동부 표준근로계약서는 **3종이 단일 HWP 파일에 통합**되어 배포된다 (정규직 / 기간제 / 단시간). 연도별 분리본은 없고, 개정 시 단일 파일이 갱신된다.

- 공식 다운로드: `https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=20250300356` (게시 페이지)
- HWP 직접 다운로드 URL 도 동일 페이지 안에 노출
- 외국인·청소년·건설일용은 본 범위 밖

절차:

1. moel.go.kr 정책자료실에서 HWP 파일 다운로드
2. (자동) Upstage Document Parse 호출 → HTML 변환 (조항·항목 헤딩 + 단시간 계약서의 요일별 근로시간 표 보존). HWP 안정성 검증은 단시간 표 보존을 1차 체크포인트로
3. (자동) Upstage Information Extract 호출 → 조항·항목 단위 JSON 추출
4. (사람) 결과 검토 + `dimension_keys` list 수기 매핑 + 3종 분리
5. 검수 게이트 5 룰 통과 row 만 commit

자동화 안 돌리고 HWP 보면서 사람이 직접 JSON 작성도 가능 (단시간 표가 가장 복잡).

### 4.3 row 형식

```json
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
```

### 4.4 자료별 고유 필드

| 필드 | 타입 | NOT NULL | 비고 |
|---|---|---|---|
| `contract_type` | 문자열 | NOT NULL | `"regular"` / `"fixed_term"` / `"part_time"` 셋 중 하나 |
| `clause_number` | 문자열 | NOT NULL | 사람 친화 (`"제5조"`) |
| `clause_title` | 문자열 | NOT NULL | 조항 제목 |
| `clause_text` | 문자열 | NOT NULL | 원본 텍스트 (임의 수정 금지). 줄바꿈은 `\n` |
| `dimension_keys` | list[문자열] | NOT NULL, ≥1 | 다중 매핑 허용 (한 조항이 임금+주휴 둘 다 다루면 `["wage_weekly_rest"]` 처럼 둘 다 포함) |

### 4.5 분량

| contract_type | 항목 수 (추정) | dimension 매핑 row (추정) |
|---|---|---|
| `regular` | 8-12 | 8 |
| `fixed_term` | 8-12 | 8 |
| `part_time` | 8-12 | 8 |
| 합계 | 25-35 | ~24 |

DoD 최소 = row ≥ 18 (안전 마진).

---

## 5. 판례

### 5.1 산출 파일

`backend/seed/precedents.json`

### 5.2 수집 절차 (두 경로 중 선택)

**경로 A — 법제처 OpenAPI (자동화 스크립트 제공)**

`scripts/fetch_precedents.py` 가 자동 수집한다. 환경변수 `LAWSEARCH_API_KEY` 필요.

```bash
export LAWSEARCH_API_KEY=<your_key>
python3 scripts/fetch_precedents.py --per-keyword 8
```

수집 정책 (스크립트 내장):
- 본문 검색 (`search=2`) — 사건명 검색은 hit 매우 적어 본문 매칭으로
- 참조조문 필터 — 응답 `참조조문` 에 `근로기준법` / `근로자퇴직급여` / `최저임금법` / `고용보험법` / `산업안전보건법` / `기간제 및 단시간근로자` / `남녀고용평등` / `노동조합` / `근로자참여` 중 하나 포함된 row 만 통과
- case_number 전역 dedupe — 한 사건은 1번만 채택
- 빈 판결요지 row 제외

산출: `backend/seed/_raw/precedents_raw.json` (raw 후보, gitignore). 이후 사람 검수 게이트 (또는 LLM 검수 에이전트) 통과 후 `backend/seed/precedents.json` 으로 정제 이관.

검수 시:
- `<br/>` 태그 제거
- 날짜 ISO (`2024.12.11` 또는 `20241211` → `2024-12-11`)
- 판결요지 200자 발췌 (자의적 요약 금지, 원문 발췌만)
- 판시사항 200자 발췌
- `summary` / `key_holding` 서로 다른 문장 선택 (사실관계 vs 법리)

**경로 B — 웹사이트 수기**

1. `www.law.go.kr` 검색
2. dimension 별 키워드로 검색 → 사회초년생 wedge 부합 N건 선택
3. 각 케이스의 사건번호 / 날짜 / 법원 / 판시사항 / URL 을 수기 입력
4. 검수 게이트 5 룰 통과 후 commit

### 5.3 dimension 별 키워드 (실측)

스크립트의 `DIMENSION_KEYWORDS` 와 일치. 모두 `search=2` (본문 검색) 기준.

| dimension | 키워드 |
|---|---|
| `penalty_predetermined` | `근로기준법 제20조`, `위약 예정`, `손해배상 예정`, `근로계약 위약금`, `신원보증` |
| `dismissal` | `근로기준법 제26조 해고예고`, `부당해고 구제` |
| `non_compete` | `근로자 경업금지`, `퇴직 후 경업금지`, `전직금지`, `경업금지의무`, `동종업체 취업금지` |
| `probation` | `수습근로자 최저임금`, `수습기간 임금`, `수습평가 본채용`, `시용기간` |
| `annual_leave` | `근로기준법 제60조 연차` |
| `wage_weekly_rest` | `최저임금법 위반`, `근로기준법 제55조 주휴` |
| `contract_period` | `기간제 및 단시간근로자 갱신`, `갱신기대권` |
| `overtime_premium` | `근로기준법 제56조 가산임금`, `연장근로 가산수당` |
| `social_insurance` | `근로자 4대보험`, `고용보험 사업주`, `건강보험 가입 의무`, `국민연금 직장가입자` |
| `severance_pay` | `근로자퇴직급여 보장법 미지급`, `퇴직금 산정` |

**약함 dimension**: `non_compete` 는 법제처 DB 에 *노동법 경업금지 사건* 자체가 드물어 키워드 보강해도 keep 2-3건 수준. 시연 시 *미가용 라벨* 또는 *일반 법리 인용* 으로 흡수.

### 5.4 row 형식

```json
{
  "id": "case_614479",
  "case_number": "2024나10738",
  "court": "대전고등법원",
  "decided_at": "2024-12-11",
  "title": "경업금지및손해배상",
  "summary": "의사인 甲이 자신이 운영하던 정형외과 병원을 의사인 乙에게 양도양수계약을 통해 양도하였으나 동일 건물 2층에 같은 종류의 의원을 개원하자 乙이 경업금지 및 손해배상을 구한 사안",
  "key_holding": "위 양도양수계약에 상법 제41조가 유추적용되고 묵시적 경업금지약정이 인정되어, 영업양도일로부터 10년 동안 동일 시에서 동종 영업을 하여서는 아니 된다",
  "dimension_key": "non_compete",
  "source_type": "case",
  "source_url": "https://www.law.go.kr/LSW/precInfoP.do?precSeq=614479",
  "source_title": "대전고등법원 2024나10738",
  "source_published_at": "2024-12-11",
  "source_locator": "2024나10738"
}
```

`id` 는 `case_<판례일련번호>` 형식. `source_url` 은 법제처 일반 판례 URL (`/LSW/precInfoP.do?precSeq=<일련번호>`) — `.go.kr` suffix 통과 + 클릭 시 본문 페이지.

### 5.5 자료별 고유 필드

| 필드 | 타입 | NOT NULL | 비고 |
|---|---|---|---|
| `case_number` | 문자열 | NOT NULL | 사건번호만 (예: `"2020도1234"`). 법원명은 `court` 필드로 분리 |
| `court` | 문자열 | NOT NULL | 법원명 |
| `decided_at` | 문자열 (ISO 날짜) | NOT NULL | 선고일 |
| `title` | 문자열 | NOT NULL | 사람 친화 제목 |
| `summary` | 문자열 | NOT NULL | 사실관계 요약 (사람이 발췌) |
| `key_holding` | 문자열 | NOT NULL | 판시사항. **200자 권장** (Solar 비교 prompt 입력) |
| `dimension_key` | 문자열 | NOT NULL | 단수 (1 판례 = 1 핵심 dimension) |

### 5.6 분량

총 ≈30건. dimension 별 평균 3건. 경업금지 / 위약 / 해고는 4-5건씩, 통계 가용 dimension 은 2건씩. DoD 최소 = row ≥ 25.

---

## 6. 통계

### 6.1 산출 파일

`backend/seed/stats.json`

### 6.2 수집 절차

1. 사람이 공공기관 dataset URL 을 직접 연다 (`.go.kr` / `.or.kr` suffix)
2. 해당 수치를 *그대로* 옮겨 적는다 — **가공·평균·percentile 계산 금지**
3. `source_url` 은 *해당 dataset* 의 영구 URL (dataset ID 명시)
4. 검수 게이트 5 룰 통과 row 만 commit (특히 룰 4 — 공공기관 외 출처 차단)
5. 발표 시점 기준 *3년 이내* 가능하면 우선

### 6.3 dataset 매핑 (조사 결과)

가용 7 dimension / 미가용 3 dimension. 모든 URL `.go.kr` / `.or.kr` suffix 통과.

| dimension | dataset 이름 | URL | 도메인 | 비고 |
|---|---|---|---|---|
| `wage_weekly_rest` | 고용형태별근로실태조사 (시간당 임금) | `https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1295` | laborstat.moel.go.kr | 2025-04-29 발표 (2024년 6월 기준). 시간당 임금총액 + 월 총근로시간. 주휴수당 발생률은 별도 집계 없음 — 시간당 임금으로 대리 |
| `annual_leave` | 근로자휴가조사 (2024년판) | `https://www.mcst.go.kr/site/s_policy/dept/deptView.jsp?pSeq=2061&pDataCD=0417000000&pType=02` | mcst.go.kr | 문화체육관광부. 평균 부여 15.1일 / 사용 7.9일 / 소진율 52.3% |
| `contract_period` | 사업체기간제근로자현황조사 | `https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1296` | laborstat.moel.go.kr | 기간제 비율·계약기간 분포. e-나라지표 연계: `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1489` |
| `overtime_premium` | 사업체노동력조사 (월별 초과근로) | `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1485` | index.go.kr | 월평균 초과급여·초과근로시간. 상세 표: `https://stathtml.moel.go.kr/statHtml/statHtml.do?orgId=118&tblId=DT_118N_MON051` |
| `social_insurance` | 고용보험 피보험자 / 국민연금 가입자 / 건강보험 적용인구 | (a) `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1506` <br/> (b) `https://www.nps.or.kr/pnsinfo/statistics/getOHAF0111M0.do` <br/> (c) `https://www.nhis.or.kr/announce/wbhaec11401m01.do` | index.go.kr / nps.or.kr / nhis.or.kr | 4대 중 3 source. 산재보험은 별도 |
| `severance_pay` | 퇴직연금 도입 현황 + 임금체불 통계 | (a) `https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1769` <br/> (b) `https://labor.moel.go.kr/arrstat/arrstat_list.do` | index.go.kr / labor.moel.go.kr | 사업장 규모별 도입률 + 체불 통계 조합 |
| `dismissal` | 임금체불 (해고 관련 체불 포함) + 중앙노동위원회 부당해고 구제신청 | (a) `https://labor.moel.go.kr/arrstat/arrstat_list.do` <br/> (b) `https://nlrc.go.kr/nlrc/board/reportData/index.do` | labor.moel.go.kr / nlrc.go.kr | 해고예고 위반 단독 통계 없음 — 간접 통계만 |
| `probation` | — | — | — | 공식 통계 없음 (수습 평균·감액률 집계 없음). row 자체 부재 |
| `penalty_predetermined` | — | — | — | 공식 통계 없음. row 자체 부재 |
| `non_compete` | — | — | — | 공식 통계 없음. row 자체 부재 |

**효율 1순위 dataset**: `laborstat.moel.go.kr` 고용형태별근로실태조사 (1·6·8 dimension 한 PDF 커버) + `labor.moel.go.kr/arrstat` 임금체불 통계 (5·10 dimension).

**주의 — KOSIS (`kosis.kr`)**: 도메인이 `.go.kr` / `.or.kr` suffix 가 아니라 검증 정책으로 통과 안 됨. 같은 통계가 `kostat.go.kr` / `laborstat.moel.go.kr` / `index.go.kr` 에 있으면 그쪽 우선. 대안 부재 시 보고 — 검증 정책 확장 별도 결정.

### 6.4 row 형식

```json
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
  "source_url": "https://laborstat.moel.go.kr/...",
  "source_title": "고용형태별근로실태조사 (시간당 임금)",
  "source_published_at": "2024-03-15",
  "source_locator": "MOEL-LFS-2023-WAGE"
}
```

### 6.5 자료별 고유 필드

| 필드 | 타입 | NOT NULL | 비고 |
|---|---|---|---|
| `metric_name` | 문자열 | NOT NULL | 지표명 |
| `value_numeric` | 숫자 | NOT NULL | 비교 연산용 (Solar prompt 가 사용) |
| `value_unit` | 문자열 | NOT NULL | `"원/시간"` / `"일"` / `"%"` 등 |
| `value_label` | 문자열 | NOT NULL | 사람 친화 표기 (4단 패널에 그대로 노출) |
| `industry` | 문자열 또는 null | NULL 허용 | null = 전 업종 평균 |
| `year` | 정수 | NOT NULL | dataset 발표 연도 |
| `dimension_key` | 문자열 | NOT NULL | 단수 |

### 6.6 분량

dimension 별 1-2 row, 미가용 dimension (위약·경업금지) 은 row 자체 없음. 총 ≈14-20 row. DoD 최소 = row ≥ 14.

---

## 7. 작업 흐름 권장

1. 자료 1개 골라 *1-2 row 만 우선* 작성 → 검증 스크립트 실행 (다음 섹션) → 형식 OK 확인 → 본격 수집
2. dimension 별로 row 채워가면서 매트릭스 (§3.1) 의 가용 셀과 대조
3. 검수 게이트 5 룰 위반 row 는 *수집 단계에서 제외* — JSON 에 포함 시 검증 스크립트가 어차피 거르고 prebake 시점에 row 누락
4. commit 전 마지막으로 검증 스크립트 1회 실행

---

## 8. 검증·도구

### 8.1 `scripts/fetch_precedents.py` (판례 자동 수집)

가용. §5.2 경로 A 참고. raw 후보를 `backend/seed/_raw/precedents_raw.json` 에 dump → 사람/LLM 검수 → `backend/seed/precedents.json` 으로 정제 이관.

### 8.2 `scripts/validate_seed.py` (Pydantic 검증)

개발 중. 준비되면 사용법 추가.

검증이 자동으로 잡을 항목:
- 공통 5 필드 NOT NULL
- `source_url` 의 host suffix (`.go.kr` / `.or.kr`)
- `source_published_at` 의 ISO8601 파싱
- `dimension_key(s)` 가 §3 의 10개 안에 있는지
- `source_type` 이 자료별 고정값과 일치
- id prefix (`std_` / `case_` / `stat_`)
- id 중복 (자료 안에서)

### 8.3 사람 검수 책임 (자동화 불가)

- 텍스트 사실 정확성 (특히 판례 `summary` / `key_holding` 의 원문 충실도)
- 표준조항의 *임의 수정* 여부
- dimension 매핑의 의미적 적합도
- 통계 수치의 *원본 dataset* 일치

---

## 9. 완료 기준 (단계 1)

| 항목 | 기준 |
|---|---|
| `standard_clauses.json` | 존재 + row ≥ 18 + 검증 통과 |
| `precedents.json` | 존재 + row ≥ 25 + 검증 통과 |
| `stats.json` | 존재 + row ≥ 14 + 검증 통과 |
| dimension × 자료 가용 셀 | 예상 23개 이상 실제 채워짐 |

단계 1 충족 시 prebake 가 SQLite + Chroma 에 자동 적재. 단계 2 (sample reports narrative verify) 는 spec-9 알고리즘 완료 후 별도 절차.
