# 분석 페이지 디자인 폴리싱

## 1. 목적

`/r/{id}` 분석 리포트 페이지의 시각 톤을 `_mockup-landing-scroll-reveal.html` 의 editorial 톤(ink/cta CSS 변수 · Pretendard · 라운드 8/12/14 · 카드 lift hover · tabular nums · 컬러는 위험 신호에만)과 일관되게 정제한다. 동시에 LLM 이 제공한 `Mark.text_span` 을 활용해 우측 차이 카드 선택 시 좌측 원문의 해당 텍스트만 형광펜 sweep 으로 강조하는 인터랙션을 추가한다.

## 2. 비범위

다음은 본 명세에 포함하지 않는다.

- 데이터 모델 변경 (`Paragraph.marks`, `ClauseCard.severity` 등 스키마는 그대로).
- 백엔드 응답 추가 필드.
- 라우팅·페이지 진입 흐름 변경.
- `LandingPage` 등 다른 페이지 (이미 일관된 톤). 본 spec 은 리포트 페이지(`ReportLayout` 및 하위)에 한정.
- 모바일 전용 레이아웃 최적화 (기존 breakpoint 유지, 단순 컬럼 stack).

## 3. mockup 참조

확정 톤: `docs/superpowers/specs/_mockup-report-polish-v4.html`
(v1 → v4 변천: v1 추천안 → v2 eyebrow/§ 데코·좌측 색 바 제거 → v3 KPI 재방향·하이라이트 시연 → v4 KPI V5 edge case·라인 애니메이션 variant 토글)

## 4. 디자인 토큰

기존 `frontend/src/globals.css` 의 `--ink-*`, `--cta-*`, `--paper`, `--risk-*` CSS 변수를 그대로 사용. 추가/조정:

- `--risk-red-200`, `--risk-amber-200`, `--risk-green-200` 가 없다면 mockup 의 hex (`#FECACA`, `#FDE68A`, `#A7F3D0`) 로 globals.css 에 추가. sweep 애니메이션의 "강조" 색에 사용.
- 라운드 단계: 8 (작은 버튼) / 10 (행 카드, 내부 my-clause) / 12 (RiskCard) / 14 (ClauseViewer · LawyerCTA).
- shadow 단계:
  - 정적 카드: `shadow: 0 1px 2px rgba(15,23,42,0.03)` (거의 없음, 톤 다운).
  - hover lift: `transform: translateY(-2px) + box-shadow: 0 12px 32px -16px rgba(15,23,42,0.16) + border-color: ink-200`.
  - selected 카드: `box-shadow: 0 12px 32px -16px rgba(15,23,42,0.14) + border-color: ink-300` (호버보다 약간 깊고 영구).
- transition: `200ms cubic-bezier(0.22, 1, 0.36, 1)` 또는 `160ms ease` (마이크로 인터랙션).
- 폰트: `font-feature-settings: "tnum", "ss03"` 를 숫자 표시 영역(KPI, 페이지 indicator)에 강제. body 전역에도 OK.

## 5. 영역별 설계

### 5.1 Hero (헤더 + KPI)

대상 컴포넌트: `frontend/src/features/report/ReportLayout.tsx` 의 `ReportHeader`, `frontend/src/features/report/RiskSummaryLine.tsx`.

**제거**:
- 우상단 위법 의심 배지 (`<span className="inline-flex ... ${tier.tone}">…</span>`) — eyebrow 형태로 우측 메타에 흡수.
- mono 라벨, 짧은 가로선 prefix, § 데코.

**구조** (좌우 정렬, baseline 일치):
- 좌: `<h1>` (40px, weight 800, ls -0.028em, line-height 1.12) — `contract_type_label ?? "계약서 분석 결과"`.
- 우: 메타 블록 (right-aligned, flex-shrink: 0).
  - 1행: 위험 레벨 텍스트 (text 13px, weight 700, dot 7px + `tier.text`). 색: tier 별 (`risk-red` / `risk-amber` / `risk-green`).
  - 2행: 날짜 13px, ink-400, 포맷 `2026. 05. 14.`.
