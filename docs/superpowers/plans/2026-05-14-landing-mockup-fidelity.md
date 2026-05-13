# Landing Mockup Fidelity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development. Steps use `- [ ]`.

**Goal:** `_mockup-landing-scroll-reveal.html` 의 UI/UX/스크롤 효과를 production LandingPage 에 1:1 재현. Mission tile 04 + closing 카피만 grill 결정 보존. §109 disclaimer 보존 (Footer 3-line).

**Architecture:**
- scroll-reveal 동작 = mockup 의 IntersectionObserver 패턴 (transition 700ms, threshold 0.15 단일, `.is-instant` 분기 제거)
- 페이지 모든 element 에 useReveal wrap + delay 표 적용
- Samples h2/sub 카피 변경, SampleCard 시각 = mockup `.sample-card` (badge / h3 / p / meta+risk pill) + 콘텐츠는 SampleMeta + 일부 hardcode
- Footnote → 3-line Footer: brand line + Upstage 위탁고지 + §109 disclaimer

**Tech Stack:** React 18 + TS + Vite, Tailwind arbitrary-value, Vitest + @testing-library/react, 기존 useReveal hook + globals.css `.reveal` utility.

**Spec refs:**
- mockup `docs/superpowers/specs/_mockup-landing-scroll-reveal.html` (UI/UX SOT 1:1)
- `docs/superpowers/specs/2026-05-14-scroll-reveal-design.md` (delay 표 §4 — Footer line 2 추가 + R-1/R-2 patch 필요)
- `docs/superpowers/specs/2026-05-14-mission-section-design.md` (Mission 부분 — D/E grill 보존, §5.2 변경 안 함 룰 update)

**Pre-existing fail (본 plan 의 Task 5 가 흡수):** `src/features/landing/__tests__/SamplesSection.test.tsx` 의 `sample-card-s1.textContent` mismatch 1 case fail.

---

## File Structure

| 작업 | 경로 | 책임 |
|---|---|---|
| Modify | `docs/superpowers/specs/2026-05-14-scroll-reveal-design.md` | R-1 (instant 제거) / R-2 (700ms) patch + §4 Footer line 2 추가 |
| Modify | `docs/superpowers/specs/2026-05-14-mission-section-design.md` | §5.2 변경 안 함 룰 update (mockup 1:1 으로 다른 컴포넌트 변경 인정) |
| Modify | `frontend/src/globals.css` | `.reveal` transition 400ms → 700ms, `.is-instant` 룰 제거 |
| Modify | `frontend/src/lib/useReveal.ts` | threshold `[0.15, 0.5]` → `0.15`, `is-instant` 분기 제거, return shape 4-key 그대로 (`className` 은 `"reveal"` / `"reveal is-visible"` 만) |
| Modify | `frontend/src/lib/__tests__/useReveal.test.ts` | instant 관련 test 케이스 제거 |
| Modify | `frontend/src/features/landing/LandingPage.tsx` | Hero/Numbers 의 child element 에 useReveal wrap + Footnote → 3-line Footer |
| Modify | `frontend/src/features/landing/__tests__/LandingPage.test.tsx` | Footer 변경 + reveal wrap 노출 검증 |
| Modify | `frontend/src/features/landing/SamplesSection.tsx` | h2/sub 카피 변경 + 3 card reveal wrap |
| Modify | `frontend/src/features/landing/__tests__/SamplesSection.test.tsx` | 카피 변경 + pre-existing fail fix |
| Modify | `frontend/src/features/landing/SampleCard.tsx` | mockup `.sample-card` 시각 디자인 (badge + h3 + p + meta + risk pill) + reveal-ready props |
| MissionSection | 변경 없음 | 이미 mockup 일치 (D/E grill 보존) |

---

## Task 1: scroll-reveal spec patch (R-1/R-2 + §4 Footer)

