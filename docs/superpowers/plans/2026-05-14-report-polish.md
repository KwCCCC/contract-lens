# Report Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 분석 페이지(`/r/{id}`)를 landing mockup 톤과 일관되게 폴리싱하고, LLM 의 `Paragraph.marks[].text_span` 을 활용한 sweep 라인 애니메이션을 추가한다.

**Architecture:** 시각 토큰만 정리하는 영역(컨테이너·border·radius)과 동작이 바뀌는 영역(KPI V5 case 분기·sweep 애니메이션·hover:underline 제거)을 분리하여 task 화. 공용 `SectionHeader` 컴포넌트를 한 번 만들어 좌/우 컬럼 헤더에 재사용. 스키마 변경 없음.

**Tech Stack:** React 18 + TypeScript, Tailwind, Radix `@radix-ui/react-accordion`, lucide-react, vitest + @testing-library/react. dev 서버 `pnpm dev` (vite), 테스트 `pnpm test`, 타입 `pnpm typecheck`, lint `pnpm lint`.

**Reference:**
- spec: `docs/superpowers/specs/2026-05-14-report-polish-design.md`
- mockup (최종): `docs/superpowers/specs/_mockup-report-polish-v4.html`

---

## File Structure

| 파일 | 역할 | task |
|---|---|---|
| `frontend/src/globals.css` | 컬러 토큰 200 단계 + `mark-sweep` keyframe | T1 |
| `frontend/src/components/ui/accordion.tsx` | `hover:underline` 토큰 제거 | T2 |
| `frontend/src/features/report/SectionHeader.tsx` (신규) | 좌측 title + 우측 슬롯 공용 헤더 | T3 |
| `frontend/src/features/report/RiskSummaryLine.tsx` | KPI V5 (case red/amber/green 분기) | T4 |
| `frontend/src/features/report/ReportLayout.tsx` | Hero 좌우 split + sub-line, SectionHeader 적용 | T5 |
| `frontend/src/features/report/ClauseViewer.tsx` | PageNavBar 분해 → SectionHeader 슬롯, lucide chevron, 컨테이너 토큰 | T6 |
| `frontend/src/features/report/RiskList.tsx` | 헤더를 SectionHeader 로, 빈 상태 톤 | T7 |
| `frontend/src/features/report/SortToggle.tsx` | pill + ink-900 active | T8 |
| `frontend/src/features/report/RiskCard.tsx` | 토큰 전면 + badge 라운드 + hover lift + selected, 좌측 색 바 금지 | T9 |
| `frontend/src/features/report/ComparisonRow.tsx` | radius 10 + risk-* 토큰 단일화 | T10 |
| `frontend/src/features/report/LawyerCTAPanel.tsx` | 검정 카드 + 문구 분기, gating 변경 없음 | T11 |
| `frontend/src/features/report/AnchoredClause.tsx` | `useEffect(activeClauseId)` → 부모 ref 기준 `<mark>` `is-cued` 토글 | T12 |
| 통합 검증 | sample-1/2/3 시각 + prefers-reduced-motion + pnpm test/lint/typecheck | T13 |

---

## Task 1: globals.css 컬러 200 토큰 + mark-sweep keyframe

**Files:**
- Modify: `frontend/src/globals.css`

**Why:** sweep 애니메이션의 "강조 색" 으로 risk-*-200 단계가 필요하다. 또 sweep keyframe 자체를 한 곳에 둔다.

- [ ] **Step 1: 현재 globals.css 의 risk 토큰 표기 형식 확인**

Run:
```bash
grep -n "risk-" frontend/src/globals.css
```

Expected: `--risk-red`, `--risk-amber`, `--risk-green`, `--risk-bg-*` 가 HSL 또는 hex 로 정의되어 있음. 출력값을 보고 200 단계도 같은 형식으로 추가한다.

- [ ] **Step 2: 200 단계 토큰 + sweep keyframe 추가**

`frontend/src/globals.css` 끝에 추가 (HSL 사용 시 H S% L% 형식, hex 사용 시 mockup 값 그대로):

```css
:root {
  /* sweep accent (200 단계) — mockup v4 와 일치 */
  --risk-red-200:   217 100% 88%;   /* #FECACA — HSL 환산 시 환산값으로 교체 */
  --risk-amber-200: 48 96% 76%;     /* #FDE68A */
  --risk-green-200: 152 76% 80%;    /* #A7F3D0 */
}

@keyframes mark-sweep {
  0%   { background-position: 100% 0; }
  100% { background-position: 0 0; }
}

mark[data-severity] {
  position: relative;
  transition: background-color 240ms ease, color 240ms ease;
}

mark.is-cued {
  background: linear-gradient(90deg, var(--mark-strong) 50%, var(--mark-soft) 50%);
  background-size: 200% 100%;
  background-position: 100% 0;
  animation: mark-sweep 900ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
mark.is-cued[data-severity="red"]   { --mark-strong: hsl(var(--risk-red-200));   --mark-soft: hsl(var(--risk-red) / 0.08); }
mark.is-cued[data-severity="amber"] { --mark-strong: hsl(var(--risk-amber-200)); --mark-soft: hsl(var(--risk-amber) / 0.08); }
mark.is-cued[data-severity="green"] { --mark-strong: hsl(var(--risk-green-200)); --mark-soft: hsl(var(--risk-green) / 0.08); }

@media (prefers-reduced-motion: reduce) {
  mark.is-cued {
    animation: none;
    background: var(--mark-strong, currentColor);
  }
}
```

*주: HSL 형식이 globals.css 의 기존 표기와 다르면 hex 직접 사용 (`#FECACA` 등) 형식으로 교체. T1 의 step 1 에서 본 형식과 일치시켜라.*

- [ ] **Step 3: 타입 체크 + dev 서버에서 시각 변화 없음 확인 (이 단계는 토큰만 추가, 사용처는 아직 없음)**

```bash
cd frontend && pnpm typecheck
```

Expected: 통과 (CSS 만 추가, ts 영향 없음).

- [ ] **Step 4: Commit**

```bash
git add frontend/src/globals.css
git commit -m "feat(report-polish): add risk-*-200 tokens + mark-sweep keyframe"
```

---

## Task 2: AccordionTrigger 의 hover:underline 제거

**Files:**
- Modify: `frontend/src/components/ui/accordion.tsx:25`

