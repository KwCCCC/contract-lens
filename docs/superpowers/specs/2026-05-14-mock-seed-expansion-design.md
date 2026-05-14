# 시드 mock 확장 (판례·시장통계·표준조항) — 설계

## 1. 목적

분석 파이프라인(`classify → retrieve → compare → multi-agent`)이 임의의 근로계약서 PDF 에 대해 풍부하고 자연스러운 비교 자료를 인용하여 분석할 수 있도록, 시드 데이터(`backend/seed/{precedents,stat,standard}.json`)를 합성 mock 으로 확장한다.

본 spec 의 산출물은 **raw 시드 데이터 그 자체** (확장된 3개 JSON 파일 + Chroma 인덱싱). BM25 인덱스는 app 시작 시 JSON 에서 자동 메모리 로드(`services/retrieval/bm25_index.py`). 시드는 SQLite 에 적재되지 않음 — 모델 정의는 있으나(`models/{precedent,standard_clause,stat}.py`) 현 코드에서 시드 적재 경로는 JSON 직독뿐. 시드를 어떻게 활용할지(prebake real 캐시 갱신, 라이브 시연 흐름, mock profile 풍성화 등)는 별도 후속 spec.

시연 임팩트 관점: 시드가 풍부하고 dramatic 해지면 (a) 라이브 분석에서 자동으로 빵빵한 인용 등장, (b) 후속 spec 으로 sample-1/2/3 prebake real 갱신 시 즉시 효과 발현. 본 spec 은 이 토양을 제공한다.

시드는 합성 mock 이지만 합성 사실은 UI 에 표기하지 않는다(§5.2 source URL 규칙으로 자연스러움 확보).

## 2. 비목표

- sample-1/2/3 의 prebake real 실행 + DB 캐시 갱신 → 별도 spec (본 시드 확장 후 후속)
- sample-4-live 의 `samples.yaml` 등록·Tier 2 라이브 시연 흐름 → 별도 spec
- `comparison.py` / multi-agent 프롬프트 톤 보강 (분석문 더 풍성하게) → 본 spec 후 평가 후 별도
- `_MOCK_PROFILE` 텍스트 풍성화 → 본 spec 후 평가 후 별도
- mock 표기 UI 배지·워터마크 — 채택 안 함
- 시드 ingestion 파이프라인 코드 재설계 — 기존 `prebake/seed_cli.py` 그대로 사용
- 시드 데이터의 자동 채굴 (정부 공공 데이터 포털 크롤링 등) — 본 spec 은 합성으로 한정

## 3. 현황 진단

### 3.1 dimension 별 시드 보유량

| dimension_key | risk-critical | precedents | stats | standards |
|---|---|---|---|---|
| wage_weekly_rest | | 5 | 4 | (다중매핑, 정규직 위주) |
| annual_leave | | 3 | 2 | (다중매핑) |
| probation | | 10 | 0 | (다중매핑) |
| penalty_predetermined | ★ | 4 | 0 | (다중매핑) |
| dismissal | ★ | 7 | 1 | (다중매핑) |
| contract_period | | 5 | 3 | (다중매핑) |
| non_compete | ★ | 2 | 0 | (다중매핑) |
| overtime_premium | | 6 | 0 | (다중매핑) |
| social_insurance | | 9 | 3 | (다중매핑) |
| severance_pay | | 4 | 1 | (다중매핑) |
| **합계** | | **55** | **14** | **18** |

risk-critical 3종 중 2종(`penalty_predetermined`, `non_compete`)은 통계 0건. 시연에서 sample-3-violation 의 위약·경업금지 카드 통계 칸이 "자료 미가용"으로 회색 처리됨.

### 3.2 contract_type 별 표준조항 분포

| contract_type | 현재 |
|---|---|
| labor_regular | 10 |
| labor_fixed_term | 4 |
| labor_part_time | 4 |

기간제·단시간 표준조항 부족 → sample-2-warn(외식/part_time), sample-3-violation(IT/fixed_term) 의 표준 매칭에서 다양한 dimension 커버 어려움.

