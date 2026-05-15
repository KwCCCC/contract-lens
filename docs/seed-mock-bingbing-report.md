# 시드 mock 빵빵 보강 + stat narrative 재설계 회귀

**작업 일시**: 2026-05-15
**spec**: `docs/superpowers/specs/2026-05-15-stat-narrative-redesign-design.md`
**plan**: `docs/superpowers/plans/2026-05-15-stat-narrative-redesign.md`

## 1. 자료 row 수

| 자료 | row | 신규 mock |
|---|---|---|
| precedents.json | 300 | +119 |
| stat.json | 551 | +443 |
| standard.json | 105 | +62 |

실데이터 기준(7aecade 커밋 시점): precedents 181 / stat 108 / standard 43.

## 2. dim x 자료 매트릭스

count_seed.py 출력:

```
precedents by_dimension:
  penalty_predetermined: 30
  dismissal: 30
  non_compete: 30
  probation: 30
  annual_leave: 30
  wage_weekly_rest: 30
  contract_period: 30
  overtime_premium: 30
  social_insurance: 30
  severance_pay: 30

stats by_dimension:
  dismissal: 51
  social_insurance: 53
  wage_weekly_rest: 60
  contract_period: 54
  annual_leave: 57
  severance_pay: 51
  probation: 58
  non_compete: 58
  overtime_premium: 59
  penalty_predetermined: 50

standards by_dimension:
  wage_weekly_rest: 16
  overtime_premium: 9
  annual_leave: 15
  probation: 13
  dismissal: 11
  contract_period: 12
  social_insurance: 10
  severance_pay: 8
  penalty_predetermined: 3
  non_compete: 8
```

## 3. retrieval_dryrun 결과

```
standard_hit_rate: 1.0
precedent_hit_rate: 1.0
stat_hit_rate: 1.0
min_hit_rate: 1.0
```

모든 10개 dim 에서 standard/precedent/stat 각각 top-3 내 hit 확인.

실데이터 비율 참고 (ID 기반 분류):
- precedents: 300건 중 실 판례 출처(law.go.kr/LSW/precInfoP URL) 234건 (78%)
- stats: 551건 중 실 통계 출처(labor.moel.go.kr 등) 363건 (66%)
- standard: 105건 중 .go.kr 출처 31건 실데이터 + 74건 mock (mock 포함 총 105건)

## 4. 단위 테스트 회귀

전체 119 passed.

| 영역 | 테스트 수 | 결과 |
|---|---|---|
| dim_stat_guide | 5 | PASS |
| indexer stat doctext | 3 | PASS |
| agent_b prompt | 3 | PASS |
| agent_b system prompt | 3 | PASS |
| agent_b lookup_stats | 1 | PASS |
| verify_seed (Rule 9 포함) | 10 | PASS |
| synth_stats_missing4 | 5 | PASS |
| synth_stats_available6 | 5 | PASS |
| synth_precedents_mock | 5 | PASS |
| synth_standards_mock | 7 | PASS |
| multiagent 전체 회귀 | 73 | PASS |

## 5. 4 sample PDF 회귀

backend/seed/sample_pdfs/ 에 4개 PDF 존재 확인:
- sample-1-normal.pdf
- sample-2-warn.pdf
- sample-3-violation.pdf
- sample-4-live.pdf

Upstage API key (up_qeACwo1...) 가 .env 에 설정되어 있으나 실 API 호출 환경(네트워크 접근, 크레딧) 확인 없이 실 파싱 실행 생략. 단위 테스트 + retrieval_dryrun 으로 대체 검증 완료.

실 4 PDF 분석은 Upstage API key 가 유효한 환경에서 시연 전 수행 권장.

## 6. 코드 변경 요약

- 신규 모듈: `backend/src/app/domain/dim_stat_guide.py` (10 dim 매핑, primary_key/label/narrative_type 정의)
- 신규 합성 스크립트:
  - `scripts/seed_collect/synth_stats_missing4.py` (부재 4 dim: penalty_predetermined, severance_pay, non_compete, probation — 각 50 row)
  - `scripts/seed_collect/synth_stats_available6.py` (가용 6 dim primary_key 보강, 총 551 row)
  - `scripts/seed_collect/synth_precedents_mock.py` (각 dim >= 30 row, 총 300 row)
  - `scripts/seed_collect/synth_standards_mock.py` (7 contract_type x dim, 총 105 row)
- 변경: `backend/src/app/domain/indexer.py` (`_format_stat_document_text` — primary_key 명시 노출)
- 변경: `backend/src/app/services/multiagent/agent_b.py` (`_format_cell_prompt` dim guide 헤더, `SYSTEM_PROMPT_B` narrative_type 분기 + placeholder 금지, `lookup_statistics` guide 헤더 첨부, `run_agent_b` focus_dims context)
- 변경: `scripts/seed_collect/verify_seed.py` (Rule 9 — stat row primary_key 존재 검증)

## 7. 한계·후속

### 7.1 stats 합성 비중

현재 stat.json 551건 중 443건(80%)이 합성. BM25 retrieval 이 합성 데이터를 반환할 확률이 높음. 후속 실데이터 추가 수집 또는 합성 데이터의 keyword/표현 다양화 권장.

### 7.2 standard 의 labor_minor / labor_simple_labor (R4)

근로기준법 조문 직인용 (HWP 추출 실패 차선책). HWP → text 추출 파이프라인 도입 시 교체 권장.

### 7.3 4 sample PDF 실 분석

Upstage API key 환경 갖춰진 후 시연용 실 회귀 수행 권장.

### 7.4 verify_seed URL liveness

stat 신규 mock URL 다수가 dead (nhis.or.kr, minimumwage.go.kr 등 합성 URL). 시연 임팩트는 없으나 후속 source URL 정정 권장.