- 그 아래 sub 한 줄: ink-500, 16px, `표준·통계·판례 대비 N개 차이가 검출되었습니다.` (N = red_count + amber_count, sub-line 텍스트는 단순 문장. green 만 있는 경우 sub 문구 분기는 5.2 KPI 의 case 분기와 연동).

**KPI = V5 패턴 (`RiskSummaryLine` 전면 교체)**

- 컨테이너: 흰 카드 (`bg-white`, border ink-100, radius 14, padding 22px 26px), flex justify-between, gap 32.
- 좌측 lead: `<큰 숫자 56px> + <텍스트 블록>`. 숫자 weight 800, ls -0.035em, tabular nums.
- 우측 rest: 작은 stat 3개 (20px 숫자 + 12px 라벨), 우측 정렬, gap 28.
- "기타" 라벨 = `total_clauses - red - amber - green` (severity 분류되지 않은 조항).

**edge case (severity 우선순위 = red > amber > green)**:

| 조건 | lead 숫자 | lead 텍스트 | lead 색 | rest 표시 |
|---|---|---|---|---|
| `red > 0` | `red_count` | "위반 의심 조항" / "전체 N개 조항 중" | `risk-red` | 검토 권장(amber) · 표준 부합(green) · 기타(ink-900) |
| `red == 0 && amber > 0` | `amber_count` | "검토 권장 조항" / "위반 의심은 없지만, 표준과 차이가 있는 항목이 있어요" | `risk-amber` | 위반 의심(muted=ink-300, 값 0) · 표준 부합(green) · 기타(ink-900) |
| `red == 0 && amber == 0` | 체크 아이콘 (56x56 원형, `risk-green-100` bg, `risk-green-700` stroke) | "표준에 부합하는 계약입니다" / "위반 의심·검토 권장 항목 없음 · 전체 N개 조항" | green | 위반 의심(muted, 0) · 검토 권장(muted, 0) · 표준 부합(green) |

3번째 case 의 lead 는 숫자 자리에 체크 SVG 가 들어간다 (mockup 의 `.check-ic` 참조). 따라서 동일 컴포넌트 내에서 `case`/`mode` prop 으로 분기, 또는 별도 컴포넌트 `KpiHeadline` 로 추출.

Hero 의 sub 문구도 같은 분기로:
- red>0: `표준·통계·판례 대비 ${red+amber}개 차이가 검출되었습니다.`
- red=0 && amber>0: `위반 의심은 없으나, 표준과 차이가 있는 ${amber}개 조항을 확인하세요.`
- red=0 && amber=0: `검출된 차이가 없습니다.`

### 5.2 메인 grid

`ReportLayout` 의 `<section className="grid grid-cols-1 lg:grid-cols-12 ...">` 그대로 유지. 비율 5/7 그대로. gap `gap-x-8 gap-y-8` → `gap-6` (24px) 로 좁힘.

### 5.3 Section label (좌·우 컬럼 공용)

대상: `ReportLayout` 의 `SectionLabel` 컴포넌트.

**제거**:
- mono `§01` / `§02` 데코.
- `[0.24em]` 트래킹.

**대체**:
- `<div>` flex justify-between, 좌: `<span class="text-sm font-bold text-ink-900 -tracking-[0.015em]">계약서 원본</span>` / `조항별 분석 결과`. 우: 영역별 컨트롤 (page nav 또는 sort toggle).
- min-height 32px 로 양 컬럼 라벨 baseline 일치 보장.

`ReportLayout` 의 호출부 두 곳도 `SectionLabel left="§01" right="원문"` 패턴 → `<SectionHeader title="계약서 원본">{우측 컨트롤}</SectionHeader>` 형태로 재구성 (좌측 컬럼은 page nav 가 그 슬롯에 들어가도록).