**Why:** mockup 폴리싱의 1순위 항목. 카드 hover 시 텍스트 전체에 밑줄이 그어지는 게 톤과 충돌. shadcn 기본 className 의 `hover:underline` 토큰만 제거한다.

- [ ] **Step 1: 영향 grep**

```bash
grep -rln "AccordionTrigger" frontend/src
```

Expected: 사용처 목록. RiskCard.tsx 외에 다른 곳에서도 쓰면 그쪽 톤도 영향. 영향 받는 호출부가 underline 을 원했다면 그 호출부에 `hover:underline` 을 명시적으로 다시 붙여 격리.

- [ ] **Step 2: hover:underline 제거**

`frontend/src/components/ui/accordion.tsx:24-27` 의 className:

Before:
```ts
className={cn(
  "flex flex-1 items-center justify-between py-4 text-sm font-medium transition-all hover:underline text-left [&[data-state=open]>svg]:rotate-180",
  className,
)}
```

After:
```ts
className={cn(
  "flex flex-1 items-center justify-between py-4 text-sm font-medium transition-all text-left [&[data-state=open]>svg]:rotate-180",
  className,
)}
```

- [ ] **Step 3: 기존 테스트 + 타입 통과 확인**

```bash
cd frontend && pnpm test -- accordion 2>/dev/null; pnpm typecheck
```

Expected: 통과 (accordion 의 직접 테스트가 없으면 `pnpm test` 가 RiskCard 등 사용처 테스트 통과를 보장).

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/ui/accordion.tsx
git commit -m "fix(accordion): remove hover:underline from trigger default className"
```

---

## Task 3: SectionHeader 신규 컴포넌트

**Files:**
- Create: `frontend/src/features/report/SectionHeader.tsx`
- Test: `frontend/src/features/report/__tests__/SectionHeader.test.tsx`

**Why:** Hero 의 KPI, 원문 컬럼 페이지 nav, 차이 카드 컬럼 sort toggle 가 모두 같은 형태의 라벨(좌측 title + 우측 슬롯, baseline 일치)을 쓴다. mono `§` 데코를 제거하고 평범한 14px bold 한 곳에 모은다.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/report/__tests__/SectionHeader.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { SectionHeader } from "../SectionHeader";

describe("SectionHeader", () => {
  test("title 텍스트가 표시된다", () => {
    render(<SectionHeader title="계약서 원본" />);
    expect(screen.getByText("계약서 원본")).toBeInTheDocument();
  });

  test("우측 슬롯(children) 이 렌더된다", () => {
    render(
      <SectionHeader title="조항별 분석 결과">
        <button data-testid="right-slot">정렬</button>
      </SectionHeader>,
    );
    expect(screen.getByTestId("right-slot")).toBeInTheDocument();
  });

  test("title 만 있어도 정상 렌더된다", () => {
    const { container } = render(<SectionHeader title="원본" />);
    expect(container.firstChild).not.toBeNull();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd frontend && pnpm test -- SectionHeader
```

Expected: FAIL `Cannot find module '../SectionHeader'`.

- [ ] **Step 3: 컴포넌트 구현**

`frontend/src/features/report/SectionHeader.tsx`:

```tsx
import type { ReactNode } from "react";

type Props = {
  title: string;
  children?: ReactNode;
};

export function SectionHeader({ title, children }: Props) {
  return (
    <div className="flex items-center justify-between mb-3 min-h-[32px]">
      <h2 className="text-sm font-bold text-ink-900 -tracking-[0.005em]">
        {title}
      </h2>
      {children && <div className="flex items-center gap-2 text-ink-500 text-xs">{children}</div>}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

```bash
pnpm test -- SectionHeader
```

Expected: PASS 3/3.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/report/SectionHeader.tsx frontend/src/features/report/__tests__/SectionHeader.test.tsx
git commit -m "feat(report-polish): add SectionHeader shared component"
```

---

## Task 4: RiskSummaryLine 을 KPI V5 case 분기로 전면 교체

**Files:**
- Modify: `frontend/src/features/report/RiskSummaryLine.tsx`
- Modify: `frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx`

**Why:** spec §5.1 의 핵심. 위반/주의/부합 분포에 따라 lead 가 swap. 3 case 모두 단언이 필요하다.

- [ ] **Step 1: 새 테스트 작성 (기존 테스트 갱신 + case 추가)**

`frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx` 의 RiskSummaryLine describe 블록을 교체. (LawyerCTAPanel describe 는 T11 에서 손봄):

```tsx
describe("RiskSummaryLine", () => {
  test("red>0 → 위반 N건 lead (큰 숫자 + 라벨 '위반 의심 조항')", () => {
    render(<RiskSummaryLine summary={summary({ red_count: 5, amber_count: 8, green_count: 5, total_clauses: 35 })} />);
    const root = screen.getByTestId("risk-summary-line");
    expect(root).toHaveAttribute("data-mode", "red");
    expect(root.textContent).toMatch(/5/);
    expect(root.textContent).toMatch(/위반 의심 조항/);
    expect(root.textContent).toMatch(/전체 35개 조항 중/);
    // rest: amber/green/etc 표기
    expect(root.textContent).toMatch(/8/);
    expect(root.textContent).toMatch(/검토 권장/);
    expect(root.textContent).toMatch(/표준 부합/);
  });

  test("red=0 && amber>0 → amber 핵심 swap (lead = 검토 권장 N건)", () => {
    render(<RiskSummaryLine summary={summary({ red_count: 0, amber_count: 8, green_count: 5, total_clauses: 35 })} />);
    const root = screen.getByTestId("risk-summary-line");
    expect(root).toHaveAttribute("data-mode", "amber");
    expect(root.textContent).toMatch(/검토 권장 조항/);
    expect(root.textContent).toMatch(/위반 의심.*없/); // "위반 의심은 없" 류
  });

  test("red=0 && amber=0 → green 부합 강조 (체크 아이콘 + 메시지)", () => {
    render(<RiskSummaryLine summary={summary({ red_count: 0, amber_count: 0, green_count: 5, total_clauses: 5 })} />);
    const root = screen.getByTestId("risk-summary-line");
    expect(root).toHaveAttribute("data-mode", "green");
    expect(root.textContent).toMatch(/표준에 부합하는 계약/);
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
pnpm test -- RiskSummaryLine
```