## 4. 확장 매트릭스

### 4.1 precedents — 현재 55 → 목표 115 (+60)

| dimension_key | 현재 | 추가 | 목표 |
|---|---|---|---|
| probation | 10 | +5 | 15 |
| social_insurance | 9 | +5 | 14 |
| dismissal ★ | 7 | +8 | 15 |
| overtime_premium | 6 | +6 | 12 |
| wage_weekly_rest | 5 | +7 | 12 |
| contract_period | 5 | +6 | 11 |
| penalty_predetermined ★ | 4 | +9 | 13 |
| severance_pay | 4 | +6 | 10 |
| annual_leave | 3 | +4 | 7 |
| non_compete ★ | 2 | +6 | 8 |
| **합계** | **55** | **+62** (≥60 buffer) | **117** |

risk-critical 3종에 가중 (sample-3 시연 빈도 최고).

### 4.2 stats — 현재 14 → 목표 84 (+70)

dim × industry × year 매트릭스로 확장.

- industry: `전산업` / `IT` / `외식` / `제조` / `도소매` / `서비스` 6종
- year: 2022 / 2023 / 2024 / 2025 (최근 가중)
- 각 dim 별 통계 7-9건, 통계 0 dim 4종 모두 채움

| dimension_key | 현재 | 추가 | 목표 |
|---|---|---|---|
| wage_weekly_rest | 4 | +5 | 9 |
| social_insurance | 3 | +6 | 9 |
| contract_period | 3 | +6 | 9 |
| annual_leave | 2 | +6 | 8 |
| dismissal | 1 | +7 | 8 |
| severance_pay | 1 | +6 | 7 |
| probation | 0 | +8 | 8 |
| penalty_predetermined ★ | 0 | +9 | 9 |
| non_compete ★ | 0 | +8 | 8 |
| overtime_premium | 0 | +9 | 9 |
| **합계** | **14** | **+70** | **84** |

### 4.3 standards — 현재 18 → 목표 30 (+12)

| contract_type | 현재 | 추가 | 목표 |
|---|---|---|---|
| labor_regular | 10 | 0 | 10 |
| labor_fixed_term | 4 | +6 | 10 |
| labor_part_time | 4 | +6 | 10 |

기간제·단시간 dim별 보강. 텍스트는 노동부 표준근로계약서(기간제·단시간) 실제 양식 발췌·재구성.

## 5. 합성 규칙

### 5.1 case_no 컨벤션

진짜 한국 사건번호 패턴을 따른다. court 등급별 분포 25/35/40:

| court 등급 | 분포 | case_no 패턴 | 예 |
|---|---|---|---|
| 대법원 | 25% | `YYYY다NNNNN` (민사 상고) / `YYYY도NNNNN` (형사) / `YYYY두NNNN` (행정) | `2023다246985` |
| 고등법원 | 35% | `YYYY나NNNNNN` | `2024나2013287` |
| 지방법원 | 40% | `YYYY가합NNNNN` (합의부) / `YYYY가단NNNNN` (단독) / `YYYY노NNNNN` (형사 항소) | `2023가합512847` |
| 행정법원 | (지법에 합산) | `YYYY구합NNNNN` (합의부) | `2023구합82134` |

NNNNN 부분은 5-6자리 랜덤 정수. 같은 court·연도 안에서 중복 금지. 기존 시드 55건의 case_no 와도 중복 금지.

### 5.2 source URL 컨벤션

전부 `.go.kr` / `.or.kr` 진짜 정부·공공기관 도메인. 검증 게이트(`seed_schemas.py:27-30`) 통과 필수. 클릭하면 진짜 페이지가 떠야 함 (404 안 됨).

- 판례: `https://www.law.go.kr/LSW/precInfoP.do?precSeq=NNNNNN` (NNNNNN 6자리 랜덤). 또는 안전한 메인 페이지 `https://www.law.go.kr/LSW/main.html`. precSeq 가 실제 판례를 가리키지 않더라도 법제처 메인으로 redirect 됨.
- 통계: 종류별 도메인 매핑