### 5.4 좌측 — 계약서 원본 (ClauseViewer)

대상: `frontend/src/features/report/ClauseViewer.tsx`.

**변경**:
- `PageNavBar` 의 `<h2>계약서 원본</h2>` 와 `<button>←/→</button>` 분리. `<h2>` 는 `SectionHeader.title` 로 이동, nav 버튼은 `SectionHeader` 우측 슬롯으로 이동.
- nav 버튼: 텍스트 `←`/`→` → `lucide-react` 의 `ChevronLeft` / `ChevronRight` 14px. 28x28 라운드(`rounded-full`), border ink-100, bg white, color ink-500, hover color ink-900 + border ink-200, disabled opacity 0.4.
- indicator 텍스트: `tabular-nums text-xs text-ink-500 min-w-[40px] text-center`. mono 글꼴 제거 (대신 `font-feature-settings: tnum` 으로 정렬 보존).

**컨테이너**:
- `bg-white border border-slate-200 rounded-lg shadow-card` → `bg-white border border-ink-100 rounded-[14px] shadow-[0_1px_2px_rgba(15,23,42,0.03)]`.
- padding `px-6 py-5` → `px-7 py-6` (28 / 24px).
- text size `text-[13px]` → `text-[13.5px]`, leading-7 → `leading-[1.85]` (보다 읽기 좋은 줄간격).

**페이지 마커** (`— {currentPage} —`): mono 제거, 11px, ink-300, tabular nums, mb 22px.

### 5.5 우측 — 차이 카드 (RiskList + RiskCard + ComparisonGrid + ComparisonRow)

대상:
- `frontend/src/features/report/RiskList.tsx` (헤더 부분만, Accordion 구조 유지).
- `frontend/src/features/report/RiskCard.tsx` (시각 톤 전면).
- `frontend/src/features/report/SortToggle.tsx`.
- `frontend/src/features/report/ComparisonGrid.tsx` / `ComparisonRow.tsx`.
- `frontend/src/components/ui/accordion.tsx` (밑줄 hover 제거를 위해).

**RiskList 헤더**:
- `<h2>` 의 `text-sm font-semibold text-slate-700 uppercase tracking-wider` → 평범한 14px bold ink-900. SectionHeader 로 추출 (5.3 과 동일 컴포넌트).
- 우측: `SortToggle`.

**SortToggle**:
- 컨테이너: `bg-ink-50 rounded-full p-[3px] gap-[2px]`.
- 버튼: `px-3.5 py-1.5 rounded-full text-xs font-semibold`. inactive = ink-500, active = `bg-ink-900 text-white`. transition 160ms.

**RiskCard (닫힘 상태)**:
- 컨테이너: `bg-white border border-ink-100 rounded-[12px] overflow-hidden`.
- transition: `transition-all duration-200 ease-[cubic-bezier(0.22,1,0.36,1)]`.
- hover: `hover:-translate-y-0.5 hover:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.16)] hover:border-ink-200`.
- selected (현재 펼쳐진 카드): `border-ink-300 shadow-[0_12px_32px_-16px_rgba(15,23,42,0.14)]`. 좌측 색 바 추가 **금지**.

**RiskCard trigger 내부**:
- 패딩: 16px 18px.
- 배지: `inline-flex items-center gap-1.5 rounded-full px-2.5 py-[3px] text-[11.5px] font-semibold border` + severity 별 배경/색 (red-50/red-700/red-100, amber-50/amber-700/amber-100). 내부 5px dot.
- 본문: 제 N 조 텍스트 14.5px weight 700 ink-900 ls -0.015em, summary 13px ink-500 leading-[1.55].
- chevron: 우측, `ChevronDown` 16px ink-300, open 시 `rotate-180` + ink-500.

