# sample-4-complex-B 시연용 리포트 페이지 — 설계

발표 시 화면 캡처용으로, sample-4-complex-B.pdf 를 분석한 것 같은 mock 리포트를 보여주는 정적 페이지를 추가한다. GPT 응답은 본 페이지 범위 밖 (사용자가 별도로 확보) — 본 spec 은 "우리 분석 결과" 만 mock 으로 채운다.

## 1. 목적

- 발표/시연 시 사용자가 `/showcase/sample-4-B` URL 한 줄만 띄우면 분석 리포트 풀 화면이 나오도록 한다
- 기존 `/report/:reportId` 와 동일한 컴포넌트 트리 (ReportLayout / RiskCard / ComparisonGrid) 를 그대로 재사용. 시연용이라고 "축소판" 따로 만들지 않는다
- 백엔드 의존성 0 — useReport / job 큐 없이 프론트 정적 mock 만으로 렌더

## 2. 라우트와 파일 배치

- 라우트: `/showcase/sample-4-B` (router.tsx 한 줄 추가)
- 페이지: `frontend/src/features/report/showcase/Sample4BShowcasePage.tsx` — `ReportLayout` 을 import 해서 mock `ReportResponse` 를 그대로 주입. AppShell 안에서 정상 렌더되도록 `<section data-testid="page-report" data-state="loaded">` wrapper 동일 유지
- Mock 데이터: `frontend/src/features/report/showcase/sample4BMock.ts` — `components["schemas"]["ReportResponse"]` 타입의 단일 상수 export

## 3. Mock ReportResponse 구성

전체 11조 계약 가정. RiskList 가 red/amber 만 노출하므로 7개 RiskCard 가 보이도록 다음 분포:

| # | dimension_keys | severity | 함정 |
|---|---|---|---|
| 1 | dismissal | red | "회사 사정 시 즉시 해지, 보상 없음" — 근기법 §26 해고예고 30일 위반 |
| 2 | probation | red | 수습 6개월 + 임금 80% — 3개월 초과 시 100% 의무 |
| 3 | overtime_premium | red | 포괄임금제 + 60h 초과 30% 가산 — 근기법 §56 50% 의무 위반 |
| 4 | severance_pay | red | 퇴직금 "통상임금 30일분" — 근로자퇴직급여보장법 §8 평균임금 기준 |
| 5 | penalty_predetermined | red | 퇴사 30일 통보 위반 시 1개월분 위약금 — 근기법 §20 위약금 예정 금지 |
| 6 | annual_leave | amber | "근로기준법 제56조에 따른 연차" 인용 — 실제 §60. 조문 오인용 |
| 7 | non_compete | amber | 경업금지 5년 + 1억 손해배상 — 영업비밀보호법 판례상 과도 |

- `risk_summary`: `level: "high"`, `red_count: 5`, `amber_count: 2`, `green_count: 4`, `total_clauses: 11`, `score`: 적절한 값
- `original_filename`: `"sample-4-complex-B.pdf"`
- `created_at`: 2026-05-15 기준 ISO 문자열
- 각 ClauseCard:
  - `paragraphs[]` 에 본문 발췌 + `marks[]` 로 핵심 어구 하이라이트 (`red` 또는 `amber`)
  - `source_text` 는 원본 인용
  - `commentary_text` 는 짧은 한국어 해설 (1-2문장, 단정 회피 — "수습 임금이 100% 미만으로 책정되어 있어 임금체불 가능성이 제기됩니다." 톤)
  - `comparisons.standard`: 고용노동부 표준근로계약서 인용 + `source_url` = `https://www.moel.go.kr/...` (`.go.kr` 라야 ComparisonRow 가 링크로 렌더)
  - `comparisons.precedent`: 대법원/하급심 판례 mock + `source_url` = `https://glaw.scourt.go.kr/...` 또는 `https://www.law.go.kr/...`
  - `comparisons.stat`: 임금실태/근로형태 통계 mock + `value_label` + `year`. `source_url` 은 `.go.kr` 가 가능하면 (kosis 는 `.kr` 라 링크 안 됨 — 그 경우 `relevant: true` 만 두고 source_url 생략, ComparisonRow 가 라벨만 표시)
  - `metadata`: 일부 카드에 `has_table: true` (수습 임금표) / `has_stamp: true` (서명 페이지) 부여해 ClauseMetadataBadges 가 노출되도록