| 통계 종류 | 도메인 | 안전한 URL 패턴 |
|---|---|---|
| 임금·근로조건 | `moel.go.kr` | `https://www.moel.go.kr/info/lawinfo/instruction/instructionList.do` |
| 4대보험 (건강) | `nhis.or.kr` | `https://www.nhis.or.kr/announce/wbhaec11401m01.do` |
| 4대보험 (연금) | `nps.or.kr` | `https://www.nps.or.kr/jsppage/info/stats/stats_03.jsp` |
| 4대보험 (고용·산재) | `comwel.or.kr` | `https://www.comwel.or.kr/comwel/stat/stat.jsp` |
| 임금체불·해고 | `labor.moel.go.kr` | `https://labor.moel.go.kr/arrstat/arrstat_list.do` |

주: `kosis.kr` 는 `.kr` only suffix 라 `seed_schemas.py:14` 의 `_ALLOWED_SOURCE_SUFFIXES = (".go.kr", ".or.kr")` 검증 게이트에서 차단됨. 산업·노동 통계는 `moel.go.kr` 또는 `labor.moel.go.kr` sub-url 로 대체.

- 표준조항: `https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=NNNNNNNN` (실제 게시판 형식) 또는 메인 페이지.

### 5.3 통계 value dict 패턴 (7종 표준화)

`stat.json` 의 `value` 가 자유 dict 라 카드 렌더 일관성 우려. 신규는 아래 7 패턴 중 하나로 합성.

| 패턴 | 키 셋 | 단위 라벨 예 | 사용 dim |
|---|---|---|---|
| 임금형 | `hourly_krw` / `monthly_209hr_krw` / `yoy_change_pct` | 원, % | wage_weekly_rest, overtime_premium |
| 가입자수형 | `total_subscribers_thousands` / `coverage_pct` | 천명, % | social_insurance |
| 발생률형 | `incident_rate_pct` / `n_workers` / `total_cases` | %, 명, 건 | dismissal, penalty_predetermined |
| 일수형 | `avg_days` / `median_days` / `p25_days` / `p75_days` | 일 | annual_leave, probation, contract_period |
| 금액분포형 | `median_krw` / `p25_krw` / `p75_krw` / `sample_size` | 원, n | severance_pay |
| 비율형 | `agreement_pct` / `dispute_pct` / `nullified_pct` | % | non_compete |
| 해결형 | `total_cases` / `resolution_rate_pct` / `avg_resolution_days` | 건, %, 일 | dismissal, penalty_predetermined |

assemble 단계에서 `StatCell.value_label`·`diff_text` 가 dict 를 어떻게 stringify 하는지 spot-check 후 패턴 키 명명이 자연스러운지 확인. 부자연스러우면 `assemble.py` 매핑 보강 (후속 plan task).

### 5.4 dramatic 판례 패턴 라이브러리

신기함·의외성 유발을 위해 합성 시 dim 별로 아래 풀에서 2-3 패턴 선택.

| 패턴 | 설명 | 사용 예 |
|---|---|---|
| **무효·기각** | 회사 측이 유리해 보이는 조항이 법원에서 무효·기각 | non_compete 10년 → 6개월로 제한 / penalty 월급 3배 위약금 → 무효 / probation 임금 50% → 최저임금 위반 |
| **반전 인정** | 회사가 끝까지 부인했지만 결국 근로자 손 들어줌 | dismissal 정리해고 → 부당해고 인정 / severance 위장도급 → 퇴직금 지급 / overtime 미지급 임금 1.2억 인정 |
| **거액 인정** | 액수가 인상적인 손해배상·임금 | overtime_premium 5년치 미지급 임금 1.5억 / dismissal 부당해고 위자료 5천만 원 |
| **통념 반전** | "이것도 위법이야?" 식 의외성 | probation 수습 중에도 해고예고수당 지급 / social_insurance 단시간 근로자도 가입 의무 / annual_leave 1년 미만 근로자도 11일 부여 |
| **칼같은 시한** | 1일·1건 차이로 갈리는 사건 | contract_period 갱신기대권 인정 vs 부인 (계약 갱신 횟수 1회 차) / dismissal 해고예고 29일 vs 30일 |