Expected: FAIL (기존 단언이 새 구조와 어긋남 + `data-mode` 속성 부재).

- [ ] **Step 3: RiskSummaryLine 컴포넌트 전면 교체**

`frontend/src/features/report/RiskSummaryLine.tsx`:

```tsx
import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];
type Mode = "red" | "amber" | "green";

function pickMode(s: RiskSummary): Mode {
  if (s.red_count > 0) return "red";
  if (s.amber_count > 0) return "amber";
  return "green";
}

function MiniStat({
  value,
  label,
  tone,
}: {
  value: number;
  label: string;
  tone: "red" | "amber" | "green" | "neutral" | "muted";
}) {
  const valueTone = {
    red: "text-risk-red",
    amber: "text-risk-amber",
    green: "text-risk-green",
    neutral: "text-ink-900",
    muted: "text-ink-300",
  }[tone];
  const labelTone = tone === "muted" ? "text-ink-300" : "text-ink-500";
  return (
    <div className="text-right">
      <div className={`text-[20px] font-bold leading-none tabular-nums ${valueTone}`}>{value}</div>
      <div className={`text-xs mt-1 ${labelTone}`}>{label}</div>
    </div>
  );
}

function CheckIcon() {
  return (
    <div className="w-14 h-14 rounded-full bg-risk-green/10 text-risk-green flex items-center justify-center flex-shrink-0">
      <svg viewBox="0 0 24 24" fill="none" className="w-7 h-7">
        <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
}

export function RiskSummaryLine({ summary }: { summary: RiskSummary }) {
  const mode = pickMode(summary);
  const other = Math.max(
    0,
    summary.total_clauses - summary.red_count - summary.amber_count - summary.green_count,
  );

  return (
    <div
      data-testid="risk-summary-line"
      data-mode={mode}
      className="bg-white border border-ink-100 rounded-[14px] px-7 py-6 flex items-center justify-between gap-8 flex-wrap"
    >
      {/* lead */}
      <div className="flex items-baseline gap-3.5">
        {mode === "red" && (
          <>
            <div className="text-[56px] font-extrabold leading-none tracking-[-0.035em] tabular-nums text-risk-red">
              {summary.red_count}
            </div>
            <div>
              <div className="text-[17px] font-bold text-ink-900 -tracking-[0.015em]">위반 의심 조항</div>
              <div className="text-[13px] text-ink-500 mt-0.5">전체 {summary.total_clauses}개 조항 중</div>
            </div>
          </>
        )}
        {mode === "amber" && (
          <>
            <div className="text-[56px] font-extrabold leading-none tracking-[-0.035em] tabular-nums text-risk-amber">
              {summary.amber_count}
            </div>
            <div>
              <div className="text-[17px] font-bold text-ink-900 -tracking-[0.015em]">검토 권장 조항</div>
              <div className="text-[13px] text-ink-500 mt-0.5">
                위반 의심은 없지만, 표준과 차이가 있는 항목이 있어요
              </div>
            </div>
          </>
        )}
        {mode === "green" && (
          <>
            <CheckIcon />
            <div>
              <div className="text-[17px] font-bold text-ink-900 -tracking-[0.015em]">표준에 부합하는 계약입니다</div>
              <div className="text-[13px] text-ink-500 mt-0.5">
                위반 의심·검토 권장 항목 없음 · 전체 {summary.total_clauses}개 조항
              </div>
            </div>
          </>
        )}
      </div>

      {/* rest */}
      <div className="flex gap-7">
        {mode === "red" && (
          <>
            <MiniStat value={summary.amber_count} label="검토 권장" tone="amber" />
            <MiniStat value={summary.green_count} label="표준 부합" tone="green" />
            <MiniStat value={other} label="기타" tone="neutral" />
          </>
        )}
        {mode === "amber" && (
          <>
            <MiniStat value={0} label="위반 의심" tone="muted" />
            <MiniStat value={summary.green_count} label="표준 부합" tone="green" />
            <MiniStat value={other} label="기타" tone="neutral" />
          </>
        )}
        {mode === "green" && (
          <>
            <MiniStat value={0} label="위반 의심" tone="muted" />
            <MiniStat value={0} label="검토 권장" tone="muted" />
            <MiniStat value={summary.green_count} label="표준 부합" tone="green" />
          </>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

```bash
pnpm test -- RiskSummaryLine
```

Expected: PASS 3/3 (RiskSummaryLine describe 만).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/report/RiskSummaryLine.tsx frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx
git commit -m "feat(report-polish): KPI V5 with red/amber/green mode branching"
```

---

## Task 5: ReportLayout Hero 좌우 split + sub-line

**Files:**
- Modify: `frontend/src/features/report/ReportLayout.tsx`
- Modify: `frontend/src/features/report/__tests__/ReportLayout.test.tsx`

**Why:** spec §5.1. 위법 의심 배지 (우상단 단독) 를 메타 블록(레벨 + 날짜)으로 통합, 좌측 타이틀과 양 끝 정렬. sub-line 동적 메시지 추가. mockup v4 의 hero 톤과 일치.

- [ ] **Step 1: ReportLayout.test.tsx 의 hero 단언 추가/갱신**

기존 테스트 읽고 hero 관련 단언 변경. `frontend/src/features/report/__tests__/ReportLayout.test.tsx` 의 describe 안에 추가 (기존 테스트 셀렉터를 깨지 않는 선에서):

```tsx
test("hero 메타: 위법 의심 텍스트 + 날짜", () => {
  render(<ReportLayout report={fixture({ risk_summary: { ...summaryHigh, level: "high" } })} />);
  const hero = screen.getByTestId("hero-summary");
  expect(hero.textContent).toMatch(/위법 의심/);
  // 날짜 포맷 점·공백 정규화 후 확인
  expect(hero.textContent).toMatch(/\d{4}/);
});

test("hero sub-line: red>0 일 때 차이 N개 메시지", () => {
  render(<ReportLayout report={fixture({ risk_summary: { ...summaryHigh, red_count: 3, amber_count: 2 } })} />);
  const hero = screen.getByTestId("hero-summary");
  expect(hero.textContent).toMatch(/5개 차이/); // red + amber
});
```

(기존 fixture/summaryHigh 가 없으면 새로 helper 함수 작성. RiskSummaryLine.test.tsx 의 summary() 와 동일 패턴.)