**Files:**
- Modify: `docs/superpowers/specs/2026-05-14-scroll-reveal-design.md`

---

- [ ] **Step 1: R-1 row patch**

Find R-1 row, patch 결정 body:
- `is-instant` (fast-scroll bypass) 분기 **제거**. mockup 1:1 채택.
- threshold `[0.15, 0.5]` → `0.15` 단일.
- fast-scroll 시각 충돌 인정 (mockup 가 그렇게 작동, 시연 디바이스 ≥1280 에서 stagger 그대로).

R-1 row 끝에 추가:
```
**Patch (2026-05-14, mockup 1:1):** is-instant 분기 폐기, threshold 단일화 (0.15). fast-scroll 시 다음 섹션과 시각 충돌 발생 가능 — mockup 가 그대로 작동하므로 인정.
```

- [ ] **Step 2: R-2 row patch**

R-2 row 끝에 추가:
```
**Patch (2026-05-14, mockup 1:1):** 400ms → **700ms**. R-2 의 "fast-scroll 충돌 윈도우 축소" 명분 폐기 (R-1 patch 와 일관).
```

- [ ] **Step 3: §4 delay 표 patch — Footer line 2 추가**

§4 표의 `| Footnote | <p> | 0 | up |` 행을 다음 두 줄로 교체:

```
| Footer | line 1 (brand) | 0 | up |
| Footer | line 2 (위탁고지) | 100 | up |
| Footer | line 3 (§109 disclaimer) | 180 | up |
```

(line 3 = §109 disclaimer 보존, mockup 의 2-line + disclaimer 1 line = 3 line)

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/specs/2026-05-14-scroll-reveal-design.md
git commit -m "docs(spec/scroll-reveal): R-1/R-2 patch (mockup 1:1) + §4 Footer 3-line delay"
```

---

## Task 2: useReveal hook + globals.css patch

**Files:**
- Modify: `frontend/src/globals.css`
- Modify: `frontend/src/lib/useReveal.ts`
- Modify: `frontend/src/lib/__tests__/useReveal.test.ts`

---

- [ ] **Step 1: Failing test — instant 분기 제거 expectation**

`frontend/src/lib/__tests__/useReveal.test.ts` 의 existing instant 관련 test 케이스 (`intersectionRatio >= 0.5 시 .is-instant`) 를 *제거*. 신규 test 추가:

```ts
it("threshold 단일화 — 0.15", () => {
  // mock observer 의 생성 옵션 inspection
  const observerSpy = vi.spyOn(window, "IntersectionObserver");
  // ... render + assert observerSpy.mock.calls[0][1].threshold === 0.15
});

it("intersectionRatio 0.5+ 시에도 is-instant class 없음 (mockup 1:1)", () => {
  // render hook + fire IntersectionObserverEntry with intersectionRatio 0.8
  // assert className === "reveal is-visible" (no "is-instant")
});
```

(기존 useReveal.test.ts 의 instant test 정확한 위치는 작업 시 확인.)

- [ ] **Step 2: Run, expect fail**

```bash
pnpm test src/lib/__tests__/useReveal.test.ts
```

Expected: FAIL ("is-instant" expectation 거꾸로)

- [ ] **Step 3: useReveal hook 구현 patch**

`frontend/src/lib/useReveal.ts`:
- `INSTANT_RATIO` 상수 제거
- `DEFAULT_THRESHOLD` `[0.15, 0.5]` → `0.15`
- 내부 `instant` state 제거
- IntersectionObserver callback 의 `intersectionRatio >= 0.5 시 setInstant(true)` 분기 제거
- return `className` = `visible ? "reveal is-visible" : "reveal"` (instant 추가 없음)

핵심 변경 영역 (앞 Read 결과 기준 — 작업 시 정확한 line 확인):

```ts
const DEFAULT_THRESHOLD = 0.15;
const DEFAULT_ROOT_MARGIN = "0px 0px -50px 0px";

