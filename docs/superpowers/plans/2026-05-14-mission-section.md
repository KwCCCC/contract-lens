# Mission Section Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 랜딩 페이지 Hero 다음 + SamplesSection 직전에 *왜 만들었나 / 문제 정의* Mission 섹션 (bento 4-tile + closing 1줄) 을 추가한다.

**Architecture:** 신규 `MissionSection.tsx` 컴포넌트 (props 없음, 정적 콘텐츠) 를 `LandingPage.tsx` 안에 추가. 콘텐츠 SOT = `docs/superpowers/specs/2026-05-14-mission-section-design.md` §2. reveal 애니메이션 = 기존 `useReveal` (`@/lib/useReveal`) hook + `.reveal` CSS utility (이미 적용) 를 §5 example 형태로 결합. delay 표 SOT = `docs/superpowers/specs/2026-05-14-scroll-reveal-design.md` §4 의 Mission 섹션 부분.

**Tech Stack:** React 18 + TypeScript + Vite, Tailwind (arbitrary value + ink/cta tokens), Vitest + @testing-library/react, 기존 `useReveal` hook.

**Spec refs:**
- mission-section-design.md (§0 책임 범위 / §1 Decision log / §2 SOT / §3 구조 / §5 통합 / §6 acceptance criteria)
- scroll-reveal-design.md §4 Mission row + §5 example

---

## File Structure

| 작업 | 경로 | 책임 |
|---|---|---|
| Create | `frontend/src/features/landing/MissionSection.tsx` | bento 4-tile + closing + reveal wrap. props 없음 |
| Create | `frontend/src/features/landing/__tests__/MissionSection.test.tsx` | 콘텐츠 SOT 1:1 + testid + 카피 검증 |
| Create | `frontend/src/features/landing/__tests__/LandingPage.test.tsx` | Mission 노출 + 기존 Hero/Samples/Footnote 보존 + 기존 testid 보존 |
| Modify | `frontend/src/features/landing/LandingPage.tsx` (라인 23 위) | `<MissionSection />` 호출 추가 |

`useReveal` / `.reveal` CSS = 이미 적용 (commit `0029556`). 본 plan 에서 신규 작성 안 함.

---

## Task 1: MissionSection 컴포넌트 (TDD)

**Files:**
- Create: `frontend/src/features/landing/__tests__/MissionSection.test.tsx`
- Create: `frontend/src/features/landing/MissionSection.tsx`

---

- [ ] **Step 1: Failing test 작성**

`frontend/src/features/landing/__tests__/MissionSection.test.tsx`:

```tsx
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MissionSection } from "../MissionSection";

describe("MissionSection", () => {
  it("renders wrapper with data-testid='mission-section'", () => {
    render(<MissionSection />);
    expect(screen.getByTestId("mission-section")).toBeInTheDocument();
  });

  it("renders eyebrow '왜 만들었나 · Problem'", () => {
    render(<MissionSection />);
    expect(screen.getByText("왜 만들었나 · Problem")).toBeInTheDocument();
  });

  it("renders h2 with normal lead + em '가장 무방비합니다.'", () => {
    render(<MissionSection />);
    const h2 = screen.getByRole("heading", { level: 2 });
    expect(h2).toHaveTextContent("근로계약, 가장 자주 맺지만");
    expect(h2).toHaveTextContent("가장 무방비합니다.");
    const em = within(h2).getByText("가장 무방비합니다.");
    expect(em.tagName).toBe("EM");
  });

  it.each([
    ["mission-tile-01", "01", "2조 678", "억 원", "2025년 임금체불 신고액 · 3년 연속 사상 최대"],
    ["mission-tile-02", "02", "1만 9,577", "건", "연간 부당해고 구제신청"],
    ["mission-tile-03", "03", "26.9", "%", "부당해고 인정률 · 4건 중 1건만 인정"],
    ["mission-tile-04", "04", "50", "%↑", "매년 5인 미만 사업장 사유로 각하 증가"],
  ])(
    "tile %s shows index %s, num %s, unit %s, label %s",
    (testid, index, num, unit, label) => {
      render(<MissionSection />);
      const tile = screen.getByTestId(testid);
      expect(within(tile).getByText(index)).toBeInTheDocument();
      expect(within(tile).getByText(num)).toBeInTheDocument();
      expect(within(tile).getByText(unit)).toBeInTheDocument();
      expect(within(tile).getByText(label)).toBeInTheDocument();
    },
  );

  it("renders closing bold lede '계약서가 있다면 차이부터 확인하세요.'", () => {
    render(<MissionSection />);
    const bold = screen.getByText("계약서가 있다면 차이부터 확인하세요.");
    expect(bold).toBeInTheDocument();
    expect(bold.tagName).toBe("STRONG");
  });

  it("renders closing follow-up body + disclaimer", () => {
    render(<MissionSection />);
    expect(
      screen.getByText(
        /표준·통계·판례와 조항별로 맞춰 차이만 추려 드립니다\. 위법 여부는 가리지 않습니다\./,
      ),
    ).toBeInTheDocument();
  });

  it("renders source chip '고용노동부 · 중앙노동위원회'", () => {
    render(<MissionSection />);
    expect(screen.getByText("고용노동부 · 중앙노동위원회")).toBeInTheDocument();
  });
});
```

