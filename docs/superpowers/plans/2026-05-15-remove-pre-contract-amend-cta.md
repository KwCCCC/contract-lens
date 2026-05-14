# 계약 전 "조항 수정 요청서" 기능 제거 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 리포트 하단 `AdminCTAPanel`에서 계약 전(서명 전) 분기를 통째로 제거하고, 계약 후 처리 전용 단일 패널로 축소한다.

**Architecture:** `scenarios.ts`의 `Branch` 추상화와 pre 시나리오 3개를 삭제해 데이터 계층을 계약 후 2개 시나리오로 축소한다. `AdminCTAPanel.tsx`는 branch state와 전/후 토글 바를 제거하고 정적 헤더로 교체한다. 시그니처 변경이 두 소스 파일에 동시에 파급되므로 한 태스크에서 원자적으로 처리한다.

**Tech Stack:** React, TypeScript, Vitest, Testing Library, pnpm

---

## File Structure

- `frontend/src/features/admin-actions/scenarios.ts` — 시나리오 카탈로그·헬퍼. `Branch` 타입과 pre 시나리오 제거, 함수 시그니처에서 `branch` 파라미터 제거.
- `frontend/src/features/admin-actions/AdminCTAPanel.tsx` — CTA 패널 컴포넌트. branch state·전후 토글 바·"계약 전 처리 보기" 버튼 제거, 정적 헤더로 교체.
- `frontend/src/features/admin-actions/__tests__/scenarios.test.ts` — 새 시그니처 기준 재작성.
- `frontend/src/features/admin-actions/__tests__/AdminCTAPanel.test.tsx` — pre 분기·토글 테스트 제거, 계약 후 단일 렌더 검증으로 교체.
- `frontend/src/features/admin-actions/dimensions.ts` — 변경 없음 (참고용).
- `frontend/src/features/report/ReportLayout.tsx` — 변경 없음. `<AdminCTAPanel report={report} />` 호출부 그대로.

---

## Task 1: 계약 전 분기 제거 + 계약 후 전용 패널로 축소

`scenarios.ts`의 시그니처 변경이 `AdminCTAPanel.tsx`로 즉시 파급되므로 4개 파일을 한 태스크에서 처리한다. 테스트 2개를 먼저 새 기대값으로 갱신해 빨갛게 만든 뒤, 소스 2개를 고쳐 통과시킨다.

**Files:**
- Modify: `frontend/src/features/admin-actions/scenarios.ts`
- Modify: `frontend/src/features/admin-actions/AdminCTAPanel.tsx`
- Test: `frontend/src/features/admin-actions/__tests__/scenarios.test.ts`
- Test: `frontend/src/features/admin-actions/__tests__/AdminCTAPanel.test.tsx`

모든 명령은 `frontend/` 디렉토리에서 실행한다.

- [ ] **Step 1: `scenarios.test.ts`를 새 기대값으로 교체**

파일 전체를 아래로 덮어쓴다.

```ts
import { describe, expect, test } from "vitest";

import {
  SCENARIOS,
  browseScenarios,
  recommendedContent,
  recommendedScenario,
} from "../scenarios";

describe("SCENARIOS catalog", () => {
  test("2 시나리오 — 계약 후 전용", () => {
    expect(SCENARIOS).toHaveLength(2);
    expect(SCENARIOS.map((s) => s.id)).toEqual([
      "post-void",
      "post-renegotiate",
    ]);
  });

  test("추천 시나리오 1개", () => {
    expect(SCENARIOS.filter((s) => s.recommended)).toHaveLength(1);
  });
});

describe("recommendedScenario", () => {
  test("post-void (9,900원)", () => {
    const s = recommendedScenario();
    expect(s.id).toBe("post-void");
    expect(s.price).toBe(9900);
  });
});

describe("browseScenarios", () => {
  test("추천 제외 1개 (재협상)", () => {
    expect(browseScenarios().map((s) => s.id)).toEqual(["post-renegotiate"]);
  });
});

describe("recommendedContent", () => {
  test("riskCount 가 eyebrow·checklist 에 치환", () => {
    const c = recommendedContent(2);
    expect(c.price).toBe(9900);
    expect(c.eyebrow).toContain("2건");
    expect(c.h3).toBe("시정 요구 내용증명 만들기");
    expect(c.checklist).toHaveLength(3);
    expect(c.checklist[0]).toContain("2건");
  });
});
```

