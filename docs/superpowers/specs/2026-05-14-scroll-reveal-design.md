# 2026-05-14 — Scroll Reveal Animation Pattern

랜딩 페이지 *전체* 의 콘텐츠가 스크롤 in-view 시점에 stagger 로 등장하는 1-shot reveal 패턴. 본 spec 가 닫는 범위:

- `useReveal` React hook 의 API · 반환 shape · 의존성 (`IntersectionObserver` + `matchMedia`)
- `.reveal` CSS 유틸 (`globals.css` `@layer utilities`) · variant 2종 (up / scale) + `.is-instant` (fast-scroll bypass) · `prefers-reduced-motion` 이중 안전망
- stagger 모델 (`--reveal-delay` CSS 변수 inline 주입)
- 랜딩 페이지 전체 element 별 delay 표 (Hero / Mission / Samples / Footnote)
- `IntersectionObserver` 미지원 환경 (또는 JS 비활성) fallback 룰
- 분석 / 리포트 페이지 미적용 (랜딩 전용)

위임 (본 spec 가 닫지 않는 범위):
- Mission 섹션 콘텐츠 · 위치 · 컴포넌트 분리 → `2026-05-14-mission-section-design.md`
- multi-agent analyze UI 의 시각 효과 (halo pulse · edge dash flow · spinner) → `2026-05-14-multiagent-analyze-ui-design.md` (reveal 패턴과 별개)
- 디자인 토큰 · Pretendard · color → 기존 spec-11 / tailwind config
- shadcn-animate / Framer Motion 도입 검토 → 본 spec 채택 X (R-1 결정)