---

- [ ] **Step 2: Test 실패 확인**

Run:
```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test src/features/landing/__tests__/MissionSection.test.tsx
```
Expected: FAIL with "Cannot find module '../MissionSection'"

---

- [ ] **Step 3: MissionSection 구현**

`frontend/src/features/landing/MissionSection.tsx`:

```tsx
import { useReveal } from "@/lib/useReveal";

export function MissionSection() {
  const eyebrow = useReveal<HTMLDivElement>({ delay: 0 });
  const heading = useReveal<HTMLHeadingElement>({ delay: 80 });
  const closing = useReveal<HTMLDivElement>({ delay: 200 });
  const t1 = useReveal<HTMLElement>({ delay: 0, variant: "scale" });
  const t2 = useReveal<HTMLElement>({ delay: 100, variant: "scale" });
  const t3 = useReveal<HTMLElement>({ delay: 180, variant: "scale" });
  const t4 = useReveal<HTMLElement>({ delay: 260, variant: "scale" });

  return (
    <section
      data-testid="mission-section"
      className="py-24"
    >
      <div
        ref={eyebrow.ref}
        className={`${eyebrow.className} flex items-center gap-3 mb-5`}
        style={eyebrow.style}
        data-reveal={eyebrow["data-reveal"]}
      >
        <span className="block w-7 h-px bg-ink-400" aria-hidden="true" />
        <span className="text-[11px] font-semibold tracking-[0.18em] uppercase text-ink-400">
          왜 만들었나 · Problem
        </span>
      </div>

      <h2
        ref={heading.ref}
        className={`${heading.className} text-[28px] sm:text-[34px] leading-[1.25] font-extrabold text-ink-900 tracking-[-0.02em] mb-9 break-keep`}
        style={heading.style}
        data-reveal={heading["data-reveal"]}
      >
        근로계약, 가장 자주 맺지만{" "}
        <em className="not-italic font-extrabold text-ink-400">
          가장 무방비합니다.
        </em>
      </h2>

      <div className="grid grid-cols-1 min-[520px]:grid-cols-2 min-[880px]:grid-cols-[1.55fr_1fr] gap-4">
        <Tile
          reveal={t1}
          testid="mission-tile-01"
          index="01"
          tone="bg-ink-900 text-white"
          num="2조 678"
          unit="억 원"
          label="2025년 임금체불 신고액 · 3년 연속 사상 최대"
        />
        <Tile
          reveal={t2}
          testid="mission-tile-02"
          index="02"
          tone="bg-white border border-ink-100 text-ink-900"
          num="1만 9,577"
          unit="건"
          label="연간 부당해고 구제신청"
        />
        <Tile
          reveal={t3}
          testid="mission-tile-03"
          index="03"
          tone="bg-cta-700 text-white"
          num="26.9"
          unit="%"
          label="부당해고 인정률 · 4건 중 1건만 인정"
        />
        <Tile
          reveal={t4}
          testid="mission-tile-04"
          index="04"
          tone="bg-ink-50 text-ink-900"
          num="50"
          unit="%↑"
          label="매년 5인 미만 사업장 사유로 각하 증가"
        />
      </div>

      <div
        ref={closing.ref}
        className={`${closing.className} border-t border-ink-100 pt-[22px] mt-7 flex justify-between flex-wrap gap-6`}
        style={closing.style}
        data-reveal={closing["data-reveal"]}
      >
        <p className="text-[15px] leading-[1.7] text-ink-700 max-w-[680px] break-keep">
          <strong className="font-bold text-ink-900">
            계약서가 있다면 차이부터 확인하세요.
          </strong>{" "}
          표준·통계·판례와 조항별로 맞춰 차이만 추려 드립니다. 위법 여부는
          가리지 않습니다.
        </p>
        <span className="text-[11.5px] text-ink-400 self-end">
          고용노동부 · 중앙노동위원회
        </span>
      </div>
    </section>
  );
}

interface TileProps {
  reveal: ReturnType<typeof useReveal<HTMLElement>>;
  testid: string;
  index: string;
  tone: string;
  num: string;
  unit: string;
  label: string;
}

function Tile({ reveal, testid, index, tone, num, unit, label }: TileProps) {
  return (
    <article
      ref={reveal.ref}
      data-testid={testid}
      data-reveal={reveal["data-reveal"]}
      style={reveal.style}
      className={`${reveal.className} ${tone} relative rounded-[20px] p-8 min-h-[180px] min-[880px]:min-h-[220px] flex flex-col justify-between`}
    >
      <span className="absolute top-5 right-5 text-[11px] font-semibold tracking-[0.14em] uppercase opacity-50">
        {index}
      </span>
      <div className="font-extrabold tracking-[-0.04em] leading-[0.95] tabular-nums break-keep">
        <span className="text-[48px] min-[880px]:text-[64px]">{num}</span>
        <span className="text-[22px] min-[880px]:text-[28px] font-bold tracking-[-0.02em] ml-0.5">
          {unit}
        </span>
      </div>
      <p className="text-[14.5px] font-semibold leading-[1.5] tracking-[-0.01em] break-keep mt-6">
        {label}
      </p>
    </article>
  );
}
```

