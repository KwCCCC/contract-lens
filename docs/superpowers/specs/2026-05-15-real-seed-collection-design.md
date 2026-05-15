# 시드 실데이터 수집 — 설계

브레인스토밍 결과 합의된 설계. mock 혼합 상태인 `backend/seed/{precedents,stat,standard}.json` 을 백업하고, 실데이터만으로 재구성한다. 자동 수집 + Claude sub-agent 검수가 핵심.

---

## 1. 목적과 범위

- **목적**: 현 시드 3종을 실데이터로 재구성. 10 dim 각각 자료 합산 ≥ 3 row, 판례 dim당 ≥ 1 row floor, 통계는 best-effort.
- **시연 기준**: `backend/seed/sample_pdfs/sample-{1-normal,2-warn,3-violation,4-live}.pdf` 4건. 4 PDF 합집합 dim = 10 dim 전부 (sample-3 단독으로 10 dim 거의 다 커버).
- **본 spec에서 다루는 자료**: `precedents.json`, `stat.json`, `standard.json`. `law_articles.json` 은 별개.

---

## 2. 합의된 의사결정

| ID | 결정 |
|---|---|
| D1 | dim당 자료 합산 ≥ 3 row. 가능한 만큼 최대한 모음 |
| D2 | 판례는 dim당 ≥ 1 row floor 무조건 보장 |
| D3 | 통계는 best-effort. 부재 dim은 보고서에 명시 |
| D4 | 4 PDF 등장 dim 우선 → 결과적으로 10 dim 모두 동등 처리 |
| D5 | mock 백업 위치: `backend/seed/_mock/*.mock.json` |
| D6 | 백업 트리거: 사용자가 "백업해줘" 명령 시에만 실행. 자동 백업 없음 |
| D7 | 실 *.json 은 백업 후 빈 array `[]` 로 reset |
| D8 | `law_articles.json` 은 backup 대상 외, 별도 처리 |
| D9 | standard 도 같은 룰. mock 12개 → `_mock/`, 실 18 + 실데이터 추가 보강 시도 |
| D10 | 자동 수집 + Claude sub-agent 검수. 수집 sub-agent ≠ 검수 sub-agent (confirmation bias 방지) |
| D11 | 법제처 LawSearch API key: `upstage_hack_0512` (환경변수 `LAWSEARCH_API_KEY`) |

---

## 3. 산출물

### 3.1 데이터 파일

```
backend/seed/
├── _mock/
│   ├── README.md                  — 백업 시점·복원 방법·mock row 식별 방법
│   ├── precedents.mock.json       — 현 121 row (실 55 + mock 66)
│   ├── stat.mock.json             — 현 84 row (실 14 + mock 70)
│   └── standard.mock.json         — 현 30 row (실 18 + mock 12, mock 식별: `-mock-` infix)
├── precedents.json                — 실데이터만, 10 dim 각 ≥ 3, 판례 ≥ 1 floor
├── stat.json                      — 실데이터만, 가용 6 dim 각 ≥ 3, 부재 4 dim 0 허용
├── standard.json                  — 실데이터만, contract_type ≥ 5 종
├── law_articles.json              — (별개, 미변경)
├── samples.yaml                   — 미변경 (단 sample-4-live 메타 누락 별도 보강)
├── samples/                       — 미변경
└── sample_pdfs/                   — 미변경 (시연 대상)
```

### 3.2 스크립트 (신규 디렉토리: `scripts/seed_collect/`)

| 스크립트 | 역할 |
|---|---|
| `backup_mock.py` | 1회성 백업. 현 `backend/seed/*.json` → `_mock/*.mock.json` 이전 + 실 *.json 빈 array reset. **사용자 명령 시에만 실행** |
| `fetch_precedents.py` | 기존 `scripts/fetch_precedents.py` 확장. dim×keyword 그리드 확대, per-keyword ≥ 5, raw dump |
| `fetch_stats.py` | 신규. dim별 dataset URL → WebFetch → row JSON. Claude sub-agent 분담 |
| `fetch_standards.py` | 신규. 고용노동부 표준양식 5종 외 fetch + 발췌. Claude sub-agent 분담 |
| `verify_seed.py` | 신규. 자동 검수 게이트 (8룰) |

### 3.3 문서