SSOT:
- 시각·타이밍 = mockup `_mockup-landing-scroll-reveal.html`
- React hook API = 본 spec §3

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| R-1 | reveal 트리거 모델 = **IntersectionObserver 1-shot** | threshold `[0.15, 0.5]` + rootMargin `'0px 0px -50px 0px'`. 한 번 보이면 즉시 `unobserve` — 위로 스크롤 back 시 재실행 없음 (어지러움 방지 + 성능). 첫 트리거 시점에 `entry.intersectionRatio >= 0.5` 면 stagger / transition 건너뛰고 즉시 visible (`.is-instant`) — fast-scroll 시 이전 섹션 transition 진행 중에 다음 섹션 동시 reveal 로 인한 시각 충돌 방지. rootMargin scope = 시연 디바이스 (laptop 1440px+ / 외부 모니터) 기준, 모바일 landscape (height < 500px) 미수용. `view-timeline` (CSS native scroll-driven) · scroll event polyfill · MutationObserver 미채택. Framer Motion · `tailwindcss-animate` 의 scroll variant 미채택 (이미 의존성 있어도 직접 hook 이 가볍고 명시적). observer pool 미채택 — 20개 native 인스턴스 frame budget 영향 0 가정, 측정 후 frame drop 발견 시 pool 화는 본 spec 범위 밖. **Patch (mockup 1:1):** `.is-instant` 분기 폐기, threshold 단일화 (`0.15`) — fast-scroll 시 다음 섹션과 시각 충돌 발생 가능성 인정 (mockup 가 그대로 작동, 시연 디바이스 ≥1280) |
| R-2 | reveal 시각 효과 = **transform + opacity 만** | 기본 `opacity: 0; translateY(16px)` → `opacity: 1; translateY(0)`. 400ms `cubic-bezier(0.22, 1, 0.36, 1)` (entrance 전용 ease-out). entrance 권장 범위 (150-300ms) 상단 채택 — 단축 사유 = stagger 표 최대 delay 260ms 와 합쳐 섹션당 전체 reveal < 700ms, fast-scroll 시 다음 섹션과 시각 충돌 윈도우 축소. width / height / top / left / margin 변경 0 → CLS 0 보장. ui-ux-pro-max §3 `image-dimension` · §7 `transform-performance` 준수. **Patch (mockup 1:1):** 400ms → **700ms** (R-1 patch 와 일관, fast-scroll 충돌 윈도우 명분 폐기) |
| R-3 | variant 2종 | `up` (기본, translateY 16px) · `scale` (scale 0.96 → 1, Mission tile 전용). variant 추가는 본 spec 갱신 후 가능, ad-hoc 금지. 미사용 variant 사전 정의 금지 — 필요 시 spec patch 로 재추가 |
| R-4 | stagger 모델 = **inline CSS 변수 `--reveal-delay`** | 자식별 `style={{ "--reveal-delay": "120ms" }}` inline 주입 → CSS `transition-delay: var(--reveal-delay, 0ms)` 가 소비. `:nth-child` selector 기반 stagger 미채택 (조건부 렌더 시 깨짐). 60–120ms 간격이 표준, 한 부모 안 자식 4개 기준 0/100/200/300ms (가속 X) |
| R-5 | reduced-motion 대응 = **이중 안전망** | (a) JS = mount 시 `matchMedia('(prefers-reduced-motion: reduce)').matches` 매치 시 IntersectionObserver 생성 자체 skip · 즉시 `setVisible(true)`. (b) CSS = `@media (prefers-reduced-motion: reduce)` 룰이 모든 `.reveal` variant 에 `opacity: 1 !important; transform: none !important; transition: none !important` 강제. 기존 `globals.css` 의 `animation-duration: 0.01ms !important` (115~117) 도 그대로 유지 (다른 라이브러리 애니 안전망). `.reveal` element 의 다른 transition / transform (hover scale, transition-colors 등) 도 reduced-motion 시 같이 꺼짐 — 의도된 동작 (WCAG 2.3.3 / Apple HIG motion-safe 표준) |
| R-6 | hook 위치 = **`frontend/src/lib/useReveal.ts`** | spec-12 D-5 의 공유 layer 구조 준수. feature folder 안 X (Hero/Mission/Samples 3 feature 가 공통 사용). test = `frontend/src/lib/__tests__/useReveal.test.ts`. mockIntersectionObserver fixture 1개 (이미 다른 spec 의 test 에 mock 패턴 존재 시 재사용) |
| R-7 | CSS 위치 = **`frontend/src/globals.css` `@layer utilities`** | `.reveal` + `.reveal.is-visible` + 3 variant + reduced-motion 룰. Tailwind plugin 신규 미작성. tailwindcss-animate (이미 의존성) 미사용. utility class 로만 스코프 |
| R-8 | fallback 룰 | `IntersectionObserver` undefined (구형 브라우저) 또는 SSR / hydration 직전 = 즉시 `setVisible(true)` (콘텐츠 즉시 가시). JS 비활성 환경 = CSS 만으로는 `opacity: 0` 잠금이지만, `<noscript>` 미사용 — 시연 환경은 항상 JS 활성 가정. 진짜 JS 비활성 fallback 는 본 spec 미포함 (시연 risk 미수용 시 추후 spec) |
| R-9 | 분석 / 리포트 페이지 미적용 | `useReveal` 은 *랜딩 페이지 전용*. AnalyzePage / ReportPage 안 호출 금지. multi-agent deluxe panel (analyze) 은 자체 시각 효과 (halo pulse / dash flow / spinner) 만 — reveal 패턴 mixing 시 정보 우선 원칙 깨짐 |
| R-10 | one-time-reveal | `useReveal` 인스턴스 별 `observer.disconnect()` 호출은 첫 `isIntersecting` true 시점 1회. unmount cleanup 에서도 호출 (race 안전). visible 상태는 컴포넌트 lifetime 내 유지, scroll up 으로 unmount 되면 다시 visible=false 로 시작 (정상) |

---

## 2. CSS utility (`frontend/src/globals.css`)

`@layer utilities` 안 추가:

```css
.reveal {
  opacity: 0;
  transform: translateY(16px);
  transition:
    opacity 400ms cubic-bezier(0.22, 1, 0.36, 1),
    transform 400ms cubic-bezier(0.22, 1, 0.36, 1);
  transition-delay: var(--reveal-delay, 0ms);
  will-change: opacity, transform;
}
.reveal.is-visible {
  opacity: 1;
  transform: translateY(0);
}

.reveal[data-reveal="up"]              { transform: translateY(24px); }
.reveal[data-reveal="up"].is-visible   { transform: translateY(0); }

.reveal[data-reveal="scale"]           { transform: scale(0.96); }
.reveal[data-reveal="scale"].is-visible { transform: scale(1); }

.reveal.is-instant {
  opacity: 1;
  transform: none;
  transition: none;
  transition-delay: 0ms;
}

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

기존 `globals.css` 의 reduced-motion 룰 (115~117 줄, `animation-duration: 0.01ms`) 보존 — 별개 안전망.

---

## 3. React hook API (`frontend/src/lib/useReveal.ts`)

```ts
type RevealVariant = "up" | "scale";

interface UseRevealOptions {
  /** ms — child stagger 용 */
  delay?: number;
  /** 시각 변종 — default "up" */
  variant?: RevealVariant;
  /** IntersectionObserver threshold — default [0.15, 0.5]. 0.5 통과 시 .is-instant */
  threshold?: number | number[];
  /** rootMargin override — default "0px 0px -50px 0px" */
  rootMargin?: string;
}

interface UseRevealReturn<T extends HTMLElement> {
  ref: RefObject<T>;
  className: string;                // "reveal" | "reveal is-visible" | "reveal is-visible is-instant"
  style: CSSProperties;             // hook 내부 `as CSSProperties` cast — 호출자 cast 의식 0
  "data-reveal": RevealVariant;
}

export function useReveal<T extends HTMLElement = HTMLDivElement>(
  opts?: UseRevealOptions,
): UseRevealReturn<T>;
```

동작:

```
on mount (useEffect):
  let mounted = true
  if matchMedia('(prefers-reduced-motion: reduce)').matches:
    setVisible(true); return
  if typeof IntersectionObserver === "undefined":
    setVisible(true); return
  observer = new IntersectionObserver((entries) => {
    if (!mounted) return
    const entry = entries[0]
    if (!entry.isIntersecting) return
    setVisible(true)
    if (entry.intersectionRatio >= 0.5) setInstant(true)
    observer.disconnect()
  }, { threshold: [0.15, 0.5], rootMargin })
  if (ref.current) observer.observe(ref.current)

on cleanup:
  mounted = false
  observer?.disconnect()
```

`ref.current` null 인 사이 observe 시도 silent return — hydration 안전. `mounted` closure flag = StrictMode double mount + cleanup race 안전망 (unmounted setState 회피).

return 의 `style` = `{ "--reveal-delay": "${delay}ms" } as CSSProperties` 형태로 hook 내부에서 1회 cast. 호출자는 cast 의식 0 — `style={r.style}` 그대로 전달.

---

## 4. 랜딩 페이지 element 별 delay 표 (SOT)

| 섹션 | 자식 | delay (ms) | variant |
|---|---|---|---|
| Hero | h1 | 0 | up |
| Hero | lede `<p>` | 120 | up |
| Hero | CTA row | 220 | up |
| Hero / Numbers | item 1 (18) | 0 | up |
| Hero / Numbers | item 2 (55) | 80 | up |
| Hero / Numbers | item 3 (6) | 160 | up |
| Hero / Numbers | item 4 (30) | 240 | up |
| Mission | eyebrow | 0 | up |
| Mission | h2 | 80 | up |
| Mission | tile 01 (좌상 hero) | 0 | scale |
| Mission | tile 02 (우상) | 100 | scale |
| Mission | tile 03 (좌하) | 180 | scale |
| Mission | tile 04 (우하) | 260 | scale |
| Mission | closing row | 200 | up |
| Samples | h2 | 0 | up |
| Samples | sub `<p>` | 80 | up |
| Samples | sample card 1 | 0 | up |
| Samples | sample card 2 | 120 | up |
| Samples | sample card 3 | 240 | up |
| Footer | line 1 (brand) | 0 | up |
| Footer | line 2 (Upstage 위탁고지) | 100 | up |
| Footer | line 3 (§109 disclaimer) | 180 | up |

순서·delay 변경은 본 spec patch 후 가능. ad-hoc 미허용.

---

## 5. 사용 예시

```tsx
import { useReveal } from "@/lib/useReveal";