**Grid 해설** (spec §2.2 + M-7):
- 2 컬럼 grid `[1.55fr_1fr]` × 2 행 = 좌측 컬럼이 1.55fr (= tile 01 + 03 폭), 우측 1fr (= tile 02 + 04 폭). 자연 배치로 01/02/03/04 가 (col1/col2/col1/col2) 채워짐.
- `useReveal` return 4-key 분해 = scroll-reveal §5 example 그대로. `data-testid` 와 reveal 의 ref/className/style/data-reveal = 같은 article 에 공존, 무충돌 (mission spec §5.3 lock).
- breakpoint 880/520 = arbitrary value (`min-[520px]:` / `min-[880px]:`). spec M-7 의 mission 전용 분기, 페이지 다른 컴포넌트의 sm/md 와 분리.

---

- [ ] **Step 4: Test 통과 확인**

Run:
```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test src/features/landing/__tests__/MissionSection.test.tsx
```
Expected: PASS (8 test cases 포함 it.each 4)

---

- [ ] **Step 5: Lint + Typecheck**

Run:
```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm lint && pnpm typecheck
```
Expected: 둘 다 exit 0.

---

- [ ] **Step 6: Commit**

```bash
git add frontend/src/features/landing/MissionSection.tsx frontend/src/features/landing/__tests__/MissionSection.test.tsx
git commit -m "feat(mission-section): bento 4-tile mission 컴포넌트 신규 (TDD)"
```

---

## Task 2: LandingPage 통합 + 보존 테스트 (TDD)

**Files:**
- Create: `frontend/src/features/landing/__tests__/LandingPage.test.tsx`
- Modify: `frontend/src/features/landing/LandingPage.tsx` (라인 23 위)

---

- [ ] **Step 1: Failing test 작성**

`frontend/src/features/landing/__tests__/LandingPage.test.tsx`:

```tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LandingPage } from "../LandingPage";

vi.mock("@/api/queries", () => ({
  useConfig: () => ({
    max_upload_mb: 10,
    max_pages: 30,
    allowed_extensions: [".pdf"],
  }),
  useSamples: () => ({ data: [], isLoading: false }),
}));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <LandingPage />
    </QueryClientProvider>,
  );
}

describe("LandingPage 통합", () => {
  it("renders page wrapper testid (보존)", () => {
    renderPage();
    expect(screen.getByTestId("page-landing")).toBeInTheDocument();
  });

  it("renders hero-cta + upload-zone testid (보존)", () => {
    renderPage();
    expect(screen.getByTestId("hero-cta")).toBeInTheDocument();
    expect(screen.getByTestId("upload-zone")).toBeInTheDocument();
  });

  it("renders Hero h1 카피 보존", () => {
    renderPage();
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1).toHaveTextContent("내 계약서가");
    expect(h1).toHaveTextContent("표준과 어디서");
  });

  it("renders MissionSection (mission-section testid 노출)", () => {
    renderPage();
    expect(screen.getByTestId("mission-section")).toBeInTheDocument();
  });

  it("renders Footnote 보존", () => {
    renderPage();
    expect(
      screen.getByText(/본 서비스는 비교 사실만 제공합니다/),
    ).toBeInTheDocument();
  });

  it("MissionSection 이 Hero 다음 + SamplesSection 직전에 위치", () => {
    renderPage();
    const page = screen.getByTestId("page-landing");
    const hero = page.querySelector("h1");
    const mission = screen.getByTestId("mission-section");
    const samplesH2 = screen.getByRole("heading", {
      level: 2,
      name: /내가 자주 보는 계약|샘플|이런 차이/i,
    });
    expect(hero).not.toBeNull();
    expect(
      hero!.compareDocumentPosition(mission) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      mission.compareDocumentPosition(samplesH2) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });
});
```

> NOTE: 마지막 test 의 SamplesSection h2 name 정규식 = 현재 SamplesSection 의 실제 h2 카피 매치. 작업 시작 시 `frontend/src/features/landing/SamplesSection.tsx` 의 h2 카피 확인 후 정규식 조정. 카피와 mismatch 면 정확한 카피로 patch.

---

- [ ] **Step 2: Test 실패 확인**

Run:
```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test src/features/landing/__tests__/LandingPage.test.tsx
```
Expected: FAIL with "Unable to find element by testid: mission-section" (LandingPage 가 아직 MissionSection 호출 안 함)

---

- [ ] **Step 3: LandingPage 변경 — Mission 호출 추가**

`frontend/src/features/landing/LandingPage.tsx` 변경 (라인 5/6 import + 라인 23 위 호출):

```tsx
import { useState } from "react";

import { useConfig, useSamples } from "@/api/queries";

import { MissionSection } from "./MissionSection";
import { SamplesSection } from "./SamplesSection";
import { UploadModal } from "./UploadModal";

export function LandingPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const config = useConfig();
  const { data: samples, isLoading: isSamplesLoading } = useSamples();

  return (
    <main className="relative" data-testid="page-landing">
      <BackgroundGrid />
      <div className="relative max-w-5xl mx-auto px-6 pt-16 pb-24 sm:pt-24 sm:pb-32">
        <Hero
          onUploadClick={() => setUploadOpen(true)}
          maxMb={config.max_upload_mb}
          maxPages={config.max_pages}
          extLabel={config.allowed_extensions.join(", ")}
        />
        <MissionSection />
        <SamplesSection samples={samples ?? []} isLoading={isSamplesLoading} />
        <Footnote />
      </div>
      <UploadModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        config={config}
      />
    </main>
  );
}

// (BackgroundGrid / Hero / Numbers / UploadIcon / Footnote 정의는 변경 없음)
```

= import 1 줄 추가 + JSX 1 줄 추가. 나머지 모두 보존.

---

- [ ] **Step 4: 모든 landing test 통과 확인**

Run:
```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test src/features/landing
```
Expected: 모든 test PASS (MissionSection.test + LandingPage.test + 기존 SamplesSection.test + UploadModal.test)

---

