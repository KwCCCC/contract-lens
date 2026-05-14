# 분석 페이지 리디자인 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 분석 진행 화면의 가로 컨베이어 UI 를 세로 스텝 리스트로 전면 교체한다 — 백엔드·프론트 상태 레이어는 건드리지 않고 UI 컴포넌트만.

**Architecture:** `frontend/src/features/analyze/` 의 UI 컴포넌트를 폐기하고 새로 만든다. 세로 스텝 리스트(`StageList` → `StageRow` → 단계별 디테일 컴포넌트). 완료 단계는 요약 칩으로 접히고 진행 단계만 펼쳐진다. comparing 단계는 동일 패턴을 한 겹 안에 반복(완료/검토 중/대기 3섹션). 상태 레이어(`state.ts`·`agentState.ts`·`sseMapper.ts`·`useAnalyze.ts`·`useTierOneFakeStream.ts`)와 백엔드는 변경 0 — UI 는 이 레이어가 노출하는 상태를 읽기만 한다.

**Tech Stack:** React 19 + TypeScript, Tailwind v3 + spec-11 디자인 토큰, shadcn/ui primitives (`frontend/src/components/ui/`), vitest + @testing-library/react. 애니메이션은 `globals.css` 의 `@keyframes` + 유틸 클래스.

**필독 참고 문서:**
- 설계 스펙: `docs/superpowers/specs/2026-05-15-analyze-page-redesign-design.md`
- 디자인 토큰 SSOT: `docs/superpowers/specs/spec-11-design-system.md`
- 목업 (손 CSS — 실제 스택으로 번역할 *레이아웃·비율·애니메이션 타이밍* 참고물, 복붙 소스 아님. raw hex 는 spec-11 토큰으로 치환):
  - `docs/superpowers/specs/_mockup-analyze-redesign-final.html` — 전체 페이지 + "더 세게" 애니메이션 keyframe
  - `docs/superpowers/specs/_mockup-analyze-redesign-stages.html` — 데이터 부족 4단계 콘텐츠 + 상태 도트
  - `docs/superpowers/specs/_mockup-analyze-redesign-comparing.html` — 대조 분석 3섹션
  - `docs/superpowers/specs/_mockup-analyze-redesign-transition.html` — 단계 전환 순차 베이턴 안무

**시각/애니메이션 크래프트 규칙:** presentational 컴포넌트의 "구현" 스텝은 *테스트를 통과시키는 구조 골격*만 코드로 제시한다. 시각 마감과 애니메이션은 각 task 의 마지막 "polish" 스텝에서 `frontend-design` 스킬을 invoke 하고 위 목업을 참고해 완성한다 — 이게 이 plan 의 의도된 작업 방식이다(시각 마감이 직전 디자인 반려 사유였음).

**작업 환경:** 이미 worktree `worktree-analyze-page-redesign` 안. 새 worktree 불필요. 이 브랜치 HEAD 에 백엔드 SSE + 상태 레이어가 이미 올바르게 올라가 있고, 폐기 대상 UI 컴포넌트도 같이 있다. Phase A 는 새 파일만 추가하므로 빌드가 계속 green, Phase B 에서 배선 후 폐기한다.

**커밋 규칙:** `Co-Authored-By` / `Generated with Claude Code` 푸터 금지. 이모지 금지. 메시지는 한국어 `feat(analyze): ...` / `chore(analyze): ...` / `test(analyze): ...`.

**검증 명령 (각 task 의 "통과 확인" 및 최종):**
- 단위 테스트: `cd frontend && pnpm test`
- 타입체크: `cd frontend && pnpm typecheck`
- 린트: `cd frontend && pnpm lint`
- 빌드: `cd frontend && pnpm build`

---

## Phase A — 기반 + 새 컴포넌트 (빌드 green 유지, 새 파일은 Phase B 전까지 미사용)

### Task 1: analyze-stages.ts — 6단계 표시 매핑

새 UI 의 표시 단계 정의. 기존 `i18n/stage-labels.ts` 의 `DISPLAY_STAGE_*` 는 폐기 대상 `StageConveyor` 가 쓰므로 건드리지 않고, 새 모듈을 만든다(Phase B 에서 옛 것 제거).

**Files:**
- Create: `frontend/src/features/analyze/analyze-stages.ts`
- Test: `frontend/src/features/analyze/__tests__/analyze-stages.test.ts`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/analyze-stages.test.ts`:

```ts
import { describe, expect, test } from "vitest";

import {
  ANALYZE_STAGE_ORDER,
  ANALYZE_STAGE_LABEL,
  toAnalyzeStage,
  stageStatus,
} from "../analyze-stages";