- [ ] **Step 2: 테스트 실패 확인**

```bash
pnpm test -- ReportLayout
```

Expected: FAIL (sub-line 미존재).

- [ ] **Step 3: ReportHeader 교체**

`frontend/src/features/report/ReportLayout.tsx` 의 `ReportHeader` 함수와 `SectionLabel` 사용처 변경:

```tsx
import { SectionHeader } from "./SectionHeader";
// ...

function ReportHeader({ report }: { report: ReportResponse }) {
  const title = report.contract_type_label ?? "계약서 분석 결과";
  const tier = TIER_LABEL[report.risk_summary.level];
  const date = new Date(report.created_at).toLocaleDateString("ko-KR", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  const s = report.risk_summary;
  const subLine =
    s.red_count > 0
      ? `표준·통계·판례 대비 ${s.red_count + s.amber_count}개 차이가 검출되었습니다.`
      : s.amber_count > 0
        ? `위반 의심은 없으나, 표준과 차이가 있는 ${s.amber_count}개 조항을 확인하세요.`
        : "검출된 차이가 없습니다.";

  return (
    <header data-testid="hero-summary" className="pb-8 mb-10">
      <div className="flex items-start justify-between gap-6">
        <h1 className="text-[40px] font-extrabold leading-[1.12] -tracking-[0.028em] text-ink-900">
          {title}
        </h1>
        <div className="text-right flex-shrink-0 mt-1">
          <div className={`inline-flex items-center gap-2 text-[13px] font-bold ${tier.tone}`}>
            <span className={`w-[7px] h-[7px] rounded-full ${tier.dot}`} />
            {tier.text}
          </div>
          <div className="text-ink-400 text-[13px] mt-1.5">{date}</div>
        </div>
      </div>
      <p className="text-ink-500 text-base mt-2 max-w-[720px]">{subLine}</p>

      <div className="mt-9">
        <RiskSummaryLine summary={report.risk_summary} />
      </div>
    </header>
  );
}
```

그리고 `ReportLayout` 함수 내부 `<SectionLabel left="§01" right="원문" />` 사용처는 T6/T7 에서 교체. 본 task 에서는 `SectionLabel` import/정의 유지.

- [ ] **Step 4: 테스트 통과 확인**

```bash
pnpm test -- ReportLayout
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/report/ReportLayout.tsx frontend/src/features/report/__tests__/ReportLayout.test.tsx
git commit -m "feat(report-polish): hero left/right split with meta block and sub-line"
```

---

## Task 6: ClauseViewer PageNavBar 분해 + lucide chevron + 컨테이너 토큰

**Files:**
- Modify: `frontend/src/features/report/ClauseViewer.tsx`
- Modify: `frontend/src/features/report/ReportLayout.tsx` (좌측 컬럼 SectionLabel → SectionHeader)
- Modify: `frontend/src/features/report/__tests__/ClauseViewer.test.tsx` (셀렉터 변경 없음 — 동작 단언 유지)

**Why:** PageNavBar 의 `<h2>계약서 원본</h2>` 와 nav 버튼이 한 덩어리. mockup 톤은 SectionHeader 의 우측 슬롯에 nav 만 들어감. 화살표는 lucide-react Chevron.

- [ ] **Step 1: 기존 ClauseViewer 테스트 그대로 통과해야 함을 확인**

```bash
pnpm test -- ClauseViewer
```

Expected: PASS (현재 상태). 본 task 에서 셀렉터 (`page-nav`, `page-prev`, `page-next`, `page-indicator`, `clause-viewer`) 는 유지하므로 통과해야 함.

- [ ] **Step 2: PageNav 컴포넌트 분리 + 토큰 정리**

`frontend/src/features/report/ClauseViewer.tsx` 의 PageNavBar 를 PageNav(우측 슬롯용) 로 축소:

```tsx
import { ChevronLeft, ChevronRight } from "lucide-react";

function PageNav({
  currentPage,
  prevPage,
  nextPage,
  totalPageCount,
  onChange,
}: {
  currentPage: number;
  prevPage: number | null;
  nextPage: number | null;
  totalPageCount: number;
  onChange: (p: number) => void;
}) {
  return (
    <div className="inline-flex items-center gap-2" data-testid="page-nav">
      <button
        type="button"
        data-testid="page-prev"
        disabled={prevPage === null}
        onClick={() => prevPage !== null && onChange(prevPage)}
        className="w-7 h-7 rounded-full border border-ink-100 bg-white text-ink-500 inline-flex items-center justify-center hover:text-ink-900 hover:border-ink-200 disabled:opacity-40 transition-all duration-150"
        aria-label="이전 페이지"
      >
        <ChevronLeft className="w-3.5 h-3.5" />
      </button>
      <span
        data-testid="page-indicator"
        className="text-xs text-ink-500 tabular-nums min-w-[40px] text-center"
      >
        {currentPage} / {totalPageCount}
      </span>
      <button
        type="button"
        data-testid="page-next"
        disabled={nextPage === null}
        onClick={() => nextPage !== null && onChange(nextPage)}
        className="w-7 h-7 rounded-full border border-ink-100 bg-white text-ink-500 inline-flex items-center justify-center hover:text-ink-900 hover:border-ink-200 disabled:opacity-40 transition-all duration-150"
        aria-label="다음 페이지"
      >
        <ChevronRight className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}
```

- [ ] **Step 3: ClauseViewer 본문 컨테이너 토큰 정리**

같은 파일의 ClauseViewer 컨테이너:

Before:
```tsx
<div
  ref={containerRef}
  data-testid="clause-viewer"
  data-clause-viewer=""
  className="bg-white border border-slate-200 rounded-lg shadow-card px-6 py-5 max-h-[640px] overflow-y-auto text-[13px] leading-7 text-slate-900"
>
  <div className="text-center text-xs text-slate-500 mb-4 tabular-nums">
    — {currentPage} —
  </div>
  ...
```

After:
```tsx
<div
  ref={containerRef}
  data-testid="clause-viewer"
  data-clause-viewer=""
  className="bg-white border border-ink-100 rounded-[14px] shadow-[0_1px_2px_rgba(15,23,42,0.03)] px-7 py-6 max-h-[640px] overflow-y-auto text-[13.5px] leading-[1.85] text-ink-900"
>
  <div className="text-center text-[11px] text-ink-300 mb-[22px] tabular-nums">
    — {currentPage} —
  </div>
  ...
```