- [ ] **Step 2: `AdminCTAPanel.test.tsx`의 describe 블록을 새 기대값으로 교체**

파일 상단의 import·헬퍼(`emptyComparisons`, `clause`, `baseReport`)는 그대로 두고, `describe("AdminCTAPanel", ...)` 블록(48번째 줄부터 파일 끝까지)을 아래로 교체한다.

```tsx
describe("AdminCTAPanel", () => {
  test("renders when non-green 조항 >= 1", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(screen.getByTestId("admin-cta-panel")).toBeInTheDocument();
  });

  test("returns null when 모든 조항 green", () => {
    const { container } = render(
      <AdminCTAPanel report={baseReport({ clauses: [clause("green")] })} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  test("returns null when clauses empty", () => {
    const { container } = render(
      <AdminCTAPanel report={baseReport({ clauses: [] })} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  test("계약 후 처리 — 시정 요구 내용증명 + 9,900원", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(screen.getByText("시정 요구 내용증명 만들기")).toBeInTheDocument();
    expect(screen.getByTestId("admin-cta-price").textContent).toContain(
      "9,900",
    );
  });

  test("위험 N건 카운트가 eyebrow 에 표시", () => {
    const report = baseReport({
      clauses: [clause("red"), clause("amber"), clause("green")],
    });
    render(<AdminCTAPanel report={report} />);
    expect(screen.getByText(/위험 조항 2건/)).toBeInTheDocument();
  });

  test("메인 CTA 는 준비 중 — disabled", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(
      screen.getByRole("button", { name: /빈칸 채우고 문서 받기/ }),
    ).toBeDisabled();
  });

  test("전/후 토글 버튼이 더 이상 렌더되지 않음", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(
      screen.queryByRole("button", { name: /계약 전/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /계약 후/ }),
    ).not.toBeInTheDocument();
  });
});
```

- [ ] **Step 3: 테스트 실행 — 실패 확인**

Run: `pnpm test src/features/admin-actions`
Expected: FAIL. `scenarios.test.ts`는 `recommendedScenario`/`browseScenarios`/`recommendedContent`가 아직 `branch` 인자를 요구해 타입·런타임 에러. `AdminCTAPanel.test.tsx`의 "전/후 토글 버튼이 더 이상 렌더되지 않음"은 기존 토글 버튼이 잡혀 실패.

- [ ] **Step 4: `scenarios.ts`를 계약 후 전용으로 교체**

파일 전체를 아래로 덮어쓴다.

```ts
export type ScenarioMeta = {
  id: string;
  name: string;
  docName: string;
  price: number | null;
  recommended: boolean;
  browseLabel: string;
};

export const SCENARIOS: ScenarioMeta[] = [
  {
    id: "post-void",
    name: "조항 무효 주장",
    docName: "시정 요구 내용증명",
    price: 9900,
    recommended: true,
    browseLabel: "시정 요구 내용증명 (9,900원)",
  },
  {
    id: "post-renegotiate",
    name: "재협상",
    docName: "변경 합의서 / 부속합의서",
    price: 9900,
    recommended: false,
    browseLabel: "변경 합의서 · 부속합의서 (9,900원)",
  },
];

export function recommendedScenario(): ScenarioMeta {
  const found = SCENARIOS.find((s) => s.recommended);
  if (!found) {
    throw new Error("no recommended scenario");
  }
  return found;
}

export function browseScenarios(): ScenarioMeta[] {
  return SCENARIOS.filter((s) => !s.recommended);
}

export type RecommendedContent = {
  price: number;
  eyebrow: string;
  h3: string;
  intro: string;
  checklist: [string, string, string];
};

export function recommendedContent(riskCount: number): RecommendedContent {
  const price = recommendedScenario().price ?? 0;
  return {
    price,
    eyebrow: `위험 조항 ${riskCount}건의 시정을 요구한다면`,
    h3: "시정 요구 내용증명 만들기",
    intro:
      "이미 서명한 계약의 무효 의심 조항에 대해, 회사에 공식적으로 시정을 요구하는 내용증명입니다.",
    checklist: [
      `위험 ${riskCount}건이 빈칸에 미리 채워진 내용증명 초안`,
      "내가 빈칸을 채우면 표준 양식으로 자동 정리",
      "완성본 .hwp / .pdf 다운로드",
    ],
  };
}
```

