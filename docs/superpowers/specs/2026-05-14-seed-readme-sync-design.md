# 2026-05-14 — backend/seed/README.md 와 실 코드 sync

## 0. 목적

`backend/seed/README.md` 는 도메인 자료 (표준조항·판례·통계) 수집 가이드인데, 본문이 가정하는 schema·파일명·필드명·id prefix 가 `backend/seed/*.json` 실 파일과 어긋난다. 본 작업은 README 를 **실 코드 (JSON 파일 + `scripts/fetch_precedents.py`) 기준으로 sync** 한다. JSON 데이터 자체는 변경하지 않는다.

## 1. SSOT

- **단일 진실 = `backend/seed/{standard,precedents,stat}.json` 의 실제 row 구조 + `scripts/fetch_precedents.py` 의 동작**
- README, `docs/superpowers/specs/spec-6-domain-schema.md`, `spec-15-domain-knowledge.md` 가 실 코드와 어긋난 부분은 본 spec 범위에서 **README 만** 정정. spec-6 / spec-15 충돌은 §6 에 명기 후 후속 결정 보류.

## 2. 어긋남 인벤토리 (14 항목)

| # | README 위치 | 현 README | 실 코드 | 처리 |
|---|---|---|---|---|
| 1 | §1 표 파일명 | `standard_clauses.json` / `stats.json` | `standard.json` / `stat.json` | 표 갱신 |
| 2 | §1 표 row 목표 | ≥18 / ≥25 / ≥14 | 실제 18 / 55 / 6 | DoD 는 유지, 현 row 수 별도 컬럼으로 표시 |
| 3 | §2.2 출처 메타 | 5종 `source_type/url/title/published_at/locator` NOT NULL | 단일 `source` (URL) 만 | 단일 `source` 룰로 갱신, 5종 분리 룰 삭제 |
| 4 | §2.4 id prefix | `std_` / `case_` / `stat_` (전부 underscore) | `std-` / `case_` / `stat-` (standard/stat 은 dash, precedents 만 underscore) | 실제 prefix 로 갱신 + mixed 사실 명기 |
| 5 | §3.1 dim×자료 매트릭스 | non_compete 표준 X | 실제 standard.json 에 non_compete 1 row 존재 | 매트릭스 갱신 |
| 6 | §4.2 수집 절차 | HWP → Upstage Document Parse → Information Extract pipeline | 코드에 pipeline 없음. 실 데이터는 사람이 작성한 요약문 | "수집 절차" 섹션을 *현재 데이터 출처 표기* 로 단순화 |
| 7 | §4.3 row 형식 (standard) | `clause_number/clause_title/clause_text/source_*` | `id/base_id/contract_type/dimension_keys/title/text/source` | 실 row 예시로 교체 |
| 8 | §4.4 standard 필드표 | `contract_type` ∈ {regular, fixed_term, part_time} | 실제 `labor_regular/labor_fixed_term/labor_part_time` | 값 보정 |
| 9 | §5.4 row 형식 (precedents) | `case_number/title/summary/key_holding/source_*` | `id/dimension_key/court/decided_at/case_no/summary/source` (title, key_holding 없음) | 실 schema 로 교체 |
| 10 | §5.5 precedents 필드표 | title/key_holding 있음 | 없음 | 표에서 두 필드 삭제 |
| 11 | §6.3 dataset URL 표 | 7 dim × dataset URL | 코드와 무관한 외부 자료 가이드 | "추가 row 수집 시 참조" 로 역할 명시 후 유지 |
| 12 | §6.4 row 형식 (stat) | `metric_name/value_numeric/value_unit/value_label/industry/year/source_*` | `id/dimension_key/industry/year/value(dict)/source` | 실 schema (value 가 dict, key 는 metric 별 union: `average_*`, `median_*`, `monthly_average_krw`, `share_*_pct`, `sample_size` 등) 로 교체 |
| 13 | §8.2 `validate_seed.py` | "개발 중" | 파일 없음 | §8.2 통째 삭제 |
| 14 | §10 samples (누락) | 언급 없음 | `samples.yaml` + `samples/sample-{1-normal,2-warn,3-violation}.html` + `sample_pdfs/sample-*.pdf` 존재 | §10 신설: samples.yaml schema + 3건 메타 |