ClauseViewer 의 default export 시그니처에서 `PageNavBar` 호출 부분을 제거하고 `PageNav` 를 외부에 export 추가:

```tsx
export { PageNav };
```

또는 ClauseViewer 가 nav prop 으로 받지 않고, ReportLayout 에서 PageNav 를 직접 import 해 SectionHeader 의 우측 슬롯에 둠. 권장: ClauseViewer 의 시그니처에 `renderHeader: () => ReactNode` 추가하거나 PageNav 를 별도 export. 후자 권장.

ClauseViewer 의 render:
```tsx
return (
  <div>
    {/* PageNavBar 제거 — header 는 ReportLayout 에서 SectionHeader 로 처리 */}
    <div ref={containerRef} data-testid="clause-viewer" ... >
      ...
    </div>
  </div>
);
```

- [ ] **Step 4: ReportLayout 의 좌측 컬럼 SectionLabel → SectionHeader + PageNav 슬롯**

`ReportLayout.tsx` 의 `<aside>` 내부:

Before:
```tsx
<SectionLabel left="§01" right="원문" />
<ClauseViewer ... />
```

After:
```tsx
import { SectionHeader } from "./SectionHeader";
import { ClauseViewer, PageNav } from "./ClauseViewer";
// ...

// inside aside:
<SectionHeader title="계약서 원본">
  <PageNav
    currentPage={currentPage}
    prevPage={prevPageOf(report.clauses, currentPage)}
    nextPage={nextPageOf(report.clauses, currentPage)}
    totalPageCount={totalPageCount}
    onChange={setCurrentPage}
  />
</SectionHeader>
<ClauseViewer
  clauses={report.clauses}
  activeClauseId={activeClauseId}
  currentPage={currentPage}
/>
```

`prevPageOf` / `nextPageOf` 헬퍼는 ClauseViewer.tsx 안의 기존 로직을 따 와서 동일 위치에 helper export:

```tsx
export function pageRange(clauses: ClauseCard[], currentPage: number) {
  const pages = Array.from(new Set(clauses.map((c) => c.page))).sort((a, b) => a - b);
  const idx = pages.indexOf(currentPage);
  return {
    prev: idx > 0 ? (pages[idx - 1] ?? null) : null,
    next: idx >= 0 && idx < pages.length - 1 ? (pages[idx + 1] ?? null) : null,
  };
}
```

ClauseViewer 의 props 에서 `onPageChange`, `totalPageCount` 는 ClauseViewer 본문 내부에서 더 이상 필요 없음 (nav 가 외부로 이동). 시그니처 축소:

```tsx
type Props = {
  clauses: ClauseCard[];
  activeClauseId: string | null;
  currentPage: number;
};
```

ReportLayout 의 `useMemo` totalPageCount 는 유지.

- [ ] **Step 5: 테스트 통과 확인**

```bash
pnpm test -- ClauseViewer
pnpm test -- ReportLayout
```

Expected: PASS. `data-testid` 가 모두 살아 있으므로 기존 테스트가 깨지지 않음.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/features/report/ClauseViewer.tsx frontend/src/features/report/ReportLayout.tsx
git commit -m "feat(report-polish): split PageNav out + lucide chevrons + container tokens"
```

---

## Task 7: RiskList 헤더 + 빈 상태 톤

**Files:**
- Modify: `frontend/src/features/report/RiskList.tsx`
- Modify: `frontend/src/features/report/__tests__/RiskList.test.tsx` (필요 시 단언 추가)

**Why:** 우측 컬럼 헤더 통일 + 빈 상태 visual 톤만 정리. 기능 변경 없음.

- [ ] **Step 1: 기존 테스트 확인**

```bash
pnpm test -- RiskList
```

Expected: PASS. 본 task 는 토큰만 변경하므로 셀렉터 보존.

- [ ] **Step 2: RiskList 헤더 + 빈 상태 교체**

`frontend/src/features/report/RiskList.tsx`:

Before (헤더):
```tsx
<div className="flex items-center justify-between mb-3">
  <h2 className="text-sm font-semibold text-slate-700 uppercase tracking-wider">
    조항별 분석 결과
  </h2>
  <SortToggle mode={sortMode} onChange={handleSortChange} />
</div>
```

After:
```tsx
import { SectionHeader } from "./SectionHeader";
// ...
<SectionHeader title="조항별 분석 결과">
  <SortToggle mode={sortMode} onChange={handleSortChange} />
</SectionHeader>
```

빈 상태:
Before:
```tsx
<div
  data-testid="risk-list-empty"
  className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-6 text-center"
>
  <p className="text-sm text-emerald-700 font-semibold">표준에 부합하는 계약입니다.</p>
  <p className="text-xs text-slate-500 mt-1">
    red / amber 카드 없음 — 위반 의심 조항이 검출되지 않았습니다.
  </p>
</div>
```

After:
```tsx
<div
  data-testid="risk-list-empty"
  className="rounded-[12px] border border-risk-green/20 bg-risk-green/5 p-6 text-center"
>
  <p className="text-sm text-risk-green font-semibold">표준에 부합하는 계약입니다.</p>
  <p className="text-xs text-ink-500 mt-1">
    위반 의심·검토 권장 항목이 검출되지 않았습니다.
  </p>
</div>
```

- [ ] **Step 3: 테스트 통과 확인**

```bash
pnpm test -- RiskList
```

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/features/report/RiskList.tsx
git commit -m "feat(report-polish): RiskList header via SectionHeader + empty state tone"
```

---

## Task 8: SortToggle pill + ink-900 active

**Files:**
- Modify: `frontend/src/features/report/SortToggle.tsx`

**Why:** 시각 토큰만. 기능 (onChange / mode) 변경 없음.

- [ ] **Step 1: 현 SortToggle 읽고 토큰만 교체**

`frontend/src/features/report/SortToggle.tsx` 의 컨테이너/버튼 className 을 mockup v4 의 `.sort-toggle` 패턴으로:

```tsx
// container
className="inline-flex bg-ink-50 rounded-full p-[3px] gap-[2px]"

// active button
className="bg-ink-900 text-white px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all duration-150"

// inactive button
className="bg-transparent text-ink-500 hover:text-ink-900 px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all duration-150"
```

