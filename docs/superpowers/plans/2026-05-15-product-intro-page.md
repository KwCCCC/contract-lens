# 제품 소개 페이지 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `/product` 라우트에 4단계 파이프라인 스토리 형태의 제품 소개 페이지를 신설한다.

**Architecture:** `features/product/` 디렉토리에 페이지 1 + 구조 컴포넌트 4 + 정적 figure 컴포넌트 5를 둔다. `ProductPage`가 유일한 조립·배선 지점이며, figure는 `PipelineStep`/`ProductHero`의 `figure` prop(ReactNode 슬롯)으로 주입된다. 백엔드 변경 없음, frontend only.

**Tech Stack:** React 18, react-router-dom v6, Tailwind (`ink-*`/`cta-*`/`risk-*`/`paper` 토큰), `useReveal` 훅, vitest + @testing-library/react.

**참조:** spec `docs/superpowers/specs/2026-05-15-product-intro-page-design.md`. 시각 SSOT = `docs/superpowers/specs/_mockup-product-intro.html` — figure·레이아웃의 정확한 마크업/간격은 이 목업을 기준으로 맞춘다.

**공통 규칙:** 모든 작업은 `frontend/`에서 실행. 게이트 = `pnpm test <파일>` (해당 테스트) → 작업 완료 시 `pnpm lint && pnpm typecheck`. Tailwind 토큰만 사용(신규 색 토큰 금지). 윈도우 크롬 장식 점은 `bg-[#f87171]/bg-[#fbbf24]/bg-[#34d399]` arbitrary 값 허용. 코드 주석은 달지 않는다.

---

### Task 1: ProductPage 셸

**Files:**
- Create: `frontend/src/features/product/ProductPage.tsx`
- Test: `frontend/src/features/product/__tests__/ProductPage.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/__tests__/ProductPage.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { ProductPage } from "../ProductPage";

function renderPage() {
  return render(
    <MemoryRouter>
      <ProductPage />
    </MemoryRouter>,
  );
}

describe("ProductPage", () => {
  it("renders page wrapper testid", () => {
    renderPage();
    expect(screen.getByTestId("page-product")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/__tests__/ProductPage.test.tsx`
Expected: FAIL — `Cannot find module '../ProductPage'`

- [ ] **Step 3: 최소 구현**

`frontend/src/features/product/ProductPage.tsx`:

```tsx
export function ProductPage() {
  return (
    <main className="relative bg-paper" data-testid="page-product">
      <div className="max-w-5xl mx-auto px-6" />
    </main>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/__tests__/ProductPage.test.tsx`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/ProductPage.tsx src/features/product/__tests__/ProductPage.test.tsx
git commit -m "feat(product): ProductPage 셸 + page-product testid"
```

---

### Task 2: 라우트 등록 + Header 네비

**Files:**
- Modify: `frontend/src/router.tsx`
- Modify: `frontend/src/components/layout/Header.tsx:5-12`
- Modify: `frontend/src/__tests__/router.test.tsx`
- Create: `frontend/src/components/layout/__tests__/Header.test.tsx`

- [ ] **Step 1: 실패하는 테스트 작성 — router**

`frontend/src/__tests__/router.test.tsx`의 `describe("router", ...)` 안에 추가:

```tsx
  test("renders ProductPage at /product", () => {
    renderAt("/product");
    expect(screen.getByTestId("page-product")).toBeInTheDocument();
  });
```

- [ ] **Step 2: 실패하는 테스트 작성 — Header**

`frontend/src/components/layout/__tests__/Header.test.tsx` (신규):

```tsx
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Header } from "../Header";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Header />
    </MemoryRouter>,
  );
}

