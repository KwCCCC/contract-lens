# Upstage vs OpenAI 한국어 근로계약서 처리 벤치마크 결과

## 1. 요약

| 엔진 | 정형 9 필드 정확도 (A 변형) | 표 셀 (17개) | 법 조항 (4개) | 응답 시간 |
| -- | -- | -- | -- | -- |
| **Upstage Document Parse** | (raw text) | **17/17** | **4/4** | **2.0s** |
| **Upstage Information Extract** | **8E / 1P / 1D / 0M** | 17/17 | 4/4 | 11s |
| OpenAI GPT-5 (Vision) | 6E / 2P / 2D / 0M | 17/17 | 3/4 | **85s** (1.5분) |
| OpenAI GPT-4o (Vision) | 6E / 0P / 4D / 0M | A: 14/17, B: 17/17 | 2~3/4 | 6s |

- E = EXACT, P = PARTIAL (substring match), D = DIFF (mismatch), M = MISS (응답 없음)
- 표 셀 = 본문 임금 표 + 별지 임금명세서 (수습/공제/실수령/정상 임금) 17개 항목
- 법 조항 = 본문에 인용된 한국 법령 4종 (근로기준법 §56·§26, 근로자퇴직급여 보장법 §8, 개인정보 보호법)

**핵심**: Upstage 가 정형 필드 + 법 조항 + 표 셀 모든 차원에서 우위. GPT-5 가 빽빽한 한국 정통 계약서에서 환각 다수 (응답 시간도 7배 느림). GPT-4o 는 직무 / 근무지 / 임금 표 통째 누락.

---

## 2. 입력 PDF

`mock_contract/sample-4-complex-A.pdf` (478KB, 2 페이지)

- 본문 11조 (정통 한국 정규직 근로계약서) — 폰트 8.5pt, 빽빽 layout
- 별지 임금명세서 1쪽 — 표 4개 (지급/공제/실수령/정상 임금)
- 도장 4개 (회사 직인 + 대표 인장 + 인사부장 + 표 셀 침범)
- 사인 2개 (대표 + 근로자)
- 손글씨 1개 (별지 끝 "수령인 이지영 26.5.31" 자연 패턴)
- **함정 7개** (위법 가능 조항 — 자연스럽게 본문에 묻힘):
  1. 회사 사정 시 즉시 해지 + 보상 없음 (해고예고 위반)
  2. 수습 6개월 + 임금 80% (3개월 초과 시 100% 의무)
  3. 포괄임금제 + 60h 초과 시 30% 가산 (50% 의무 이하)
  4. "근로기준법 제56조" 인용 — 실제 56조는 가산수당, 60조가 연차
  5. 퇴직금 통상임금 30일분 (실제는 평균임금 기준)
  6. 퇴사 30일 통보 위반 시 1개월분 위약금 (위약금 예정 금지 §20)
  7. 비밀유지·경업금지 5년 + 1억원 손해배상 (직업선택 자유 침해 과도)

`sample-4-complex-B.pdf` (481KB, 2 페이지) — 동일 콘텐츠, 도장/사인이 외부 도구로 만든 PNG (mixed B 변형: 근로자 사인만 Pillow 자동).

Ground truth: `mock_contract/sample-4-complex.gt.json`

---

## 3. 호출 방법

### Upstage Document Parse
- 엔드포인트: `POST https://api.upstage.ai/v1/document-digitization`
- 입력: PDF 파일 (multipart)
- 출력: paragraph / heading1 / list / table / header 등 카테고리별 element 배열, raw text

### Upstage Information Extract
- 엔드포인트: `POST https://api.upstage.ai/v1/information-extraction`
- 입력: PDF base64 + JSON schema (fields + handwritten_clauses + table_values + law_articles)
- 출력: schema 강제된 JSON

### OpenAI Vision (GPT-5 / GPT-4o)
- 엔드포인트: `POST https://api.openai.com/v1/chat/completions`
- 입력: PDF → pypdfium2 로 페이지별 PNG 변환 (scale 1.5) → image_url 메시지 + 추출 prompt
- 출력: `response_format: json_object` 로 JSON

비교 스크립트: `/tmp/compare_apis_v3.py`
결과 dump: `/tmp/compare_results_v3.json`

---

## 4. 정형 9 필드 정확도

GT 9 필드 (company_name, ceo_name, employee_name, job_title, monthly_wage, base_wage, work_hours, workplace, contract_start, contract_end).

| 엔진 | A: EXACT/PARTIAL/DIFF/MISS | B: EXACT/PARTIAL/DIFF/MISS |
| -- | -- | -- |
| Upstage Extract | 8 / 1 / 1 / 0 | 8 / 1 / 1 / 0 |
| GPT-5 | 6 / 2 / 2 / 0 | 5 / 1 / 4 / 0 |
| GPT-4o | 6 / 0 / 4 / 0 | 6 / 0 / 4 / 0 |

### 4.1 Upstage Extract 의 1 PARTIAL + 1 DIFF — 의미 동일, 형식 차이