**AccordionTrigger 의 `hover:underline` 제거**:
- `frontend/src/components/ui/accordion.tsx:25` 의 `hover:underline` 토큰을 className 에서 제거. (Shadcn 기본값이지만 본 프로젝트의 톤과 맞지 않음. 다른 페이지의 Accordion 사용 처가 있다면 — 본 작업 직전 grep 으로 영향 범위 확인 후 진행. 영향 시 그 호출부에 `hover:underline` 을 명시적으로 다시 붙이는 방식으로 격리.)

**ComparisonRow (행 카드)**:
- `rounded-md` → `rounded-[10px]`.
- padding `p-4` → `px-4 py-3.5` (13 / 15).
- bg `bg-red-50/50` 등 → `bg-risk-red-50` (alpha 제거, 단색).
- border `border-red-100` 등 → `border-risk-red-100` 으로 토큰 통일.
- 비관련 (`relevant: false`) 행: `bg-ink-50 border-ink-100 text-ink-500`.
- source link: `text-ink-400 underline decoration-dotted underline-offset-[3px] text-[11.5px]` (현재 톤 유지).

### 5.6 LawyerCTAPanel

대상: `frontend/src/features/report/LawyerCTAPanel.tsx`.

**gating 은 변경하지 않는다.** 기존대로 `riskSummary.lawyer_cta === true` 일 때만 렌더 (테스트 `RiskSummaryLine.test.tsx` 의 `lawyer_cta=true && red=0 → 여전히 panel 표시` 케이스가 SSOT).

**시각만 변경**:
- 흰 카드 → **검정 카드**: `bg-ink-900 text-white rounded-[14px] px-7 py-6` (24/28).
- 좌: 큰 텍스트 `text-[19px] font-extrabold tracking-[-0.02em] leading-[1.3]`.
- sub: `text-ink-300 text-[13.5px]`, 한 줄.
- 우 버튼/링크: `bg-white text-ink-900 rounded-[8px] px-4.5 py-2.5 font-bold text-[13.5px]` + 우측 화살표 SVG 14px.

**문구 분기** (red/amber/green 케이스):
- `red > 0`: 메인 "위반 의심 ${red}개 조항, 변호사 자문이 필요할 수 있어요"
- `red == 0 && amber > 0`: 메인 "검토 권장 ${amber}개 조항, 변호사 자문이 도움될 수 있어요"
- `red == 0 && amber == 0`: 메인 "위험 조항 0건. 필요 시 추가 자문 안내" (기존 테스트의 "위험 조항 0건" 문구 호환).

### 5.7 조건부 렌더링

- RiskList 의 빈 상태 (`sorted.length === 0`): 현재 emerald 카드 메시지가 5.1 의 case 3 hero 와 의미 중복. **빈 상태 컴포넌트 자체는 유지**하되 시각 톤만 정리 (`bg-risk-green-50 border-risk-green-100 text-risk-green-700 rounded-[12px]`).

## 6. 라인 애니메이션 (sweep)

### 6.1 데이터 흐름

기존 그대로 활용:
- `ClauseCard.paragraphs[].marks[].text_span` (LLM 이 짚어준 강조 substring).
- `AnchoredClause.tsx:22-59` 의 `renderParagraphWithMarks` 가 이미 `<mark data-severity={s.severity} className="...">` 로 렌더.

추가:
- `<mark>` 의 정적 className 은 유지 (정적 severity 배경 색).
- 부모 `clause-anchor` (이미 `data-clause={clause.id}` 보유) 의 ref 기준으로 자기 내부 `<mark>` 들을 일괄 처리. `<mark>` 자체에 새 속성을 더하지 않음 (10 의 결론과 일치).

### 6.2 활성화 트리거

대상: `frontend/src/features/report/ReportLayout.tsx` (state), `AnchoredClause.tsx` (렌더), `RiskList.tsx` (이벤트).