export function useReveal<T extends HTMLElement = HTMLDivElement>(
  opts: UseRevealOptions = {},
): UseRevealReturn<T> {
  const { delay = 0, variant = "up", threshold = DEFAULT_THRESHOLD, rootMargin = DEFAULT_ROOT_MARGIN } = opts;
  const ref = useRef<T>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    let mounted = true;
    if (typeof window === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setVisible(true);
      return;
    }
    if (typeof IntersectionObserver === "undefined") {
      setVisible(true);
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (!mounted) return;
        const entry = entries[0];
        if (!entry?.isIntersecting) return;
        setVisible(true);
        observer.disconnect();
      },
      { threshold, rootMargin },
    );
    if (ref.current) observer.observe(ref.current);
    return () => {
      mounted = false;
      observer.disconnect();
    };
  }, [threshold, rootMargin]);

  return {
    ref,
    className: visible ? "reveal is-visible" : "reveal",
    style: { "--reveal-delay": `${delay}ms` } as CSSProperties,
    "data-reveal": variant,
  };
}
```

- [ ] **Step 4: globals.css patch**

`frontend/src/globals.css` 의 `.reveal` 룰 (라인 ~123-167 안) 변경:

- transition duration `400ms` → `700ms` (두 곳 — opacity, transform)
- `.reveal.is-instant` 룰 통째 삭제

수정 후 모양:

```css
.reveal {
  opacity: 0;
  transform: translateY(16px);
  transition:
    opacity 700ms cubic-bezier(0.22, 1, 0.36, 1),
    transform 700ms cubic-bezier(0.22, 1, 0.36, 1);
  transition-delay: var(--reveal-delay, 0ms);
  will-change: opacity, transform;
}
.reveal.is-visible {
  opacity: 1;
  transform: translateY(0);
}
.reveal[data-reveal="up"]            { transform: translateY(24px); }
.reveal[data-reveal="up"].is-visible { transform: translateY(0); }
.reveal[data-reveal="scale"]            { transform: scale(0.96); }
.reveal[data-reveal="scale"].is-visible { transform: scale(1); }

@media (prefers-reduced-motion: reduce) {
  .reveal,
  .reveal[data-reveal="up"],
  .reveal[data-reveal="scale"] {
    opacity: 1 !important;
    transform: none !important;
    transition: none !important;
  }
}
```

- [ ] **Step 5: Run all tests, expect pass**

```bash
pnpm test src/lib && pnpm test src/features/landing/__tests__/MissionSection.test.tsx
```

Expected: PASS (useReveal test + MissionSection 의 reveal 결합 무영향)

- [ ] **Step 6: Lint + Typecheck**

```bash
pnpm lint && pnpm typecheck
```

Expected: 0 errors

- [ ] **Step 7: Commit**

```bash
git add frontend/src/lib/useReveal.ts frontend/src/lib/__tests__/useReveal.test.ts frontend/src/globals.css
git commit -m "refactor(reveal): instant 분기 제거 + transition 700ms (mockup 1:1)"
```

---

## Task 3: Hero element 에 reveal wrap 부착

**Files:**
- Modify: `frontend/src/features/landing/LandingPage.tsx` (Hero 함수)
- Modify: `frontend/src/features/landing/__tests__/LandingPage.test.tsx`

---

- [ ] **Step 1: Failing test 추가**

`LandingPage.test.tsx` 에 추가:

```ts
it("Hero child elements (h1 / lede / cta row) 모두 .reveal class", () => {
  renderPage();
  const h1 = screen.getByRole("heading", { level: 1 });
  expect(h1.className).toContain("reveal");
  // lede paragraph
  const lede = screen.getByText(/계약서 PDF 한 장을 올리면/);
  expect(lede.className).toContain("reveal");
  // CTA wrapper — contains hero-cta button + drop-hint span
  const cta = screen.getByTestId("hero-cta").parentElement;
  expect(cta?.className).toContain("reveal");
});
```

- [ ] **Step 2: Run, expect fail**

```bash
pnpm test src/features/landing/__tests__/LandingPage.test.tsx
```

Expected: FAIL (Hero 에 reveal class 없음)

- [ ] **Step 3: Hero 함수에 reveal wrap 부착**

`LandingPage.tsx` 의 `Hero` 함수 (현재 라인 ~57-141) 안:

```tsx
import { useReveal } from "@/lib/useReveal";