- [ ] **Step 5: `AdminCTAPanel.tsx`를 branch 제거 + 정적 헤더로 교체**

파일 전체를 아래로 덮어쓴다. `useState` import와 `Branch` import가 사라지고, 전/후 토글 바가 정적 헤더로, browse 행의 otherBranch 버튼이 제거된다.

```tsx
import { Check } from "lucide-react";

import type { components } from "@/api/openapi";

import { countContractRisks, hasContractRisk } from "./dimensions";
import { browseScenarios, recommendedContent } from "./scenarios";

type Props = {
  report: components["schemas"]["ReportResponse"];
};

const NOISE_BG =
  "radial-gradient(rgba(255,255,255,0.018) 1px, transparent 1px) 0 0 / 6px 6px, #15203A";
const AMBER_600 = "#D97706";

export function AdminCTAPanel({ report }: Props) {
  if (!hasContractRisk(report)) return null;

  const count = countContractRisks(report);
  const content = recommendedContent(count);
  const others = browseScenarios();

  return (
    <div
      data-testid="admin-cta-panel"
      className="mt-8 rounded-[14px] overflow-hidden border border-slate-200 bg-white shadow-[0_1px_0_rgba(15,23,42,0.04),_0_8px_24px_-16px_rgba(15,23,42,0.16)]"
    >
      {/* 정적 헤더 */}
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-slate-200 bg-slate-100 px-5 py-[13px]">
        <span className="text-[13px] font-bold text-ink-900">
          이미 서명한 계약서라면
        </span>
        <span className="text-[11.5px] text-slate-500">
          서명 후에도 할 수 있는 행정 처리가 있습니다
        </span>
      </div>

      {/* 추천 시나리오 본문 */}
      <div className="grid grid-cols-1 md:grid-cols-[300px_1fr]">
        {/* 좌측 hero */}
        <div
          className="flex flex-col gap-[22px] px-[26px] py-[26px] text-white"
          style={{ background: NOISE_BG }}
        >
          <div className="flex flex-col gap-2">
            <p className="break-keep text-[13px] font-medium leading-[1.4] text-white/55">
              {content.eyebrow}
            </p>
            <h3 className="break-keep text-[20px] font-extrabold leading-[1.35] -tracking-[0.014em] text-white">
              {content.h3}
            </h3>
          </div>

          <div className="h-px bg-gradient-to-r from-white/15 to-transparent" />

          <div
            data-testid="admin-cta-price"
            className="mt-auto flex items-baseline gap-1"
          >
            <span className="text-[32px] font-extrabold leading-none -tracking-[0.022em] tabular-nums">
              {content.price.toLocaleString("ko-KR")}
            </span>
            <span className="ml-0.5 text-[15px] font-semibold text-white/80">
              원
            </span>
            <span className="ml-2.5 text-[11.5px] text-white/45">
              · 1회 결제
            </span>
          </div>

          <button
            type="button"
            disabled
            className="inline-flex cursor-not-allowed items-center justify-between gap-2 whitespace-nowrap rounded-[9px] bg-white px-[18px] py-3 text-sm font-bold text-ink-900 opacity-50 shadow-[0_1px_0_rgba(15,23,42,0.18)]"
          >
            빈칸 채우고 문서 받기
            <span className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em] text-ink-500">
              준비 중
            </span>
          </button>
        </div>

        {/* 우측 — intro + 체크리스트 + 면책 */}
        <div className="flex flex-col gap-3.5 bg-white px-6 pb-6 pt-7">
          <p className="break-keep text-[13.5px] leading-[1.55] text-ink-500">
            {content.intro}
          </p>
          <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
            {content.checklist.map((item) => (
              <li
                key={item}
                className="flex items-start gap-[11px] break-keep text-[13.5px] leading-[1.5] text-ink-700"
              >
                <Check
                  className="mt-px h-[17px] w-[17px] shrink-0"
                  strokeWidth={2.4}
                  style={{ color: AMBER_600 }}
                />
                <span>{item}</span>
              </li>
            ))}
          </ul>
          <div className="mt-[18px] flex flex-col gap-1.5 border-t border-slate-100 pt-3.5">
            <p className="m-0 break-keep text-[11.5px] leading-[1.6] text-slate-500">
              표준 양식과 절차 안내만 제공합니다. 문서 본문 자동 작성·대행은 하지
              않으며, 빈칸은 사용자가 직접 채웁니다.
            </p>
            <div className="mt-1 flex flex-wrap gap-1.5">
              <span className="whitespace-nowrap rounded bg-slate-50 px-[7px] py-px font-mono text-[10px] tracking-[0.02em] text-ink-500">
                행정사법 §35
              </span>
              <span className="whitespace-nowrap rounded bg-slate-50 px-[7px] py-px font-mono text-[10px] tracking-[0.02em] text-ink-500">
                변호사법 §109
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* browse 행 */}
      <div className="flex flex-wrap items-center gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3">
        <span className="mr-1 text-[11.5px] font-semibold text-slate-500">
          다른 상황인가요?
        </span>
        {others.map((s) => (
          <span
            key={s.id}
            className="inline-flex cursor-not-allowed select-none items-center gap-1.5 rounded-full border border-slate-200 bg-white px-[11px] py-[5px] text-[12px] text-slate-400"
          >
            {s.browseLabel}
            <span className="rounded bg-slate-100 px-1.5 py-px font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-slate-500">
              준비 중
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 6: 테스트 실행 — 통과 확인**

Run: `pnpm test src/features/admin-actions`
Expected: PASS. `scenarios.test.ts` 5개 + `AdminCTAPanel.test.tsx` 7개 전부 통과.

- [ ] **Step 7: lint + typecheck 실행 — 그린 확인**

Run: `pnpm lint && pnpm typecheck`
Expected: 에러 0. 미사용 `useState`/`Branch` import 잔재 없음 (Step 5에서 import 줄을 통째로 교체했으므로).

- [ ] **Step 8: 커밋**

```bash
git add frontend/src/features/admin-actions/scenarios.ts frontend/src/features/admin-actions/AdminCTAPanel.tsx frontend/src/features/admin-actions/__tests__/scenarios.test.ts frontend/src/features/admin-actions/__tests__/AdminCTAPanel.test.tsx
git commit -m "feat(admin-cta): 계약 전 조항 수정 요청서 분기 제거 — 계약 후 전용 패널로 축소"
```

---

## Task 2: 전체 프론트엔드 회귀 확인

`scenarios.ts` 시그니처 변경이 admin-actions 외 다른 파일에 영향을 주지 않았는지 전체 스위트로 확인한다.

**Files:** 없음 (검증 전용)

- [ ] **Step 1: 전체 프론트엔드 테스트 실행**

Run (`frontend/`에서): `pnpm test`
Expected: PASS. 기존 그린 스위트 + 본 변경 반영. admin-actions 외 파일은 `scenarios.ts`를 import하지 않으므로 영향 없음.

- [ ] **Step 2: 전체 lint + typecheck**

Run (`frontend/`에서): `pnpm lint && pnpm typecheck`
Expected: 에러 0.

Task 1의 커밋에 회귀가 포함되지 않았음을 확인하는 게이트이므로 별도 커밋 없음.

---

## Self-Review

**1. Spec coverage:**
- scenarios.ts — `Branch` 타입·`branch` 필드·`branch` 파라미터 제거, pre 3개 제거, post 2개 유지 → Task 1 Step 4. OK
- AdminCTAPanel.tsx — branch state·토글 바·otherBranch 버튼 제거, 정적 헤더 교체 → Task 1 Step 5. OK
- scenarios.test.ts 재작성 → Task 1 Step 1. OK
- AdminCTAPanel.test.tsx 재작성 (pre/토글 테스트 삭제, 토글 미렌더 검증 추가) → Task 1 Step 2. OK
- 동작 보존 (null 반환, 준비중 disabled, 위험 N건 카운트) → Task 1 Step 2 테스트로 검증. OK
- ReportLayout.tsx 변경 없음 → 명시. OK
- 검증 (pnpm test/lint/typecheck) → Task 1 Step 6-7 + Task 2. OK

**2. Placeholder scan:** TBD/TODO/"적절히 처리" 없음. 모든 코드 스텝에 전체 코드 포함.

**3. Type consistency:** `recommendedScenario()`, `browseScenarios()`, `recommendedContent(riskCount)` — Step 4 정의와 Step 1 테스트·Step 5 호출부의 시그니처 1:1 일치. `ScenarioMeta`에서 `branch` 필드 제거 — Step 4 타입 정의와 `SCENARIOS` 리터럴 일치.