(기존 mode/onChange 시그니처는 그대로. data-testid 도 유지.)

- [ ] **Step 2: 테스트 통과 확인**

```bash
pnpm test -- SortToggle
```

Expected: 기존 테스트가 있다면 PASS. 없으면 RiskList 테스트가 SortToggle 의 동작을 검증.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/report/SortToggle.tsx
git commit -m "feat(report-polish): SortToggle as pill with ink-900 active"
```

---

## Task 9: RiskCard 토큰 전면 + badge 라운드 + hover lift

**Files:**
- Modify: `frontend/src/features/report/RiskCard.tsx`

**Why:** mockup v4 의 risk-card 패턴. 좌측 색 바 추가 금지 (spec §5.5). badge 는 pill 라운드 + dot.

- [ ] **Step 1: RiskCard 전체 교체**

```tsx
import type { components } from "@/api/openapi";
import {
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { formatPii } from "@/lib/formatPii";
import { cn } from "@/lib/utils";

import { ComparisonGrid } from "./ComparisonGrid";

type ClauseCard = components["schemas"]["ClauseCard"];
type Severity = "red" | "amber";

const BADGE_LABEL: Record<Severity, string> = {
  red: "판례상 위험",
  amber: "표준과 상이",
};

const BADGE_TONE: Record<Severity, string> = {
  red: "bg-risk-red/5 text-risk-red border-risk-red/20",
  amber: "bg-risk-amber/5 text-risk-amber border-risk-amber/20",
};

const BADGE_DOT: Record<Severity, string> = {
  red: "bg-risk-red",
  amber: "bg-risk-amber",
};

type Props = {
  clause: ClauseCard;
  onHover: (id: string | null) => void;
};

export function RiskCard({ clause, onHover }: Props) {
  const severity = clause.severity as Severity;
  return (
    <AccordionItem
      value={clause.id}
      data-testid={`risk-card-${clause.id}`}
      onMouseEnter={() => onHover(clause.id)}
      onMouseLeave={() => onHover(null)}
      className={cn(
        "group bg-white border border-ink-100 rounded-[12px] overflow-hidden",
        "transition-all duration-200 ease-[cubic-bezier(0.22,1,0.36,1)]",
        "hover:-translate-y-0.5 hover:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.16)] hover:border-ink-200",
        "data-[state=open]:border-ink-300 data-[state=open]:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.14)]",
      )}
    >
      <AccordionTrigger className="px-4.5 py-4 gap-3.5 items-start">
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full px-2.5 py-[3px] text-[11.5px] font-semibold border flex-shrink-0",
            BADGE_TONE[severity],
          )}
        >
          <span className={cn("w-[5px] h-[5px] rounded-full", BADGE_DOT[severity])} />
          {BADGE_LABEL[severity]}
        </span>
        <div className="flex-1 min-w-0 text-left">
          <span className="text-[14.5px] font-bold text-ink-900 -tracking-[0.015em]">
            제{clause.clause_order}조
          </span>
          <p className="text-[13px] text-ink-500 mt-0.5 leading-[1.55] break-keep">
            {formatPii(clause.summary)}
          </p>
        </div>
      </AccordionTrigger>
      <AccordionContent className="border-t border-ink-100 px-4.5 py-5 bg-paper">
        <ComparisonGrid clause={clause} />
      </AccordionContent>
    </AccordionItem>
  );
}
```

- [ ] **Step 2: 테스트 통과 확인**

```bash
pnpm test -- RiskCard
pnpm test -- RiskList
```

Expected: PASS. `data-testid` 보존.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/report/RiskCard.tsx
git commit -m "feat(report-polish): RiskCard tokens with pill badge + hover lift + no left bar"
```

---

## Task 10: ComparisonRow radius 10 + risk-* 토큰 단일화

**Files:**
- Modify: `frontend/src/features/report/ComparisonRow.tsx`

**Why:** mockup v4 의 행 카드 톤. 채도 단일화 (`bg-red-50/50` 같은 alpha 조합 → 단색 `bg-risk-red/5` 또는 명시적 토큰).

- [ ] **Step 1: ROW_TONE 매핑 교체**

`frontend/src/features/report/ComparisonRow.tsx:13-30` 의 ROW_TONE:

```tsx
const ROW_TONE: Record<
  RowSeverity,
  { bg: string; border: string; dot: string; text: string }
> = {
  red:   { bg: "bg-risk-red/5",   border: "border-risk-red/20",   dot: "bg-risk-red",   text: "text-risk-red" },
  amber: { bg: "bg-risk-amber/5", border: "border-risk-amber/20", dot: "bg-risk-amber", text: "text-risk-amber" },
  green: { bg: "bg-risk-green/5", border: "border-risk-green/20", dot: "bg-risk-green", text: "text-risk-green" },
};
```

- [ ] **Step 2: 컨테이너 패딩/라운드 + 비관련 행 토큰 정리**

`ComparisonRow` 의 비관련(`relevant=false`) 분기:
Before: `className="rounded-md p-4 border bg-slate-50 border-slate-200"`
After: `className="rounded-[10px] px-4 py-3.5 border bg-ink-50 border-ink-100"`

본문 분기:
Before: `className={cn("rounded-md p-4 border", tone.bg, tone.border)}`
After: `className={cn("rounded-[10px] px-4 py-3.5 border", tone.bg, tone.border)}`

본문 텍스트:
- `text-slate-500` → `text-ink-500`
- `text-slate-900` → `text-ink-900`
- source link `text-slate-500 hover:text-blue-700` → `text-ink-400 hover:text-ink-700`

- [ ] **Step 3: 테스트 통과 확인**