export function MissionSection() {
  const eyebrow = useReveal({ delay: 0 });
  const heading = useReveal({ delay: 80 });
  const closing = useReveal({ delay: 200 });
  const t1 = useReveal({ delay: 0,   variant: "scale" });
  const t2 = useReveal({ delay: 100, variant: "scale" });
  const t3 = useReveal({ delay: 180, variant: "scale" });
  const t4 = useReveal({ delay: 260, variant: "scale" });

  return (
    <section data-testid="mission-section" className="py-24">
      <div ref={eyebrow.ref} className={eyebrow.className} style={eyebrow.style} data-reveal={eyebrow["data-reveal"]}>
        …
      </div>
      <h2 ref={heading.ref} className={`${heading.className} mb-9 text-3xl font-extrabold`} style={heading.style} data-reveal={heading["data-reveal"]}>
        …
      </h2>
      <div className="bento grid">
        <article ref={t1.ref} className={`${t1.className} tile hero`} style={t1.style} data-reveal={t1["data-reveal"]} data-testid="mission-tile-01">
          …
        </article>
        {/* t2 (data-testid="mission-tile-02"), t3 ("mission-tile-03"), t4 ("mission-tile-04") 동일 패턴 */}
      </div>
      <div ref={closing.ref} className={`${closing.className} closing`} style={closing.style} data-reveal={closing["data-reveal"]}>
        …
      </div>
    </section>
  );
}
```

`useReveal` 반환 4-key 를 일일이 prop 분해 — debugging 가독성 우선. helper (`spreadReveal(...)`) 도입은 시연 후 cleanup.

---

## 6. Acceptance criteria

- 페이지 첫 진입 (랜딩 `/`) 시 Hero 4 child + Numbers 4 item 이 §4 표 delay 그대로 stagger reveal
- 스크롤 down 으로 Mission 진입 시 eyebrow → h2 → 4 tile (scale 0.96 → 1) → closing 순 reveal
- Samples 섹션 진입 시 h2 → sub → 3 card stagger
- 모든 element 1-shot — 위로 scroll back 시 재실행 없음
- fast-scroll 시 (첫 트리거 시점 `intersectionRatio >= 0.5` 도달) stagger / transition 없이 즉시 visible (`.is-instant`) — devtools 로 첫 트리거 ratio 확인
- macOS / iOS `Reduce Motion` 토글 ON 상태에서 모든 reveal 즉시 visible · transition 0 · IntersectionObserver 미생성 (devtools 로 observer 존재 확인 시 0개)
- `useReveal` 호출당 IntersectionObserver 1개 인스턴스 생성 후 첫 트리거에 disconnect — leak 0
- 320 / 768 / 1024 / 1440 width 4종에서 reveal 정상 (rootMargin 동일 적용)
- variant 호출 = `up` 또는 `scale` 만 — `grep -rn 'variant: "fade"' frontend/src/` = 0건
- 분석 페이지 (`/analyze/:jobId`) · 리포트 페이지 (`/report/:reportId`) 에서 `useReveal` 호출 0건 (grep 검증)
- 기존 e2e (Tier 1 fake / Tier 2 streaming) 통과 — reveal 패턴이 SSE 흐름 / `data-testid` 식별자 무영향

---

## 7. Out of scope

- 본 spec 의 패턴을 분석 / 리포트 / admin 페이지로 확장 → R-9 폐기
- Mission · Samples · Hero 의 *콘텐츠* 변경 → mission-section spec / 기존 spec
- shadcn-animate / Framer Motion 도입 → R-1 폐기
- SSR / hydration 시점 reveal 깜빡임 — 본 spec 미수용 (시연 환경은 CSR 우선, hydration 직후 mount 에서 즉시 observer attach 가 충분)
- JS 비활성 환경 fallback → R-8 명시, 본 spec 미포함
- 모바일 landscape (height < 500px) 의 rootMargin 절대값 (-50px) 적정성 — 시연 디바이스 외 케이스
- `fade` variant — R-3 폐기. 필요 시 spec patch 로 재추가
- observer pool 화 (single IO + Map<Element, callback>) — R-1 폐기, 측정 후 frame drop 발견 시 검토