자잘:
- §4.1 / §5.1 / §6.1 산출 파일명 reference (stale 이름) → 실 파일명
- §9 DoD 표 파일명
- §5.3 dim 별 keyword 표는 `fetch_precedents.py` 의 `DIMENSION_KEYWORDS` dict 와 대조하여 일치하지 않는 row 정정 (probation 4개 → 코드는 `["수습근로자 최저임금", "수습기간 임금"]` 2개)

## 3. 작업 범위

### 3.1 포함

- `backend/seed/README.md` 전면 재작성 (Write tool 1 회). 9 섹션 기존 골격 유지 + §10 samples 신설
- 모든 schema / 필드명 / 파일명 / 예시 row 를 실 JSON 파일에서 직접 추출한 값으로 교체
- §6.3 dataset URL 표 는 *외부 참조 가이드* 로 역할 명시 후 유지 (코드와 무관함을 헤더에 명기)

### 3.2 제외

- `backend/seed/*.json` 데이터 변경 (stat.json 의 probation row, dim 매핑 오류 의심 등은 별도 audit 으로 분리)
- `docs/superpowers/specs/spec-6-domain-schema.md` 갱신
- `docs/superpowers/specs/spec-15-domain-knowledge.md` 갱신
- `scripts/validate_seed.py` 작성

### 3.3 산출

- 변경 파일 1개: `backend/seed/README.md`
- commit 1개: `docs(seed): README 를 실 JSON schema 와 sync` 류
- remote push

## 4. 새 README 의 §10 (신설) 골격

```
## 10. Sample 계약서 (시연 자료)

`backend/seed/samples.yaml` 가 3 sample 메타 (id / title / industry / contract_type / risk_tier / html_path / pdf_path / prebaked_report_id / display_order). 본문은 다음 2 디렉토리에 분리 저장.

- HTML: `backend/seed/samples/sample-{1-normal,2-warn,3-violation}.html`
- PDF: `backend/seed/sample_pdfs/sample-{1-normal,2-warn,3-violation}.pdf`

| id | 제목 | risk_tier | 설명 |
| sample-1-normal | 스타트업 백엔드 정규직 | low | 표준 부합 |
| sample-2-warn | 카페 단시간 알바 | medium | 수습·주휴·연차 표준 차이 |
| sample-3-violation | IT 외주 계약 | high | 경업금지·위약·해고예고 등 위반 의심 |

`risk_tier` 는 `low` / `medium` / `high` 셋 중 하나 (samples.yaml 에 명시).
samples 는 본 도메인 자료 (표준·판례·통계) 와 별개 — 시연 시 *입력* 으로 쓰이고, 표준·판례·통계는 *비교 대상*.
```

## 5. DoD

- [ ] `backend/seed/README.md` 안에 더 이상 `standard_clauses.json` / `stats.json` 등 stale 파일명 reference 없음
- [ ] schema 예시 row 3종 모두 실제 JSON 파일에서 `[0]` 값과 동일 (id/필드 일치 — placeholder 금지)
- [ ] `validate_seed.py` 언급 없음
- [ ] `samples.yaml` + samples/ + sample_pdfs/ 가 §10 으로 문서화
- [ ] §6.3 dataset URL 표는 "외부 참조" 헤더로 역할 명시 후 유지
- [ ] commit + push 완료, remote `origin/main` head 가 새 commit

## 6. 남은 충돌 (본 spec 범위 밖)

본 spec 은 README 만 sync 한다. 다음 충돌은 여전히 남는다:

1. **spec-6-domain-schema.md** 가 정의하는 Pydantic / SQLModel (`StandardClause.clause_text`, `Precedent.case_number`, `Stat.value_numeric` 등) 은 현 JSON 파일 schema 와 불일치. prebake 가 이 클래스로 적재한다면 현 JSON 은 검증 실패 예상. → 후속 결정: (a) spec-6 을 코드에 sync (b) JSON 을 spec-6 에 sync (c) prebake 시점에 변환 layer 삽입
2. **spec-15-domain-knowledge.md** 의 산출 파일명 (`standard_clauses.json` 등) 도 README 와 동일하게 stale. spec-15 sync 별도 결정
3. **stat.json 의 probation row** 는 README §6.3 가 "공식통계 부재" 로 미가용 dim 명시. 데이터 audit 별도

이 3 항목은 본 README sync 와 분리해서 후속 task 로 처리.