`docs/seed-collection-report.md` — 수집 결과 + dim×자료 매트릭스 + 통계 부재 dim + 4 PDF 회귀 결과.

---

## 4. 파이프라인

```
1. 백업 (수동 트리거)
   backend/seed/*.json  →  backend/seed/_mock/*.mock.json
   backend/seed/*.json  →  reset to []
   commit

2. 수집 (자동, Claude sub-agent 병렬)
   판례:  fetch_precedents.py    →  _raw/precedents_raw_<dim>.json
   통계:  fetch_stats.py         →  _raw/stat_raw_<dim>.json
   표준:  fetch_standards.py     →  _raw/standard_raw_<contract_type>.json

3. 검수 (Claude sub-agent, 수집과 분리된 인스턴스)
   각 raw 결과 → 검수 sub-agent → 통과 row만 통합
   reject row → _raw/<file>_rejected.json (사유 포함)

4. 자동 게이트 (verify_seed.py)
   8룰 (§7.1) 통과 검사
   dim×자료 매트릭스 floor 검사

5. 사람 spot-check (사용자)
   자료별 무작위 5 row → source URL 직접 열람

6. 반영
   backend/seed/{precedents,stat,standard}.json 덮어쓰기
   commit
   scripts/init-db.sh 재실행 (Chroma + SQLite 재빌드)

7. 회귀 검증
   4 PDF dry-run
   각 dim 카드의 reference 매핑 + mock 텍스트 잔존 0 확인
   docs/seed-collection-report.md 작성·commit
```

---

## 5. 자료별 수집 사양

### 5.1 판례 (precedents.json)

**기존 자산 확장**: `scripts/fetch_precedents.py` 재사용.

**확장 사항**:
- dim×keyword 그리드: 현재 dim당 1-2 keyword → dim당 ≥ 3 keyword
- per-keyword 후보 ≥ 5 (검수 탈락 고려해 over-collect)
- 참조조문 화이트리스트 유지 (README §5.2 의 9개 법령)
- dedupe: `case_no` + `precSeq` 양쪽

**dim별 keyword 확장 예** (예시 — 실제 확장은 fetch 단계에서):
```
dismissal:
  - 근로기준법 제26조 해고예고
  - 부당해고 구제
  - 통상해고 정당사유
  - 해고예고수당 미지급
```

**Row 형식** (README §5.4 그대로):
```json
{
  "id": "case_616255",
  "dimension_key": "penalty_predetermined",
  "court": "서울고등법원",
  "decided_at": "2025-12-12",
  "case_no": "2024나2013287",
  "summary": "...",
  "source": "https://www.law.go.kr/LSW/precInfoP.do?precSeq=616255"
}
```

**Sub-agent 분담**: dim 10개 → 2-3 dim씩 묶어 3-4 sub-agent 병렬 수집.

**완료 조건**:
- 판례 자체 기준: dim당 ≥ 1 row (D2 floor) 무조건. dim당 ≥ 3 row 가능한 만큼 over-collect 목표
- 자료 합산 기여: dim당 (판례 + 통계 + 표준) ≥ 3 (D1) 의 주력 자료. 통계 부재 4 dim 에서 ≥ 3 책임 진다

### 5.2 통계 (stat.json)

**부재 dim 4종 (보고만, 0 row 허용)**:
- `probation` — 공식 통계 부재
- `penalty_predetermined` — 공식 통계 부재
- `non_compete` — 공식 통계 부재
- `overtime_premium` — dataset 접근 제한

**가용 6 dim — dataset URL 매핑**:

| dim | 추천 dataset | URL host |
|---|---|---|
| `wage_weekly_rest` | 고용형태별근로실태조사 | `laborstat.moel.go.kr` |
| `annual_leave` | 근로자휴가조사 | `mcst.go.kr` |
| `contract_period` | 사업체기간제근로자현황 | `laborstat.moel.go.kr` |
| `social_insurance` | 4대보험 가입 | `index.go.kr` |
| `severance_pay` | 퇴직연금 도입현황 + 임금체불 | `index.go.kr` |
| `dismissal` | 임금체불 + 부당해고 구제신청 | `labor.moel.go.kr` |

**Sub-agent 분담**:
1. fetch sub-agent — dim별 dataset URL WebFetch
2. 정제 sub-agent — 수치 원본 그대로 (가공/평균/percentile 금지) row JSON 생성
3. 검수 sub-agent (별도) — 같은 URL 재 fetch, row 수치 ↔ source 일치 verify