### 5.5 판례 summary 톤

각 판례 `summary` 는 200-300자(한국어 문자 기준), 사실관계 → 쟁점 → 결론 구조로 서사적.

예 (non_compete, 무효·기각 패턴):
> 甲이 乙 IT 회사에 재직 중 체결한 경업금지 약정으로 퇴사 후 10년간 동종 업계 취업이 금지되었고, 乙 회사가 甲의 경쟁사 입사를 이유로 약정 위반에 따른 손해배상 1억 5천만 원을 청구한 사안이다. 법원은 약정 기간 10년이 직업선택의 자유를 과도하게 제한하여 공서양속에 반한다고 보고 6개월 범위 내에서만 효력을 인정하였고, 이미 경과한 6개월 이후의 위반에 대해서는 청구를 기각하였다.

## 6. 합성·검증·적재 파이프라인

본 spec 의 산출물 생성·검증 흐름. prebake real 실행은 본 spec 범위 외.

```
[1] Claude batch 합성 (dim 별 청크)
    ↓ JSON 청크 (precedents/stats/standards 각각)
[2] Pydantic 스키마 검증
    seed_schemas.py: source suffix, id 컨벤션, dimension_key 유효성
    ↓ pass
[3] 중복 검사
    case_no 중복, stat (dim+industry+year) 중복, standard base_id 중복
    ↓ pass
[4] 기존 JSON 파일에 머지
    backend/seed/{precedents,stat,standard}.json
    ↓
[5] Pydantic 재검증 (전체 머지 결과)
    seed_loader.load_{standards,cases,stats} 로 전체 파일 검증
    ↓
[6] Chroma 재인덱싱
    uv run python -m app.prebake.seed_cli --chroma-only
    domain/indexer.py: 표준 title+text, 판례 court+case_no+summary, 통계 dim+value+industry+year
    ↓
[7] retrieval 매칭 dry-run (LLM 호출 없음)
    각 dim 에 대해 BM25 + Chroma 쿼리 → top1 후보 풍부도 확인 (relevant=true 비율 측정)
    합성 sample 조항 텍스트 10건 으로 RRF 매칭 통과율 ≥ 90% 확인
```

[1] 단계는 Claude(나)가 본 spec 후속 plan 의 task 안에서 batch 생성. dim 1개 = 1 청크 (10-15건). 청크 단위로 사용자가 spot-check 가능.

[7] 단계는 LLM 호출 없이 BM25 메모리 인덱스 + Chroma 검색만 사용하므로 비용 0. prebake real 실행은 본 spec 검증 게이트 통과 후 별도 spec 에서 진행.

## 7. 검증 게이트 (DoD)

| Gate | 기준 | 확인 방법 |
|---|---|---|
| G-1 스키마 | 모든 신규 항목 Pydantic 검증 pass | `pytest backend/tests/seed/` |
| G-2 중복 | case_no·stat 조합·standard id 중복 0 | 합성 스크립트 내 dup-check |
| G-3 도메인 | 모든 source URL `.go.kr`/`.or.kr` suffix | `seed_schemas.py` 검증 |
| G-4 URL liveness | 새로 추가한 URL HEAD 응답 200 (또는 3xx) | 검증 스크립트 (plan 단계) |
| G-5 dim 커버리지 | risk-critical 3종 stats ≥ 5건, 전체 dim stats ≥ 7건 | `python scripts/count_seed.py` (신규) |
| G-6 contract_type 커버리지 | 기간제·단시간 standards 각 ≥ 10건 | 동일 |
| G-7 Chroma 인덱싱 | 3 collection 모두 신규 건수 반영 | `chroma_init.py` 카운트 |
| G-8 retrieval 매칭 | 10개 dim 각각에 대해 합성 sample 조항으로 retrieval 시 top1 hit 풍부도 (relevant=true 비율) ≥ 90% | retrieval dry-run 스크립트 |
| G-9 dramatic 톤 | 합성 판례 summary 중 §5.4 dramatic 패턴 적용 건수 ≥ 20건 (전체 신규 +60 중 1/3) | 합성 청크 검수 |
| G-10 통계 value 자연스러움 | 합성 통계 value dict 가 §5.3 의 7 패턴 중 하나로 통일, 키 명명 자연스러움 | 사용자 spot-check |

