# 계약 전 "조항 수정 요청서" 기능 제거 — 설계

## 목적

리포트 하단 `AdminCTAPanel`에서 계약 전(서명 전) 행정 처리 분기를 통째로 제거한다. 패널을 계약 후(서명 후) 처리 전용 단일 패널로 축소한다.

## 배경

`AdminCTAPanel`은 전/후 토글로 두 분기를 보여준다. 계약 전 분기의 메인(추천) 카드가 "조항 수정 요청서 만들기"(`pre-amend`, 5,000원)다. 계약 전 분기에는 그 외 무료·준비중 시나리오 2개(`pre-negotiate` 협상 포인트 보기, `pre-report` 미교부 신고)가 browse 칩으로 붙어 있다.

계약 전 메인 카드를 빼면 계약 전 분기에 hero 카드가 없어진다. 남는 무료 시나리오 2개만으로 분기를 유지할 가치가 없어, 계약 전 분기 전체를 제거한다.

## 범위

대상 시나리오 제거: `pre-amend`, `pre-negotiate`, `pre-report` (계약 전 3개 전부).
유지: `post-void`(추천), `post-renegotiate`(browse) — 계약 후 2개.

## 결정

- **D-1: branch 추상화 통째로 제거.** `pre` 제거 후 branch는 `"post"` 하나만 남으므로 `Branch` 타입과 모든 `branch` 파라미터를 삭제한다. 단일값 enum이라는 죽은 추상화를 남기지 않는다.
- **D-2: 상단 헤더 바를 정적 타이틀로 교체.** 전/후 토글이 사라지면 "이미 서명하셨나요?" 질문이 무의미해진다. 토글을 제거하고 정적 헤더 한 줄로 교체한다. 카피: 제목 "이미 서명한 계약서라면" / 보조 "서명 후에도 할 수 있는 행정 처리가 있습니다".

## 변경 사항

### `scenarios.ts`

- `Branch` 타입 삭제. `ScenarioMeta`의 `branch` 필드 삭제.
- `SCENARIOS`에서 `pre-*` 3개 제거 — `post-void`, `post-renegotiate` 2개만 남김.
- `recommendedScenario()` — `branch` 파라미터 제거. `recommended: true`인 시나리오 반환.
- `browseScenarios()` — `branch` 파라미터 제거. `recommended: false`인 시나리오 반환.
- `recommendedContent(riskCount)` — `branch` 파라미터 제거. 기존 post 분기 카피(시정 요구 내용증명)만 반환.

### `AdminCTAPanel.tsx`

- `useState<Branch>` 및 `branch`/`otherBranch` 관련 로직 제거.
- 상단 전/후 토글 바 제거 → 정적 헤더 한 줄로 교체 (D-2 카피).
- 우측 영역(intro·체크리스트·면책) 그대로 유지.
- 좌측 hero(eyebrow·h3·가격·"준비 중" disabled CTA) 그대로 유지 — 단 항상 post 콘텐츠.
- browse 행에서 "계약 전 처리 보기 →" 토글 버튼 제거. `post-renegotiate` 칩만 남김.

### 동작 보존

- `hasContractRisk(report)` false면 `null` 반환 — 유지.
- 메인 CTA "준비 중" disabled — 유지.
- hero eyebrow·checklist의 위험 N건 카운트 치환 — 유지.
- `ReportLayout.tsx`의 `<AdminCTAPanel report={report} />` 호출부 — 변경 없음.

## 테스트

### `__tests__/scenarios.test.ts`

- "5 시나리오 — 계약 전 3 / 계약 후 2" → "2 시나리오 (계약 후 전용)"로 재작성.
- "분기별 추천 시나리오" → 추천 시나리오 1개(`post-void`) 검증으로 축소.
- `recommendedScenario("pre")` 케이스 삭제. `recommendedScenario()` → `post-void` 검증.
- `browseScenarios("pre")` 케이스 삭제. `browseScenarios()` → `[post-renegotiate]` 검증.
- `recommendedContent` — `pre` 케이스 삭제. `recommendedContent(2)` → 내용증명 카피 검증.

### `__tests__/AdminCTAPanel.test.tsx`

- "기본 분기 = 계약 전" 테스트 삭제.
- "토글 → 계약 후" 테스트 삭제.
- "browse '계약 후 처리 보기' 클릭 시 분기 전환" 테스트 삭제.
- 단일 렌더 검증으로 교체: 패널이 "시정 요구 내용증명 만들기" + 9,900원을 표시.
- 유지: green-only/empty → `null`, 위험 N건 카운트, 메인 CTA disabled.
- 추가: 전/후 토글 버튼이 더 이상 렌더되지 않음을 검증.

## 검증

- `pnpm test` (frontend) 그린.
- `pnpm lint`, `pnpm typecheck` 그린 — 미사용 `Branch` import·심볼 잔재 없음.