function Hero({ onUploadClick, maxMb, maxPages, extLabel }: HeroProps) {
  const h1 = useReveal<HTMLHeadingElement>({ delay: 0 });
  const lede = useReveal<HTMLParagraphElement>({ delay: 120 });
  const cta = useReveal<HTMLDivElement>({ delay: 220 });

  return (
    <section className="relative">
      <h1
        ref={h1.ref}
        className={`${h1.className} text-[40px] sm:text-[60px] leading-[1.08] font-extrabold text-ink-900 tracking-[-0.025em] mb-7 break-keep`}
        style={h1.style}
        data-reveal={h1["data-reveal"]}
      >
        {/* 기존 h1 content (내 계약서가 / 표준과 어디서 / 다른지) 그대로 */}
      </h1>
      <p
        ref={lede.ref}
        className={`${lede.className} text-[16px] sm:text-[17px] leading-[1.75] text-ink-700 max-w-[40rem] mb-12 break-keep`}
        style={lede.style}
        data-reveal={lede["data-reveal"]}
      >
        {/* 기존 lede content 그대로 */}
      </p>
      <div
        ref={cta.ref}
        className={`${cta.className} flex flex-col sm:flex-row items-stretch sm:items-center gap-3 mb-16`}
        style={cta.style}
        data-reveal={cta["data-reveal"]}
      >
        {/* 기존 button + upload-zone span 그대로 (hero-cta / upload-zone testid 보존) */}
      </div>

      <Numbers />
    </section>
  );
}
```

기존 h1/p/div 의 *내용물* (text content + child elements) = 변경 X. wrapper attribute (ref/className/style/data-reveal) 만 추가.

- [ ] **Step 4: Run, expect pass**

```bash
pnpm test src/features/landing
```

Expected: 모든 landing test PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/landing/LandingPage.tsx frontend/src/features/landing/__tests__/LandingPage.test.tsx
git commit -m "feat(landing/hero): reveal wrap 3-element (h1/lede/cta, delay 0/120/220)"
```

---

## Task 4: Numbers strip 4 item reveal wrap

**Files:**
- Modify: `frontend/src/features/landing/LandingPage.tsx` (Numbers 함수)
- Modify: `frontend/src/features/landing/__tests__/LandingPage.test.tsx`

---

- [ ] **Step 1: Failing test**

```ts
it("Numbers strip 4 item 에 모두 .reveal class", () => {
  renderPage();
  const items = ["18", "55", "6", "30"];
  for (const v of items) {
    const el = screen.getByText(v).closest("div");
    expect(el?.className).toContain("reveal");
  }
});
```

- [ ] **Step 2: Run, expect fail**

- [ ] **Step 3: Numbers 함수 변경**

`LandingPage.tsx` 의 `Numbers` 함수:

```tsx
function Numbers() {
  const items: { value: string; suffix: string; label: string; delay: number }[] = [
    { value: "18", suffix: "건", label: "정부 표준계약서 조항", delay: 0 },
    { value: "55", suffix: "건", label: "대법원·하급심 판례", delay: 80 },
    { value: "6", suffix: "종", label: "업종별 임금·근로 통계", delay: 160 },
    { value: "30", suffix: "초", label: "평균 분석 소요", delay: 240 },
  ];
  return (
    <div className="border-t border-b border-ink-100 py-8 grid grid-cols-2 sm:grid-cols-4 gap-y-7 gap-x-4">
      {items.map((it, i) => (
        <NumberItem key={it.label} item={it} index={i} />
      ))}
    </div>
  );
}

function NumberItem({ item, index }: { item: { value: string; suffix: string; label: string; delay: number }; index: number }) {
  const r = useReveal<HTMLDivElement>({ delay: item.delay });
  return (
    <div
      ref={r.ref}
      className={`${r.className} text-left ${index > 0 ? "sm:border-l sm:border-ink-100 sm:pl-6" : "sm:pl-0"}`}
      style={r.style}
      data-reveal={r["data-reveal"]}
    >
      <div className="text-[36px] sm:text-[40px] leading-none font-extrabold text-ink-900 tracking-[-0.03em] tabular-nums">
        {item.value}
        <span className="text-[15px] font-medium text-ink-400 ml-0.5 tracking-normal">
          {item.suffix}
        </span>
      </div>
      <div className="text-[11px] font-medium text-ink-400 mt-2.5 tracking-wide">
        {item.label}
      </div>
    </div>
  );
}
```

(별도 `NumberItem` 컴포넌트로 분리 — `.map` 안에서 hook 호출 불가 룰 회피.)

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git commit -m "feat(landing/numbers): NumberItem 분리 + reveal wrap (delay 0/80/160/240)"
```

---

## Task 5: SamplesSection 카피 + 3 card reveal wrap + pre-existing fail fix

**Files:**
- Modify: `frontend/src/features/landing/SamplesSection.tsx`
- Modify: `frontend/src/features/landing/__tests__/SamplesSection.test.tsx`

---

- [ ] **Step 1: Failing test 갱신**

`SamplesSection.test.tsx` 의 기존 케이스:
- h2 카피 "업로드 전에..." → "실제 계약서 3건으로 먼저 보기"
- sub 카피 mismatch test 갱신

추가:
```ts
it("h2 + sub mockup 카피 1:1", () => {
  renderPage({ samples: [sampleA, sampleB, sampleC], isLoading: false });
  expect(screen.getByRole("heading", { level: 2, name: "실제 계약서 3건으로 먼저 보기" })).toBeInTheDocument();
  expect(screen.getByText(/업로드 없이 분석 결과를 바로 확인할 수 있습니다/)).toBeInTheDocument();
});

it("h2 / sub / 3 sample card 모두 .reveal class", () => {
  renderPage({ samples: [sampleA, sampleB, sampleC], isLoading: false });
  const h2 = screen.getByRole("heading", { level: 2 });
  expect(h2.className).toContain("reveal");
  const sub = screen.getByText(/업로드 없이 분석 결과를 바로 확인/);
  expect(sub.className).toContain("reveal");
  const cards = screen.getAllByRole("button", { name: /sample/i });
  for (const c of cards) expect(c.className).toContain("reveal");
});
```

기존 `sample-card-s1.textContent` mismatch fail = SampleCard 디자인 변경 (Task 6) 후 카피 regex 갱신. 본 Task 5 의 test 변경 시 그 case 의 expectation 도 작업 시점에 갱신.

- [ ] **Step 2: Run, expect fail**

- [ ] **Step 3: SamplesSection 구현 patch**

```tsx
import { useReveal } from "@/lib/useReveal";