describe("analyze-stages", () => {
  test("표시 단계는 6개, 순서 고정", () => {
    expect(ANALYZE_STAGE_ORDER).toEqual([
      "reading",
      "extracting",
      "classifying",
      "retrieving",
      "comparing",
      "assembling",
    ]);
  });

  test("queued/format/validate/parsing 은 reading 으로", () => {
    expect(toAnalyzeStage("queued")).toBe("reading");
    expect(toAnalyzeStage("format_conversion")).toBe("reading");
    expect(toAnalyzeStage("validate_post_conversion")).toBe("reading");
    expect(toAnalyzeStage("parsing")).toBe("reading");
  });

  test("classifying 과 retrieving 은 각자 별도 표시 단계", () => {
    expect(toAnalyzeStage("classifying")).toBe("classifying");
    expect(toAnalyzeStage("retrieving")).toBe("retrieving");
  });

  test("comparing/assembling/done 매핑", () => {
    expect(toAnalyzeStage("comparing")).toBe("comparing");
    expect(toAnalyzeStage("assembling")).toBe("assembling");
    expect(toAnalyzeStage("done")).toBe("done");
  });

  test("stageStatus — 현재 단계 기준으로 done/active/pending 분류", () => {
    expect(stageStatus("reading", "retrieving")).toBe("done");
    expect(stageStatus("retrieving", "retrieving")).toBe("active");
    expect(stageStatus("comparing", "retrieving")).toBe("pending");
  });

  test("stageStatus — current=done 이면 모든 단계 done", () => {
    expect(stageStatus("reading", "done")).toBe("done");
    expect(stageStatus("assembling", "done")).toBe("done");
  });

  test("ANALYZE_STAGE_LABEL — 6단계 한국어 라벨", () => {
    expect(ANALYZE_STAGE_LABEL.reading).toBe("문서 읽기");
    expect(ANALYZE_STAGE_LABEL.comparing).toBe("대조 분석");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- analyze-stages`
Expected: FAIL — `Cannot find module '../analyze-stages'`

- [ ] **Step 3: 구현**

`frontend/src/features/analyze/analyze-stages.ts`:

```ts
import type { JobStage } from "./state";

export type AnalyzeStage =
  | "reading"
  | "extracting"
  | "classifying"
  | "retrieving"
  | "comparing"
  | "assembling";

export const ANALYZE_STAGE_ORDER: AnalyzeStage[] = [
  "reading",
  "extracting",
  "classifying",
  "retrieving",
  "comparing",
  "assembling",
];

export const ANALYZE_STAGE_LABEL: Record<AnalyzeStage, string> = {
  reading: "문서 읽기",
  extracting: "항목 추출 · 개인정보 보호",
  classifying: "조항 분류",
  retrieving: "근거 검색",
  comparing: "대조 분석",
  assembling: "리포트 작성",
};

/** 각 단계의 기술 배지 (어떤 Upstage/Solar 기술이 도는지 표기) */
export const ANALYZE_STAGE_TECH: Record<AnalyzeStage, string> = {
  reading: "Upstage Document Parse",
  extracting: "Upstage Information Extract",
  classifying: "Solar Pro 3",
  retrieving: "RAG · Chroma + BM25",
  comparing: "Solar Pro 3 · 4 에이전트",
  assembling: "Solar Pro 3",
};

export function toAnalyzeStage(stage: JobStage): AnalyzeStage | "done" {
  switch (stage) {
    case "queued":
    case "format_conversion":
    case "validate_post_conversion":
    case "parsing":
      return "reading";
    case "extracting":
      return "extracting";
    case "classifying":
      return "classifying";
    case "retrieving":
      return "retrieving";
    case "comparing":
      return "comparing";
    case "assembling":
      return "assembling";
    case "done":
      return "done";
  }
}

export type StageStatus = "done" | "active" | "pending";

export function stageStatus(row: AnalyzeStage, current: JobStage): StageStatus {
  const cur = toAnalyzeStage(current);
  if (cur === "done") return "done";
  const rowIdx = ANALYZE_STAGE_ORDER.indexOf(row);
  const curIdx = ANALYZE_STAGE_ORDER.indexOf(cur);
  if (rowIdx < curIdx) return "done";
  if (rowIdx === curIdx) return "active";
  return "pending";
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- analyze-stages`
Expected: PASS (7 tests)

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/features/analyze/analyze-stages.ts frontend/src/features/analyze/__tests__/analyze-stages.test.ts
git commit -m "feat(analyze): 6단계 표시 매핑 모듈 analyze-stages"
```

---

### Task 2: globals.css — 새 애니메이션 keyframes 추가 (additive)

폐기 토큰 제거는 Phase B(Task 17). 여기서는 새 keyframes/유틸만 *추가*하므로 빌드 green 유지. 새 컴포넌트들이 이 클래스를 참조한다.

**Files:**
- Modify: `frontend/src/globals.css` (파일 끝에 새 블록 추가)

- [ ] **Step 1: 애니메이션 블록 추가**

`frontend/src/globals.css` 끝에 다음을 추가. spec-11 §4.4 의 `@media (prefers-reduced-motion: reduce)` 가드가 이미 globals.css 에 있으므로 이 애니메이션들은 reduced-motion 에서 자동 무력화된다.

```css
/* analyze redesign — stage list animations */
@keyframes al-pulse {
  0%   { opacity: 0.5; transform: scale(0.85); }
  100% { opacity: 0;   transform: scale(1.75); }
}
@keyframes al-breathe {
  0%, 100% { box-shadow: 0 1px 2px rgba(2,6,23,0.04), 0 1px 3px rgba(2,6,23,0.06); }
  50%      { box-shadow: 0 0 0 3px rgba(3,105,161,0.07), 0 3px 14px rgba(3,105,161,0.10); }
}
@keyframes al-sheen {
  0%   { left: -38%; }
  100% { left: 100%; }
}
@keyframes al-rise {
  0%, 3%  { opacity: 0; transform: translateY(5px); }
  13%, 100% { opacity: 1; transform: translateY(0); }
}
@keyframes al-shim {
  0%   { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
@keyframes al-checkpop {
  0%, 42%  { transform: scale(0); }
  50%      { transform: scale(1.45); }
  58%, 100% { transform: scale(1); }
}
@keyframes al-badgepop {
  0%   { opacity: 0; transform: scale(0.5); }
  60%  { opacity: 1; transform: scale(1.25); }
  100% { opacity: 1; transform: scale(1); }
}
@keyframes al-checkdraw {
  to { stroke-dashoffset: 0; }
}

/* 진행 중 상태 도트 pulse 링 */
.al-pulse-ring::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 9999px;
  border: 2px solid hsl(var(--cta-700));
  animation: al-pulse 1.5s ease-out infinite;
}
/* 활성 펼침 카드 breathing glow */
.al-breathe { animation: al-breathe 3.4s ease-in-out infinite; }
/* 진행 중 텍스트 shimmer */
.al-shimmer {
  background: linear-gradient(90deg, hsl(var(--ink-500)) 25%, hsl(var(--cta-700)) 50%, hsl(var(--ink-500)) 75%);
  background-size: 200% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: al-shim 1.6s linear infinite;
}
/* staggered reveal — 인라인 style 로 animation-delay 부여 */
.al-rise { animation: al-rise 0.5s ease-out both; }
/* 단계 전환: 완료 체크 stroke draw */
.al-checkdraw { stroke-dasharray: 16; stroke-dashoffset: 16; animation: al-checkdraw 0.32s ease-out forwards; }
/* 에이전트 완료 체크 pop */
.al-checkpop { animation: al-checkpop 0.45s ease-out; }
/* 판정 배지 pop-in */
.al-badgepop { animation: al-badgepop 0.4s ease-out; }
```

- [ ] **Step 2: 빌드 green 확인**

Run: `cd frontend && pnpm build`
Expected: 성공 (CSS 추가만 했으므로 깨질 일 없음)

- [ ] **Step 3: 커밋**

```bash
git add frontend/src/globals.css
git commit -m "feat(analyze): 스텝 리스트 애니메이션 keyframes 추가"
```

---

### Task 3: StageDot.tsx — 상태 도트

"도트안 2" — 소프트 틴트 채움 + 얇은 SVG 체크. 레일에서 단계 상태를, subtrail 에서 하위 항목 상태를 표시.

**Files:**
- Create: `frontend/src/features/analyze/StageDot.tsx`
- Test: `frontend/src/features/analyze/__tests__/StageDot.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/StageDot.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageDot } from "../StageDot";

describe("StageDot", () => {
  test("done — SVG 체크 렌더, 글자 'v' 없음", () => {
    const { container } = render(<StageDot status="done" />);
    expect(container.querySelector("svg")).not.toBeNull();
    expect(container.textContent).toBe("");
  });

  test("active — pulse 링 클래스 부여", () => {
    const { container } = render(<StageDot status="active" />);
    expect(container.querySelector(".al-pulse-ring")).not.toBeNull();
  });

  test("pending — 체크도 pulse 도 없음", () => {
    const { container } = render(<StageDot status="pending" />);
    expect(container.querySelector("svg")).toBeNull();
    expect(container.querySelector(".al-pulse-ring")).toBeNull();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- StageDot`
Expected: FAIL — `Cannot find module '../StageDot'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/StageDot.tsx`:

```tsx
import { cn } from "@/lib/utils";

import type { StageStatus } from "./analyze-stages";

interface Props {
  status: StageStatus;
  /** 단계 전환 시 체크 stroke draw 애니메이션 적용 */
  drawCheck?: boolean;
  className?: string;
}

function Check({ draw }: { draw?: boolean }) {
  return (
    <svg viewBox="0 0 12 12" className="w-3 h-3" aria-hidden="true">
      <path
        d="M2.5 6.3 L5 8.8 L9.5 3.5"
        stroke="hsl(var(--risk-green))"
        strokeWidth="1.7"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
        className={draw ? "al-checkdraw" : undefined}
      />
    </svg>
  );
}

export function StageDot({ status, drawCheck, className }: Props) {
  return (
    <span
      className={cn(
        "relative inline-flex items-center justify-center rounded-full shrink-0",
        "w-[18px] h-[18px]",
        status === "done" && "bg-riskBg-green",
        status === "active" && "bg-cta-700 al-pulse-ring",
        status === "pending" && "bg-muted",
        className,
      )}
    >
      {status === "done" && <Check draw={drawCheck} />}
      {status === "active" && <span className="w-[7px] h-[7px] rounded-full bg-white" />}
      {status === "pending" && <span className="w-[5px] h-[5px] rounded-full bg-ink-400" />}
    </span>
  );
}
```

> `bg-riskBg-green` / `bg-muted` / `bg-cta-700` / `bg-ink-400` 는 spec-11 토큰. tailwind.config 에 `riskBg.green` 이 있는지 확인하고, 없으면 spec-11 §2.3 의 `riskBg` 정의를 따른다(이미 있어야 함). `--risk-green` CSS 변수는 spec-11 §2.2 에 정의됨.

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- StageDot`
Expected: PASS (3 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` 스킬을 invoke 하고 `_mockup-analyze-redesign-stages.html` 상단의 "도트안 2" 를 참고해 크기·색·체크 stroke 두께를 목업과 맞춘다. raw hex 대신 spec-11 토큰. 테스트가 계속 통과하는지 확인.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/StageDot.tsx frontend/src/features/analyze/__tests__/StageDot.test.tsx
git commit -m "feat(analyze): 상태 도트 StageDot — 소프트 틴트 + SVG 체크"
```

---

### Task 4: Subtrail.tsx — 공유 서브트레일 체크리스트

`문서 읽기` 와 `리포트 작성` 단계가 공유하는 하위 진행 체크리스트.

**Files:**
- Create: `frontend/src/features/analyze/Subtrail.tsx`
- Test: `frontend/src/features/analyze/__tests__/Subtrail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/Subtrail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { Subtrail } from "../Subtrail";

describe("Subtrail", () => {
  test("각 항목의 라벨과 메타를 렌더", () => {
    const { container } = render(
      <Subtrail
        items={[
          { label: "페이지 레이아웃 인식", meta: "3 / 3", status: "done" },
          { label: "조항 경계 분할 중", meta: "12개 발견", status: "running" },
        ]}
      />,
    );
    const text = container.textContent ?? "";
    expect(text).toContain("페이지 레이아웃 인식");
    expect(text).toContain("3 / 3");
    expect(text).toContain("조항 경계 분할 중");
    expect(text).toContain("12개 발견");
  });

  test("done 항목은 체크 SVG, running 항목은 도트", () => {
    const { container } = render(
      <Subtrail
        items={[
          { label: "A", status: "done" },
          { label: "B", status: "running" },
        ]}
      />,
    );
    const lis = container.querySelectorAll("li");
    expect(lis).toHaveLength(2);
    expect(lis[0]!.querySelector("svg")).not.toBeNull();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- Subtrail`
Expected: FAIL — `Cannot find module '../Subtrail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/Subtrail.tsx`:

```tsx
export interface SubtrailItem {
  label: string;
  meta?: string;
  status: "done" | "running" | "pending";
}

function ItemIcon({ status }: { status: SubtrailItem["status"] }) {
  if (status === "done") {
    return (
      <span className="inline-flex items-center justify-center w-[14px] h-[14px] rounded-full bg-riskBg-green shrink-0">
        <svg viewBox="0 0 12 12" className="w-2 h-2" aria-hidden="true">
          <path
            d="M2.5 6.3 L5 8.8 L9.5 3.5"
            stroke="hsl(var(--risk-green))"
            strokeWidth="1.9"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
    );
  }
  if (status === "running") {
    return (
      <span className="relative inline-flex items-center justify-center w-[14px] h-[14px] rounded-full bg-cta-700/10 al-pulse-ring shrink-0">
        <span className="w-1 h-1 rounded-full bg-cta-700" />
      </span>
    );
  }
  return <span className="inline-flex w-[14px] h-[14px] rounded-full bg-muted shrink-0" />;
}

export function Subtrail({ items }: { items: SubtrailItem[] }) {
  return (
    <ul className="m-0 p-0 list-none">
      {items.map((it, i) => (
        <li key={i} className="flex items-center gap-2 py-1 text-[11.5px] text-ink-700">
          <ItemIcon status={it.status} />
          <span className="flex-1">{it.label}</span>
          {it.meta && <span className="text-ink-500 num-mono">{it.meta}</span>}
        </li>
      ))}
    </ul>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- Subtrail`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/features/analyze/Subtrail.tsx frontend/src/features/analyze/__tests__/Subtrail.test.tsx
git commit -m "feat(analyze): 공유 서브트레일 컴포넌트 Subtrail"
```

---

### Task 5: DocumentReadingDetail.tsx — 문서 읽기 펼침 콘텐츠

데이터 부족 단계 — 정적 목업 콘텐츠(고정 샘플 값) + 애니메이션. 근로계약 도메인 일관.

**Files:**
- Create: `frontend/src/features/analyze/stages/DocumentReadingDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DocumentReadingDetail } from "../stages/DocumentReadingDetail";

describe("DocumentReadingDetail", () => {
  test("기술 배지와 안내 카피를 렌더", () => {
    const text = render(<DocumentReadingDetail />).container.textContent ?? "";
    expect(text).toContain("Upstage Document Parse");
    expect(text).toContain("페이지 레이아웃");
  });

  test("페이지 썸네일 3개 이상 + subtrail 항목", () => {
    const { container } = render(<DocumentReadingDetail />);
    expect(container.querySelectorAll("[data-testid='page-thumb']").length).toBeGreaterThanOrEqual(3);
    const text = container.textContent ?? "";
    expect(text).toContain("표·도장 구조 추출");
    expect(text).toContain("조항 경계 분할");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- DocumentReadingDetail`
Expected: FAIL — `Cannot find module '../stages/DocumentReadingDetail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/stages/DocumentReadingDetail.tsx`. 정적 목업 데이터는 컴포넌트 안 상수로. `_mockup-analyze-redesign-stages.html` 의 "문서 읽기" 섹션 참고:

```tsx
import { Subtrail } from "../Subtrail";

const PAGES: { lines: { w: string; table?: boolean }[]; running?: boolean }[] = [
  { lines: [{ w: "88%" }, { w: "100%", table: true }, { w: "66%" }, { w: "80%" }] },
  { lines: [{ w: "75%" }, { w: "92%" }, { w: "70%", table: true }, { w: "60%" }] },
  { lines: [{ w: "70%" }, { w: "48%" }], running: true },
];

export function DocumentReadingDetail() {
  return (
    <div data-testid="stage-detail-reading">
      <div className="text-[11px] text-ink-500 mb-3">
        페이지 레이아웃과 표·도장을 보존하며 문서를 읽는 중입니다.
        <span className="ml-1.5 text-ink-400">Upstage Document Parse</span>
      </div>
      <div className="flex gap-2 mb-3">
        {PAGES.map((p, i) => (
          <div
            key={i}
            data-testid="page-thumb"
            className="w-[62px] h-20 bg-white border border-ink-200 rounded-md p-1.5 flex flex-col gap-1"
          >
            {p.lines.map((ln, j) => (
              <div
                key={j}
                className={ln.table ? "bg-cta-700/30 rounded-sm h-2" : "bg-ink-200 rounded-sm h-[3px]"}
                style={{ width: ln.w }}
              />
            ))}
          </div>
        ))}
      </div>
      <Subtrail
        items={[
          { label: "페이지 레이아웃 인식", meta: "3 / 3", status: "done" },
          { label: "표·도장 구조 추출", meta: "표 2개 · 도장 1개", status: "done" },
          { label: "조항 경계 분할 중", meta: "12개 발견", status: "running" },
        ]}
      />
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- DocumentReadingDetail`
Expected: PASS (2 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` 스킬 invoke + `_mockup-analyze-redesign-stages.html` "문서 읽기" 참고. 페이지 썸네일 비율·간격, 실행 중 페이지의 강조(테두리/glow), subtrail 정렬을 목업과 맞춘다. spec-11 토큰만. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/stages/DocumentReadingDetail.tsx frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx
git commit -m "feat(analyze): 문서 읽기 펼침 콘텐츠 DocumentReadingDetail"
```

---

### Task 6: ExtractionDetail.tsx — 항목 추출·개인정보 보호 펼침 콘텐츠

PII 성격 필드는 마스킹 형태(`███`)로만, 비-PII 필드는 도메인상 그럴듯한 샘플 값.

**Files:**
- Create: `frontend/src/features/analyze/stages/ExtractionDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/ExtractionDetail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/ExtractionDetail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ExtractionDetail } from "../stages/ExtractionDetail";

describe("ExtractionDetail", () => {
  test("기술 배지와 PII 안내를 렌더", () => {
    const text = render(<ExtractionDetail />).container.textContent ?? "";
    expect(text).toContain("Upstage Information Extract");
    expect(text).toContain("개인정보");
  });

  test("필드 그리드 6칸 + PII 필드는 마스킹 표시", () => {
    const { container } = render(<ExtractionDetail />);
    expect(container.querySelectorAll("[data-testid='extract-field']")).toHaveLength(6);
    expect(container.querySelectorAll("[data-testid='masked-value']").length).toBeGreaterThan(0);
  });

  test("PII 보호 칩 — 이름·주소·연락처", () => {
    const text = render(<ExtractionDetail />).container.textContent ?? "";
    expect(text).toContain("이름");
    expect(text).toContain("주소");
    expect(text).toContain("연락처");
  });

  test("가짜 실명을 본문에 노출하지 않음 (마스킹만)", () => {
    const text = render(<ExtractionDetail />).container.textContent ?? "";
    // 사용자/근로자 칸은 ███ 로만 — 구체 가짜 이름 금지
    expect(text).not.toMatch(/홍길동|김철수/);
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- ExtractionDetail`
Expected: FAIL — `Cannot find module '../stages/ExtractionDetail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/stages/ExtractionDetail.tsx`. `_mockup-analyze-redesign-stages.html` "항목 추출" 참고:

```tsx
const FIELDS: { key: string; value: string; masked?: boolean }[] = [
  { key: "계약 종류", value: "표준근로계약" },
  { key: "근무 시작일", value: "2024-03-01" },
  { key: "월 급여", value: "2,400,000원" },
  { key: "사용자", value: "███", masked: true },
  { key: "근로자", value: "███", masked: true },
  { key: "근무 장소", value: "추출 중" },
];

const PII_CHIPS = ["이름 2", "주소 1", "연락처 2"];

export function ExtractionDetail() {
  return (
    <div data-testid="stage-detail-extracting">
      <div className="text-[11px] text-ink-500 mb-3">
        핵심 항목을 정형 데이터로 뽑고, 개인정보는 Upstage AI 에 보내기 전 가립니다.
        <span className="ml-1.5 text-ink-400">Upstage Information Extract</span>
      </div>
      <div className="grid grid-cols-3 gap-2 mb-3">
        {FIELDS.map((f) => (
          <div
            key={f.key}
            data-testid="extract-field"
            className="bg-paper border border-ink-200 rounded-md px-2.5 py-2"
          >
            <div className="text-[10px] text-ink-400">{f.key}</div>
            <div className="text-[11.5px] font-semibold text-ink-900">
              {f.masked ? (
                <span
                  data-testid="masked-value"
                  className="bg-red-50 text-risk-red rounded-sm px-1.5 tracking-widest"
                >
                  {f.value}
                </span>
              ) : (
                f.value
              )}
            </div>
          </div>
        ))}
      </div>
      <div className="bg-amber-50 border border-amber-100 rounded-lg px-3 py-2.5">
        <div className="text-[12px] font-semibold text-risk-amber">
          개인정보 5건을 가린 뒤 분석을 진행합니다
        </div>
        <p className="text-[11px] text-ink-700 mt-1 leading-relaxed">
          이름·주소·연락처는 분석 파이프라인과 Upstage AI 에 전달되기 전 마스킹되고, 리포트를
          만들 때 원래 값으로 복원됩니다.
        </p>
        <div className="flex gap-1.5 mt-2 flex-wrap">
          {PII_CHIPS.map((c) => (
            <span
              key={c}
              className="text-[10px] bg-white border border-amber-100 text-risk-amber rounded-sm px-2 py-0.5"
            >
              {c}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- ExtractionDetail`
Expected: PASS (4 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + 목업 "항목 추출" 참고. 필드 그리드 간격·마스킹 칩 스타일·PII 박스 톤을 맞춘다. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/stages/ExtractionDetail.tsx frontend/src/features/analyze/__tests__/ExtractionDetail.test.tsx
git commit -m "feat(analyze): 항목 추출 펼침 콘텐츠 ExtractionDetail"
```

---

### Task 7: ClassifyDetail.tsx — 조항 분류 펼침 콘텐츠

**Files:**
- Create: `frontend/src/features/analyze/stages/ClassifyDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/ClassifyDetail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/ClassifyDetail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ClassifyDetail } from "../stages/ClassifyDetail";

describe("ClassifyDetail", () => {
  test("안내 카피와 조항별 쟁점 태그를 렌더", () => {
    const { container } = render(<ClassifyDetail />);
    const text = container.textContent ?? "";
    expect(text).toContain("근로기준법");
    expect(container.querySelectorAll("[data-testid='clause-tag-row']").length).toBeGreaterThanOrEqual(4);
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- ClassifyDetail`
Expected: FAIL — `Cannot find module '../stages/ClassifyDetail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/stages/ClassifyDetail.tsx`. `_mockup-analyze-redesign-stages.html` "조항 분류" 참고:

```tsx
const ROWS: { clause: string; topic: string; state: "done" | "running" | "pending" }[] = [
  { clause: "제5조", topic: "근로시간·휴게", state: "done" },
  { clause: "제6조", topic: "임금", state: "done" },
  { clause: "제8조", topic: "위약금 예정", state: "done" },
  { clause: "제9조", topic: "수습기간 · 분류 중...", state: "running" },
  { clause: "제10조", topic: "대기", state: "pending" },
];

export function ClassifyDetail() {
  return (
    <div data-testid="stage-detail-classifying">
      <div className="text-[11px] text-ink-500 mb-3">
        각 조항을 근로기준법 쟁점별로 분류해 검토 대상을 정합니다.
        <span className="ml-1.5 text-ink-400">Solar Pro 3</span>
      </div>
      <div className="flex flex-col gap-1.5">
        {ROWS.map((r) => (
          <div
            key={r.clause}
            data-testid="clause-tag-row"
            className="flex items-center gap-2 text-[11.5px]"
          >
            <span className="w-11 text-ink-500 shrink-0">{r.clause}</span>
            <span
              className={
                r.state === "running"
                  ? "text-[10px] rounded-sm px-2 py-0.5 bg-cta-700/10 text-cta-700"
                  : r.state === "pending"
                    ? "text-[10px] rounded-sm px-2 py-0.5 bg-paper text-ink-400 border border-dashed border-ink-200"
                    : "text-[10px] rounded-sm px-2 py-0.5 bg-muted text-ink-700"
              }
            >
              {r.topic}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- ClassifyDetail`
Expected: PASS (1 test)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + 목업 "조항 분류" 참고. 태그 칩 스타일·정렬. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/stages/ClassifyDetail.tsx frontend/src/features/analyze/__tests__/ClassifyDetail.test.tsx
git commit -m "feat(analyze): 조항 분류 펼침 콘텐츠 ClassifyDetail"
```

---

### Task 8: RetrievalDetail.tsx — 근거 검색 펼침 콘텐츠

이 단계는 `progress` SSE 의 실시간 진행률(`itemsDone`/`itemsTotal`)을 받는다 — props 로 주입.

**Files:**
- Create: `frontend/src/features/analyze/stages/RetrievalDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/RetrievalDetail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/RetrievalDetail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { RetrievalDetail } from "../stages/RetrievalDetail";

describe("RetrievalDetail", () => {
  test("출처 칩과 진행률(실데이터)을 렌더", () => {
    const text = render(<RetrievalDetail itemsDone={7} itemsTotal={12} />).container.textContent ?? "";
    expect(text).toContain("표준계약서");
    expect(text).toContain("판례");
    expect(text).toContain("7");
    expect(text).toContain("12");
  });

  test("진행률 null 이면 fallback 카피", () => {
    const text = render(<RetrievalDetail itemsDone={null} itemsTotal={null} />).container.textContent ?? "";
    expect(text).toContain("근거 자료를 찾는 중");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- RetrievalDetail`
Expected: FAIL — `Cannot find module '../stages/RetrievalDetail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/stages/RetrievalDetail.tsx`:

```tsx
interface Props {
  itemsDone: number | null;
  itemsTotal: number | null;
}

const SOURCES = ["표준계약서", "판례", "업종 통계", "법령"];

export function RetrievalDetail({ itemsDone, itemsTotal }: Props) {
  const hasProgress = itemsTotal != null;
  return (
    <div data-testid="stage-detail-retrieving">
      <div className="text-[11px] text-ink-500 mb-3">
        각 조항에 맞는 표준조항·판례·업종 통계·법령을 검색해 모으는 중입니다.
        <span className="ml-1.5 text-ink-400">RAG · Chroma + BM25</span>
      </div>
      <div className="flex items-center gap-2 text-[11.5px] mb-3">
        <span className="flex-1 text-ink-700">
          {hasProgress ? "근거 자료 검색 중" : "근거 자료를 찾는 중"}
        </span>
        {hasProgress && (
          <span className="text-cta-700 font-semibold num-mono">
            {itemsDone ?? 0} / {itemsTotal}
          </span>
        )}
      </div>
      <div className="flex gap-1.5 flex-wrap">
        {SOURCES.map((s) => (
          <span
            key={s}
            className="text-[10px] bg-paper border border-ink-200 text-ink-700 rounded-sm px-2 py-1"
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- RetrievalDetail`
Expected: PASS (2 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + 목업 참고(`_mockup-analyze-redesign-final.html` 의 "근거 검색" 완료 칩 맥락도 함께). 출처 칩·진행률 줄·진행바 스타일. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/stages/RetrievalDetail.tsx frontend/src/features/analyze/__tests__/RetrievalDetail.test.tsx
git commit -m "feat(analyze): 근거 검색 펼침 콘텐츠 RetrievalDetail"
```

---

### Task 9: AssemblyDetail.tsx — 리포트 작성 펼침 콘텐츠

**Files:**
- Create: `frontend/src/features/analyze/stages/AssemblyDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/AssemblyDetail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/AssemblyDetail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AssemblyDetail } from "../stages/AssemblyDetail";

describe("AssemblyDetail", () => {
  test("기술 배지와 조립 서브트레일을 렌더", () => {
    const { container } = render(<AssemblyDetail />);
    const text = container.textContent ?? "";
    expect(text).toContain("Solar Pro 3");
    expect(text).toContain("위험도별 조항 정렬");
    expect(text).toContain("한국어 해설");
    expect(container.querySelectorAll("li")).toHaveLength(3);
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- AssemblyDetail`
Expected: FAIL — `Cannot find module '../stages/AssemblyDetail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/stages/AssemblyDetail.tsx`:

```tsx
import { Subtrail } from "../Subtrail";

export function AssemblyDetail() {
  return (
    <div data-testid="stage-detail-assembling">
      <div className="text-[11px] text-ink-500 mb-3">
        12개 조항의 검토 결과를 위험도순으로 묶고 한국어 해설을 답니다.
        <span className="ml-1.5 text-ink-400">Solar Pro 3</span>
      </div>
      <Subtrail
        items={[
          { label: "위험도별 조항 정렬", meta: "확인 필요 2", status: "done" },
          { label: "표준·판례·통계 비교 구성", status: "done" },
          { label: "한국어 해설 생성 중", meta: "9 / 12", status: "running" },
        ]}
      />
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- AssemblyDetail`
Expected: PASS (1 test)

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/features/analyze/stages/AssemblyDetail.tsx frontend/src/features/analyze/__tests__/AssemblyDetail.test.tsx
git commit -m "feat(analyze): 리포트 작성 펼침 콘텐츠 AssemblyDetail"
```

---

### Task 10: comparingView.ts — 대조 분석 뷰 모델 유도 (순수 함수)

`CellSlice[]` 를 완료/검토 중/대기로 가르고, 완료 조항의 판정 라벨, 에이전트 message body 에서 사람이 읽을 텍스트를 뽑는 순수 함수. presentation 과 분리해 단독 테스트 가능하게.

**Files:**
- Create: `frontend/src/features/analyze/comparingView.ts`
- Test: `frontend/src/features/analyze/__tests__/comparingView.test.ts`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/comparingView.test.ts`:

```ts
import { describe, expect, test } from "vitest";

import type { CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";
import { splitCells, readableAgentText, doneCellVerdictLabel } from "../comparingView";

function cell(over: Partial<CellSlice>): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "제8조",
    clause_ref: "",
    status: "running",
    agents: emptyAgentSlice(),
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
    ...over,
  };
}

describe("splitCells", () => {
  test("done / inflight(에이전트 활동 있음) / queued(전부 pending) 로 분리", () => {
    const done = cell({ cell_id: "d", status: "done" });
    const inflight = cell({
      cell_id: "i",
      agents: { ...emptyAgentSlice(), a: { status: "running", subtasks: [] } },
    });
    const queued = cell({ cell_id: "q" }); // 전부 pending
    const r = splitCells([done, inflight, queued]);
    expect(r.done.map((c) => c.cell_id)).toEqual(["d"]);
    expect(r.inflight.map((c) => c.cell_id)).toEqual(["i"]);
    expect(r.queued.map((c) => c.cell_id)).toEqual(["q"]);
  });
});

describe("readableAgentText", () => {
  test("summary/diff/rationale/recommendation 중 사람 텍스트만 추출", () => {
    expect(readableAgentText({ summary: "표준계약서엔 없음" })).toBe("표준계약서엔 없음");
    expect(readableAgentText({ rationale: "근거", recommendation: "확인 필요" })).toBe(
      "근거 권장: 확인 필요",
    );
  });

  test("알 수 없는 형태면 빈 문자열 — raw JSON 절대 노출 안 함", () => {
    expect(readableAgentText({ foo: 1, bar: [2, 3] })).toBe("");
    expect(readableAgentText(undefined)).toBe("");
  });
});

describe("doneCellVerdictLabel", () => {
  test("rewrite 없이 통과", () => {
    const c = cell({
      status: "done",
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    expect(doneCellVerdictLabel(c)).toBe("통과");
  });

  test("rewrite 후 통과", () => {
    const c = cell({
      status: "done",
      rewrite_attempts: 1,
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    expect(doneCellVerdictLabel(c)).toBe("재작성 1회 → 통과");
  });

  test("판정이 pass 가 아니면 검토 실패", () => {
    const c = cell({
      status: "done",
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "fail", flags: [] }],
    });
    expect(doneCellVerdictLabel(c)).toBe("검토 실패");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- comparingView`
Expected: FAIL — `Cannot find module '../comparingView'`

- [ ] **Step 3: 구현**

`frontend/src/features/analyze/comparingView.ts`:

```ts
import type { AgentId, AgentSlice, CellSlice } from "./agentState";

const AGENT_ORDER: AgentId[] = ["a", "b", "judge", "verifier"];

export interface SplitCells {
  done: CellSlice[];
  inflight: CellSlice[];
  queued: CellSlice[];
}

/** 에이전트 중 하나라도 pending 이 아니면 실제 검토 진행 중(inflight) */
function isInflight(cell: CellSlice): boolean {
  return AGENT_ORDER.some((id) => cell.agents[id].status !== "pending");
}

export function splitCells(cells: CellSlice[]): SplitCells {
  const done: CellSlice[] = [];
  const inflight: CellSlice[] = [];
  const queued: CellSlice[] = [];
  for (const c of cells) {
    if (c.status === "done") done.push(c);
    else if (isInflight(c)) inflight.push(c);
    else queued.push(c);
  }
  return { done, inflight, queued };
}

/** agent_message.body 에서 사람이 읽을 텍스트만. 알 수 없으면 빈 문자열 (raw JSON 금지) */
export function readableAgentText(body: Record<string, unknown> | undefined): string {
  if (!body) return "";
  const summary = typeof body.summary === "string" ? body.summary : "";
  const diff = typeof body.diff === "string" ? body.diff : "";
  const rationale = typeof body.rationale === "string" ? body.rationale : "";
  const reco = typeof body.recommendation === "string" ? body.recommendation : "";
  const main = summary || diff || rationale;
  if (main && reco) return `${main} 권장: ${reco}`;
  return main || reco;
}

/** 완료 조항의 판정 라벨 */
export function doneCellVerdictLabel(cell: CellSlice): string {
  const lastVerify = [...cell.loop_turns].reverse().find((t) => t.role === "verify");
  const passed = lastVerify?.verdict === "pass";
  if (!passed) return "검토 실패";
  if (cell.rewrite_attempts > 0) return `재작성 ${cell.rewrite_attempts}회 → 통과`;
  return "통과";
}

/** 에이전트 슬라이스의 표시용 텍스트 */
export function agentDisplayText(slice: AgentSlice): string {
  return readableAgentText(slice.message);
}

export { AGENT_ORDER };
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- comparingView`
Expected: PASS (6 tests)

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/features/analyze/comparingView.ts frontend/src/features/analyze/__tests__/comparingView.test.ts
git commit -m "feat(analyze): 대조 분석 뷰 모델 유도 comparingView"
```

---

### Task 11: ClauseTrace.tsx — 조항 하나의 4-에이전트 트레이스

검토 중인 조항 하나를 받아 4개 에이전트(기준 검토·사례 검토·종합 검토·표현 점검) 턴을 상태 아이콘 + 실제 한 줄 출력으로.

**Files:**
- Create: `frontend/src/features/analyze/ClauseTrace.tsx`
- Test: `frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { emptyAgentSlice, type CellSlice } from "../agentState";
import { ClauseTrace } from "../ClauseTrace";

function inflightCell(): CellSlice {
  const agents = emptyAgentSlice();
  agents.a = { status: "done", subtasks: [], duration_ms: 1200, message: { summary: "표준계약서엔 위약금 예정 조항이 없습니다" } };
  agents.b = { status: "running", subtasks: [] };
  return {
    cell_id: "c-8",
    cell_index: 7,
    title: "제8조 — 위약금 예정 조항",
    clause_ref: "",
    status: "running",
    agents,
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
  };
}

describe("ClauseTrace", () => {
  test("조항 제목과 4개 에이전트 행을 렌더", () => {
    const { container, getByTestId } = render(<ClauseTrace cell={inflightCell()} />);
    expect(getByTestId("clause-trace-c-8")).toBeInTheDocument();
    expect(container.querySelectorAll("[data-testid='agent-row']")).toHaveLength(4);
    const text = container.textContent ?? "";
    expect(text).toContain("제8조 — 위약금 예정 조항");
    expect(text).toContain("기준 검토");
    expect(text).toContain("표현 점검");
  });

  test("완료 에이전트의 실제 출력 텍스트를 렌더", () => {
    const text = render(<ClauseTrace cell={inflightCell()} />).container.textContent ?? "";
    expect(text).toContain("표준계약서엔 위약금 예정 조항이 없습니다");
  });

  test("raw JSON 을 노출하지 않음", () => {
    const cell = inflightCell();
    cell.agents.judge = { status: "done", subtasks: [], message: { unknown_field: { nested: 1 } } };
    const text = render(<ClauseTrace cell={cell} />).container.textContent ?? "";
    expect(text).not.toContain("unknown_field");
    expect(text).not.toContain("nested");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- ClauseTrace`
Expected: FAIL — `Cannot find module '../ClauseTrace'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/ClauseTrace.tsx`. `AGENT_LABEL` 은 기존 `i18n/agent-labels.ts` 에서:

```tsx
import { AGENT_LABEL } from "@/i18n/agent-labels";
import { cn } from "@/lib/utils";

import type { AgentId, CellSlice } from "./agentState";
import { AGENT_ORDER, agentDisplayText } from "./comparingView";

function AgentRow({ cell, id }: { cell: CellSlice; id: AgentId }) {
  const slice = cell.agents[id];
  const label = AGENT_LABEL[id];
  const text = agentDisplayText(slice);
  const running = slice.status === "running";
  return (
    <div data-testid="agent-row" className="flex gap-2 py-1 items-start">
      <span
        className={cn(
          "relative inline-flex items-center justify-center w-[15px] h-[15px] rounded-full shrink-0 mt-px text-[7.5px]",
          slice.status === "done" && "bg-riskBg-green text-risk-green",
          running && "bg-cta-700/15 text-cta-700 al-pulse-ring",
          slice.status === "pending" && "bg-muted text-ink-400",
          slice.status === "failed" && "bg-red-50 text-risk-red",
        )}
      >
        {slice.status === "done" ? "✓" : slice.status === "running" ? "●" : "○"}
      </span>
      <div className="min-w-0">
        <span className="text-[11px] font-semibold text-ink-900">{label.name}</span>
        {slice.duration_ms != null && (
          <span className="text-[9px] text-ink-400 ml-1.5 num-mono">
            +{(slice.duration_ms / 1000).toFixed(1)}s
          </span>
        )}
        {text && (
          <div className={cn("text-[11px] leading-snug", running ? "al-shimmer" : "text-ink-700")}>
            {text}
          </div>
        )}
      </div>
    </div>
  );
}

export function ClauseTrace({ cell }: { cell: CellSlice }) {
  return (
    <div
      data-testid={`clause-trace-${cell.cell_id}`}
      className="border border-ink-200 rounded-lg px-3 py-2.5 bg-white"
    >
      <div className="flex items-center justify-between mb-1.5">
        <span className="text-[12px] font-bold text-ink-900">{cell.title}</span>
        <span className="text-[9px] text-cta-700 bg-cta-700/10 rounded-sm px-1.5 py-0.5 font-semibold">
          검토 중
        </span>
      </div>
      {AGENT_ORDER.map((id) => (
        <AgentRow key={id} cell={cell} id={id} />
      ))}
    </div>
  );
}
```

> 상태 아이콘 글리프(✓/●/○)는 골격용. polish 스텝에서 `StageDot` 의 SVG 체크/도트 스타일과 통일한다.

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- ClauseTrace`
Expected: PASS (3 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + `_mockup-analyze-redesign-comparing.html` 의 "검토 중" 조항 카드 참고. 에이전트 행 아이콘을 `StageDot` 스타일과 통일, staggered reveal(`al-rise` + 인라인 `animationDelay`), 진행 중 행 shimmer 적용. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/ClauseTrace.tsx frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx
git commit -m "feat(analyze): 조항 4-에이전트 트레이스 ClauseTrace"
```

---

### Task 12: ComparingDetail.tsx — 대조 분석 펼침 카드 (3섹션)

완료 / 검토 중·N / 대기 3섹션. `cells=[]` (tier1_fake) 면 진행률만 표시하는 fallback.

**Files:**
- Create: `frontend/src/features/analyze/stages/ComparingDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { emptyAgentSlice, type CellSlice } from "../agentState";
import { ComparingDetail } from "../stages/ComparingDetail";

function cell(over: Partial<CellSlice>): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "제1조",
    clause_ref: "",
    status: "running",
    agents: emptyAgentSlice(),
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
    ...over,
  };
}

describe("ComparingDetail", () => {
  test("cells=[] 이면 fallback — 진행률만, 섹션 없음", () => {
    const { queryByTestId, container } = render(
      <ComparingDetail cells={[]} itemsDone={0} itemsTotal={12} />,
    );
    expect(queryByTestId("comparing-section-inflight")).toBeNull();
    expect(container.textContent).toContain("12");
  });

  test("완료/검토 중/대기 3섹션으로 분리 렌더", () => {
    const done = cell({ cell_id: "d", title: "제6조", status: "done",
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }] });
    const inflight = cell({ cell_id: "i", title: "제8조",
      agents: { ...emptyAgentSlice(), a: { status: "running", subtasks: [] } } });
    const queued = cell({ cell_id: "q", title: "제11조" });
    const { getByTestId } = render(
      <ComparingDetail cells={[done, inflight, queued]} itemsDone={1} itemsTotal={3} />,
    );
    expect(getByTestId("comparing-section-done")).toBeInTheDocument();
    expect(getByTestId("comparing-section-inflight")).toBeInTheDocument();
    expect(getByTestId("comparing-section-queued")).toBeInTheDocument();
    expect(getByTestId("clause-trace-i")).toBeInTheDocument();
  });

  test("완료 조항은 판정 배지와 함께", () => {
    const done = cell({ cell_id: "d", title: "제7조", status: "done", rewrite_attempts: 1,
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }] });
    const text = render(<ComparingDetail cells={[done]} itemsDone={1} itemsTotal={1} />)
      .container.textContent ?? "";
    expect(text).toContain("제7조");
    expect(text).toContain("재작성 1회 → 통과");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- ComparingDetail`
Expected: FAIL — `Cannot find module '../stages/ComparingDetail'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/stages/ComparingDetail.tsx`. `_mockup-analyze-redesign-comparing.html` 참고:

```tsx
import type { CellSlice } from "../agentState";
import { ClauseTrace } from "../ClauseTrace";
import { doneCellVerdictLabel, splitCells } from "../comparingView";

interface Props {
  cells: CellSlice[];
  itemsDone: number | null;
  itemsTotal: number | null;
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-[10px] uppercase tracking-wide text-ink-400 mt-3 mb-1.5">{children}</div>
  );
}

export function ComparingDetail({ cells, itemsDone, itemsTotal }: Props) {
  const total = itemsTotal ?? 0;
  const doneN = itemsDone ?? 0;

  const header = (
    <div className="flex items-baseline justify-between">
      <span className="text-[13px] font-bold text-ink-900">표준계약서·판례 대조</span>
      {itemsTotal != null && (
        <span className="text-[11.5px] text-cta-700 font-bold num-mono">
          {doneN} / {total} 조항{cells.length > 0 ? " · 동시 3" : ""}
        </span>
      )}
    </div>
  );

  // tier1_fake — cells 없음. 진행률만.
  if (cells.length === 0) {
    return (
      <div data-testid="stage-detail-comparing">
        {header}
        <div className="text-[11px] text-ink-500 mt-1">조항을 검토할 준비를 하는 중입니다.</div>
      </div>
    );
  }

  const { done, inflight, queued } = splitCells(cells);

  return (
    <div data-testid="stage-detail-comparing">
      {header}

      {done.length > 0 && (
        <div data-testid="comparing-section-done">
          <SectionLabel>완료</SectionLabel>
          {done.map((c) => (
            <div
              key={c.cell_id}
              className="flex items-center justify-between text-[11.5px] py-1.5 border-b border-ink-200/60 text-ink-700"
            >
              <span>{c.title}</span>
              <span className="text-[9.5px] font-bold text-risk-green bg-riskBg-green border border-emerald-100 rounded-sm px-2 py-0.5">
                {doneCellVerdictLabel(c)}
              </span>
            </div>
          ))}
        </div>
      )}

      {inflight.length > 0 && (
        <div data-testid="comparing-section-inflight">
          <SectionLabel>검토 중 · {inflight.length}</SectionLabel>
          <div className="flex flex-col gap-2">
            {inflight.map((c) => (
              <ClauseTrace key={c.cell_id} cell={c} />
            ))}
          </div>
        </div>
      )}

      {queued.length > 0 && (
        <div data-testid="comparing-section-queued">
          <SectionLabel>대기</SectionLabel>
          <div className="text-[11.5px] text-ink-400 py-1.5">
            {queued.map((c) => c.title).join(", ")} — {queued.length}개 조항 대기 중
          </div>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- ComparingDetail`
Expected: PASS (3 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + `_mockup-analyze-redesign-comparing.html` 참고. 진행바(sheen), 섹션 라벨·완료 행·판정 배지(pop-in `al-badgepop`) 스타일. 완료 목록이 길어질 때 최근 N개만 보이고 접기는 여기서 결정해 구현(예: 최근 4개 + "외 N개 완료" 한 줄). 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/stages/ComparingDetail.tsx frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx
git commit -m "feat(analyze): 대조 분석 펼침 카드 ComparingDetail — 3섹션"
```

---

### Task 13: StageRow.tsx — 단계 행 (레일 + 본문 + 디테일 라우팅)

한 단계 행. 좌측 레일(`StageDot` + 연결선) + 우측 본문. `active` 면 단계별 디테일 컴포넌트를 펼치고, `done` 이면 요약 칩, `pending` 이면 회색 단계명.

**Files:**
- Create: `frontend/src/features/analyze/StageRow.tsx`
- Test: `frontend/src/features/analyze/__tests__/StageRow.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/StageRow.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageRow } from "../StageRow";

const base = { itemsDone: null, itemsTotal: null, cells: [], isLast: false };

describe("StageRow", () => {
  test("done — 단계명 + 요약 칩, 디테일 없음", () => {
    const { container, queryByTestId } = render(
      <StageRow {...base} stage="reading" status="done" doneChip="3페이지 · 표 2개" />,
    );
    expect(container.textContent).toContain("문서 읽기");
    expect(container.textContent).toContain("3페이지 · 표 2개");
    expect(queryByTestId("stage-detail-reading")).toBeNull();
  });

  test("active — 단계명 + 펼침 디테일 컴포넌트", () => {
    const { getByTestId } = render(<StageRow {...base} stage="extracting" status="active" />);
    expect(getByTestId("stage-detail-extracting")).toBeInTheDocument();
  });

  test("active comparing — ComparingDetail 라우팅", () => {
    const { getByTestId } = render(<StageRow {...base} stage="comparing" status="active" />);
    expect(getByTestId("stage-detail-comparing")).toBeInTheDocument();
  });

  test("pending — 회색 단계명만, 디테일 없음", () => {
    const { container, queryByTestId } = render(
      <StageRow {...base} stage="assembling" status="pending" />,
    );
    expect(container.textContent).toContain("리포트 작성");
    expect(queryByTestId("stage-detail-assembling")).toBeNull();
  });

  test("data-testid 로 단계 식별", () => {
    const { getByTestId } = render(<StageRow {...base} stage="retrieving" status="active" />);
    expect(getByTestId("stage-row-retrieving")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- StageRow`
Expected: FAIL — `Cannot find module '../StageRow'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/StageRow.tsx`:

```tsx
import { cn } from "@/lib/utils";

import type { CellSlice } from "./agentState";
import { ANALYZE_STAGE_LABEL, type AnalyzeStage, type StageStatus } from "./analyze-stages";
import { StageDot } from "./StageDot";
import { AssemblyDetail } from "./stages/AssemblyDetail";
import { ClassifyDetail } from "./stages/ClassifyDetail";
import { ComparingDetail } from "./stages/ComparingDetail";
import { DocumentReadingDetail } from "./stages/DocumentReadingDetail";
import { ExtractionDetail } from "./stages/ExtractionDetail";
import { RetrievalDetail } from "./stages/RetrievalDetail";

interface Props {
  stage: AnalyzeStage;
  status: StageStatus;
  itemsDone: number | null;
  itemsTotal: number | null;
  cells: CellSlice[];
  doneChip?: string;
  isLast: boolean;
}

function StageDetail({ stage, itemsDone, itemsTotal, cells }: Props) {
  switch (stage) {
    case "reading":
      return <DocumentReadingDetail />;
    case "extracting":
      return <ExtractionDetail />;
    case "classifying":
      return <ClassifyDetail />;
    case "retrieving":
      return <RetrievalDetail itemsDone={itemsDone} itemsTotal={itemsTotal} />;
    case "comparing":
      return <ComparingDetail cells={cells} itemsDone={itemsDone} itemsTotal={itemsTotal} />;
    case "assembling":
      return <AssemblyDetail />;
  }
}

export function StageRow(props: Props) {
  const { stage, status, doneChip, isLast } = props;
  const label = ANALYZE_STAGE_LABEL[stage];
  return (
    <div data-testid={`stage-row-${stage}`} className="flex gap-3">
      <div className="flex flex-col items-center pt-0.5">
        <StageDot status={status} />
        {!isLast && (
          <div
            className={cn("w-px flex-1 my-1 min-h-3.5", status === "done" ? "bg-risk-green" : "bg-ink-200")}
          />
        )}
      </div>
      <div className="flex-1 pb-3">
        <div className="flex items-center gap-2.5 min-h-[21px]">
          <span
            className={cn(
              "text-[14.5px]",
              status === "active" && "font-semibold text-cta-700",
              status === "done" && "font-semibold text-ink-900",
              status === "pending" && "font-medium text-ink-400",
            )}
          >
            {label}
          </span>
          {status === "done" && doneChip && (
            <span className="text-[11px] text-ink-700 bg-muted rounded-md px-2 py-0.5">
              {doneChip}
            </span>
          )}
        </div>
        {status === "active" && (
          <div className="mt-3 bg-white border border-ink-200 rounded-lg p-4 shadow-card al-breathe">
            <StageDetail {...props} />
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- StageRow`
Expected: PASS (5 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + `_mockup-analyze-redesign-final.html` 참고. 레일 연결선·요약 칩·펼침 카드 spacing, `al-breathe` glow 적용. 단계 전환 안무(`_mockup-analyze-redesign-transition.html` 의 B 컬럼 — 체크 draw·칩 pop·레일 채워짐)는 polish 스텝에서 구현: `status` 가 바뀔 때 `StageDot` 에 `drawCheck`, 칩에 pop, 연결선에 채워지는 트랜지션. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/StageRow.tsx frontend/src/features/analyze/__tests__/StageRow.test.tsx
git commit -m "feat(analyze): 단계 행 StageRow — 레일·요약 칩·펼침 디테일 라우팅"
```

---

### Task 14: StageList.tsx — 세로 스텝 리스트 컨테이너

헤더 + 6개 `StageRow`. `StageConveyor` 와 *동일한 props 인터페이스*(`stage`/`itemsDone`/`itemsTotal`/`cells`)라 Task 15 의 `AnalyzePage` 재배선이 단순 컴포넌트 스왑이 된다.

**Files:**
- Create: `frontend/src/features/analyze/StageList.tsx`
- Test: `frontend/src/features/analyze/__tests__/StageList.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/analyze/__tests__/StageList.test.tsx`:

```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { CellSlice } from "../agentState";
import { StageList } from "../StageList";

const base = { itemsDone: null, itemsTotal: null, cells: [] as CellSlice[] };

describe("StageList", () => {
  test("6개 단계 행을 모두 렌더", () => {
    const { container } = render(<StageList {...base} stage="parsing" />);
    expect(container.querySelectorAll("[data-testid^='stage-row-']")).toHaveLength(6);
  });

  test("parsing → reading 행만 active(펼침), 나머지는 펼침 없음", () => {
    const { getByTestId, queryByTestId } = render(<StageList {...base} stage="parsing" />);
    expect(getByTestId("stage-detail-reading")).toBeInTheDocument();
    expect(queryByTestId("stage-detail-extracting")).toBeNull();
  });

  test("retrieving → retrieving 행 active, RetrievalDetail 렌더", () => {
    const { getByTestId } = render(
      <StageList {...base} stage="retrieving" itemsDone={3} itemsTotal={12} />,
    );
    expect(getByTestId("stage-detail-retrieving")).toBeInTheDocument();
  });

  test("comparing → ComparingDetail 에 cells 전달", () => {
    const cells: CellSlice[] = [];
    const { getByTestId } = render(<StageList {...base} stage="comparing" cells={cells} />);
    expect(getByTestId("stage-detail-comparing")).toBeInTheDocument();
  });

  test("data-testid stage-list 컨테이너", () => {
    const { getByTestId } = render(<StageList {...base} stage="parsing" />);
    expect(getByTestId("stage-list")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- StageList`
Expected: FAIL — `Cannot find module '../StageList'`

- [ ] **Step 3: 구조 골격 구현**

`frontend/src/features/analyze/StageList.tsx`. 완료 칩 텍스트는 단계별 상수:

```tsx
import type { CellSlice } from "./agentState";
import { ANALYZE_STAGE_ORDER, type AnalyzeStage, stageStatus } from "./analyze-stages";
import { StageRow } from "./StageRow";
import type { JobStage } from "./state";

interface Props {
  stage: JobStage;
  itemsDone: number | null;
  itemsTotal: number | null;
  cells: CellSlice[];
}

const DONE_CHIP: Record<AnalyzeStage, string> = {
  reading: "3페이지 · 표 2개 · 도장 1개",
  extracting: "핵심 항목 6개 · 개인정보 5건 보호",
  classifying: "12개 조항 분류",
  retrieving: "조항별 근거 매칭 완료",
  comparing: "12개 조항 검토 완료",
  assembling: "",
};

export function StageList({ stage, itemsDone, itemsTotal, cells }: Props) {
  return (
    <div data-testid="stage-list" className="flex flex-col">
      {ANALYZE_STAGE_ORDER.map((s, i) => {
        const status = stageStatus(s, stage);
        return (
          <StageRow
            key={s}
            stage={s}
            status={status}
            itemsDone={itemsDone}
            itemsTotal={itemsTotal}
            cells={cells}
            doneChip={DONE_CHIP[s] || undefined}
            isLast={i === ANALYZE_STAGE_ORDER.length - 1}
          />
        );
      })}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- StageList`
Expected: PASS (5 tests)

- [ ] **Step 5: 시각 polish**

`frontend-design` invoke + `_mockup-analyze-redesign-final.html` 전체 참고. 행 간 spacing, 전체 리듬. 테스트 통과 유지.

- [ ] **Step 6: 커밋**

```bash
git add frontend/src/features/analyze/StageList.tsx frontend/src/features/analyze/__tests__/StageList.test.tsx
git commit -m "feat(analyze): 세로 스텝 리스트 컨테이너 StageList"
```

---

## Phase B — 배선 + 폐기 정리

### Task 15: AnalyzePage 재배선 + AnalyzePage.test.tsx 재작성

`StageConveyor` 를 `StageList` 로 스왑. props 인터페이스가 같으므로 import + JSX 태그명만 교체. 헤더(`PageHead`)는 유지하되 `.eyebrow`/`.cancel-btn`/`.liveblip` 클래스는 Task 17 에서 제거되므로 spec-11 토큰 기반 Tailwind 로 인라인 교체.

**Files:**
- Modify: `frontend/src/features/analyze/AnalyzePage.tsx`
- Modify: `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx`

- [ ] **Step 1: AnalyzePage.test.tsx 재작성 — StageList 목 + testid 교체**

`frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx` 의 변경점:
- 7-9행의 `vi.mock("../StageConveyor", ...)` 를 `vi.mock("../StageList", () => ({ StageList: () => <div data-testid="stage-list" /> }))` 로 교체.
- `streaming state renders the stage conveyor` 테스트명을 `streaming state renders the stage list` 로, `getByTestId("stage-conveyor")` 를 `getByTestId("stage-list")` 로.
- `tier1_fake 상태에서 stage conveyor 렌더` → `tier1_fake 상태에서 stage list 렌더`, testid 동일 교체.
- `cancel_requested 단계에서 stage conveyor 렌더` → `cancel_requested 단계에서 stage list 렌더`, testid 동일 교체.
- 나머지 테스트(page-head/cancel-button/cancelled/failed/gone/opt-in)는 그대로.

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd frontend && pnpm test -- AnalyzePage`
Expected: FAIL — `AnalyzePage` 가 아직 `StageConveyor` 를 import 하므로 `stage-list` testid 없음

- [ ] **Step 3: AnalyzePage.tsx 재배선**

`frontend/src/features/analyze/AnalyzePage.tsx`:
- `import { StageConveyor } from "./StageConveyor";` → `import { StageList } from "./StageList";`
- `<StageConveyor ... />` 3곳(tier1_fake / streaming / cancel_requested case) → `<StageList ... />`. props 동일.
- `PageHead` 의 `className="eyebrow ..."` → `className="text-[11px] uppercase tracking-wide text-ink-500 flex items-center gap-2.5 mb-2"`, `className="... liveblip"` 의 `liveblip` → `al-pulse-ring` 적용한 작은 도트로(또는 단순 `bg-cta-700` 도트), `className="cancel-btn"` → `className="text-[12px] text-ink-500 border border-ink-200 bg-white rounded-md px-3.5 py-2 hover:text-risk-red hover:border-red-100 hover:bg-red-50 disabled:opacity-50"`.

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd frontend && pnpm test -- AnalyzePage`
Expected: PASS (전체 AnalyzePage 테스트)

- [ ] **Step 5: 타입체크 — StageConveyor 미사용 확인**

Run: `cd frontend && pnpm typecheck`
Expected: PASS (AnalyzePage 가 더 이상 StageConveyor 를 참조하지 않음. StageConveyor 파일 자체는 아직 존재하므로 OK)

- [ ] **Step 6: 시각 polish**

`frontend-design` invoke + `_mockup-analyze-redesign-final.html` 의 헤더 부분 참고. eyebrow·liveblip 도트·파일명 h1·취소 버튼. 테스트 통과 유지.

- [ ] **Step 7: 커밋**

```bash
git add frontend/src/features/analyze/AnalyzePage.tsx frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx
git commit -m "feat(analyze): AnalyzePage 를 StageList 로 재배선"
```

---

### Task 16: 폐기 컴포넌트·테스트 삭제 + stage-labels.ts 정리

이제 `StageList` 가 배선됐으므로 옛 UI 컴포넌트는 아무도 import 하지 않는다. 삭제.

**Files:**
- Delete: `frontend/src/features/analyze/StageConveyor.tsx`
- Delete: `frontend/src/features/analyze/LoopTopology.tsx`
- Delete: `frontend/src/features/analyze/LoopConversation.tsx`
- Delete: `frontend/src/features/analyze/ClauseLoopDetail.tsx`
- Delete: `frontend/src/features/analyze/ClauseList.tsx`
- Delete: `frontend/src/features/analyze/slots/` (디렉토리 전체 — DocumentReadingSlot/ExtractionSlot/EvidenceMatchingSlot/ComparingSlot/ReportAssemblySlot)
- Delete: `frontend/src/features/analyze/__tests__/StageConveyor.test.tsx`
- Delete: `frontend/src/features/analyze/__tests__/stageSlots.test.tsx`
- Delete: `frontend/src/features/analyze/__tests__/LoopTopology.test.tsx`
- Delete: `frontend/src/features/analyze/__tests__/LoopConversation.test.tsx`
- Delete: `frontend/src/features/analyze/__tests__/ClauseLoopDetail.test.tsx`
- Delete: `frontend/src/features/analyze/__tests__/ClauseList.test.tsx`
- Delete: `frontend/src/features/analyze/__tests__/ComparingSlot.test.tsx`
- Modify: `frontend/src/i18n/stage-labels.ts`

- [ ] **Step 1: 폐기 파일 삭제**

```bash
cd frontend
git rm src/features/analyze/StageConveyor.tsx \
  src/features/analyze/LoopTopology.tsx \
  src/features/analyze/LoopConversation.tsx \
  src/features/analyze/ClauseLoopDetail.tsx \
  src/features/analyze/ClauseList.tsx \
  src/features/analyze/__tests__/StageConveyor.test.tsx \
  src/features/analyze/__tests__/stageSlots.test.tsx \
  src/features/analyze/__tests__/LoopTopology.test.tsx \
  src/features/analyze/__tests__/LoopConversation.test.tsx \
  src/features/analyze/__tests__/ClauseLoopDetail.test.tsx \
  src/features/analyze/__tests__/ClauseList.test.tsx \
  src/features/analyze/__tests__/ComparingSlot.test.tsx
git rm -r src/features/analyze/slots
```

- [ ] **Step 2: stage-labels.ts 정리 — DISPLAY_STAGE_* 제거, STAGE_LABEL_FALLBACK 유지**

`frontend/src/i18n/stage-labels.ts` 에서 `DisplayStage` 타입, `DISPLAY_STAGE_LABEL`, `DISPLAY_STAGE_ORDER`, `toDisplayStage` 를 삭제한다. `STAGE_LABEL_FALLBACK` 만 남긴다 (`useTierOneFakeStream.ts` 가 이걸 import 함). 최종 파일:

```ts
import type { JobStage } from "@/features/analyze/state";

export const STAGE_LABEL_FALLBACK: Record<JobStage, string> = {
  queued: "분석 요청 접수",
  format_conversion: "문서 형식 변환 중",
  validate_post_conversion: "변환 무결성 검증 중",
  parsing: "표·조항 구조 인식 중",
  extracting: "근로 조건 항목 추출 중",
  classifying: "조항 토픽 분류 중",
  retrieving: "표준조항·판례·업종 통계 매칭 중",
  comparing: "표준·판례 대비 차이 해석 중",
  assembling: "분석 리포트 정리 중",
  done: "분석 완료",
};
```

- [ ] **Step 3: 잔존 참조 없음 확인**

Run: `cd frontend && grep -rn "StageConveyor\|LoopTopology\|LoopConversation\|ClauseLoopDetail\|ClauseList\|DISPLAY_STAGE\|toDisplayStage\|/slots/" src/`
Expected: 출력 없음 (참조 0)

- [ ] **Step 4: 타입체크·테스트·빌드 green 확인**

Run: `cd frontend && pnpm typecheck && pnpm test && pnpm build`
Expected: 전부 PASS. 남은 테스트 = 상태 레이어(agentState/reducer/sseMapper/useAnalyze/useTierOneFakeStream/useOptInGuard/OptInModal) + 새 컴포넌트 + AnalyzePage.

- [ ] **Step 5: 커밋**

```bash
git add -A
git commit -m "chore(analyze): 폐기 컨베이어·slot·loop 컴포넌트 + 테스트 제거"
```

---

### Task 17: globals.css 폐기 토큰 제거

옛 analyze UI 가 쓰던 CSS 클래스를 제거한다. Task 2 에서 추가한 `al-*` 애니메이션은 유지.

**Files:**
- Modify: `frontend/src/globals.css`

- [ ] **Step 1: 폐기 클래스 블록 제거**

`frontend/src/globals.css` 에서 다음 클래스/keyframe 블록을 모두 삭제한다(대략 196~620행 사이, Task 2 에서 추가한 `al-*` 블록은 제외):
- `topology` / `topology-head` / `topology-meta` 및 관련 `.topo-svg`·`.node`·`.edge` 류
- `@keyframes deluxe-enter` / `.deluxe-enter` / `.deluxe` / `.deluxe-foot`
- `@keyframes liveblip` / `.liveblip`
- `@keyframes bubble-halo` / `.avatar-wrap` / `.avatar-halo` / `.avatar`
- `.bubble` / `.bubble-head` / `.bubble-name` / `.bubble-role` / `.bubble-ts` / `.bubble-body` / `.bubble-check` / `.msg-row` / `.loop-tag*` / `.loop-verdict*` / `.loop-improve-divider` / `.typing-dots`
- `.subtrail` 및 하위(`.subtrail li`·`.ico`·`.sub-label`·`.miniprog`)
- `.eyebrow` / `.cancel-btn`
- `.conveyor*` / `.slot*` / `.stage-card*` / `.pages*` / `.fields*` / `.src-pills*` / `.pii-box*` / `.md-bar` / `.md-list*` / `.md-detail` / `.md-li*` / `.flag`

`grep -n` 으로 각 클래스의 시작·끝 줄을 확인하며 정확히 제거한다. 애매하면 클래스명으로 `grep -rn "<class>" src/` 해서 잔존 사용처가 없음을 먼저 확인.

- [ ] **Step 2: 잔존 참조 없음 확인**

Run: `cd frontend && grep -rnE "className=.*(conveyor|stage-card|topology|bubble|subtrail|md-bar|md-list|md-li|md-detail|deluxe|avatar-wrap|liveblip|cancel-btn| eyebrow|pii-box|src-pill|\bpages\b|\bfields\b)" src/`
Expected: 출력 없음

- [ ] **Step 3: 빌드·테스트 green 확인**

Run: `cd frontend && pnpm build && pnpm test`
Expected: 전부 PASS

- [ ] **Step 4: 커밋**

```bash
git add frontend/src/globals.css
git commit -m "chore(analyze): globals.css 폐기 컨베이어·loop 토큰 제거"
```

---

### Task 18: 최종 검증 + 수동 시각 확인

**Files:** 없음 (검증만)

- [ ] **Step 1: 전체 게이트**

Run: `cd frontend && pnpm typecheck && pnpm lint && pnpm test && pnpm build`
Expected: 4개 전부 PASS

- [ ] **Step 2: dev 서버 기동 + 수동 시각 확인**

```bash
cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 &
cd frontend && pnpm dev
```

브라우저에서 분석을 한 번 돌려(또는 캐시 히트 tier1_fake 경로로) 확인:
- 6단계가 세로로 배열되고, 완료 단계가 요약 칩으로 접히는지.
- 진행 중 단계만 펼쳐지고, `대조 분석` 단계에서 완료/검토 중/대기 3섹션이 나오는지.
- 단계 전환 시 순차 베이턴 안무(체크 draw → 칩 → 레일 채워짐 → 다음 열림)가 도는지.
- `agent_message` 의 raw JSON 이 화면에 노출되지 않는지.
- comparing 에서 검토 중 조항이 동시 최대 3개 펼쳐지는지.

- [ ] **Step 3: reduced-motion 수동 확인**

OS 의 "동작 줄이기"(reduce motion)를 켜고 분석 화면을 다시 본다 — `al-*` 애니메이션이 멈추고 상태 전이만 즉시 반영되는지 확인(spec-11 §4.4 의 globals.css `prefers-reduced-motion` 가드가 자동 적용).

- [ ] **Step 4: 최종 커밋 (필요 시)**

수동 확인 중 발견한 자잘한 수정이 있으면 커밋. 없으면 이 task 는 커밋 없이 완료.

---

## Self-Review

**Spec coverage (스펙 § → task):**
- §3 세로 스텝 리스트 컨테이너 → Task 14 (StageList) + Task 13 (StageRow) + Task 15 (AnalyzePage 배선)
- §4 6단계 매핑, classifying/retrieving 분리 → Task 1 (analyze-stages) + Task 16 Step 2 (stage-labels 정리)
- §5 데이터 부족 4단계 콘텐츠 (A+B, PII 마스킹) → Task 5/6/7/9 (+ §5.4 근거 검색 실데이터 = Task 8)
- §6 대조 분석 B 패턴 3섹션 + 병렬 3 + tier1 fallback → Task 10 (comparingView) + Task 11 (ClauseTrace) + Task 12 (ComparingDetail)
- §7 애니메이션 "더 세게" + 순차 베이턴 + reduced-motion → Task 2 (keyframes) + 각 task polish 스텝 + Task 13 Step 5 (전환 안무) + Task 18 Step 3 (reduced-motion 확인)
- §8 시각 토큰, 도트안 2 → Task 3 (StageDot) + 모든 컴포넌트가 spec-11 토큰 사용
- §9 폐기/신규/유지 컴포넌트 → Task 16 (폐기) + Task 1~14 (신규) + 상태 레이어 미변경(전 task)
- §9 streaming 외 상태 유지 → Task 15 (AnalyzePage 의 그 외 분기 미변경, 테스트로 확인)
- §10 데이터 출처 (실데이터 vs 목업) → Task 8/10/11/12 (실데이터) + Task 5/6/7/9 (목업)
- §11 테스트 → 각 task 의 TDD 스텝 + Task 18 (최종 게이트 + 수동 확인)

**Placeholder scan:** presentational 컴포넌트의 "구현" 스텝은 완전한 골격 코드를 제시하고, "polish" 스텝은 `frontend-design` 스킬 + 구체적 목업 파일을 가리킨다 — 모호한 "적절히 처리" 없음. 로직(analyze-stages·comparingView)과 테스트는 전부 완전한 코드.

**Type consistency:** `AnalyzeStage`/`StageStatus`(Task 1) 가 StageRow·StageList 에서 일관 사용. `CellSlice`/`AgentSlice`/`AgentId`(기존 agentState.ts) 가 comparingView·ClauseTrace·ComparingDetail 에서 일관. `StageList` props = `StageConveyor` props 와 동일(`stage`/`itemsDone`/`itemsTotal`/`cells`) → Task 15 스왑이 단순. `splitCells`/`readableAgentText`/`doneCellVerdictLabel`/`agentDisplayText`/`AGENT_ORDER`(Task 10) 가 Task 11·12 에서 동일 시그니처로 사용.