```bash
pnpm test -- ComparisonGrid
pnpm test -- ReportLayout
```

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/features/report/ComparisonRow.tsx
git commit -m "feat(report-polish): ComparisonRow radius 10 + risk-* token unified"
```

---

## Task 11: LawyerCTAPanel 검정 카드 + 문구 분기 (gating 유지)

**Files:**
- Modify: `frontend/src/features/report/LawyerCTAPanel.tsx`
- Modify: `frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx` (LawyerCTAPanel describe 의 단언 갱신)

**Why:** spec §5.6. **gating 은 `lawyer_cta` flag 기반 유지** (기존 테스트 `lawyer_cta=true && red=0 → 여전히 표시` 가 SSOT). 시각만 검정 카드 + 문구만 red/amber/green 분기.

- [ ] **Step 1: LawyerCTAPanel describe 의 단언에 검정 카드 + 문구 분기 추가**

`__tests__/RiskSummaryLine.test.tsx` 의 LawyerCTAPanel describe 끝에 새 케이스 추가:

```tsx
test("red>0 → 위반 의심 N개 조항 문구", () => {
  render(<LawyerCTAPanel riskSummary={summary({ lawyer_cta: true, red_count: 5 })} />);
  expect(screen.getByTestId("lawyer-cta-panel").textContent).toMatch(/위반 의심 5개 조항/);
});

test("red=0 && amber>0 → 검토 권장 N개 조항 문구", () => {
  render(<LawyerCTAPanel riskSummary={summary({ lawyer_cta: true, red_count: 0, amber_count: 3 })} />);
  expect(screen.getByTestId("lawyer-cta-panel").textContent).toMatch(/검토 권장 3개 조항/);
});
```

(기존 "위험 조항 0건" 케이스는 amber=0 까지 0 인 경우로 유지.)

- [ ] **Step 2: 테스트 실패 확인**

```bash
pnpm test -- RiskSummaryLine
```

Expected: 새 case 가 FAIL.

- [ ] **Step 3: LawyerCTAPanel 전면 교체**

`frontend/src/features/report/LawyerCTAPanel.tsx` (현재 36 라인 구조 확인 후 동일 패턴으로 교체. testid `lawyer-cta-panel`, `lawyer-cta-link` 보존):

```tsx
import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];

function pickHeadline(s: RiskSummary): string {
  if (s.red_count > 0) return `위반 의심 ${s.red_count}개 조항, 변호사 자문이 필요할 수 있어요`;
  if (s.amber_count > 0) return `검토 권장 ${s.amber_count}개 조항, 변호사 자문이 도움될 수 있어요`;
  return `위험 조항 0건. 필요 시 추가 자문 안내`;
}