**Fallback**: 1차 floor 미달 시 같은 dataset 의 다른 연도/업종/규모 cut 추가 → KOSIS `.go.kr` 변종 → 그래도 부족하면 보고서에 "X dim 통계 N/3" 명시.

**Row 형식** (README §6.4 그대로):
```json
{
  "id": "stat-dismissal_arrears-2025",
  "dimension_key": "dismissal",
  "industry": "전산업",
  "year": 2025,
  "value": { "...dataset-specific keys...": 12345 },
  "source": "https://labor.moel.go.kr/arrstat/arrstat_list.do"
}
```

**완료 조건**: 가용 6 dim 각 ≥ 3 row. 부재 4 dim 보고서 명시.

### 5.3 표준조항 (standard.json)

**보강 출처** (모두 고용노동부 양식, `.go.kr` 통과):
- 외국인근로자 표준근로계약서
- 건설일용근로자 표준근로계약서
- 연소근로자(18세 미만) 표준근로계약서
- 단순노무 표준근로계약서

**contract_type 신규 허용 값**:
- `labor_foreign_worker`
- `labor_construction_daily`
- `labor_minor`
- `labor_simple_labor`

**Sub-agent 분담**:
1. fetch sub-agent — `moel.go.kr` 표준양식 페이지 + 첨부 URL
2. 추출 sub-agent — 양식별 10 dim 매핑 조항 발췌. **원문 그대로** (수정/축약 금지, README §2.3 룰 5)
3. 검수 sub-agent (별도) — source 원본과 일치 verify

**제한 사항**:
- HWP/PDF 첨부 → WebFetch 실패 가능. 실패 시 보고서에 "fetch 불가 양식 N건" 명시, 사용자에게 수동 발췌 요청
- 표준조항은 dim 보강 목적이 아닌 contract_type 확장 목적. dim×자료 매트릭스의 표준 셀 0 허용

**완료 조건**: contract_type ≥ 5 종 (현 3 + 신규 ≥ 2). 신규 row 원문 일치 검수 통과.

---

## 6. Sub-agent 운용 원칙

### 6.1 수집·검수 분리

수집한 sub-agent 인스턴스가 자기 결과를 검수하지 않는다. 별도 sub-agent 인스턴스가 검수. confirmation bias 방지.

### 6.2 병렬 분담 단위

- 판례: dim 묶음 (2-3 dim / sub-agent)
- 통계: dim별 (6 dim → 6 sub-agent 가능, 또는 자료 출처별 묶음)
- 표준: contract_type 별 (양식별 1 sub-agent)

### 6.3 메인 세션 (controller) 역할

- sub-agent 디스패치 + 결과 수집
- raw dump (`_raw/*_raw_*.json`) 통합
- 검수 결과 통합 → 최종 *.json 생성
- 사용자에게 진행 보고

### 6.4 Sub-agent 작업 정의

각 sub-agent 에게 전달할 정보:
- 자료 type (precedents / stat / standard)
- 담당 범위 (dim 또는 contract_type)
- README 의 row 형식·검수 룰 인용
- 출력 파일 경로

---

## 7. 검수 게이트

### 7.1 자동 검수 (verify_seed.py — 8룰)

1. 필수 필드 NOT NULL (자료별 schema)
2. `source` URL host suffix `.go.kr` / `.or.kr` (README §2.1)
3. `source` URL liveness — HTTP 200 + content-length > 0 (`scripts/check_url_liveness.py` 재사용)
4. `dimension_key(s)` 10 dim 화이트리스트
5. id 형식:
   - precedents: `^case_\d+$`
   - stat: `^stat-[a-z_]+-\d{4}$`
   - standard: `^std-[a-z_]+-[a-z_]+-\d{3}$`
6. id 중복 금지 (자료 내 unique)
7. dedupe:
   - precedents: `case_no` + `precSeq` 양쪽
   - stat: `(dimension_key, industry, year, dataset_url)` 튜플
   - standard: `(contract_type, base_id)` 튜플
8. dim별 floor:
   - 판례 dim당 ≥ 1 (D2)
   - stat 가용 6 dim 각 ≥ 3, 부재 4 dim 0 허용
   - 전체 dim당 자료 합산 ≥ 3 (D1). 통계 부재 4 dim 도 판례+표준으로 합산 ≥ 3 충당

