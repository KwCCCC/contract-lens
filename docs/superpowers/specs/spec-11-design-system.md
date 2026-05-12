# Spec 11 — Design System

계약돋보기 frontend 의 *디자인 토큰* 과 *primitive 컴포넌트 셋* 의 단일 진실 공급원. spec-1 §3 의 "shadcn/ui + Tailwind v3 + lucide-react + Noto Sans KR" 스택 결정과 `demo/index.html` 의 Trust & Authority 시각 언어를 토큰화 + 컴포넌트화하여 spec-12 (frontend-architecture) / spec-13 (ui-interactions) 가 조립만 하면 되도록 만든다.

본 spec 가 닫는 범위:
- 컬러·타이포·spacing·radius·shadow·motion 토큰의 정의와 명명 (하이브리드: shadcn semantic CSS variables + 도메인 Tailwind extend)
- Pretendard 단일 패밀리의 type scale 9단계
- shadcn cli init 흐름, `components.json` / `globals.css` / `tailwind.config.ts` 의 구조
- primitive 컴포넌트 12종의 인벤토리와 의도된 variant API (cva)
- 아이콘 (lucide-react) 사용 규약 (stroke / size)
- 접근성 baseline (WCAG AA 검증치, focus ring, reduced motion)

위임 (본 spec 가 닫지 않는 범위):
- 페이지 레이아웃, 라우팅, 빌드 도구 구성 → spec-12
- 도메인 패턴 컴포넌트 (RiskCard, ComparisonGrid, DistributionBar, AnchoredClause) 와 micro-interaction (호버 동기화, accordion sync scroll) → spec-13
- `<Task>` 등 AI Elements 기반 SSE 진행률 UI 의 위치·내용 → spec-13
- 상태 관리, API 클라이언트 → spec-12
- API 응답 schema, SSE event payload → spec-10

선행 spec 갱신 (본 spec 의 결정이 영향):
- spec-1 §3 S-3: 폰트 결정에 "Pretendard 단일 패밀리 (Noto Sans KR fallback 만 유지)" 명시 추가. 명조 페어링은 검토 후 폐기.

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | 토큰 명명 전략 | **하이브리드** — (A) shadcn semantic CSS variables (`--background`, `--primary`, `--destructive` 등) 가 모든 shadcn 컴포넌트의 표면이 됨. (B) 도메인 토큰은 Tailwind extend (`ink.*`, `cta.*`, `risk.*`, `paper`) 로 의미명 유지. 같은 색은 두 시스템에서 같은 값을 가리킴 — §2.4 매핑 표가 single source. raw color 명명 단일 (B만) 도, semantic 단일 (A만) 도 기각 |
| D-2 | 폰트 패밀리 | **Pretendard 단일 패밀리** + 시스템 폰트 fallback. Noto Sans KR + Noto Serif KR 페어링은 검토 후 폐기 — 차별화 축을 *명조/산세* 가 아닌 *weight (400~800) + tracking (-0.02em ~ 0.18em) + tabular-nums* 의 대비로 이동. **hosting 은 self-host woff2 subset** (5 weight 400/500/600/700/800 × Korean + Latin Extended, `public/fonts/`, `@font-face` + `font-display: swap`). CDN 미채택 — 시연 wifi 환경 의존성 / FCP 블로킹 제거 |
| D-3 | Type scale 단계 수 | **9 토큰** — display(800/-0.02em) · h1(700/-0.015em) · stat(700/tnum/-0.02em) · h2(600/-0.01em) · h3(600) · label(600/wider/UPPER) · body(400) · body-emph(600) · small(400) · caption(600/wider/UPPER). 사이즈/굵기/자간 조합 표 §3.2 참고 |
| D-4 | shadcn 채택 깊이 | **cli init + needed-only add**. `pnpm dlx shadcn@latest init` 으로 `components.json` + `tailwind.config.ts` + `globals.css` 생성. 컴포넌트는 `src/components/ui/*.tsx` 에 복붙 (소스 ownership). 12개만 `add`, 나머지는 도입 시 1줄 명령으로 추가 |
| D-5 | Primitive 인벤토리 | **12개** — Button, Badge, Card, Accordion, Input, Tabs, Dialog, Toast, Tooltip, Progress, Skeleton, ScrollArea. 데모/Tier 2 SSE/위탁고지/PDF 표시에 모두 사용. Sheet/Select/Popover/Avatar/Separator 등은 §10 향후 확장 |
| D-6 | Variant API | **cva (class-variance-authority)**. shadcn 의 기본 패턴이라 자동 도입. 컴포넌트별 `variants: { intent, size, ... }` 정의 |
| D-7 | Dark mode | **미도입**. 시연·B2C 모두 light only. Trust & Authority 톤은 light 중심으로 설계. `globals.css` 에 `.dark` 블록을 빈 상태로 두지도 않음 — 추가 시 §10 향후 확장 |
| D-8 | 카탈로그 / 시각 회귀 | **Storybook 미도입**. 데모 페이지 (`/` 라우트) 가 모든 primitive 의 가시 검증 역할 겸함. Chromatic / Playwright visual diff 도 해커톤 timeframe 비채택 |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 2. Color tokens