- `RiskList` 의 카드 클릭(Accordion 열림) 시 `activeClauseId` 가 그 clause 로 set 됨 — 기존 흐름. 이는 그대로 유지.
- 추가: `activeClauseId` 변경 시 `<mark data-clause={activeClauseId}>` 에 `is-cued` 클래스를 짧게 부여 → 애니메이션 1회 재생 → 끝.

구현 옵션 (TDD 단계에서 결정):
- (a) `AnchoredClause` 내부에서 `useEffect(activeClauseId)` 로 자체 `<mark>` 들을 querySelectorAll → 클래스 토글 후 `setTimeout` 으로 제거 + 다음 cued 까지 유지하면 재트리거 가능하도록 강제 reflow.
- (b) `ClauseViewer` 에서 ref 보관 후 effect 안에서 일괄 처리.

권장: (a). `AnchoredClause` 가 자기 clause id 를 알고 있으므로 가장 응집도 높음.

### 6.3 CSS

`frontend/src/globals.css` 또는 `frontend/src/features/report/clause-mark.css` (전용 분리 권장) 에 추가:

```css
mark[data-severity] {
  /* 기존 정적 색 그대로 유지 */
  transition: background-color 240ms ease, color 240ms ease;
  position: relative;
}

@keyframes mark-sweep {
  0%   { background-position: 100% 0; }
  100% { background-position: 0 0; }
}

mark.is-cued {
  background: linear-gradient(90deg,
    var(--mark-strong) 50%,
    var(--mark-soft)   50%);
  background-size: 200% 100%;
  background-position: 100% 0;
  animation: mark-sweep 900ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
mark.is-cued[data-severity="red"]   { --mark-strong: var(--risk-red-200);   --mark-soft: var(--risk-red-50); }
mark.is-cued[data-severity="amber"] { --mark-strong: var(--risk-amber-200); --mark-soft: var(--risk-amber-50); }
mark.is-cued[data-severity="green"] { --mark-strong: var(--risk-green-200); --mark-soft: var(--risk-green-50); }

@media (prefers-reduced-motion: reduce) {
  mark.is-cued {
    animation: none;
    background: var(--mark-strong, currentColor);
  }
}
```

### 6.4 재트리거 (동일 카드 재클릭)

기존 Accordion 동작: 열린 카드를 다시 클릭하면 닫힘 → `activeClauseId` 가 null 로. 다른 카드를 누른 후 다시 첫 카드를 누르면 다시 열리며 `activeClauseId` 가 갱신 → 자연스럽게 재트리거. 별도 처리 불필요.

단, 동일 `activeClauseId` 가 두 번 연속 set 되는 케이스(`hoverId` 우선순위 등)에서는 React 가 같은 props 로 보고 effect 를 skip 할 수 있음. 강제 재트리거를 위해 `is-cued` 추가 직전에 클래스를 제거하고 `void element.offsetWidth` 로 reflow 강제.

### 6.5 접근성

- `prefers-reduced-motion: reduce` 시 애니메이션 skip — 정적 강조 색만 표시 (위 CSS 참조).
- `<mark>` 는 시멘틱 그대로. 스크린리더가 강조로 읽어줌.
- 키보드 focus 흐름은 변하지 않음 (mark 자체는 focusable 아님, 트리거는 RiskCard 의 Accordion 버튼).

## 7. 영향 컴포넌트 매핑