Fail 시 row → `_raw/<file>_rejected.json` 격리 (사유 포함).

### 7.2 LLM 검수 (sub-agent)

자동 룰 통과 row 만 대상.

- source URL 재 fetch → row 텍스트 대조
- 판례 `summary` 가 원문 판시사항·판결요지 충실 반영
- 통계 `value` 수치 = 원본 dataset (단위·연도 포함)
- 표준 `text` = source 원문 그대로
- dim 매핑 의미적 적합도

통과율 < 70% 시 수집 단계 keyword/URL 재조정 후 재실행.

### 7.3 사람 spot-check (사용자)

자료별 무작위 5 row → 사용자가 직접 source URL 열어 확인. 통과 시 commit. 실패 시 sub-agent 재수집 지시.

---

## 8. 적재 + 회귀 검증

### 8.1 적재

1. 실 *.json commit 후 `scripts/init-db.sh` 재실행
2. `backend/scripts/count_seed.py` 재실행 → dim×자료 매트릭스 출력
3. `backend/scripts/retrieval_dryrun.py` 재실행 → 10 dim 각 검색 dry-run, top-3 hit 확인

**주의**: `backend/src/app/domain/indexer.py` 에 진행 중 수정분 있음 (git status M). 본 작업 시작 전 indexer 변경분 안정화 확인.

### 8.2 4 PDF 회귀

4 sample PDF (sample-1-normal, sample-2-warn, sample-3-violation, sample-4-live) 를 분석 파이프라인 (Document Parse → Information Extract → assemble → analyze) 에 통과.

검증 항목:
- 각 dim 카드의 reference (판례 / 통계 / 표준) ≥ 1
- 카드별 reference `source` URL liveness
- mock 텍스트 잔존 0건

결과 → `docs/seed-collection-report.md` 4 PDF × 10 dim 매트릭스로 기록.

---

## 9. 보고서 구조 (docs/seed-collection-report.md)

```
# 시드 실데이터 수집 결과

## 1. 백업
- 백업 시점 (사용자 명령 일시)
- _mock/*.mock.json row 카운트

## 2. 수집 결과
- 자료별 dim 분포 (precedents·stat·standard 매트릭스)
- 통계 부재 4 dim 명시
- 표준 신규 contract_type 목록

## 3. 검수 통과율
- 자료별 raw → 정제 통과율
- reject 사유 분포

## 4. 4 PDF 회귀
- sample-1/2/3/4 각 dim 카드의 reference 매핑
- mock 잔존 여부 (0이어야 함)

## 5. 한계 · 후속
- fetch 불가 자료
- 통계 부재 dim 향후 대응
```

---

## 10. DoD (전체)

- [ ] `backend/seed/_mock/` 에 mock 백업 완료 (사용자 명령 시점)
- [ ] `backend/seed/{precedents,stat,standard}.json` 실데이터만
- [ ] 판례: 각 dim ≥ 1 row (D2 floor). over-collect 로 dim당 ≥ 3 목표
- [ ] 자료 합산 floor: 각 dim 자료 합산 ≥ 3 (D1, 통계 부재 4 dim 은 판례+표준으로 충당)
- [ ] 통계: 가용 6 dim 각 ≥ 3, 부재 4 dim 보고서 명시
- [ ] 표준: contract_type ≥ 5 종, 신규 row 원문 일치
- [ ] `verify_seed.py` 전 검사 통과
- [ ] 사람 spot-check 통과
- [ ] 4 PDF dry-run 결과 mock 텍스트 0건
- [ ] `scripts/init-db.sh` 재실행 → Chroma + SQLite 재빌드 OK
- [ ] `docs/seed-collection-report.md` commit

---

## 11. 명시 제외 (out of scope)

- `law_articles.json` 처리
- `mock_contract/sample-4-complex-scan-natural.pdf` (Upstage vs ChatGPT 벤치마크용, README §10 격리)
- `samples.yaml` 의 sample-4-live 메타 추가 (별도 작업)
- 공정거래위원회·노동위원회 양식 (근로계약 도메인 외)
- 학술 논문 / 뉴스 / 블로그 출처 (README §2.1 위반)
- 신규 API 키 요구 (`LAWSEARCH_API_KEY` 외)
- frontend 변경