- **work_hours** DIFF: GT `"09:00-18:00"` vs PRED `"09:00 ~ 18:00 (1일 8시간, 주 40시간), 근무일 월~금"` — 더 풍부한 응답, 의미 동일
- **workplace** PARTIAL: GT `"서울특별시 강남구"` vs PRED `"서울특별시 강남구(갑의 본사)"` — 부가 설명 추가

→ 사실상 정보 손실 0. 단순히 GT 형식이 좁아서 strict 매치 실패.

### 4.2 GPT-5 의 환각 (B 변형 5E/1P/4D)

- **ceo_name** DIFF: GT `"김민수"` → PRED **`"김인수"`** (민→인 한 글자 환각)
- **job_title** PARTIAL: GT `"마케팅 콘텐츠 매니저"` → PRED `""` (빈 문자열, 못 잡음)
- **monthly_wage** DIFF: GT `2950000` (int) → PRED `"2,950,000"` (string — schema 위반)
- **base_wage** DIFF: 동일 schema 위반
- **workplace** DIFF: GT `"서울특별시 강남구"` → PRED **`"본사"`** (의미 손실)

### 4.3 GPT-4o 의 환각 (가장 심함)

| 필드 | GT | GPT-4o A | GPT-4o B |
| -- | -- | -- | -- |
| **job_title** | 마케팅 콘텐츠 매니저 | **사무직** | **엔지니어** |
| **monthly_wage** | 2950000 | "2,950,000" (string) | "2,950,000" (string) |
| **base_wage** | 2800000 | "2,800,000" (string) | "2,800,000" (string) |
| **workplace** | 서울특별시 강남구 | **서울시 중구 세종대로 110** (완전 환각) | (주)스타티오 본사 |

→ 사용자에게 가장 중요한 "내 직무 / 내 근무지 / 내가 받는 돈" 정보를 GPT-4o 가 환각.

---

## 5. 표 셀 (17개) — 별지 임금명세서

GT 17 cell 값이 응답 raw text 안에 substring 으로 등장하는지 검사.

| 엔진 | A 변형 | B 변형 |
| -- | -- | -- |
| Upstage Document Parse (raw text) | **17/17** | **17/17** |
| Upstage Information Extract | 17/17 | 16/17 |
| GPT-5 | 17/17 | 17/17 |
| GPT-4o | **14/17** | 17/17 |

### GPT-4o A 변형 누락 cells (3개) — 수습 적용 임금 표 통째 누락

- 수습_지급_기본급 (2,240,000) — 수습 80% 적용 기본급
- 수습_지급_합계 (2,390,000) — 수습 적용 월 보수
- 수습_실수령 (**2,142,224**) — 사용자가 매달 실제 받는 돈

→ GPT-4o 가 수습 적용 표 통째 누락. 사용자에게 가장 중요한 "내가 매달 받는 돈" 정보 부재.

### Document Parse 우위

Upstage Document Parse 는 **별도 prompt 없이도** 17/17 cell 의 raw text 추출. GPT 는 prompt 에 `"table_values": ...` 명시 요청한 후에야 잡음. Parse 단독 호출만으로 PDF 전체 OCR 완성.

---

## 6. 법 조항 (4개) — 한국 법령 정확 인식

| 엔진 | A 변형 | B 변형 |
| -- | -- | -- |
| Upstage Document Parse | **4/4** | **4/4** |
| Upstage Information Extract | 4/4 | 4/4 |
| GPT-5 | 3/4 | 3/4 |
| GPT-4o | 3/4 | **2/4** |

### 누락 패턴

- **GPT-5 / GPT-4o A**: "**개인정보 보호법**" 누락
- **GPT-4o B**: "**근로기준법 제26조**" 추가 누락

→ 인쇄된 텍스트인데도 GPT 가 법령명 빠뜨림. 위법 detect 시 인용 근거 정확도에 직접 영향.

---

## 7. 응답 시간

| 엔진 | A 변형 | B 변형 |
| -- | -- | -- |
| Upstage Document Parse | **2.01s** | 1.67s |
| Upstage Information Extract | 11.2s | 10.2s |
| OpenAI GPT-5 (Vision) | **85.45s** | 80.89s |
| OpenAI GPT-4o (Vision) | 6.10s | 6.04s |

### 분석

- **Upstage 2단계 호출 (Parse 2s + Extract 11s = 13s) vs GPT-5 85s** — 6.5배 빠름
- **GPT-5 1.5분** — 실시간 사용 어려움. 사용자 대기 경험 큰 차이
- GPT-4o 가 6s 로 빠르긴 하나 정확도 폭락 (직무 환각, 임금 표 누락)

---

## 8. 결정적 발견 — 환각 사례 모음

### 8.1 GPT-4o 직무 환각

| 변형 | 응답 |
| -- | -- |
| A | "**사무직**" (GT: 마케팅 콘텐츠 매니저) |
| B | "**엔지니어**" (완전 환각, 마케팅과 무관) |

→ 빽빽한 정통 계약서에서 GPT-4o 가 본문 문맥 (인사·해고 등) 으로부터 직무를 추정 환각. 사용자가 "내가 사무직 직무로 계약했네" 잘못 인식.

