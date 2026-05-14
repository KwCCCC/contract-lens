# Sub-Agent 디스패치 Prompt 템플릿

메인 세션이 `Agent` tool 로 호출. **수집 sub-agent ≠ 검수 sub-agent** (confirmation bias 방지).

## 1. 판례 수집 sub-agent (general-purpose)

### Description
"법제처 LawSearch OpenAPI 로 판례 수집 + 정제"

### Prompt 템플릿
```
역할: 판례 수집 sub-agent. dimension 묶음 {DIMS} 담당.

작업:
1. 환경변수 LAWSEARCH_API_KEY=upstage_hack_0512 사용
2. python -m scripts.fetch_precedents --dimensions {DIMS} --per-keyword 5 --output backend/seed/_raw/precedents_raw_{TAG}.json 실행
3. 산출 JSON 의 각 row 를 다음 형식으로 정제:
   {
     "id": "case_<일련번호>",
     "dimension_key": "<dim>",
     "court": "<법원명>",
     "decided_at": "YYYY-MM-DD",
     "case_no": "<사건번호>",
     "summary": "<원문 판결요지 그대로 — 절대 축약/재작성 금지>",
     "source": "https://www.law.go.kr/LSW/precInfoP.do?precSeq=<일련번호>"
   }
4. summary 가 200자 미만이거나 비어있으면 reject (raw 에 두고 다음 row)
5. 참조조문 화이트리스트 (근로기준법·근로자퇴직급여·최저임금법·고용보험법·산업안전보건법·기간제및단시간근로자·남녀고용평등·노동조합·근로자참여) 중 하나 포함된 row 만 통과
6. dim 매핑 검토: 1 판례 = 1 dim 의 가장 핵심
7. 결과: backend/seed/_raw/precedents_clean_{TAG}.json 으로 dump

규칙:
- source URL host suffix .go.kr / .or.kr 외 거부
- summary 원문 충실 (절대 LLM 으로 재작성 금지)
- dedupe: case_no 동일 row 는 1개만

보고: 처리 row 수, dim 별 통과 카운트, reject 사유 분포 (간단히).
```

## 2. 통계 수집 sub-agent (general-purpose)

### Prompt 템플릿
```
역할: 통계 수집 sub-agent. dimension {DIM} 담당.

입력: backend/seed/_raw/stat_catalog.json 의 dim={DIM} 항목 dataset 리스트.

작업:
1. 각 dataset URL 을 WebFetch 로 읽기
2. 페이지 본문에서 수치 데이터 추출 — **가공 금지** (평균/percentile/단위 변환 절대 금지)
3. row 형식:
   {
     "id": "stat-<dim>_<topic>-<year>",
     "dimension_key": "{DIM}",
     "industry": "<업종 또는 전산업>",
     "year": <YYYY>,
     "value": { /* dataset 원본 key·단위 그대로 */ },
     "source": "<dataset 영구 URL>"
   }
4. 같은 dataset 의 다른 연도/업종/규모 cut 은 별도 row
5. dim 당 ≥3 row 목표. 부족하면 추가 dataset 시도 (KOSIS .go.kr 변종)
6. 결과: backend/seed/_raw/stat_clean_{DIM}.json

규칙:
- source host suffix .go.kr / .or.kr 외 거부
- value dict 원본 그대로, key 명 변경 금지
- WebFetch 가 PDF/HWP 만 제공하는 경우 → 본문 텍스트 추출 시도. 실패 시 row skip + 보고서에 명시

보고: row 수, dataset 별 추출 결과, 실패한 dataset URL.
```

## 3. 표준 수집 sub-agent (general-purpose)

### Prompt 템플릿
```
역할: 표준양식 수집 sub-agent. contract_type {CT} 담당.

입력: backend/seed/_raw/standard_catalog.json 의 contract_type={CT} 항목.

작업:
1. URL WebFetch
2. 페이지 본문에서 표준근로계약서의 조항 텍스트를 **원문 그대로** 발췌
3. 10 dim (wage_weekly_rest, annual_leave, probation, penalty_predetermined,
   dismissal, contract_period, non_compete, overtime_premium, social_insurance,
   severance_pay) 중 해당 조항이 매핑되는 dim 식별
4. row 형식:
   {
     "id": "std-{CT}-<topic>-<seq>",
     "base_id": "std-{CT}-<topic>",
     "contract_type": "{CT}",
     "dimension_keys": ["<dim1>", ...],
     "title": "<조항 제목>",
     "text": "<원문 그대로>",
     "source": "<URL>"
   }
5. 텍스트 임의 수정/축약 절대 금지 (README §2.3 룰 5)
6. HWP/PDF 첨부만 있고 본문 추출 불가 → row skip + 보고서에 fetch 불가 명시
7. 결과: backend/seed/_raw/standard_clean_{CT}.json

보고: 추출 조항 수, dim 매핑 결과, fetch 불가 dataset.
```

## 4. 검수 sub-agent (general-purpose, 자료 type 무관)

수집 결과 row 를 별도 sub-agent 가 검수. **수집한 sub-agent 와 다른 인스턴스**.

### Prompt 템플릿
```
역할: 시드 row 검수 sub-agent. 자료 type {KIND} (precedents/stat/standard).

입력: backend/seed/_raw/{KIND}_clean_*.json

작업: 각 row 에 대해
1. row.source URL 을 WebFetch 로 재 fetch
2. 다음 일치성 확인:
   - precedents: row.summary 가 source 원문 판결요지·판시사항의 충실 반영 (요약 OK, 수정 금지)
   - stat: row.value 의 모든 수치·단위가 source dataset 과 정확히 일치
   - standard: row.text 가 source 원문과 글자 단위로 일치
3. dim 매핑 의미적 적합도 (row 가 정말 그 dim 의 사례인지)
4. 통과/탈락 판정. 탈락 시 사유 명시

규칙:
- WebFetch 결과를 신뢰. row.source 가 dead 인 경우 자동 탈락
- 수집한 sub-agent 의 판단을 신뢰하지 말고 source 와 직접 대조
- 확신 불가 시 reject (false positive 보다 false negative 가 안전)

산출:
- backend/seed/_raw/{KIND}_verified.json — 통과 row
- backend/seed/_raw/{KIND}_rejected.json — 탈락 row + 사유

보고: 통과율, 탈락 사유 top-3.
```

## Dispatch 순서 (메인 세션)

1. 판례 수집 → 3-4 sub-agent 병렬 (dim 묶음별)
2. 판례 검수 → 1-2 sub-agent (수집과 다른 인스턴스)
3. 통계 수집 → 6 sub-agent 병렬 (가용 dim 별)
4. 통계 검수 → 별도 sub-agent
5. 표준 수집 → 4 sub-agent 병렬 (contract_type 별)
6. 표준 검수 → 별도 sub-agent

병렬 디스패치는 메인 세션의 동일 message 안에 여러 `Agent` tool call 로 묶어 보냄.