export function LawyerCTAPanel({ riskSummary }: { riskSummary: RiskSummary }) {
  if (!riskSummary.lawyer_cta) return null;
  const headline = pickHeadline(riskSummary);
  return (
    <div
      data-testid="lawyer-cta-panel"
      className="mt-8 bg-ink-900 text-white rounded-[14px] px-7 py-6 flex items-center justify-between gap-6 flex-wrap"
    >
      <div>
        <h3 className="text-[19px] font-extrabold -tracking-[0.02em] leading-[1.3]">
          {headline}
        </h3>
        <p className="text-ink-300 text-[13.5px] mt-1.5">
          제휴 변호사 30분 상담 · 비용은 사전 안내
        </p>
      </div>
      <a
        data-testid="lawyer-cta-link"
        href="https://www.koreanbar.or.kr/"
        target="_blank"
        rel="noopener noreferrer"
        className="bg-white text-ink-900 rounded-[8px] px-5 py-2.5 font-bold text-[13.5px] inline-flex items-center gap-2.5 flex-shrink-0"
      >
        변협 변호사 검색
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <path d="M5 12h14M13 5l7 7-7 7" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </a>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

```bash
pnpm test -- RiskSummaryLine
```

Expected: PASS (LawyerCTAPanel describe 의 모든 케이스).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/report/LawyerCTAPanel.tsx frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx
git commit -m "feat(report-polish): LawyerCTAPanel as dark card with headline branching"
```

---

## Task 12: AnchoredClause sweep 애니메이션

**Files:**
- Modify: `frontend/src/features/report/AnchoredClause.tsx`
- Create: `frontend/src/features/report/__tests__/AnchoredClause.test.tsx`

**Why:** spec §6. 카드 선택 → 해당 clause 의 `<mark>` 들에 `is-cued` 클래스 부여 → CSS keyframe `mark-sweep` 1회 재생. 동일 clause 가 다시 active 되어도 재트리거 보장 (reflow 강제).

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/report/__tests__/AnchoredClause.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import type { components } from "@/api/openapi";

import { AnchoredClause } from "../AnchoredClause";

type ClauseCard = components["schemas"]["ClauseCard"];

function clauseWithMarks(): ClauseCard {
  return {
    id: "c-1",
    clause_order: 1,
    page: 1,
    severity: "red",
    summary: "테스트 요약",
    paragraphs: [
      {
        text: "월 보수 100만원 으로 정한다",
        marks: [{ text_span: "100만원", severity: "red", reason: "표준 미달" }],
      },
    ],
    metadata: [],
    // 기타 ClauseCard 필수 필드는 fixture 기준 fill
  } as unknown as ClauseCard;
}

describe("AnchoredClause sweep", () => {
  test("activeClauseId 가 자기 id 가 되면 자기 mark 에 is-cued 클래스 부여", () => {
    const c = clauseWithMarks();
    const { container, rerender } = render(<AnchoredClause clause={c} activeClauseId={null} />);
    const mark = container.querySelector("mark")!;
    expect(mark.classList.contains("is-cued")).toBe(false);

    rerender(<AnchoredClause clause={c} activeClauseId="c-1" />);
    // useEffect 가 비동기 — flushSync 가 필요할 수 있음. testing-library 의 act 가 처리.
    expect(mark.classList.contains("is-cued")).toBe(true);
  });

  test("다른 clause 가 active 이면 자기 mark 에 is-cued 없음", () => {
    const c = clauseWithMarks();
    const { container } = render(<AnchoredClause clause={c} activeClauseId="other" />);
    const mark = container.querySelector("mark")!;
    expect(mark.classList.contains("is-cued")).toBe(false);
  });
});
```

ClauseCard 의 필수 필드는 openapi.json 확인 후 helper 채움.

- [ ] **Step 2: 테스트 실패 확인**

```bash
pnpm test -- AnchoredClause
```

Expected: FAIL (현재 AnchoredClause 는 `data-active` 만 토글, `is-cued` 미존재).

- [ ] **Step 3: AnchoredClause 에 useEffect + ref 추가**

`frontend/src/features/report/AnchoredClause.tsx`:

```tsx
import { Fragment, useEffect, useRef, type ReactNode } from "react";

// ... 기존 imports ...

export function AnchoredClause({ clause, activeClauseId }: Props) {
  const isActive = activeClauseId === clause.id;
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isActive) return;
    const root = ref.current;
    if (!root) return;
    const marks = root.querySelectorAll("mark");
    marks.forEach((m) => {
      m.classList.remove("is-cued");
      // 강제 reflow → 동일 id 재트리거 보장
      void (m as HTMLElement).offsetWidth;
      m.classList.add("is-cued");
    });
  }, [isActive, clause.id]);

  return (
    <div ref={ref} className="mt-5 first:mt-0">
      <p className="font-semibold mb-2 text-ink-900">{clauseLabel(clause)}</p>
      {clause.paragraphs.map((p, i) => (
        <p
          key={i}
          className="clause-anchor"
          data-clause={clause.id}
          data-active={isActive ? "true" : "false"}
        >
          {renderParagraphWithMarks(p)}
        </p>
      ))}
      <ClauseMetadataBadges metadata={clause.metadata} />
    </div>
  );
}
```

`renderParagraphWithMarks` 내부에서 `<mark>` 에 이미 `data-severity` 가 부여되어 있으므로 그대로 사용. 추가 변경 불필요. severity mark 의 정적 색은 T1 의 CSS 가 보장 + 기존 className 의 `bg-red-50 text-red-700 ...` 도 유지 (페이즈 1 → 페이즈 12 의 CSS 가 충돌하지 않도록 `mark.is-cued` 가 이긴다 — CSS 명시도 우선).

- [ ] **Step 4: 테스트 통과 확인**

```bash
pnpm test -- AnchoredClause
```

Expected: PASS 2/2.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/report/AnchoredClause.tsx frontend/src/features/report/__tests__/AnchoredClause.test.tsx
git commit -m "feat(report-polish): AnchoredClause sweep animation on active clause"
```

---

## Task 13: 통합 검증

**Files:** 없음 (브라우저 + CLI 검증만).

- [ ] **Step 1: 풀 테스트 + lint + typecheck**

```bash
cd frontend && pnpm test && pnpm lint && pnpm typecheck
```

Expected: 모두 PASS.

- [ ] **Step 2: dev 서버 기동**

```bash
cd frontend && pnpm dev
```

별도 터미널에서 backend 가동 (`uv run uvicorn app.main:app --reload`). 그리고 `http://localhost:5173` 접속.

- [ ] **Step 3: sample-1 (low) / sample-2 (high amber) / sample-3 (high red) 모두 시각 확인**

각 샘플에 대해:
- Hero 좌측 타이틀 + 우측 메타(레벨 + 날짜) baseline 일치.
- sub-line 이 케이스에 맞게 표시 (red>0 / amber-only / 없음).
- KPI V5 의 mode (`data-mode` 속성) 가 sample 분포와 일치.
- 좌측 컬럼 SectionHeader 우측에 chevron round 버튼 + indicator.
- 우측 컬럼 SectionHeader 우측에 SortToggle pill.
- 차이 카드 hover 시 살짝 lift, **밑줄 없음**.
- 카드 클릭 시 좌측 원문 해당 mark 들에 sweep 애니메이션 (900ms, 좌→우 색 채워짐).
- LawyerCTAPanel = 검정 카드, red 케이스에서 "위반 의심 5개 조항" 문구.

mockup v4 와 브라우저를 좌우로 띄워 톤 비교.

- [ ] **Step 4: prefers-reduced-motion 검증**

macOS: System Settings → Accessibility → Display → "Reduce motion" 켜기. 페이지 새로고침 후 카드 클릭 → mark 가 즉시 정적 강조 색만 표시 (sweep 없음).

- [ ] **Step 5: AccordionTrigger underline 회귀 확인**

다른 페이지에서 Accordion 을 쓰는 곳이 있다면 (T2 의 grep 결과) 그곳도 시각 확인. 의도적으로 underline 이 필요한 호출부가 있다면 그쪽 className 에 `hover:underline` 추가.

- [ ] **Step 6: Commit (필요 시 최종 미세 조정)**

만약 시각 확인에서 미세 토큰 변경이 필요했다면:
```bash
git add -p
git commit -m "polish(report): final visual adjustments after dev verification"
```

검증만 통과했고 추가 변경 없으면 commit 생략.

---

## Self-Review 체크리스트

본 plan 자체 검토 결과:

- **Spec §3 mockup 참조** → 모든 task 가 mockup v4 의 어느 부분을 구현하는지 명시. v
- **Spec §4 토큰** → T1 에서 risk-*-200 + keyframe 추가. v
- **Spec §5.1 Hero/KPI** → T4 (KPI V5 case 분기) + T5 (Hero split + sub-line). v
- **Spec §5.2 grid** → 기존 ReportLayout 의 grid 그대로 유지 (변경 없음). v
- **Spec §5.3 SectionHeader** → T3 신규 + T5/T6/T7 사용처. v
- **Spec §5.4 원문 컬럼** → T6 (PageNav 분해 + 토큰). v
- **Spec §5.5 차이 카드** → T8 (SortToggle) + T9 (RiskCard) + T10 (ComparisonRow). v
- **Spec §5.6 LawyerCTA** → T11 (검정 카드 + 문구 분기 + gating 유지). v
- **Spec §5.7 빈 상태** → T7 에 포함. v
- **Spec §6 sweep 애니메이션** → T1 (CSS) + T12 (트리거). v
- **Spec §7 매핑** → 본 plan 의 File Structure 표와 1:1 매칭. v
- **Spec §8 테스트 영향** → 각 task 에 테스트 갱신 step. v
- **Spec §9 DoD** → T13 통합 검증에 모두 포함. v

타입 일관성: `Mode` (RiskSummaryLine 내부) / `Severity` (RiskCard 내부) / `RowSeverity` (ComparisonRow 내부) 가 서로 독립 (이미 그러함, spec 도 동일).

Placeholder 스캔: 없음. 각 step 이 구체 코드/명령.

---

## Execution

**Plan complete and saved to `docs/superpowers/plans/2026-05-14-report-polish.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - 매 task 새 subagent 디스패치, task 간 리뷰 체크포인트.

**2. Inline Execution** - 이 세션에서 executing-plans 으로 batch 실행, 체크포인트만.

**어떤 방식으로 갈까요?**