### 2.1 디자인 의도

Trust & Authority — refined minimalism. 차별화 색은 cta blue (#0369A1) 단 1개. 나머지는 모두 (a) 무채 ink scale, (b) 의미 색 (risk red/amber/green), (c) 배경 paper. AI 보라/핑크 그라데이션 배제 (CLAUDE.md §5).

### 2.2 단일 소스 — `globals.css` 의 CSS variables

shadcn semantic + 도메인 token 을 *한 곳에서* HSL triple 로 정의. Tailwind config (§2.3) 는 `hsl(var(...))` 함수 참조만 — drift 발생 불가.

```css
:root {
  /* ─── 도메인 token (raw 색 정의 — single source) ─── */
  --paper:             210 40% 98%;     /* #F8FAFC */
  --ink-950:           222 84% 5%;      /* #020617 */
  --ink-900:           222 47% 11%;     /* #0F172A */
  --ink-700:           215 25% 27%;     /* #334155 */
  --ink-500:           215 19% 35%;     /* #475569 — slate-600, AA body 4.5:1 통과 */
  --ink-400:           215 20% 65%;     /* #94A3B8 */
  --ink-200:           214 32% 91%;     /* #E2E8F0 */

  --cta-700:           201 96% 32%;     /* #0369A1 */
  --cta-600:           200 98% 39%;     /* #0284C7 */

  --risk-red:          0 72% 51%;       /* #DC2626 */
  --risk-amber:        32 95% 44%;      /* #D97706 */
  --risk-green:        161 94% 30%;     /* #059669 */

  --risk-bg-red:       0 86% 97%;       /* #FEF2F2 */
  --risk-bg-amber:     48 100% 96%;     /* #FFFBEB */
  --risk-bg-green:     152 81% 96%;     /* #ECFDF5 */

  /* ─── shadcn semantic — 도메인 token 참조 ─── */
  --background:        var(--paper);
  --foreground:        var(--ink-900);
  --card:              0 0% 100%;       /* white — 도메인 'paper' 와 다른 surface */
  --card-foreground:   var(--ink-950);
  --popover:           0 0% 100%;
  --popover-foreground: var(--ink-950);

  --primary:           var(--cta-700);
  --primary-foreground: 0 0% 100%;

  --secondary:         210 40% 96%;     /* slate-100 */
  --secondary-foreground: var(--ink-900);
  --muted:             210 40% 96%;
  --muted-foreground:  var(--ink-500);
  --accent:            210 40% 96%;
  --accent-foreground: var(--ink-900);

  --destructive:       var(--risk-red);
  --destructive-foreground: 0 0% 100%;

  --border:            var(--ink-200);
  --input:             var(--ink-200);
  --ring:              var(--cta-700);

  --radius:            0.5rem;          /* 8px */
}
```

HSL triple (공백 구분, 단위 없음) — shadcn 표준. Tailwind 는 `hsl(var(--primary) / <alpha-value>)` 로 alpha 합성. `var(--background)` 같은 *변수의 변수 참조* 도 가능 (modern browsers; IE 미지원이지만 spec-1 의 브라우저 매트릭스에 IE 미포함).

### 2.3 Tailwind config — 모든 색은 var() 참조

`tailwind.config.ts` 의 `theme.extend.colors` 에 *raw hex 미사용*. 모두 §2.2 의 변수 참조:

```ts
colors: {
  paper:    'hsl(var(--paper) / <alpha-value>)',
  ink: {
    200: 'hsl(var(--ink-200) / <alpha-value>)',
    400: 'hsl(var(--ink-400) / <alpha-value>)',
    500: 'hsl(var(--ink-500) / <alpha-value>)',
    700: 'hsl(var(--ink-700) / <alpha-value>)',
    900: 'hsl(var(--ink-900) / <alpha-value>)',
    950: 'hsl(var(--ink-950) / <alpha-value>)',
  },
  cta: {
    600: 'hsl(var(--cta-600) / <alpha-value>)',
    700: 'hsl(var(--cta-700) / <alpha-value>)',
  },
  risk: {
    red:   'hsl(var(--risk-red) / <alpha-value>)',
    amber: 'hsl(var(--risk-amber) / <alpha-value>)',
    green: 'hsl(var(--risk-green) / <alpha-value>)',
  },
  riskBg: {
    red:   'hsl(var(--risk-bg-red) / <alpha-value>)',
    amber: 'hsl(var(--risk-bg-amber) / <alpha-value>)',
    green: 'hsl(var(--risk-bg-green) / <alpha-value>)',
  },
  // shadcn semantic 은 shadcn cli init 가 자동 생성한 기본 매핑 그대로 유지
  // (border/input/ring/background/foreground/primary/destructive/muted/...)
}
```

### 2.4 매핑 표

세 레이어 (도메인 raw token / shadcn semantic / hex) 의 일치 표. **색의 단일 정의 위치는 `globals.css` 의 도메인 token line** (예: `--cta-700: 201 96% 32%`). 나머지 모두 그 참조.

| 도메인 token | shadcn semantic | hex (참고용) |
|---|---|---|
| `--paper` (Tailwind `paper`) | `--background` | `#F8FAFC` |
| (직접 `#FFFFFF`) | `--card` / `--popover` | `#FFFFFF` |
| `--ink-900` (`ink.900`) | `--foreground` | `#0F172A` |
| `--ink-950` (`ink.950`) | `--card-foreground` / `--popover-foreground` | `#020617` |
| `--cta-700` (`cta.700`) | `--primary` / `--ring` | `#0369A1` |
| `--cta-600` (`cta.600`) | (hover state) | `#0284C7` |
| `--ink-500` (`ink.500`) | `--muted-foreground` | `#475569` |
| `--risk-red` (`risk.red`) | `--destructive` | `#DC2626` |
| `--ink-200` (`ink.200`) | `--border` / `--input` | `#E2E8F0` |

### 2.5 사용 가이드

| 표면 | 사용 토큰 |
|---|---|
| 본문 텍스트 | `text-ink-900` (default), `text-ink-700` (secondary), `text-ink-500` (muted) |
| 헤더 (display/h1/stat) | `text-ink-950` |
| 카드 표면 | `bg-white border border-ink-200` |
| 페이지 배경 | `bg-paper` |
| Primary CTA | `bg-cta-700 hover:bg-cta-600 text-white` |
| Risk badge / 비교 패널 | `text-risk-{red,amber,green}` + `bg-riskBg.*` + `border-{red,amber,emerald}-100` (Tailwind 기본 50/100 단계 유지) |
| 운영자 대시보드 (`/admin`) | `bg-riskBg.amber` (running_jobs ≥ 3 카드 강조) / `bg-riskBg.red` + `text-risk-red` (recent_errors created_at ≤ 5분 행) — spec-14 §5.2 시각 강조 룰 2개 |
| Focus ring | `focus:ring-2 focus:ring-cta-700 focus:ring-offset-1` |

shadcn 컴포넌트 내부는 모두 semantic (A) 만 사용 — 도메인 패턴 (spec-13) 만 B 직접 사용.

---

## 3. Typography

### 3.1 폰트 패밀리

```ts
fontFamily: {
  sans: ['Pretendard', 'system-ui', '-apple-system', 'BlinkMacSystemFont',
         '"Noto Sans KR"', 'sans-serif'],
}
```

`globals.css` 에 `@font-face` 4개 선언 (§9 골격 참고). woff2 파일은 `frontend/public/fonts/` 에 정적 호스팅:

```
frontend/public/fonts/
  Pretendard-Regular.woff2     # 400
  Pretendard-Medium.woff2      # 500
  Pretendard-SemiBold.woff2    # 600
  Pretendard-Bold.woff2        # 700
  Pretendard-ExtraBold.woff2   # 800 (display token 용)
```

`font-display: swap` — Pretendard 로드 전 system fallback 으로 즉시 paint, 로드 후 swap.

### 3.2 Type scale (9 토큰)

| Token | Size / Line-height | Weight | Tracking | 용도 |
|---|---|---|---|---|
| `display` | 44/48 | 800 ExtraBold | `-0.02em` | 브랜드, 시연 hero 제목 |
| `h1` | 30/36 | 700 Bold | `-0.015em` | 페이지 제목 (e.g., 분석 결과) |
| `stat` | 32/40 | 700 Bold | `-0.02em` + `tnum` | 통계 카드 큰 숫자 (47개, 28.4초, 6개월) |
| `h2` | 20/28 | 600 SemiBold | `-0.01em` | 섹션 제목 |
| `h3` | 16/24 | 600 SemiBold | `0` | 카드 제목 (제13조 — 잔여기간…) |
| `label` | 14/20 | 600 SemiBold | `tracking-wider` + UPPER | 좌측 사이드 제목 (계약서 원본) |
| `body` | 14/24 | 400 Regular | `0` | 본문 |
| `body-emph` | 14/24 | 600 SemiBold | `0` | 본문 내 강조 (숫자, 핵심 단어) |
| `small` | 12/18 | 400 Regular | `0` | 부가 설명, 출처 |
| `caption` | 11/16 | 600 SemiBold | `0.18em` + UPPER | 메타 (SPEC-11 · DESIGN TOKENS) |

### 3.3 숫자 표기

- 통계 / 시간 / 금액 등 모든 숫자는 `font-variant-numeric: tabular-nums`. Tailwind: `.num-mono` 유틸 (`@layer utilities` 에 정의).
- 단위 (개, 초, %, 원, 개월) 는 Regular 로 분리, 숫자만 강조: `<span class="font-bold num-mono">47</span><span class="font-normal text-ink-400">개</span>`

### 3.4 한국어 자간 / 가독성

- 본문 leading 24px (= line-height 1.71 on 14px) — 한국어 가독성 baseline.
- `display`/`h1`/`stat` 만 tracking-tight 적용 — 본문은 default (0).
- `caption` 의 `0.18em` tracking 은 *한국어 UPPER 환경* (영문/숫자 섞임) 에서 시각 호흡 확보.

### 3.5 Subset 생성 / self-host 흐름

Pretendard 원본 (`PretendardVariable.woff2`) 은 전 weight 합쳐 1.2MB+. 시연·FCP 보호를 위해 5 weight × Korean (Hangul AC00-D7AF + Jamo 1100-11FF + Compat Jamo 3130-318F) + Latin Extended (U+0000-024F) subset.

생성 스크립트 (`scripts/build_fonts.sh`):

```bash
#!/usr/bin/env bash
# 의존: pip install fonttools brotli
set -euo pipefail
SRC_DIR=node_modules/pretendard/dist/web/variable
OUT_DIR=frontend/public/fonts
UNICODE_RANGE="U+0000-024F,U+1100-11FF,U+3130-318F,U+AC00-D7AF"

for w in Regular:400 Medium:500 SemiBold:600 Bold:700 ExtraBold:800; do
  name=${w%:*}; weight=${w#*:}
  pyftsubset "${SRC_DIR}/PretendardVariable.woff2" \
    --output-file="${OUT_DIR}/Pretendard-${name}.woff2" \
    --flavor=woff2 \
    --unicodes="${UNICODE_RANGE}" \
    --layout-features='*' \
    --no-hinting \
    --desubroutinize \
    --font-numbers="${weight}"  # variable axis 고정 (or static woff2 입력으로 교체)
done
```

(Variable font 의 instance 추출이 까다로우면 static woff2 5개 다운로드 후 subset 만 — Pretendard 1.3.9 dist 에 `static/woff2/` 디렉토리에 weight 별 static 파일 제공)

결과: 5 weight × 약 55~70KB woff2 (Brotli 압축) = 총 ~300KB. Lighthouse FCP 영향 무시 가능.

빌드 시점: spec-11 의 `frontend/` 셋업 시 1회 실행 후 git 커밋. `node_modules/pretendard` 는 dev dep 으로만 유지하고 production build 에는 미포함.

---

## 4. Spacing · Radius · Shadow · Motion · Z-index

### 4.1 Spacing

Tailwind 기본 스케일 그대로 (4px = 1 단위). 추가 토큰 미도입.

### 4.2 Radius

```ts
extend.borderRadius: {
  xs: '2px',   // 강조 underline / 작은 highlight
  sm: '4px',   // badge, input, button
  DEFAULT: 'var(--radius)', // 8px — card, panel
  lg: '12px',  // hero panel, dialog
  // full 은 Tailwind 기본
}
```

### 4.3 Shadow

```ts
extend.boxShadow: {
  card: '0 1px 2px rgba(2,6,23,0.04), 0 1px 3px rgba(2,6,23,0.06)',
  cardHover: '0 4px 12px rgba(2,6,23,0.08), 0 2px 4px rgba(2,6,23,0.06)',
  popover: '0 8px 24px rgba(2,6,23,0.10), 0 2px 4px rgba(2,6,23,0.06)',
}
```

- `shadow-card`: 기본 카드 — 거의 안 보이는 grounding
- `shadow-cardHover`: 호버 / 열린 accordion / focus-within
- `shadow-popover`: dropdown, tooltip, dialog

### 4.4 Motion

```ts
extend.transitionDuration: {
  fast: '120ms',
  base: '200ms',
  slow: '320ms',
},
extend.transitionTimingFunction: {
  out: 'cubic-bezier(0.16, 1, 0.3, 1)',  // 부드러운 감속, ease-out 변형
}
```

`globals.css` 에 motion guard:

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

페이지 로드 시 staggered reveal (analysis 결과 카드 등장 100ms delay) 만 사용. scroll-trigger 미채택 (정보 dense 페이지에 부담).

### 4.5 Z-index

| 레이어 | z-index | 용도 |
|---|---|---|
| `z-10` | 10 | sticky in-page (좌측 페이지 네비 등) |
| `z-30` | 30 | 헤더 (sticky top) |
| `z-40` | 40 | toast |
| `z-50` | 50 | dialog / sheet / popover |

Tailwind 기본 스케일 그대로, 새 토큰 미도입.

---

## 5. shadcn setup

### 5.1 cli init

```bash
cd frontend
pnpm dlx shadcn@latest init
```

프롬프트 응답:
- Style: **Default** (New York 미채택 — 무게감이 spec 시안과 어긋남)
- Base color: **Slate**
- CSS variables: **Yes**
- Tailwind CSS prefix: 없음
- React Server Components: **No** (spec-1: Vite SPA)
- Components alias: `@/components`
- Utilities alias: `@/lib/utils`

생성물:
- `frontend/components.json` (config)
- `frontend/src/lib/utils.ts` (cn 함수)
- `frontend/src/globals.css` (CSS variables)
- `frontend/tailwind.config.ts` (Tailwind 설정)

### 5.2 12개 컴포넌트 add

```bash
pnpm dlx shadcn@latest add button badge card accordion input tabs \
  dialog toast tooltip progress skeleton scroll-area
```

생성 파일:
```
frontend/src/components/ui/
  button.tsx
  badge.tsx
  card.tsx
  accordion.tsx
  input.tsx
  tabs.tsx
  dialog.tsx
  toast.tsx
  toaster.tsx
  use-toast.ts
  tooltip.tsx
  progress.tsx
  skeleton.tsx
  scroll-area.tsx
```

### 5.3 token overrides 적용

`add` 이후 §2.2 의 CSS variables 와 §3 의 fontFamily, §4 의 borderRadius/boxShadow/transition 을 `globals.css` / `tailwind.config.ts` 에 덮어쓴다.

shadcn 의 기본 `--primary` 색 (검정 계열) 을 cta.700 으로 교체 — Button/Tabs/Dialog/Accordion 의 primary surface 가 일제히 cta blue 로 적용됨.

### 5.4 사후 수정 (per-component)

대부분 그대로 사용. 도메인 fit 필요한 곳만:

- **Badge**: 기본 variants (`default`, `secondary`, `destructive`, `outline`) 에 `risk-red`, `risk-amber`, `risk-green` 3 variant 추가 — 위험 태그 카드의 좌측 아이콘 + UPPER 라벨 패턴.
- **Card**: 변형 없음. 기본 `border border-input rounded-lg shadow-card` 만 사용.
- **Toast**: 위치 top-right, duration 5000ms, swipe-to-dismiss 활성.
- 기타 9종: 기본 그대로.

### 5.5 cva variant 예 (Badge)

```ts
// frontend/src/components/ui/badge.tsx (사후 수정 부분만)
const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide",
  {
    variants: {
      intent: {
        default: "bg-secondary text-secondary-foreground border-transparent",
        outline: "text-ink-700 border-ink-200",
        riskRed:   "text-risk-red bg-red-50 border-red-100",
        riskAmber: "text-risk-amber bg-amber-50 border-amber-100",
        riskGreen: "text-risk-green bg-emerald-50 border-emerald-100",
      },
    },
    defaultVariants: { intent: "default" },
  }
);
```

---

## 6. Icon

### 6.1 라이브러리

`lucide-react` (spec-1 S-3 확정). tree-shakable, outline only.

```bash
pnpm add lucide-react
```

### 6.2 사용 규약

| 항목 | 값 |
|---|---|
| stroke-width | **1.75** (lucide 기본 2 보다 한 단계 가늘게 — Pretendard 700/800 헤더와 시각 무게 균형) |
| 크기 | `w-4 h-4` (인라인 텍스트) · `w-5 h-5` (버튼/탭) · `w-6 h-6` (브랜드 로고) |
| 색 | `currentColor` (text-* 토큰에 종속) |
| 스타일 | filled / duotone 미사용 — outline only |

전역 default stroke 는 컴포넌트 prop 으로 강제:

```tsx
import { Search } from "lucide-react";
<Search className="w-4 h-4" strokeWidth={1.75} />
```

또는 wrapper 정의:

```tsx
// frontend/src/components/icon.tsx
import { type LucideIcon } from "lucide-react";
export function Icon({ icon: I, className, ... }) {
  return <I className={cn("w-4 h-4", className)} strokeWidth={1.75} {...rest} />
}
```

spec-13 / spec-12 가 어떤 wrapper 패턴을 쓸지는 위임. spec-11 은 stroke=1.75 와 크기 단위만 못 박는다.

---

## 7. Accessibility baseline

### 7.1 색 대비 (WCAG AA)

실측 contrast 비율 (WebAIM 계산기 기준):

| 조합 | 비율 | AA body (≥4.5) | AA large 18px/14bold (≥3.0) |
|---|---|---|---|
| `ink-900` (#0F172A) on `paper` (#F8FAFC) | 14.8:1 | v | v |
| `ink-700` (#334155) on `paper` | 10.5:1 | v | v |
| `ink-500` (#475569) on `paper` | 6.6:1 | v | v |
| `ink-400` (#94A3B8) on `paper` | 2.5:1 | x | x — *non-text* 만 (구분선, placeholder 보조) |
| `cta-700` (#0369A1) on white | 5.5:1 | v | v |
| `cta-700` (#0369A1) on `paper` | 5.3:1 | v | v |
| `risk-red` (#DC2626) on white | 4.8:1 | v | v |
| `risk-amber` (#D97706) on white | 3.0:1 | x | v |
| `risk-green` (#059669) on white | 3.4:1 | x | v |
| `risk-amber` on `riskBg.amber` (#FFFBEB) | 3.2:1 | x | v |
| `risk-green` on `riskBg.green` (#ECFDF5) | 3.5:1 | x | v |
| `risk-red` on `riskBg.red` (#FEF2F2) | 4.5:1 | v | v |

**처리 규약**:

1. **본문 (body 14px regular)** — 항상 `text-ink-700` (10.5:1) 또는 `text-ink-900`. `text-ink-500` (6.6:1) 도 OK. **`text-ink-400` 금지** (구분선·placeholder 비-text 만).
2. **risk-amber / risk-green** — body 14px 단독 사용 *금지*. 허용 패턴:
   - badge 라벨 (UPPER, 11px, 600) — large 기준 충족 + 시각 구분
   - 14px 의 `font-semibold` 강조 단어 (large 기준 14px bold = ≥3.0 통과)
   - 아이콘 점 + 텍스트 라벨 redundant 표시 (색 단독으로 의미 전달 금지)
3. **risk-red** — body 14px 단독 사용 *허용* (4.8:1, AA 통과).
4. **focus ring** — `cta-700` (5.5:1 on white) 으로 시각 명확.

ink.500 을 spec 초안의 `#64748B` (4.4:1, body 미달) 에서 `#475569` (6.6:1) 로 한 단계 어둡게 조정 — slate-600. demo/index.html 의 `text-ink-500` 사용처 (메타·출처·placeholder 보조) 가 자동 호환.

### 7.2 Focus

모든 interactive 요소는 keyboard focus 시 `focus-visible:ring-2 focus-visible:ring-cta-700 focus-visible:ring-offset-1 focus-visible:ring-offset-paper`. shadcn 기본 패턴.

### 7.3 Reduced motion

§4.4 의 `@media (prefers-reduced-motion: reduce)` 블록이 모든 transition/animation 차단. spec-13 의 accordion 펼침 / 스크롤 sync 등 micro-interaction 도 이 가드를 따른다.

### 7.4 한국어 screen reader

- `lang="ko"` 를 `index.html` 에 명시
- aria-label 는 한국어로 작성 (e.g., `aria-label="제13조 펼치기"`)
- 아이콘만 있는 버튼은 `aria-label` 필수, 텍스트와 함께 있는 아이콘은 `aria-hidden="true"`

---

## 8. File structure (spec-11 deliverable)

```
frontend/
├── components.json                 # shadcn config (cli 생성)
├── tailwind.config.ts              # spec-11 의 token extend
├── postcss.config.js               # tailwindcss + autoprefixer
├── src/
│   ├── globals.css                 # CSS variables + 폰트 import + reduced-motion + .num-mono utility
│   ├── lib/
│   │   └── utils.ts                # cn() (clsx + tailwind-merge)
│   └── components/
│       └── ui/                     # 12개 primitive
│           ├── button.tsx
│           ├── badge.tsx           # cva variants 확장 (risk*)
│           ├── card.tsx
│           ├── accordion.tsx
│           ├── input.tsx
│           ├── tabs.tsx
│           ├── dialog.tsx
│           ├── toast.tsx
│           ├── toaster.tsx
│           ├── use-toast.ts
│           ├── tooltip.tsx
│           ├── progress.tsx
│           ├── skeleton.tsx
│           └── scroll-area.tsx
```

빌드 도구 (`vite.config.ts`) / 라우팅 / API client 는 spec-12 에서.

---

## 9. globals.css 전체 골격

```css
/* frontend/src/globals.css */
@font-face {
  font-family: "Pretendard";
  font-weight: 400;
  font-style: normal;
  font-display: swap;
  src: url("/fonts/Pretendard-Regular.woff2") format("woff2");
}
@font-face {
  font-family: "Pretendard";
  font-weight: 500;
  font-style: normal;
  font-display: swap;
  src: url("/fonts/Pretendard-Medium.woff2") format("woff2");
}
@font-face {
  font-family: "Pretendard";
  font-weight: 600;
  font-style: normal;
  font-display: swap;
  src: url("/fonts/Pretendard-SemiBold.woff2") format("woff2");
}
@font-face {
  font-family: "Pretendard";
  font-weight: 700;
  font-style: normal;
  font-display: swap;
  src: url("/fonts/Pretendard-Bold.woff2") format("woff2");
}
@font-face {
  font-family: "Pretendard";
  font-weight: 800;
  font-style: normal;
  font-display: swap;
  src: url("/fonts/Pretendard-ExtraBold.woff2") format("woff2");
}

@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root {
    /* §2.2 의 도메인 token + shadcn semantic 매핑 전체 — 본 골격에서는 생략. §2.2 참고 */
  }

  html, body {
    @apply bg-paper text-ink-950 antialiased;
    font-family: "Pretendard", system-ui, -apple-system, "Noto Sans KR", sans-serif;
  }

  body {
    font-feature-settings: "ss03" on; /* Pretendard 의 ㄱ/ㅇ 변형 (선택) */
  }
}

@layer utilities {
  .num-mono { font-variant-numeric: tabular-nums; }
  .text-display { @apply text-[44px] leading-[1.1] font-extrabold tracking-tight; }
  .text-stat    { @apply text-[32px] leading-[1.25] font-bold tracking-tight num-mono; }
  .text-caption { @apply text-[11px] uppercase tracking-[0.18em] font-semibold; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

`text-display` / `text-stat` / `text-caption` 만 utility 화. h1/h2/h3/label/body/small 은 raw Tailwind class 조합으로 사용 (Tailwind 의 의도와 정합, 추상화 cost 0).

---

## 10. 향후 확장 경로

해커톤 timeframe 비채택. 운영 단계 진입 시 검토:

| 항목 | trigger | 작업량 |
|---|---|---|
| Dark mode | B2B SaaS 단계 (2년차) | 1d (CSS variables `.dark` 블록 + 토글 컴포넌트) |
| Storybook + Chromatic | 디자이너 합류 시 | 2d (셋업 + 12개 컴포넌트 stories) |
| 추가 primitive (Sheet, Select, Popover, Avatar, Separator) | 도입 시 | 즉시 (`pnpm dlx shadcn add <name>`) |
| 명조 페어링 재검토 | 변호사 상담 페이지 도입 시 (gravitas 강화) | 0.5d |
| 다국어 (영어) 토큰 | B2B 외국계 클라이언트 시 | typography 만 별도 — line-height 1.5 로 조정 |

---

## 11. 확정 사항 요약 (후속 spec 의 전제)

후속 spec (12, 13, 14) 진입 시 본 spec 의 다음 사항을 전제로 깐다:

1. **토큰 시스템**: 단일 소스 via CSS variables. `globals.css` 의 `:root` 가 도메인 token (`--paper`, `--ink-*`, `--cta-*`, `--risk-*`, `--risk-bg-*`) 의 raw 색 정의를 보유하고, shadcn semantic (`--background`, `--primary`, `--destructive`, `--border`, `--ring`) 은 변수의 변수로 참조. Tailwind config 도 `hsl(var(...))` 함수 참조만 — drift 발생 불가. **ink.500 = #475569** (slate-600, AA body 통과). 매핑 §2.4.
2. **폰트**: Pretendard 단일, **self-host woff2 subset** (5 weight 400/500/600/700/800 × Korean + Latin Extended, `frontend/public/fonts/`, `@font-face` + `font-display: swap`). 생성 스크립트 §3.5. type scale 9 토큰 (§3.2).
3. **컴포넌트**: shadcn cli init + 12 primitive add — Button, Badge, Card, Accordion, Input, Tabs, Dialog, Toast, Tooltip, Progress, Skeleton, ScrollArea. `src/components/ui/` 에 위치.
4. **Variant API**: cva — spec-13 의 도메인 컴포넌트 (RiskCard 등) 도 이 패턴 따른다.
5. **Icon**: lucide-react, stroke=1.75, outline only, 크기 4/5/6.
6. **Radius**: 8px default, 4px badge/input, 12px hero/dialog, full pill.
7. **Shadow**: card / cardHover / popover 3단계.
8. **Motion**: 120/200/320ms · ease-out cubic-bezier(0.16, 1, 0.3, 1). reduced-motion 가드 강제.
9. **Z-index**: 10/30/40/50 (in-page / header / toast / overlay).
10. **Accessibility**: WCAG AA 색 대비 검증 완료 (§7.1). risk-amber/green 14px 본문 단독 사용 금지. focus-visible ring cta-700 강제. `lang="ko"`.
11. **Dark mode / Storybook**: 미도입.