describe("Header 네비", () => {
  it("제품 소개 링크가 /product 로 연결된다", () => {
    renderAt("/");
    const link = screen.getByRole("link", { name: "제품 소개" });
    expect(link).toHaveAttribute("href", "/product");
  });

  it("/product 에서 제품 소개가 active(aria-current=page)", () => {
    renderAt("/product");
    expect(screen.getByRole("link", { name: "제품 소개" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("/ 에서는 제품 소개가 active 아님", () => {
    renderAt("/");
    expect(
      screen.getByRole("link", { name: "제품 소개" }),
    ).not.toHaveAttribute("aria-current");
  });
});
```

- [ ] **Step 3: 테스트 실패 확인**

Run: `pnpm test src/__tests__/router.test.tsx src/components/layout/__tests__/Header.test.tsx`
Expected: FAIL — router는 `page-product` 못 찾음, Header는 "제품 소개" 링크 없음

- [ ] **Step 4: router.tsx 수정**

`frontend/src/router.tsx` — import 추가 + `children` 배열에 라우트 추가:

```tsx
import { ProductPage } from "@/features/product/ProductPage";
```

`children` 배열에서 `{ index: true, ... }` 다음 줄에 추가:

```tsx
      { path: "product", element: <ProductPage /> },
```

- [ ] **Step 5: Header.tsx 수정**

`frontend/src/components/layout/Header.tsx`의 `NAV_ITEMS` 배열을 교체 (홈 다음에 제품 소개 삽입):

```tsx
const NAV_ITEMS = [
  { to: "/", label: "홈", isActive: (p: string) => p === "/" },
  {
    to: "/product",
    label: "제품 소개",
    isActive: (p: string) => p.startsWith("/product"),
  },
  {
    to: "/admin",
    label: "관리자",
    isActive: (p: string) => p.startsWith("/admin"),
  },
];
```

- [ ] **Step 6: 테스트 통과 확인**

Run: `pnpm test src/__tests__/router.test.tsx src/components/layout/__tests__/Header.test.tsx`
Expected: PASS (router 6 tests + Header 3 tests)

- [ ] **Step 7: 커밋**

```bash
git add src/router.tsx src/components/layout/Header.tsx src/__tests__/router.test.tsx src/components/layout/__tests__/Header.test.tsx
git commit -m "feat(product): /product 라우트 등록 + Header 제품 소개 네비"
```

---

### Task 3: ProductFooter

**Files:**
- Create: `frontend/src/features/product/ProductFooter.tsx`
- Test: `frontend/src/features/product/__tests__/ProductFooter.test.tsx`

랜딩 `LandingPage.tsx`의 `Footnote`와 동일 내용. 단 `useReveal` 3개로 라인별 리빌.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/__tests__/ProductFooter.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProductFooter } from "../ProductFooter";

describe("ProductFooter", () => {
  it("브랜드 라인 렌더", () => {
    render(<ProductFooter />);
    expect(
      screen.getByText(/연고전 AI 해커톤 Business Track/),
    ).toBeInTheDocument();
  });

  it("위탁 고지 라인 렌더", () => {
    render(<ProductFooter />);
    expect(screen.getByText(/Upstage AI · 자동 폐기/)).toBeInTheDocument();
  });

  it("변호사법 §109 면책 문구 렌더", () => {
    render(<ProductFooter />);
    expect(
      screen.getByText(/본 서비스는 비교 사실만 제공합니다/),
    ).toBeInTheDocument();
  });

  it("3개 라인 모두 .reveal class", () => {
    render(<ProductFooter />);
    const lines = [
      screen.getByText(/계약돋보기/).closest("[data-reveal]"),
      screen.getByText(/Upstage AI/).closest("[data-reveal]"),
      screen.getByText(/본 서비스는 비교 사실/).closest("[data-reveal]"),
    ];
    for (const l of lines) {
      expect(l).not.toBeNull();
      expect(l?.className).toContain("reveal");
    }
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/__tests__/ProductFooter.test.tsx`
Expected: FAIL — `Cannot find module '../ProductFooter'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/ProductFooter.tsx`:

```tsx
import { useReveal } from "@/lib/useReveal";

export function ProductFooter() {
  const l1 = useReveal<HTMLDivElement>({ delay: 0 });
  const l2 = useReveal<HTMLDivElement>({ delay: 100 });
  const l3 = useReveal<HTMLParagraphElement>({ delay: 180 });
  return (
    <footer
      data-testid="product-footer"
      className="border-t border-ink-100 pt-14 pb-20 text-[12.5px] text-ink-500 flex flex-col gap-2"
    >
      <div
        ref={l1.ref}
        className={l1.className}
        style={l1.style}
        data-reveal={l1["data-reveal"]}
      >
        <strong className="text-ink-900 font-bold">계약돋보기</strong> · 연고전
        AI 해커톤 Business Track
      </div>
      <div
        ref={l2.ref}
        className={l2.className}
        style={l2.style}
        data-reveal={l2["data-reveal"]}
      >
        위탁 고지 · Upstage AI · 자동 폐기
      </div>
      <p
        ref={l3.ref}
        className={`${l3.className} text-[11px] font-mono leading-relaxed text-ink-300 max-w-md break-keep mt-2`}
        style={l3.style}
        data-reveal={l3["data-reveal"]}
      >
        ※ 본 서비스는 비교 사실만 제공합니다. 위법 여부 판단은 변호사법 §109 에
        따라 하지 않으며, 구체적 사안은 변호사 자문이 필요합니다.
      </p>
    </footer>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/__tests__/ProductFooter.test.tsx`
Expected: PASS (4 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/ProductFooter.tsx src/features/product/__tests__/ProductFooter.test.tsx
git commit -m "feat(product): ProductFooter — 랜딩 면책 문구 동기화"
```

---

### Task 4: ProductHero

**Files:**
- Create: `frontend/src/features/product/ProductHero.tsx`
- Test: `frontend/src/features/product/__tests__/ProductHero.test.tsx`

`figure` prop(ReactNode)으로 히어로 figure를 슬롯 주입받는다. 버튼 2개는 `Link to="/"`.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/__tests__/ProductHero.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { ProductHero } from "../ProductHero";

function renderHero() {
  return render(
    <MemoryRouter>
      <ProductHero figure={<div data-testid="stub-figure" />} />
    </MemoryRouter>,
  );
}

describe("ProductHero", () => {
  it("h1 카피 렌더", () => {
    renderHero();
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1).toHaveTextContent("계약서 한 장이");
    expect(h1).toHaveTextContent("리포트가 되기까지");
  });

  it("figure prop 으로 받은 노드를 렌더", () => {
    renderHero();
    expect(screen.getByTestId("stub-figure")).toBeInTheDocument();
  });

  it("버튼 2개가 모두 / 로 연결", () => {
    renderHero();
    const upload = screen.getByRole("link", { name: "계약서 올려보기" });
    const sample = screen.getByRole("link", { name: "샘플 리포트 보기" });
    expect(upload).toHaveAttribute("href", "/");
    expect(sample).toHaveAttribute("href", "/");
  });

  it("h1 / lede / cta row 가 .reveal class", () => {
    renderHero();
    expect(
      screen.getByRole("heading", { level: 1 }).className,
    ).toContain("reveal");
    expect(
      screen.getByText(/단계별로 따라가며 보여드립니다/).className,
    ).toContain("reveal");
    expect(
      screen.getByRole("link", { name: "계약서 올려보기" }).parentElement
        ?.className,
    ).toContain("reveal");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/__tests__/ProductHero.test.tsx`
Expected: FAIL — `Cannot find module '../ProductHero'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/ProductHero.tsx`:

```tsx
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { useReveal } from "@/lib/useReveal";

export function ProductHero({ figure }: { figure: ReactNode }) {
  const eyebrow = useReveal<HTMLDivElement>({ delay: 0 });
  const h1 = useReveal<HTMLHeadingElement>({ delay: 80 });
  const lede = useReveal<HTMLParagraphElement>({ delay: 160 });
  const cta = useReveal<HTMLDivElement>({ delay: 240 });
  const fig = useReveal<HTMLDivElement>({ delay: 200, variant: "scale" });

  return (
    <section
      data-testid="product-hero"
      className="grid grid-cols-1 md:grid-cols-[1.05fr_0.95fr] gap-11 items-center pt-16 pb-16 sm:pt-20"
    >
      <div>
        <div
          ref={eyebrow.ref}
          className={`${eyebrow.className} text-[11px] tracking-[0.16em] uppercase text-cta-500 font-bold mb-4`}
          style={eyebrow.style}
          data-reveal={eyebrow["data-reveal"]}
        >
          Upstage AI · 4종 API 파이프라인
        </div>
        <h1
          ref={h1.ref}
          className={`${h1.className} text-[34px] sm:text-[42px] leading-[1.16] font-extrabold text-ink-900 tracking-[-0.03em] mb-4 break-keep`}
          style={h1.style}
          data-reveal={h1["data-reveal"]}
        >
          계약서 한 장이
          <br />
          <span className="relative inline-block">
            <span className="relative z-10">리포트가 되기까지</span>
            <span
              aria-hidden="true"
              className="absolute left-0 right-0 bottom-0.5 h-2 bg-cta-400/30 -z-0"
            />
          </span>
          ,<br />4단계.
        </h1>
        <p
          ref={lede.ref}
          className={`${lede.className} text-[14px] leading-[1.75] text-ink-700 max-w-[30rem] mb-7 break-keep`}
          style={lede.style}
          data-reveal={lede["data-reveal"]}
        >
          업로드한 계약서가 어떤 과정을 거쳐 비교 리포트로 바뀌는지, 단계별로
          따라가며 보여드립니다. 각 단계에서 어떤 AI가 무슨 일을 하는지 그대로
          드러납니다.
        </p>
        <div
          ref={cta.ref}
          className={`${cta.className} flex flex-col sm:flex-row gap-2.5`}
          style={cta.style}
          data-reveal={cta["data-reveal"]}
        >
          <Link
            to="/"
            className="inline-flex items-center justify-center bg-ink-900 text-paper px-5 py-2.5 rounded-lg text-[13px] font-semibold hover:bg-ink-700 transition-colors"
          >
            계약서 올려보기
          </Link>
          <Link
            to="/"
            className="inline-flex items-center justify-center bg-white text-ink-700 border border-ink-100 px-5 py-2.5 rounded-lg text-[13px] font-semibold hover:text-ink-900 transition-colors"
          >
            샘플 리포트 보기
          </Link>
        </div>
      </div>
      <div
        ref={fig.ref}
        className={fig.className}
        style={fig.style}
        data-reveal={fig["data-reveal"]}
      >
        {figure}
      </div>
    </section>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/__tests__/ProductHero.test.tsx`
Expected: PASS (4 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/ProductHero.tsx src/features/product/__tests__/ProductHero.test.tsx
git commit -m "feat(product): ProductHero — 라이트 히어로 + figure 슬롯"
```

---

### Task 5: PipelineStep

**Files:**
- Create: `frontend/src/features/product/PipelineStep.tsx`
- Test: `frontend/src/features/product/__tests__/PipelineStep.test.tsx`

단계 1개. props: `n`(번호), `side`(`"left"`|`"right"` — 텍스트가 어느 쪽인지), `badge`, `title`, `body`, `figure`. `side="left"`면 텍스트가 왼쪽·우측 정렬, figure 오른쪽. `side="right"`면 반대. `useReveal`로 전체 step 리빌.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/__tests__/PipelineStep.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PipelineStep } from "../PipelineStep";

function renderStep(side: "left" | "right") {
  return render(
    <PipelineStep
      n={3}
      side={side}
      badge="Solar Pro 3 · RAG"
      title="표준·판례 대조"
      body="네 개의 에이전트가 조항을 함께 검토합니다."
      figure={<div data-testid="stub-figure" />}
    />,
  );
}

describe("PipelineStep", () => {
  it("n / badge / title / body 렌더", () => {
    renderStep("left");
    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText("Solar Pro 3 · RAG")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "표준·판례 대조" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/조항을 함께 검토합니다/),
    ).toBeInTheDocument();
  });

  it("figure prop 노드를 렌더", () => {
    renderStep("left");
    expect(screen.getByTestId("stub-figure")).toBeInTheDocument();
  });

  it("step wrapper testid = pipeline-step-{n}", () => {
    renderStep("left");
    expect(screen.getByTestId("pipeline-step-3")).toBeInTheDocument();
  });

  it("side=left 면 텍스트 블록이 figure 블록보다 앞에 위치", () => {
    renderStep("left");
    const txt = screen.getByRole("heading", { name: "표준·판례 대조" });
    const fig = screen.getByTestId("stub-figure");
    expect(
      txt.compareDocumentPosition(fig) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("side=right 면 figure 블록이 텍스트 블록보다 앞에 위치", () => {
    renderStep("right");
    const txt = screen.getByRole("heading", { name: "표준·판례 대조" });
    const fig = screen.getByTestId("stub-figure");
    expect(
      fig.compareDocumentPosition(txt) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("step wrapper 가 .reveal class", () => {
    renderStep("left");
    expect(
      screen.getByTestId("pipeline-step-3").className,
    ).toContain("reveal");
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/__tests__/PipelineStep.test.tsx`
Expected: FAIL — `Cannot find module '../PipelineStep'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/PipelineStep.tsx`:

```tsx
import type { ReactNode } from "react";

import { useReveal } from "@/lib/useReveal";

export interface PipelineStepProps {
  n: number;
  side: "left" | "right";
  badge: string;
  title: string;
  body: string;
  figure: ReactNode;
}

export function PipelineStep({
  n,
  side,
  badge,
  title,
  body,
  figure,
}: PipelineStepProps) {
  const reveal = useReveal<HTMLDivElement>({ delay: 0 });

  const textBlock = (
    <div
      className={`px-0 sm:px-6 py-4 ${
        side === "left" ? "sm:text-right" : "sm:text-left"
      }`}
    >
      <span className="inline-block text-[9px] font-bold text-cta-500 bg-cta-500/10 rounded-md px-2 py-1 mb-2">
        {badge}
      </span>
      <h3 className="text-[18px] font-extrabold text-ink-900 tracking-[-0.02em] mb-1.5">
        {title}
      </h3>
      <p className="text-[12px] leading-[1.75] text-ink-700">{body}</p>
    </div>
  );

  const figureBlock = <div className="px-1">{figure}</div>;

  return (
    <div
      ref={reveal.ref}
      data-testid={`pipeline-step-${n}`}
      className={`${reveal.className} grid grid-cols-1 sm:grid-cols-[1fr_56px_1fr] items-center mb-3.5`}
      style={reveal.style}
      data-reveal={reveal["data-reveal"]}
    >
      {side === "left" ? textBlock : figureBlock}
      <div className="hidden sm:flex justify-center">
        <div className="w-[38px] h-[38px] rounded-full bg-white border-2 border-ink-900 text-ink-900 font-extrabold text-[15px] flex items-center justify-center z-10">
          {n}
        </div>
      </div>
      {side === "left" ? figureBlock : textBlock}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/__tests__/PipelineStep.test.tsx`
Expected: PASS (6 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/PipelineStep.tsx src/features/product/__tests__/PipelineStep.test.tsx
git commit -m "feat(product): PipelineStep — 좌우 교차 단계 + figure 슬롯"
```

---

### Task 6: PipelineSteps 컨테이너

**Files:**
- Create: `frontend/src/features/product/PipelineSteps.tsx`
- Test: `frontend/src/features/product/__tests__/PipelineSteps.test.tsx`

가운데 세로선(스파인)을 그리는 컨테이너. `children`(=`PipelineStep`들)을 그대로 렌더한다.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/__tests__/PipelineSteps.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PipelineSteps } from "../PipelineSteps";

describe("PipelineSteps", () => {
  it("children 을 그대로 렌더", () => {
    render(
      <PipelineSteps>
        <div data-testid="child-a" />
        <div data-testid="child-b" />
      </PipelineSteps>,
    );
    expect(screen.getByTestId("child-a")).toBeInTheDocument();
    expect(screen.getByTestId("child-b")).toBeInTheDocument();
  });

  it("컨테이너 testid = product-pipeline", () => {
    render(
      <PipelineSteps>
        <div />
      </PipelineSteps>,
    );
    expect(screen.getByTestId("product-pipeline")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/__tests__/PipelineSteps.test.tsx`
Expected: FAIL — `Cannot find module '../PipelineSteps'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/PipelineSteps.tsx`:

```tsx
import type { ReactNode } from "react";

export function PipelineSteps({ children }: { children: ReactNode }) {
  return (
    <div data-testid="product-pipeline" className="relative pt-8 pb-14">
      <div
        aria-hidden="true"
        className="hidden sm:block absolute left-1/2 top-16 bottom-16 w-0.5 bg-ink-100 -translate-x-1/2"
      />
      {children}
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/__tests__/PipelineSteps.test.tsx`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/PipelineSteps.tsx src/features/product/__tests__/PipelineSteps.test.tsx
git commit -m "feat(product): PipelineSteps — 스파인 컨테이너"
```

---

### Task 7: AnalyzeLoopFigure (히어로 figure A)

**Files:**
- Create: `frontend/src/features/product/figures/AnalyzeLoopFigure.tsx`
- Test: `frontend/src/features/product/figures/__tests__/AnalyzeLoopFigure.test.tsx`

스타일라이즈드 톤. 정적, props 없음. 정확한 간격/색은 `_mockup-product-intro.html`의 `.figA` 블록을 기준으로 맞춘다. 분석 페이지 리디자인(슬롯 컨베이어 + agentic loop)을 묘사한다.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/figures/__tests__/AnalyzeLoopFigure.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AnalyzeLoopFigure } from "../AnalyzeLoopFigure";

describe("AnalyzeLoopFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<AnalyzeLoopFigure />);
    expect(screen.getByTestId("figure-analyze-loop")).toBeInTheDocument();
  });

  it("agentic loop 핵심 문구 노출", () => {
    render(<AnalyzeLoopFigure />);
    expect(
      screen.getByText(/4개 에이전트가 조항을 함께 검토합니다/),
    ).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/figures/__tests__/AnalyzeLoopFigure.test.tsx`
Expected: FAIL — `Cannot find module '../AnalyzeLoopFigure'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/figures/AnalyzeLoopFigure.tsx`:

```tsx
function Dots() {
  return (
    <div className="flex gap-1.5 items-center">
      <span className="w-[7px] h-[7px] rounded-full bg-[#f87171]" />
      <span className="w-[7px] h-[7px] rounded-full bg-[#fbbf24]" />
      <span className="w-[7px] h-[7px] rounded-full bg-[#34d399]" />
    </div>
  );
}

function RailNode({
  state,
  label,
  glyph,
}: {
  state: "done" | "active" | "wait";
  label: string;
  glyph: string;
}) {
  const tone =
    state === "done"
      ? "bg-riskBg-green text-risk-green"
      : state === "active"
        ? "bg-ink-900 text-white"
        : "bg-slate-100 text-ink-300";
  return (
    <div className="flex-1 text-center">
      <div
        className={`w-[26px] h-[26px] rounded-lg mx-auto mb-1.5 flex items-center justify-center text-[11px] ${tone}`}
      >
        {glyph}
      </div>
      <span className="text-[7.5px] text-ink-400 font-semibold">{label}</span>
    </div>
  );
}

export function AnalyzeLoopFigure() {
  return (
    <div
      data-testid="figure-analyze-loop"
      className="bg-white border border-ink-100 rounded-xl overflow-hidden shadow-[0_24px_50px_-22px_rgba(15,23,42,0.4)]"
    >
      <div className="bg-slate-100 px-3 py-1.5">
        <Dots />
      </div>
      <div className="p-[18px]">
        <div className="text-[8px] tracking-[0.12em] text-ink-400 font-bold">
          AGENTIC LOOP
        </div>
        <div className="text-[13px] font-extrabold tracking-[-0.02em] mt-1.5 mb-3.5">
          4개 에이전트가 조항을 함께 검토합니다
        </div>
        <div className="flex items-center mb-3.5">
          <RailNode state="done" label="문서 읽기" glyph="✓" />
          <span className="w-3 h-px bg-ink-100 mb-4" />
          <RailNode state="done" label="항목 추출" glyph="✓" />
          <span className="w-3 h-px bg-ink-100 mb-4" />
          <RailNode state="active" label="표준 대조" glyph="◆" />
          <span className="w-3 h-px bg-ink-100 mb-4" />
          <RailNode state="wait" label="리포트" glyph="○" />
        </div>
        <div className="border-[1.5px] border-ink-100 rounded-lg p-3.5 bg-slate-50">
          <span className="inline-block text-[7.5px] font-bold text-cta-500 bg-cta-500/10 rounded px-1.5 py-0.5 mb-2">
            Solar Pro 3 · RAG
          </span>
          <div className="bg-white border border-ink-100 rounded-md px-2.5 py-2 mb-1.5">
            <div className="text-[7.5px] font-bold text-cta-500 mb-1">
              행동 · 기준 검토
            </div>
            <div className="h-[5px] rounded-[3px] bg-ink-100 mb-[3px] w-[80%]" />
            <div className="h-[5px] rounded-[3px] bg-ink-100 w-[55%]" />
          </div>
          <div className="bg-white border border-ink-100 rounded-md px-2.5 py-2">
            <div className="text-[7.5px] font-bold text-risk-amber mb-1">
              검증 · 표현 점검
            </div>
            <div className="h-[5px] rounded-[3px] bg-ink-100 w-[72%]" />
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/figures/__tests__/AnalyzeLoopFigure.test.tsx`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/figures/AnalyzeLoopFigure.tsx src/features/product/figures/__tests__/AnalyzeLoopFigure.test.tsx
git commit -m "feat(product): AnalyzeLoopFigure — 히어로 스타일라이즈드 figure"
```

---

### Task 8: DocumentParseFigure (단계 1)

**Files:**
- Create: `frontend/src/features/product/figures/DocumentParseFigure.tsx`
- Test: `frontend/src/features/product/figures/__tests__/DocumentParseFigure.test.tsx`

스타일라이즈드 톤. `_mockup-product-intro.html`의 `.sf` + `.pages` + `.subtrail` 블록 (단계 1) 기준.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/figures/__tests__/DocumentParseFigure.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DocumentParseFigure } from "../DocumentParseFigure";

describe("DocumentParseFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByTestId("figure-document-parse")).toBeInTheDocument();
  });

  it("Document Parse 라벨 + subtrail 수치 노출", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByText(/Document Parse/)).toBeInTheDocument();
    expect(screen.getByText(/조항 경계 분할/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/figures/__tests__/DocumentParseFigure.test.tsx`
Expected: FAIL — `Cannot find module '../DocumentParseFigure'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/figures/DocumentParseFigure.tsx`:

```tsx
function Dots() {
  return (
    <div className="flex gap-1">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function PageThumb({ recognized }: { recognized: boolean }) {
  return (
    <div
      className={`flex-1 h-[42px] rounded-[3px] border relative ${
        recognized
          ? "border-risk-green/40 bg-riskBg-green"
          : "border-ink-100 bg-slate-50"
      }`}
    >
      <span className="absolute left-1 right-1 top-1.5 h-0.5 bg-ink-100 shadow-[0_4px_0_theme(colors.ink.100),0_8px_0_theme(colors.ink.100)]" />
    </div>
  );
}

export function DocumentParseFigure() {
  return (
    <div
      data-testid="figure-document-parse"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_14px_32px_-20px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 px-2.5 py-1.5">
        <Dots />
      </div>
      <div className="p-3.5">
        <div className="text-[7.5px] font-bold text-ink-400 tracking-[0.06em] uppercase mb-2.5">
          문서 읽기 · Document Parse
        </div>
        <div className="flex gap-1.5 mb-2.5">
          <PageThumb recognized />
          <PageThumb recognized />
          <PageThumb recognized={false} />
        </div>
        <div className="text-[7px] text-ink-500 leading-[1.7]">
          페이지 레이아웃 인식 <strong className="text-risk-green">3/3</strong>
          <br />표 구조 추출 <strong className="text-risk-green">2개</strong> ·
          조항 경계 분할{" "}
          <strong className="text-risk-green">12개</strong> 발견
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/figures/__tests__/DocumentParseFigure.test.tsx`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/figures/DocumentParseFigure.tsx src/features/product/figures/__tests__/DocumentParseFigure.test.tsx
git commit -m "feat(product): DocumentParseFigure — 단계 1 figure"
```

---

### Task 9: ExtractionFigure (단계 2)

**Files:**
- Create: `frontend/src/features/product/figures/ExtractionFigure.tsx`
- Test: `frontend/src/features/product/figures/__tests__/ExtractionFigure.test.tsx`

스타일라이즈드 톤. `_mockup-product-intro.html`의 `.sf` + `.kv` + `.pii` 블록 (단계 2) 기준.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/figures/__tests__/ExtractionFigure.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ExtractionFigure } from "../ExtractionFigure";

describe("ExtractionFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<ExtractionFigure />);
    expect(screen.getByTestId("figure-extraction")).toBeInTheDocument();
  });

  it("Information Extract 라벨 + 개인정보 보호 문구 노출", () => {
    render(<ExtractionFigure />);
    expect(screen.getByText(/Information Extract/)).toBeInTheDocument();
    expect(
      screen.getByText(/개인정보를 가린 뒤 분석합니다/),
    ).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/figures/__tests__/ExtractionFigure.test.tsx`
Expected: FAIL — `Cannot find module '../ExtractionFigure'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/figures/ExtractionFigure.tsx`:

```tsx
function Dots() {
  return (
    <div className="flex gap-1">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function KvCell({ k, v }: { k: string; v: string }) {
  return (
    <div className="border border-slate-100 rounded-[3px] px-1.5 py-1">
      <span className="block text-[5.5px] text-ink-400 font-bold uppercase tracking-[0.04em]">
        {k}
      </span>
      <p className="mt-px text-[7px] text-ink-700 font-semibold">{v}</p>
    </div>
  );
}

export function ExtractionFigure() {
  const piiKinds = ["이름", "주소", "연락처", "주민번호"];
  return (
    <div
      data-testid="figure-extraction"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_14px_32px_-20px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 px-2.5 py-1.5">
        <Dots />
      </div>
      <div className="p-3.5">
        <div className="text-[7.5px] font-bold text-ink-400 tracking-[0.06em] uppercase mb-2.5">
          항목 추출 · Information Extract
        </div>
        <div className="grid grid-cols-2 gap-1 mb-2">
          <KvCell k="임대인" v="홍○○" />
          <KvCell k="임차인" v="김○○" />
          <KvCell k="보증금" v="3,000만원" />
          <KvCell k="월 차임" v="180만원" />
        </div>
        <div className="bg-cta-300/10 border border-cta-300/35 rounded-md px-[7px] py-1.5">
          <div className="text-[7px] font-bold text-cta-500 mb-1">
            개인정보를 가린 뒤 분석합니다
          </div>
          <div className="flex gap-[3px] flex-wrap">
            {piiKinds.map((k) => (
              <span
                key={k}
                className="text-[6px] bg-white border border-cta-300/40 text-cta-500 rounded-full px-1.5 py-px"
              >
                {k}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/figures/__tests__/ExtractionFigure.test.tsx`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/figures/ExtractionFigure.tsx src/features/product/figures/__tests__/ExtractionFigure.test.tsx
git commit -m "feat(product): ExtractionFigure — 단계 2 figure"
```

---

### Task 10: AnalyzeScreenFigure (단계 3)

**Files:**
- Create: `frontend/src/features/product/figures/AnalyzeScreenFigure.tsx`
- Test: `frontend/src/features/product/figures/__tests__/AnalyzeScreenFigure.test.tsx`

스크린샷 톤. `_mockup-product-intro.html`의 `.figB` + `.scr` 블록 (단계 3) 기준. 분석 페이지(단계 칩 레일 + 조항 리스트 + loop 대화 피드)를 묘사한다.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/figures/__tests__/AnalyzeScreenFigure.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AnalyzeScreenFigure } from "../AnalyzeScreenFigure";

describe("AnalyzeScreenFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByTestId("figure-analyze-screen")).toBeInTheDocument();
  });

  it("loop 대화 피드 + 검증 단계 문구 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText(/표준·판례 대조/)).toBeInTheDocument();
    expect(screen.getByText(/검증 · 표현 점검/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/figures/__tests__/AnalyzeScreenFigure.test.tsx`
Expected: FAIL — `Cannot find module '../AnalyzeScreenFigure'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/figures/AnalyzeScreenFigure.tsx`:

```tsx
function Dots() {
  return (
    <div className="flex gap-1 items-center">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

const CHIPS = [
  { label: "준비", state: "done" },
  { label: "문서 읽기", state: "done" },
  { label: "항목 추출", state: "done" },
  { label: "근거 매칭", state: "done" },
  { label: "표준 대조", state: "active" },
  { label: "리포트", state: "idle" },
] as const;

const CLAUSES = [
  "제1조 목적",
  "제2조 계약기간",
  "제3조 보증금",
  "제4조 위약금 !",
  "제5조 갱신",
  "제6조 수선의무",
  "제7조 대기",
] as const;

function Msg({
  role,
  roleColor,
  meta,
  text,
}: {
  role: string;
  roleColor: string;
  meta?: string;
  text: string;
}) {
  return (
    <div className="border border-slate-100 rounded-[3px] px-1.5 py-1 mb-[3px]">
      <div className="text-[5.5px] font-bold flex justify-between">
        <span className={roleColor}>{role}</span>
        {meta ? <span className="text-risk-amber">{meta}</span> : null}
      </div>
      <p className="mt-0.5 text-[6px] text-ink-700 leading-[1.5]">{text}</p>
    </div>
  );
}

export function AnalyzeScreenFigure() {
  return (
    <div
      data-testid="figure-analyze-screen"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_16px_38px_-22px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 border-b border-ink-100 px-2.5 py-1.5 flex items-center gap-1">
        <Dots />
        <span className="ml-2 text-[7px] text-ink-400">analyze/a3f2-9c</span>
      </div>
      <div className="p-2.5 bg-slate-50">
        <div className="flex justify-between items-baseline mb-2">
          <b className="text-[9px]">표준·판례 대조</b>
          <span className="text-[6.5px] text-ink-400">
            제 4 조 검토 · 경과 18s
          </span>
        </div>
        <div className="flex gap-0.5 mb-2">
          {CHIPS.map((c) => (
            <span
              key={c.label}
              className={`flex-1 text-[5.5px] text-center px-px py-[2.5px] rounded-[3px] border ${
                c.state === "done"
                  ? "bg-riskBg-green border-risk-green/40 text-risk-green"
                  : c.state === "active"
                    ? "bg-ink-900 border-ink-900 text-white"
                    : "bg-white border-ink-100 text-ink-400"
              }`}
            >
              {c.label}
            </span>
          ))}
        </div>
        <div className="grid grid-cols-[70px_1fr] gap-1.5">
          <div className="bg-white border border-ink-100 rounded p-1">
            {CLAUSES.map((cl, i) => (
              <div
                key={cl}
                className={`text-[6px] px-[3px] py-[2.5px] rounded-sm flex gap-[3px] items-start ${
                  i === 3
                    ? "bg-slate-100 text-ink-900 font-semibold"
                    : i === 6
                      ? "text-ink-300"
                      : "text-ink-500"
                }`}
              >
                <span
                  className={`w-1 h-1 rounded-full mt-px shrink-0 ${
                    i === 3 ? "bg-ink-900" : "bg-ink-300"
                  }`}
                />
                {cl}
              </div>
            ))}
          </div>
          <div className="bg-white border border-ink-100 rounded p-1.5">
            <div className="flex gap-[3px] items-center justify-center mb-1.5">
              <span className="w-[18px] h-[13px] rounded-[3px] bg-slate-100 text-[5px] text-ink-500 flex items-center justify-center">
                기준
              </span>
              <span className="w-1.5 h-px bg-ink-300" />
              <span className="w-[18px] h-[13px] rounded-[3px] bg-ink-900 text-white text-[5px] flex items-center justify-center">
                종합
              </span>
              <span className="w-1.5 h-px bg-ink-300" />
              <span className="w-[18px] h-[13px] rounded-[3px] bg-riskBg-amber text-risk-amber text-[5px] flex items-center justify-center">
                점검
              </span>
              <span className="w-[18px] h-[13px] rounded-[3px] bg-slate-100 text-[5px] text-ink-500 flex items-center justify-center -ml-5 mt-3.5">
                사례
              </span>
            </div>
            <Msg
              role="행동 · 기준 검토"
              roleColor="text-cta-500"
              meta="RAG ×3"
              text="표준계약서 제12조와 비교하면 위약금 비율이 통상 범위를 상회합니다."
            />
            <Msg
              role="판단 · 종합 검토"
              roleColor="text-cta-500"
              text="위약금 조항이 임차인에게 불리하게 설정돼 있습니다."
            />
            <Msg
              role="검증 · 표현 점검"
              roleColor="text-risk-amber"
              meta="재작성 요청"
              text="단정적 표현 감지 — 비교 사실 위주로 재작성 필요."
            />
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/figures/__tests__/AnalyzeScreenFigure.test.tsx`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/figures/AnalyzeScreenFigure.tsx src/features/product/figures/__tests__/AnalyzeScreenFigure.test.tsx
git commit -m "feat(product): AnalyzeScreenFigure — 단계 3 figure"
```

---

### Task 11: ReportScreenFigure (단계 4)

**Files:**
- Create: `frontend/src/features/product/figures/ReportScreenFigure.tsx`
- Test: `frontend/src/features/product/figures/__tests__/ReportScreenFigure.test.tsx`

스크린샷 톤. `_mockup-product-intro.html`의 `.figB` + `.rep` 블록 (단계 4) 기준. 비교 리포트(위험도 요약 3종 + 4단 비교 카드)를 묘사한다.

- [ ] **Step 1: 실패하는 테스트 작성**

`frontend/src/features/product/figures/__tests__/ReportScreenFigure.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ReportScreenFigure } from "../ReportScreenFigure";

describe("ReportScreenFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<ReportScreenFigure />);
    expect(screen.getByTestId("figure-report-screen")).toBeInTheDocument();
  });

  it("비교 리포트 제목 + 4단 비교 컬럼 노출", () => {
    render(<ReportScreenFigure />);
    expect(
      screen.getByText(/상가 임대차계약서 · 비교 리포트/),
    ).toBeInTheDocument();
    expect(screen.getByText("내 계약서")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/figures/__tests__/ReportScreenFigure.test.tsx`
Expected: FAIL — `Cannot find module '../ReportScreenFigure'`

- [ ] **Step 3: 구현**

`frontend/src/features/product/figures/ReportScreenFigure.tsx`:

```tsx
function Dots() {
  return (
    <div className="flex gap-1 items-center">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function Col({ k, v, mine }: { k: string; v: string; mine?: boolean }) {
  return (
    <div
      className={`border border-slate-100 rounded-[3px] px-1 py-[3px] ${
        mine ? "bg-slate-50" : ""
      }`}
    >
      <span className="block text-[5px] text-ink-400 font-bold uppercase mb-0.5">
        {k}
      </span>
      <p className="text-[5.5px] text-ink-700 leading-[1.45]">{v}</p>
    </div>
  );
}

function ClauseCard({
  title,
  level,
  cols,
}: {
  title: string;
  level: "red" | "amber";
  cols: { k: string; v: string; mine?: boolean }[];
}) {
  return (
    <div
      className={`bg-white border border-ink-100 rounded-md p-[7px] mb-1 border-l-[3px] ${
        level === "red" ? "border-l-risk-red" : "border-l-risk-amber"
      }`}
    >
      <div className="flex justify-between items-center mb-1.5">
        <b className="text-[7.5px]">{title}</b>
        <span
          className={`text-[5.5px] font-bold px-1.5 py-0.5 rounded-full ${
            level === "red"
              ? "bg-riskBg-red text-risk-red"
              : "bg-riskBg-amber text-risk-amber"
          }`}
        >
          {level === "red" ? "주의" : "확인 권장"}
        </span>
      </div>
      <div className="grid grid-cols-4 gap-[3px]">
        {cols.map((c) => (
          <Col key={c.k} k={c.k} v={c.v} mine={c.mine} />
        ))}
      </div>
    </div>
  );
}

export function ReportScreenFigure() {
  return (
    <div
      data-testid="figure-report-screen"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_16px_38px_-22px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 border-b border-ink-100 px-2.5 py-1.5 flex items-center gap-1">
        <Dots />
        <span className="ml-2 text-[7px] text-ink-400">report/r-77b1</span>
      </div>
      <div className="p-2.5 bg-slate-50">
        <div className="flex justify-between items-baseline mb-2">
          <b className="text-[9px]">상가 임대차계약서 · 비교 리포트</b>
          <span className="text-[6px] text-ink-400">조항 12개</span>
        </div>
        <div className="flex gap-1 mb-2">
          <div className="flex-1 rounded-md px-1 py-1.5 text-center text-[6px] font-semibold bg-riskBg-red text-risk-red">
            <b className="block text-[12px]">2</b>주의
          </div>
          <div className="flex-1 rounded-md px-1 py-1.5 text-center text-[6px] font-semibold bg-riskBg-amber text-risk-amber">
            <b className="block text-[12px]">3</b>확인 권장
          </div>
          <div className="flex-1 rounded-md px-1 py-1.5 text-center text-[6px] font-semibold bg-riskBg-green text-risk-green">
            <b className="block text-[12px]">7</b>표준 유사
          </div>
        </div>
        <ClauseCard
          title="제4조 · 위약금"
          level="red"
          cols={[
            { k: "내 계약서", v: "월 차임의 3배", mine: true },
            { k: "표준", v: "1배 이내" },
            { k: "판례", v: "과다 감액 사례" },
            { k: "통계", v: "평균 1.2배" },
          ]}
        />
        <ClauseCard
          title="제6조 · 수선의무"
          level="amber"
          cols={[
            { k: "내 계약서", v: "전부 임차인", mine: true },
            { k: "표준", v: "대규모는 임대인" },
            { k: "판례", v: "구조부 임대인" },
            { k: "통계", v: "분담 다수" },
          ]}
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/figures/__tests__/ReportScreenFigure.test.tsx`
Expected: PASS (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add src/features/product/figures/ReportScreenFigure.tsx src/features/product/figures/__tests__/ReportScreenFigure.test.tsx
git commit -m "feat(product): ReportScreenFigure — 단계 4 figure"
```

---

### Task 12: ProductPage 조립 + 통합 테스트

**Files:**
- Modify: `frontend/src/features/product/ProductPage.tsx`
- Modify: `frontend/src/features/product/__tests__/ProductPage.test.tsx`

히어로 + 작동 원리 인트로 + 4단계 스파인 + 푸터를 조립하고 figure를 배선한다. 작동 원리 인트로는 ProductPage 안에 인라인.

- [ ] **Step 1: 통합 테스트 작성**

`frontend/src/features/product/__tests__/ProductPage.test.tsx`를 아래로 교체:

```tsx
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { ProductPage } from "../ProductPage";

function renderPage() {
  return render(
    <MemoryRouter>
      <ProductPage />
    </MemoryRouter>,
  );
}

describe("ProductPage", () => {
  it("renders page wrapper testid", () => {
    renderPage();
    expect(screen.getByTestId("page-product")).toBeInTheDocument();
  });

  it("4개 섹션 모두 렌더 — 히어로 / 작동원리 인트로 / 스파인 / 푸터", () => {
    renderPage();
    expect(screen.getByTestId("product-hero")).toBeInTheDocument();
    expect(screen.getByTestId("product-pipeline-intro")).toBeInTheDocument();
    expect(screen.getByTestId("product-pipeline")).toBeInTheDocument();
    expect(screen.getByTestId("product-footer")).toBeInTheDocument();
  });

  it("4단계 step 이 1→4 순서로 렌더", () => {
    renderPage();
    for (const n of [1, 2, 3, 4]) {
      expect(screen.getByTestId(`pipeline-step-${n}`)).toBeInTheDocument();
    }
    const s1 = screen.getByTestId("pipeline-step-1");
    const s4 = screen.getByTestId("pipeline-step-4");
    expect(
      s1.compareDocumentPosition(s4) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("figure 5종이 모두 배선됨", () => {
    renderPage();
    expect(screen.getByTestId("figure-analyze-loop")).toBeInTheDocument();
    expect(screen.getByTestId("figure-document-parse")).toBeInTheDocument();
    expect(screen.getByTestId("figure-extraction")).toBeInTheDocument();
    expect(screen.getByTestId("figure-analyze-screen")).toBeInTheDocument();
    expect(screen.getByTestId("figure-report-screen")).toBeInTheDocument();
  });

  it("섹션 순서 — 히어로 → 인트로 → 스파인 → 푸터", () => {
    renderPage();
    const hero = screen.getByTestId("product-hero");
    const intro = screen.getByTestId("product-pipeline-intro");
    const pipeline = screen.getByTestId("product-pipeline");
    const footer = screen.getByTestId("product-footer");
    expect(
      hero.compareDocumentPosition(intro) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      intro.compareDocumentPosition(pipeline) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      pipeline.compareDocumentPosition(footer) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });
});
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `pnpm test src/features/product/__tests__/ProductPage.test.tsx`
Expected: FAIL — `product-hero` 등 못 찾음

- [ ] **Step 3: ProductPage 조립**

`frontend/src/features/product/ProductPage.tsx`를 아래로 교체:

```tsx
import { useReveal } from "@/lib/useReveal";

import { PipelineStep } from "./PipelineStep";
import { PipelineSteps } from "./PipelineSteps";
import { ProductFooter } from "./ProductFooter";
import { ProductHero } from "./ProductHero";
import { AnalyzeLoopFigure } from "./figures/AnalyzeLoopFigure";
import { AnalyzeScreenFigure } from "./figures/AnalyzeScreenFigure";
import { DocumentParseFigure } from "./figures/DocumentParseFigure";
import { ExtractionFigure } from "./figures/ExtractionFigure";
import { ReportScreenFigure } from "./figures/ReportScreenFigure";

function PipelineIntro() {
  const tag = useReveal<HTMLSpanElement>({ delay: 0 });
  const h2 = useReveal<HTMLHeadingElement>({ delay: 80 });
  const sub = useReveal<HTMLParagraphElement>({ delay: 160 });
  return (
    <section
      data-testid="product-pipeline-intro"
      className="text-center pt-12 pb-2"
    >
      <span
        ref={tag.ref}
        className={`${tag.className} text-[10px] font-bold tracking-[0.1em] uppercase text-cta-500`}
        style={tag.style}
        data-reveal={tag["data-reveal"]}
      >
        작동 원리
      </span>
      <h2
        ref={h2.ref}
        className={`${h2.className} text-[24px] sm:text-[26px] font-extrabold tracking-[-0.025em] text-ink-900 mt-2.5 mb-1.5 break-keep`}
        style={h2.style}
        data-reveal={h2["data-reveal"]}
      >
        업로드부터 리포트까지, 4단계
      </h2>
      <p
        ref={sub.ref}
        className={`${sub.className} text-[13px] text-ink-500`}
        style={sub.style}
        data-reveal={sub["data-reveal"]}
      >
        각 단계가 화면에 그대로 펼쳐집니다. 숨겨진 처리는 없습니다.
      </p>
    </section>
  );
}

export function ProductPage() {
  return (
    <main className="relative bg-paper" data-testid="page-product">
      <div className="max-w-5xl mx-auto px-6">
        <ProductHero figure={<AnalyzeLoopFigure />} />
        <PipelineIntro />
        <PipelineSteps>
          <PipelineStep
            n={1}
            side="left"
            badge="Upstage Document Parse"
            title="문서 읽기"
            body="한국 계약서의 표·도장·손글씨 특약·다중 페이지 구조를 보존하며 파싱합니다. 페이지 레이아웃과 조항 경계를 인식해 분석 단위를 만듭니다."
            figure={<DocumentParseFigure />}
          />
          <PipelineStep
            n={2}
            side="right"
            badge="Upstage Information Extract"
            title="항목 추출"
            body="계약 종류별 스키마로 임대인·임차인·보증금·갱신·위약금·관할법원 같은 핵심 항목을 정형 데이터로 뽑습니다. 개인정보는 가린 뒤 분석하고, 리포트 생성 시 복원합니다."
            figure={<ExtractionFigure />}
          />
          <PipelineStep
            n={3}
            side="left"
            badge="Solar Pro 3 · RAG"
            title="표준·판례 대조"
            body="4개 에이전트가 행동·판단·검증·개선 loop으로 조항을 함께 검토합니다. RAG로 표준계약서·판례·통계·법령 근거를 모으고, 검증 에이전트가 단정적 표현을 잡아 재작성합니다."
            figure={<AnalyzeScreenFigure />}
          />
          <PipelineStep
            n={4}
            side="right"
            badge="Solar Pro 3"
            title="리포트 정리"
            body="검토 결과를 위험도별로 정렬하고, 내 계약서·표준·판례·통계를 4단으로 비교한 리포트를 한국어 해설과 함께 조립합니다. 위법 판단은 하지 않고 비교 사실만 제시합니다."
            figure={<ReportScreenFigure />}
          />
        </PipelineSteps>
        <ProductFooter />
      </div>
    </main>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `pnpm test src/features/product/__tests__/ProductPage.test.tsx`
Expected: PASS (5 tests)

- [ ] **Step 5: 전체 게이트**

Run: `pnpm test src/features/product src/__tests__/router.test.tsx src/components/layout/__tests__/Header.test.tsx && pnpm lint && pnpm typecheck`
Expected: 전부 PASS

- [ ] **Step 6: 커밋**

```bash
git add src/features/product/ProductPage.tsx src/features/product/__tests__/ProductPage.test.tsx
git commit -m "feat(product): ProductPage 조립 — 히어로·인트로·4단계·푸터 + figure 배선"
```

---

## 수동 검증

전체 구현 후 `pnpm dev`로 `/product` 접속:

- 헤더 "제품 소개" 네비가 active로 표시되는지.
- 히어로 → 작동 원리 인트로 → 4단계 스파인(좌우 교차) → 푸터 순서.
- 스크롤 시 각 섹션이 페이드업(리빌)되는지.
- 데스크탑에서 가운데 세로선 + 번호 뱃지가 보이고, 모바일 폭에서는 figure가 텍스트 아래로 쌓이고 세로선이 숨는지.
- figure 5종이 `_mockup-product-intro.html`과 시각적으로 일치하는지 — 불일치 시 해당 figure 컴포넌트의 Tailwind 값을 목업 기준으로 조정.
- 히어로 버튼 2개 클릭 시 `/`로 이동하는지.

## Self-Review

**Spec coverage:**
- §3 페이지 골격(헤더/히어로/인트로/스파인/푸터) — Task 2(헤더), 4(히어로), 12(인트로·조립), 6(스파인), 3(푸터). OK
- §4.1 히어로 — Task 4. OK
- §4.2 작동 원리 인트로 — Task 12 `PipelineIntro`. OK
- §4.3 4단계 스파인 + 좌우 교차 — Task 5(PipelineStep side), 6(컨테이너), 12(4 step 배선 left/right/left/right). OK
- §4.4 푸터 — Task 3. OK
- §5.1 figure 5종 — Task 7~11. OK
- §5.3 슬롯 패턴(ProductPage 배선) — Task 4(Hero figure prop), 5(PipelineStep figure prop), 12(ProductPage 배선). OK
- §6 라우팅·헤더·히어로 버튼→/ — Task 2, 4. OK
- §7 디자인 토큰·useReveal·반응형 — 전 Task Tailwind 토큰 + useReveal, Task 4/5/6 반응형 클래스. OK
- §9 테스트 — 각 Task TDD. OK
- D-01 푸터 추출 안 함 — Task 3은 신규 컴포넌트, 랜딩 미변경. OK
- D-02 figure 슬롯, 데이터 파라미터화 안 함 — figure는 props 없는 정적 컴포넌트, prop 슬롯 주입. OK
- D-03 히어로 버튼 → / — Task 4 테스트로 강제. OK

**Placeholder scan:** 모든 Step에 실제 코드/명령/기대값 포함. figure는 `_mockup-product-intro.html`을 시각 기준으로 참조하되 Task 7~11에 완전한 JSX 제공. 플레이스홀더 없음.

**Type consistency:** `PipelineStepProps`(`n`/`side`/`badge`/`title`/`body`/`figure`)가 Task 5 정의 ↔ Task 12 사용 일치. `ProductHero`의 `figure` prop ↔ Task 12 사용 일치. figure 컴포넌트는 전부 props 없음 ↔ Task 12에서 props 없이 사용 일치. testid 네이밍(`page-product`/`product-hero`/`product-pipeline-intro`/`product-pipeline`/`product-footer`/`pipeline-step-{n}`/`figure-*`) 전 Task 일관.