export function SamplesSection({ samples, isLoading }: Props) {
  const h2 = useReveal<HTMLHeadingElement>({ delay: 0 });
  const sub = useReveal<HTMLParagraphElement>({ delay: 80 });

  if (!isLoading && samples.length === 0) return null;
  return (
    <section data-testid="samples-section" className="mt-24">
      <header className="mb-10">
        <h2
          ref={h2.ref}
          className={`${h2.className} text-[26px] sm:text-[32px] font-extrabold text-ink-900 tracking-[-0.02em] leading-tight break-keep`}
          style={h2.style}
          data-reveal={h2["data-reveal"]}
        >
          실제 계약서 3건으로 먼저 보기
        </h2>
        <p
          ref={sub.ref}
          className={`${sub.className} text-sm text-ink-500 mt-3 max-w-xl leading-relaxed break-keep`}
          style={sub.style}
          data-reveal={sub["data-reveal"]}
        >
          업로드 없이 분석 결과를 바로 확인할 수 있습니다. 정확히 어떤 차이를 어떻게 보여주는지 가늠해보세요.
        </p>
      </header>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-[18px]">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => (
              <SampleCardSkeleton key={i} />
            ))
          : samples.map((s, i) => (
              <SampleCard
                key={s.id}
                sample={s}
                index={i}
                delay={i === 0 ? 0 : i === 1 ? 120 : 240}
              />
            ))}
      </div>
    </section>
  );
}
```

(기존 grid `border + divide-x` 디자인 = mockup `gap 18px + card 자체 border` 와 다름. mockup 1:1 = `gap-[18px]` 채택, 별도 divide 제거. SampleCard 가 자체 border 갖음. SampleCardSkeleton 은 기존 컴포넌트 보존 또는 reveal 무관 단순.)

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git commit -m "feat(landing/samples): h2/sub mockup 카피 + 3 card reveal wrap (delay 0/80, 0/120/240)"
```

---

## Task 6: SampleCard 디자인 mockup 1:1 + reveal wrap

**Files:**
- Modify: `frontend/src/features/landing/SampleCard.tsx`

---

- [ ] **Step 1: Failing test**

`SamplesSection.test.tsx` 의 기존 `sample-card-s1` textContent regex 갱신 (Task 5 patch 와 함께):

```ts
it("SampleCard mockup 디자인 — badge + h3 + p + meta+risk pill", () => {
  renderPage({ samples: [{ ...sampleA, id: "s1", title: "편의점 아르바이트", description: "주휴수당 명시 없음, 휴게시간 자율 약정.", industry: "근로계약", risk_summary: "위험 3건" }], isLoading: false });
  const card = screen.getByTestId("sample-card-s1");
  expect(within(card).getByText("근로계약")).toBeInTheDocument(); // badge
  expect(within(card).getByText(/편의점 아르바이트/)).toBeInTheDocument(); // h3
  expect(within(card).getByText(/주휴수당 명시 없음/)).toBeInTheDocument(); // p (description)
  expect(within(card).getByText(/위험/)).toBeInTheDocument(); // meta risk label
  // pill 안 숫자
  expect(within(card).getByText(/^\d+$/)).toBeInTheDocument();
});
```

- [ ] **Step 2: Run, expect fail**

- [ ] **Step 3: SampleCard 구현 patch**

```tsx
import { useNavigate } from "react-router-dom";

import type { SampleMeta } from "@/api/queries";
import { useReveal } from "@/lib/useReveal";

type Props = {
  sample: SampleMeta;
  index: number;
  delay: number;
};

function extractRiskCount(risk_summary: string): number {
  // "위험 3건" / "안내 1-2건" 등에서 첫 숫자 추출
  const m = risk_summary.match(/(\d+)/);
  return m ? parseInt(m[1], 10) : 0;
}

export function SampleCard({ sample, index: _index, delay }: Props) {
  const navigate = useNavigate();
  const reveal = useReveal<HTMLButtonElement>({ delay });
  const disabled = !sample.prebaked_report_id;
  const riskN = extractRiskCount(sample.risk_summary);

  return (
    <button
      ref={reveal.ref}
      type="button"
      data-testid={`sample-card-${sample.id}`}
      onClick={() => {
        if (sample.prebaked_report_id) navigate(`/report/${sample.prebaked_report_id}`);
      }}
      disabled={disabled}
      style={reveal.style}
      data-reveal={reveal["data-reveal"]}
      className={`${reveal.className} bg-white border border-ink-100 rounded-[14px] p-[24px_22px] text-left transition-[transform,box-shadow,border-color] duration-200 hover:-translate-y-[3px] hover:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.18)] hover:border-ink-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta-500 disabled:opacity-50 disabled:cursor-not-allowed`}
    >
      <span className="inline-flex items-center gap-1.5 bg-cta-50 text-cta-700 border border-cta-200 rounded-full px-[10px] py-[3px] text-[11px] font-semibold tracking-[0.02em] mb-[14px]">
        근로계약
      </span>
      <h3 className="text-[17px] font-bold tracking-[-0.015em] leading-[1.4] text-ink-900 mb-2 break-keep">
        {sample.title}
      </h3>
      <p className="text-[13px] text-ink-500 leading-[1.6] mb-5 break-keep">
        {sample.description}
      </p>
      <div className="flex justify-between items-center pt-[14px] border-t border-ink-100 text-[12px] text-ink-400">
        <span>{sample.industry}</span>
        <span className="text-ink-900 font-bold">
          위험
          <span className="bg-ink-50 px-2 py-[2px] rounded-[4px] text-[11px] ml-1">
            {riskN}
          </span>
        </span>
      </div>
    </button>
  );
}
```