- [ ] **Step 5: Lint + Typecheck 일괄**

Run:
```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm lint && pnpm typecheck && pnpm test
```
Expected: 셋 다 exit 0.

---

- [ ] **Step 6: Commit**

```bash
git add frontend/src/features/landing/LandingPage.tsx frontend/src/features/landing/__tests__/LandingPage.test.tsx
git commit -m "feat(landing): MissionSection 을 Hero 다음 + Samples 직전에 통합"
```

---

## Task 3: 시각 검증 (dev server)

unit test 가 cover 못하는 시각 acceptance criteria 검증:
- ≥880px 좌상 hero tile 이 우상보다 와이드 (1.55fr / 1fr)
- 880~520px 2x2 균등 grid
- <520px 1col stack + num typography 축소 (64→48px)
- 모든 텍스트 contrast 4.5:1+ (white on ink-900 / cta-700, ink-700 on paper)
- 320px 폭에서 가로 스크롤 0
- reveal 동작: 첫 진입 시 eyebrow → h2 → 4 tile (scale 0.96→1 stagger) → closing 순
- macOS Reduce Motion ON 시 모든 reveal 즉시 visible

---

- [ ] **Step 1: dev server 실행**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm dev
```

브라우저로 `http://localhost:5173/` 진입.

---

- [ ] **Step 2: viewport 4종 spot check**

Chrome DevTools Device Toolbar 로 viewport resize:
- 1440 (시연 기본) → bento 1.55fr/1fr 비대칭, 좌상 hero navy / 우상 white / 좌하 cta-700 / 우하 ink-50
- 880 → 위와 동일 (분기 경계)
- 879 → 2x2 균등 grid 진입, 모든 tile 동일 폭, num 48px 축소
- 520 → 2x2 균등 유지
- 519 → 1col stack 진입, 모든 tile 가로 폭, num 48px
- 320 → 가로 스크롤 0, 모든 콘텐츠 가시

---

- [ ] **Step 3: reveal 동작 확인**

페이지 reload 후:
- Hero 가 먼저 보이고, scroll down 으로 Mission 진입 시
- eyebrow → h2 (80ms) → tile 01 (0ms scale) → tile 02 (100ms) → tile 03 (180ms) → tile 04 (260ms) → closing (200ms) 순 reveal
- 위로 scroll back 시 재실행 없음 (1-shot)

macOS System Settings → Accessibility → Display → Reduce Motion ON:
- 페이지 reload 시 Mission 즉시 visible, transition 0

---

- [ ] **Step 4: 차이 발견 시 patch + commit**

시각 차이 (예: tile 03 좌하 가 의도된 위치 X / closing border 누락 / hero 폭 비율 다름) 발견 시:
1. `MissionSection.tsx` patch
2. test 가 cover 못하는 시각 변경이면 commit 만:
   ```bash
   git add frontend/src/features/landing/MissionSection.tsx
   git commit -m "fix(mission-section): <변경 한 줄 요약>"
   ```
3. 차이 없으면 plan 종료, commit 없음

---

## Spec coverage 자기 점검

| spec §6 acceptance | task | 검증 방식 |
|---|---|---|
| Hero 다음 + Samples 직전 위치 | Task 2 | unit test (compareDocumentPosition) |
| eyebrow / h2 후반 em / 4 tile num+unit+label / 색 / 위치 | Task 1 | unit test (it.each) |
| ≥880px 1.55fr / 1fr | Task 3 | 시각 |
| 880~520px 2x2 균등 | Task 3 | 시각 |
| <520px 1col stack + num 축소 | Task 3 | 시각 |
| 4 tile 우상 모서리 01..04 index | Task 1 | unit test (it.each 의 index 매치) |
| closing 좌 본문 + 우 출처 chip 정렬 | Task 1 | unit test + Task 3 시각 |
| contrast 4.5:1+ | Task 3 | 시각 (Chrome contrast checker) |
| 320px 가로 스크롤 0 | Task 3 | 시각 |
| `page-landing` / `hero-cta` / `upload-zone` 보존 | Task 2 | unit test |
| `mission-section` / `mission-tile-NN` 신규 | Task 1, 2 | unit test |