## 4. ClauseViewer 본문 (왼쪽 sticky)

- 페이지 1-2 분할. 페이지 1 에 조항 1-6, 페이지 2 에 조항 7 + 별지 임금명세 (RiskCard 와 page 정합)
- 본문은 sample-4-complex-B 의 실제 함정 7개와 의미가 맞는 한국어 정형 계약서 톤. 길이는 한 조항당 2-3 paragraphs 정도 — 너무 길지 않게
- `marks[]` 를 통해 본문 안의 위험 문구가 카드와 hover 동기화되어 빨강/노랑 배경으로 강조됨

## 5. 시각 마감 ("예쁘게")

기존 컴포넌트가 이미 ink/risk 컬러·serif 타이포그래피·sticky 그리드를 갖추고 있어 mock data 만 잘 채우면 자동으로 떨어진다. 그래도 발표 화면에서 어색하지 않도록 명시적으로 챙길 항목:

- ReportHeader: title = "이지영 근로계약서 분석 (sample-4-complex-B)" 톤. 너무 사무적이지 않게
- RiskSummary: `red_count` 5 → "위반 의심 조항 5개" 가 hero 의 56px 숫자로 떨어짐. 발표 첫 화면 임팩트
- 각 RiskCard `summary`: 한 줄에 함정의 핵심을 응축 — 변호사 톤 아닌 시민 톤 ("회사 사정으로 즉시 해지할 수 있다고 명시되어 있습니다. 30일 전 해고예고가 표준입니다." 식)
- `commentary_text`: 단정 표현 (`위법`, `무효`) 회피 — 비교 사실만 ("표준과 다릅니다", "판례상 효력 인정받지 못한 사례가 있습니다")
- `diff_text` (StandardCell/PrecedentCell/StatCell): 한 문장 30-60자, 숫자/조문 포함 — 가독성 우선
- `source_url`: 최소 `.go.kr` 도메인. 실제 존재하는 도메인 (`moel.go.kr`, `law.go.kr`, `glaw.scourt.go.kr`) — 클릭해도 깨지지 않음 (deep link 가 404 라도 도메인은 살아있음)
- AdminCTAPanel (리포트 하단 변호사 연결 패널) 은 그대로 노출 — ReportLayout 안에 포함되어 있어 끄지 않음. 시연 시 "여기서 변호사 연결이 가능합니다" 한 줄로 설명 가능

## 6. 무엇을 만들지 않는가

- 백엔드 endpoint 신규 추가 — 안 함. 프론트 정적 mock 만
- ReportLayout / RiskCard / ComparisonGrid / RiskSummaryLine / ClauseViewer / AnchoredClause 등 기존 컴포넌트 시그니처/마크업 수정 — 안 함
- GPT 응답 컬럼/행/배너 — 안 함. 사용자가 별도로 캡처해서 옆에 배치
- 토글, 다크모드, 인쇄용 스타일 등 부가 인터랙션

## 7. Definition of Done

- `/showcase/sample-4-B` 진입 시 ReportLayout 가 mock data 로 정상 렌더 (skeleton/empty/error 분기 거치지 않음)
- 7개 RiskCard 가 RiskList 에 노출 — 5 red + 2 amber, severity sort 기본
- 각 RiskCard 클릭 시 ComparisonGrid 전개, 표준/판례/통계 3 row 모두 `relevant: true` 로 컬러 박스 노출
- ClauseViewer 가 페이지 1/2 전환 가능, 카드 hover 시 본문 anchor 가 스크롤 + 하이라이트
- TypeScript strict 통과, 기존 ReportPage 정상 작동 영향 없음
- 기존 단위 테스트 영향 없음 (showcase 페이지는 별도 라우트라 분리됨)