콘텐츠 mapping:
- badge `"근로계약"` = hardcode (모든 sample = 근로계약 wedge 가정. 다른 wedge 추가 시 본 spec patch)
- h3 = `sample.title` (mockup 의 "표준대비 N개 차이" 의 N 데이터 없음 → title 만)
- p = `sample.description`
- meta 좌 = `sample.industry` (mockup "3페이지" 대신)
- meta 우 = "위험" + pill (`risk_summary` 정규식 첫 숫자 추출)

기존 `parseSeverity` / `SEVERITY_*` / `ArrowIcon` = 본 mockup 디자인 X → 전부 *제거*.

- [ ] **Step 4: Run, expect pass**

```bash
pnpm test src/features/landing
```

- [ ] **Step 5: Lint + Typecheck**

```bash
pnpm lint && pnpm typecheck
```

- [ ] **Step 6: Commit**

```bash
git commit -m "feat(landing/sample-card): mockup 디자인 1:1 (badge + h3 + p + meta+risk pill) + reveal"
```

---

## Task 7: Footnote → 3-line Footer + reveal wrap

**Files:**
- Modify: `frontend/src/features/landing/LandingPage.tsx` (Footnote 함수)
- Modify: `frontend/src/features/landing/__tests__/LandingPage.test.tsx`

---

- [ ] **Step 1: Failing test**

```ts
it("Footer 3-line — brand / Upstage 위탁고지 / §109 disclaimer (보존)", () => {
  renderPage();
  expect(screen.getByText(/계약돋보기/)).toBeInTheDocument();
  expect(screen.getByText(/Upstage AI · 자동 폐기/)).toBeInTheDocument();
  expect(screen.getByText(/본 서비스는 비교 사실만 제공합니다/)).toBeInTheDocument();
});

it("Footer 3 line 모두 .reveal class", () => {
  renderPage();
  const lines = [
    screen.getByText(/계약돋보기/),
    screen.getByText(/Upstage AI/),
    screen.getByText(/본 서비스는 비교 사실/),
  ];
  for (const l of lines) expect(l.className).toContain("reveal");
});
```

- [ ] **Step 2: Run, expect fail**

- [ ] **Step 3: Footnote 함수 patch**

`LandingPage.tsx` 의 `Footnote` 함수 통째 교체:

```tsx
function Footnote() {
  const l1 = useReveal<HTMLDivElement>({ delay: 0 });
  const l2 = useReveal<HTMLDivElement>({ delay: 100 });
  const l3 = useReveal<HTMLParagraphElement>({ delay: 180 });
  return (
    <footer className="mt-8 border-t border-ink-100 pt-14 pb-20 text-[12.5px] text-ink-500 flex flex-col gap-2">
      <div
        ref={l1.ref}
        className={l1.className}
        style={l1.style}
        data-reveal={l1["data-reveal"]}
      >
        <span className="text-ink-900 font-bold">계약돋보기</span> · 연고전 AI 해커톤 Business Track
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
        ※ 본 서비스는 비교 사실만 제공합니다. 위법 여부 판단은 변호사법 §109 에 따라 하지 않으며, 구체적 사안은 변호사 자문이 필요합니다.
      </p>
    </footer>
  );
}
```

- [ ] **Step 4: Run all tests, expect pass**

```bash
pnpm test
```

Expected: 모든 test PASS (pre-existing SamplesSection fail 도 Task 5/6 patch 로 fix 되어 0 fail)

- [ ] **Step 5: Lint + Typecheck**

- [ ] **Step 6: Commit**

```bash
git commit -m "feat(landing/footer): 3-line (brand + Upstage 위탁 + §109 disclaimer 보존) + reveal"
```

---

## Task 8: 시각 검증 (dev server, mockup side-by-side)

unit test cover 못하는 시각 acceptance:

- 페이지 reload + scroll 시 element 별 reveal stagger 가 mockup 와 정확히 동일 timing
- transition 700ms 적용 (느린 fade-in)
- Mission bento 4-tile 의 톤 / 색 / typography mockup 일치
- Sample card 의 badge / h3 / p / meta+pill 시각 mockup 일치
- Footer 3-line + brand 강조 mockup 일치
- 1440 / 880 / 520 / 320 viewport 정상

---

- [ ] **Step 1: dev server 실행**

```bash
pnpm dev
```

브라우저 2 탭:
- 탭 A: `http://localhost:5173/` (또는 5174)
- 탭 B: `file:///<path>/docs/superpowers/specs/_mockup-landing-scroll-reveal.html`

side-by-side 비교.

- [ ] **Step 2: 4 viewport spot check**

(상세 = mission-section plan Task 3 동일)

- [ ] **Step 3: 차이 발견 시 patch + commit**

차이 = mockup 1:1 위반. patch 후 `fix(landing/<area>): <한 줄>` commit.

차이 없으면 plan 종료, commit 없음.

---

## mission-section spec §5.2 patch (Task 5 또는 7 에 흡수)

mission-section-design.md 의 §5.2 "변경 안 함" 룰이 본 plan 으로 깨짐. 본 plan 의 어느 task 에 흡수해서 spec patch:

```
§5.2 변경 안 함 (mission-section spec 책임 범위 내) — 단, landing-mockup-fidelity plan (2026-05-14) 으로 mockup 1:1 정합 시 Hero / Samples / SampleCard / Footnote 의 카피·디자인·reveal wrap 변경 발생. 본 mission-section spec 의 책임 = Mission 섹션 콘텐츠·시각만.
```

Task 7 commit 안에 흡수 또는 별도 commit `docs(spec/mission): §5.2 룰 update — mockup fidelity plan 인정`.

---

## Spec coverage 자기 점검

| mockup 영역 | task | 검증 |
|---|---|---|
| Hero h1/lede/CTA + reveal stagger | Task 3 | unit + 시각 |
| Numbers strip 4 item + reveal | Task 4 | unit + 시각 |
| Mission 4-tile bento + reveal (D/E grill 보존) | 기존 MissionSection | (변경 없음) |
| Samples h2/sub 카피 + 3 card reveal | Task 5 | unit + 시각 |
| SampleCard 디자인 mockup 1:1 | Task 6 | unit + 시각 |
| Footer 3-line + reveal | Task 7 | unit + 시각 |
| transition 700ms / threshold 0.15 / instant 제거 | Task 2 | unit + 시각 |
| scroll-reveal spec R-1/R-2 patch + §4 Footer | Task 1 | docs |
| §109 disclaimer 보존 | Task 7 | unit (line 3 보존) |