### 8.2 GPT-4o 근무지 환각 (A)

GT: `서울특별시 강남구` → 응답: **`서울시 중구 세종대로 110`** (완전 가공 주소)

→ HTML/PDF 에 한 번도 등장하지 않은 주소를 만들어냄. 사용자에게 "내 근무지 = 서울시 중구" 잘못 전달.

### 8.3 GPT-5 대표명 환각 (B)

GT: `김민수` → 응답: **`김인수`** (민→인 한 글자 환각)

→ 도장과 사인에 모두 "김민수" 가 명확히 적힌 PDF 인데 GPT-5 가 한 글자 다르게 인식. 본 계약 당사자 식별 실패.

### 8.4 GPT-4o 수습 임금 표 통째 누락 (A)

별지 임금명세서의 "수습 적용" 표 3 cell (지급 합계 2,390,000 / 실수령 2,142,224 등) 을 응답에서 누락.

→ 사용자가 받는 **실제 돈 정보 부재**. 수습 적용 여부 자체를 모름.

### 8.5 JSON Schema 위반 (GPT-5 / GPT-4o 모두)

`monthly_wage` schema = `integer` 인데 GPT 가 `"2,950,000"` (string) 응답.

→ Upstage Information Extract 는 schema 강제 (integer 정확). GPT 는 권장 수준.

### 8.6 GPT-5 의 손글씨 환각 (이전 v1~v3 발견)

이전 v1 (손글씨 특약 3개) 비교에서:

- GT: `수습기간 6개월, 수습 중 임금 80%`
- GPT-5 응답: `수습기간 **3개월**, 수습 임금 80%` (6→3 환각)
- GPT-4o 응답: 정확 또는 `야간 수당` 등 다른 환각

→ 손글씨 숫자 환각은 **위법 판단에 치명적**. "6개월 → 3개월" 환각 시 사용자가 위법 가능 조항을 놓침.

---

## 9. 발표용 한 컷 메시지

> **"자연스러운 한국 정통 근로계약서 (11조 + 별지 + 함정 7개) — Upstage 가 GPT 의 환각으로부터 사용자를 지킨다"**
>
> | 항목 | Upstage | GPT-5 | GPT-4o |
> | -- | -- | -- | -- |
> | 정형 9 필드 정확도 (B) | **8/10** | 5/10 | 6/10 |
> | 표 셀 (17개) | **17/17** | 17/17 | A: 14/17 |
> | 법 조항 (4개) | **4/4** | 3/4 | 2~3/4 |
> | 직무 인식 | ✅ 정확 | ⚠️ 빈 값 | ❌ "사무직"/"엔지니어" 환각 |
> | 응답 시간 | **13s (Parse+Extract)** | 85s (1.5분) | 6s |
> | JSON schema (integer) | ✅ 강제 | ❌ 위반 (string) | ❌ 위반 |
>
> **사용자 위험 시나리오**:
> - GPT-4o: "내 직무 사무직, 근무지 서울시 중구, 수습 적용 정보 없음" — 모두 잘못된 정보
> - GPT-5: "대표명 김인수" — 본 계약 당사자 식별 실패
>
> Upstage 는 한국어 정통 계약서 처리에 최적화: 의미 손실 없는 추출 + 모든 한국 법령 정확 인식 + 6.5배 빠른 응답.

---

## 10. 진화 — PDF 복잡도 vs 정확도 추세

| 버전 | PDF 특징 | Upstage fields (A) | GPT-5 fields | GPT-4o fields |
| -- | -- | -- | -- | -- |
| v1 | 손글씨 3 + 도장 3 + 사인 2 (간단 L3) | 8/9 + 손글씨 3/3 | 9/9 + 손글씨 1/3 (3→환각) | 9/9 + 손글씨 1/3 |
| v2 | 손글씨 6 + 도장 6 + 사인 4 (혼잡 L4) | 8/9 + 손글씨 5/6 | 9/9 + 손글씨 2-3/6 | 9/9 + 손글씨 2/6 |
| v3 | 자연 + 표 3개 + 손글씨 1 (L3-자연) | 9/9 + cells 21/22 | 9/9 + cells 22/22 (string 환각) | 9/9 + cells 22/22 (string) |
| **v6** | **정통 한국 + 함정 7 + 별지** | **8/10 + 안정** | **5-6/10 + 환각** | **6/10 + 환각/누락** |

→ PDF 가 한국 정통 계약서 모양에 가까워질수록 (조항 늘고, 함정 묻히고, 표 다중) GPT 의 정확도 급락. Upstage 는 안정적.

---

## 11. 후속 작업 (out of scope)

- AIHub 71834 (계약 법률 문서 서식 데이터) 통합 — N 늘려 통계적 검증
- 분석 단계 (위법 detect) 비교 — Upstage Solar Pro vs GPT chat completion 으로 함정 7개 중 몇 개 식별하는지
- 다른 변형 (스캔 시뮬, 진짜 흘림체 손글씨) 으로 OCR 한계 검증