| 파일 | 변경 |
|---|---|
| `frontend/src/features/report/ReportLayout.tsx` | Header 좌우 split, sub-line 추가, SectionLabel → SectionHeader 도입 |
| `frontend/src/features/report/RiskSummaryLine.tsx` | KPI V5 전면 교체 (severity case 분기 컴포넌트) |
| `frontend/src/features/report/ClauseViewer.tsx` | PageNavBar 분해 → SectionHeader 에 우측 슬롯, nav 버튼 = lucide ChevronLeft/Right, 컨테이너 토큰 정리 |
| `frontend/src/features/report/AnchoredClause.tsx` | `<mark>` 에 `data-clause` 추가, `useEffect(activeClauseId)` 로 `is-cued` 트리거 |
| `frontend/src/features/report/RiskList.tsx` | 헤더를 SectionHeader 로, 빈 상태 톤 정리 |
| `frontend/src/features/report/RiskCard.tsx` | 토큰 정리 (border ink-100, radius 12, hover lift, badge 라운드 + dot), 좌측 색 바 추가 금지 |
| `frontend/src/features/report/SortToggle.tsx` | pill + ink-900 active 토큰화 |
| `frontend/src/features/report/ComparisonRow.tsx` | radius 10, riskBg-* 토큰 사용, 채도 단일화 |
| `frontend/src/features/report/LawyerCTAPanel.tsx` | 검정 카드 전환, 화살표 추가, red=0 시 hidden |
| `frontend/src/components/ui/accordion.tsx` | `hover:underline` 토큰 제거 + 영향 grep |
| `frontend/src/globals.css` | `--risk-*-200` 토큰 보강, `mark-sweep` keyframe |
| `frontend/tailwind.config.ts` | (필요 시) `riskBg`/`risk-*-200` alias 보강 |

## 8. 테스트 영향

기존 테스트 파일 (`__tests__/`):
- `RiskSummaryLine.test.tsx` — 출력 구조 전면 변경. red>0 / amber-only / green-only 3 case 의 텍스트 단언을 새로 작성.
- `ReportLayout.test.tsx` — Header 좌우 split + sub-line, SectionHeader 등장. 셀렉터 갱신.
- `RiskList.test.tsx` — SortToggle 위치/스타일 (기능은 동일), 빈 상태 메시지 톤은 동일하지만 컨테이너 토큰 차이.
- `ClauseViewer.test.tsx` — `data-testid="page-nav"` 위치 (SectionHeader 우측 슬롯) 갱신, indicator 텍스트는 동일.
- 새 테스트: `AnchoredClause` 의 `is-cued` 클래스 부여 동작 (activeClauseId 가 자기 clause id 가 될 때만, 정적 mark 는 그대로).

테스트 정책: 기존 `data-testid` 는 가능한 유지. 토큰만 바뀌고 구조 동일한 영역(예: RiskList 의 SortToggle 배경 색)은 시각 단언 없이 통과해야 함.

## 9. Definition of Done

- 모든 시각 변경 mockup v4 와 dev 서버 결과가 톤 일치 (브라우저 비교).
- `pnpm test` 통과 (위 테스트 갱신 포함).
- `pnpm typecheck` / `pnpm lint` 통과.
- 카드 클릭 → 좌측 원문 해당 mark 들에 sweep 애니메이션 재생 + scroll 점프, 동일 카드 다시 클릭 시 닫힘.
- `prefers-reduced-motion: reduce` OS 설정 시 애니메이션 skip 검증.
- KPI V5 의 세 case 모두 mockup 과 일치 (seed 데이터로 sample-1/2/3 모두 시각 확인 — 본 프로젝트의 sample-1=low, sample-2=high amber, sample-3=high red 매트릭스에 맞춰).
- AccordionTrigger 의 `hover:underline` 이 모든 사용처에서 제거 또는 격리.

## 10. 열린 질문

- `--risk-*-200` 토큰 추가 시 mockup 의 hex (`#FECACA`, `#FDE68A`, `#A7F3D0`) 를 그대로 쓸 것인지, 기존 risk-* HSL 스케일을 200 단계로 확장할 것인지. 후자가 일관성 ↑. (구현 시 globals.css 의 HSL 표기 확인 후 결정.)
- (해결됨) `<mark>` 마다 새 속성 추가 vs 부모 `clause-anchor` ref 기준 일괄 처리 — 후자 채택 (6.1 참조).