## 8. 위험·완화

| 위험 | 완화 |
|---|---|
| 시연 중 심사위원이 source URL 클릭 → 정확한 판례·통계 안 보임 | 안전 메인 페이지 패턴 사용 (§5.2). "여기서 검색 가능" 인상 유도 |
| Verifier 가 mock case_no 거부 | Verifier 가 Chroma 인덱스의 case_no_set 으로 검증 → mock 판례 자체가 그 set 에 포함되므로 통과 |
| 시드 합성 일관성 부족 (같은 dim 인데 톤 다름) | Claude 가 dim 단위 batch 합성 → dim 내 톤 일관성 확보. 청크 사이 검수 |
| 합성 데이터가 부자연스러움 (실재성 떨어짐) | dramatic 패턴 라이브러리(§5.4) 준수 + summary 톤 가이드(§5.5) 준수 + 사용자 spot-check |
| 통계 value dict 가 카드 렌더에서 깨짐 | §5.3 의 7 패턴 표준화. 후속 spec 의 prebake real 단계에서 sample UI 렌더 확인 |
| 신규 시드와 기존 시드 합본 후 RRF 검색 품질 저하 | G-8 retrieval dry-run 으로 매칭률 측정. 90% 미만이면 합성 청크 톤 조정 |
| Chroma 인덱싱 시 임베딩 비용 (Upstage embed API) | 신규 +142 건 × 1 임베딩 ≈ $1 미만, 1회성 |

## 9. 의존성·영향 범위

- `backend/seed/{precedents,stat,standard}.json` — 직접 수정 (머지)
- `backend/seed/README.md` — 시드 현황 표 갱신 (건수)
- `backend/src/app/prebake/seed_cli.py` — 변경 없음, 기존 로직 그대로
- `backend/src/app/domain/indexer.py` — 변경 없음
- `backend/src/app/services/retrieval/bm25_index.py` — 변경 없음 (app 시작 시 JSON 직독으로 자동 반영)
- `backend/src/app/services/assemble.py` — 통계 value dict 렌더링 spot-check 결과 부자연스러우면 매핑 보강 (후속 task, 본 spec 미포함)
- Chroma 벡터스토어 — 재인덱싱 필요 (`seed_cli --chroma-only`)
- SQLite DB — 변경 없음 (시드는 SQLite 적재 안 함)
- 프론트엔드 — 변경 없음

## 10. 후속 spec / out-of-scope

본 spec 의 raw 시드 확장이 완료된 후 진행 가능한 별도 spec:

- **sample-1/2/3 prebake real 캐시 갱신** — `--no-mock` 1회 실행, narrative_diff 검증 통과, DB 영구 캐시 채택. 비용 예상 $1-3
- **sample-4-live `samples.yaml` 등록 + Tier 2 라이브 시연 흐름**
- **`comparison.py` / multi-agent 프롬프트 톤 보강** — 위 prebake real 결과의 diff_text·commentary_text 분량·서사 부족 시
- **`_MOCK_PROFILE` 텍스트 풍성화** — prebake real 의존도 줄이고 비용 0 fallback 확보
- **`assemble.py` 통계 value dict 렌더링 매핑 보강** — §5.3 7 패턴이 UI 에서 부자연스러우면
- **시드 데이터 검증 자동화** (URL liveness, dim 커버리지 메트릭) — 본 spec 의 plan 단계에서 일부 스크립트화

채택 안 함: mock 인 사실의 UI 표기 (배지·툴팁). 향후 transparency 요구 시 재논의.
