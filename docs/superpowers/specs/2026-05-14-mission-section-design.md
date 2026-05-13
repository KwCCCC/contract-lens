# 2026-05-14 — Mission Section (Landing 신규 섹션)

랜딩 페이지에 추가될 *왜 만들었나 / 문제 정의 / 서비스 컨셉* 섹션 의 콘텐츠 · 시각 · `LandingPage.tsx` 안 삽입 위치. 본 spec 가 닫는 범위:

- 섹션 콘텐츠 SOT (eyebrow · h2 · bento 4 stat tile · closing 1줄 · 출처)
- bento 4 tile 의 톤 · 위치 · 비율 · typography (mockup v2 1:1)
- 새 컴포넌트 파일 `MissionSection.tsx` 의 props · 외부 의존성
- `LandingPage.tsx` 안 삽입 위치 (Hero 다음, SamplesSection 직전)
- 수치 출처 (사용자 v0 검증 완료) 명시

위임 (본 spec 가 닫지 않는 범위):
- 스크롤 reveal 애니메이션 (각 child 의 `useReveal` wrap + delay) → `2026-05-14-scroll-reveal-design.md`
- Hero / Samples / Footnote 보존 정책 → 본 spec 의 §5 "통합" 절에서 1줄 요약, 상세 변경은 scroll-reveal spec
- 디자인 토큰 (`ink/cta/paper`) · Pretendard font · `globals.css` CSS 변수 → 이미 적용됨 (`tailwind.config.ts` / `globals.css`)
- `/about` 별도 페이지 → brainstorming Q7 = a (랜딩 내 섹션) 채택, 별도 페이지 미생성

SSOT:
- mockup `_mockup-mission-section-v2.html` 가 시각·콘텐츠 1:1 SOT
- mockup `_mockup-landing-scroll-reveal.html` 의 Mission 섹션 블록이 통합 후 최종 형태 검증용

책임 범위 lock:
- Mission 역할 = problem framing only. "우리 서비스가 어떻게 해결하나" 의 시각적 증명 = SamplesSection 의 sample card 위임
- 4 stat = 전국 통계 인용 only. 개별 계약의 법률 평가 X. 변호사법 §109 회피 카피 검토 = SamplesSection / Report spec 책임 (본 spec 미포함)
- 출처 chip = 텍스트 only (기관명 권위 인용). 외부 link · footnote · 출처 list 페이지 미포함 (시연 환경 = demo URL 1회 노출, 외부 link = 이탈 risk)

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| M-1 | 섹션 위치 | Hero 의 Numbers strip 바로 아래 + SamplesSection 직전. brainstorming Q7 = a (랜딩 내 섹션). b (별도 `/about`) · c (a + 별도 페이지) · d (헤더/푸터 미니 카피) 폐기. 시연 demo URL 1회 노출 환경에서 즉시 미션 노출이 임팩트 |
| M-2 | 섹션 형식 = bento 4-tile (mockup v2) | mockup v1 의 한계/목표 axis · target chip · lede paragraph · goal bullet list 전면 폐기. v2 = eyebrow + h2 1줄 + 4 tile + closing 1줄. 사용자 피드백 "구구절절 → 핵심만" 반영 |
| M-3 | tile 콘텐츠 4 stat 확정 | tile 01 = **2조 678억 원** / "2025년 임금체불 신고액 · 3년 연속 사상 최대". tile 02 = **1만 9,577건** / "연간 부당해고 구제신청". tile 03 = **26.9%** / "부당해고 인정률 · 4건 중 1건만 인정". tile 04 = **매년 50%↑** / "5인 미만 사업장 사유로 각하" |
| M-4 | 헤더 카피 | eyebrow = `왜 만들었나 · Problem` (좌측 28px ink-400 horizontal rule + tag span). h2 = "근로계약, 가장 자주 맺지만 *가장 무방비합니다.*" (후반 em = ink-400 800w). lede paragraph 미사용 |
| M-5 | tile 톤 mapping | 01 좌상 hero `bg-ink-900 text-white` (1.55fr 와이드) · 02 우상 `bg-white border-ink-100 text-ink-900` (1fr) · 03 좌하 `bg-cta-700 text-white` (1fr accent) · 04 우하 `bg-ink-50 text-ink-900` (1fr soft). 가장 strike 한 숫자가 가장 큰 자리 + 강조 tile 1개 (cta-700) 로 rhythm. 색 톤 mapping = bento 조형 리듬 (디자인 ID) only, 데이터 위계 함의 X — 4 stat 모두 동등 정보 가치 |
| M-6 | tile 모서리 index | `01 / 02 / 03 / 04` index 각 tile 우상 모서리. `text-[11px] font-semibold tracking-[0.14em] uppercase opacity-50`. 편집 디자인 톤 — 기능 X, 시각 리듬 |
| M-7 | 반응형 grid | ≥880px = 1.55fr / 1fr 비대칭 (좌상 hero 와이드). 880~520px = `grid-cols-2` 균등 (tile 비율 깸). <520px = 1col stack. num typography 도 단계별 축소 (64 → 48px). 880px 이하 hero 시각 위계 약화 = 의도 (bento 반응형 표준, 좁은 viewport 일수록 위계 자연 약화). 880/520 = mission 전용 bento 분기, 페이지 다른 컴포넌트의 Tailwind 기본 sm (640) / md (768) 과 의도적으로 분리 — 시연 viewport ≥1280 기준 활성 |
| M-8 | closing row | "**계약서가 있다면 차이부터 확인하세요.** 표준·통계·판례와 조항별로 맞춰 차이만 추려 드립니다. 위법 여부는 가리지 않습니다." 우측에 출처 칩 `고용노동부 · 중앙노동위원회`. 상단 `border-t border-ink-100 pt-[22px] mt-7`. 카피 = 서명 전/후 모두 cover (시제 중립) + §109 행동 약속 톤 약화 |
| M-9 | 컴포넌트 분리 | 신규 파일 `frontend/src/features/landing/MissionSection.tsx`. props 없음 (정적 콘텐츠). 외부 의존성 = Tailwind tokens + `cn` util + (scroll-reveal spec 의) `useReveal`. test = `frontend/src/features/landing/__tests__/MissionSection.test.tsx` |
| M-10 | 수치 출처 (검증 완료) | 4 수치 + closing 출처 = brainstorming 단계 사용자 v0 검증 완료. 출처 표기 = §2.3 closing chip text only (`고용노동부 · 중앙노동위원회`). 별도 URL · footnote · v0 재검증 task 미포함 |

---

## 2. 콘텐츠 SOT

### 2.1 헤더

- eyebrow: `왜 만들었나 · Problem`
- h2: `근로계약, 가장 자주 맺지만 가장 무방비합니다.` (후반부 `가장 무방비합니다.` = `<em>` ink-400)

### 2.2 Bento 4 tile

| # | grid 위치 | 톤 | num | unit | label |
|---|---|---|---|---|---|
| 01 | 좌상 | `bg-ink-900 text-white` | `2조 678` | `억 원` | `2025년 임금체불 신고액 · 3년 연속 사상 최대` |
| 02 | 우상 | `bg-white border-ink-100 text-ink-900` | `1만 9,577` | `건` | `연간 부당해고 구제신청` |
| 03 | 좌하 | `bg-cta-700 text-white` | `26.9` | `%` | `부당해고 인정률 · 4건 중 1건만 인정` |
| 04 | 우하 | `bg-ink-50 text-ink-900` | `50` | `%↑` | `매년 5인 미만 사업장 사유로 각하 증가` |

grid template (mockup v2): `grid-template-columns: 1.55fr 1fr` × `grid-template-rows: auto auto` × 2x2. **컬럼** 폭 = 좌측 1.55fr (01/03 공유) / 우측 1fr (02/04 공유). 4 tile 의 *시각 차별* = bg/fg 톤 mapping only (M-5), 폭 차별 X.

tile 공통:
- container = `rounded-[20px] p-8 min-h-[220px] flex flex-col justify-between`
- num = `text-[64px] leading-[0.95] font-extrabold tracking-[-0.04em] tabular-nums word-break-keep-all`
- unit = `text-[28px] font-bold tracking-[-0.02em] ml-0.5`
- label = `text-[14.5px] font-semibold leading-[1.5] tracking-[-0.01em] word-break-keep-all`
- index = `absolute top-5 right-5 text-[11px] font-semibold tracking-[0.14em] uppercase opacity-50`
- ≤880px: num `text-[48px]`, unit `text-[22px]`, min-h `180px`

### 2.3 Closing

```
계약서가 있다면 차이부터 확인하세요. 표준·통계·판례와 조항별로 맞춰 차이만 추려 드립니다. 위법 여부는 가리지 않습니다.
                                                                              고용노동부 · 중앙노동위원회
```

- 좌 본문 = `text-[15px] text-ink-700 max-w-[680px]`, "계약서가 있다면 차이부터 확인하세요." = `font-bold text-ink-900`
- 우 출처 = `text-[11.5px] text-ink-400`
- 행 컨테이너 = `border-t border-ink-100 pt-[22px] mt-7 flex justify-between flex-wrap gap-6`

---

## 3. 컴포넌트 시그니처

```tsx
// frontend/src/features/landing/MissionSection.tsx
export function MissionSection(): JSX.Element;
// props 없음. 콘텐츠는 본 spec §2 SOT 그대로 hardcode (i18n 미적용 — wedge=한국어 단일)
```

내부 구조 (mockup v2 1:1):

```
<section className="py-24">
  <div>  {/* eyebrow */}
    <span>왜 만들었나 · Problem</span>
  </div>
  <h2>근로계약, 가장 자주 맺지만 <em>가장 무방비합니다.</em></h2>
  <div className="bento grid">
    <article className="tile hero">…</article>
    <article className="tile b">…</article>
    <article className="tile c">…</article>
    <article className="tile d">…</article>
  </div>
  <div className="closing">…</div>
</section>
```

container wrapper (`max-w-5xl mx-auto px-6`) = LandingPage 부모 `<div>` 가 이미 제공 — MissionSection 자체에 미포함 (Hero/SamplesSection 도 동일 패턴, 이중 wrapper 회피).

className 은 Tailwind utility 1차, 복합 stat tile 4종은 globals.css 의 utility class (`.tile`, `.bento`) 또는 inline arbitrary-value Tailwind. *구현 시 선택* — 본 spec 미특정 (둘 다 acceptance criteria 통과 가능).

---

## 4. 수치 출처

§2.2 의 4 수치 + closing 출처는 brainstorming 단계 사용자 v0 검증 완료. 출처 표기 = §2.3 closing chip text only (`고용노동부 · 중앙노동위원회`). 본 spec intro 의 *책임 범위 lock* 에 따라 URL · footnote · 외부 link · 출처 list 페이지 미포함.

향후 수치 차이 발견 시 (v1 이후): §2.2 표 + `MissionSection.tsx` 동기 patch. 별도 v0 재검증 task 미존재.

---

## 5. 통합 (LandingPage.tsx)

### 5.1 변경 대상

- `frontend/src/features/landing/LandingPage.tsx` — `<Hero/>` 호출 다음 줄에 `<MissionSection/>` 추가. `<SamplesSection>` 호출은 변경 없음 (기존 위치 유지). `<Footnote/>` 변경 없음
- `frontend/src/features/landing/MissionSection.tsx` — 신규
- `frontend/src/features/landing/__tests__/MissionSection.test.tsx` — 신규
- `frontend/src/features/landing/__tests__/LandingPage.test.tsx` — Mission 섹션 노출 확인 추가, Hero/Samples/Footnote 콘텐츠 보존 검증

### 5.2 변경 안 함

- `LandingPage.tsx` 의 `<BackgroundGrid/>` (35~55 라인) — 그대로 유지, Mission 섹션은 grid 위 자연 배치
- `<Hero/>` 내부 (h1 / lede / CTA / Numbers) — 카피 · 식별자 보존
- `<SamplesSection/>` · `<SampleCard/>` · `<UploadModal/>` — 변경 없음
- `data-testid="page-landing"` / `"hero-cta"` / `"upload-zone"` — 보존 (e2e 무영향)

> 단, landing-mockup-fidelity plan (2026-05-14) 으로 mockup 1:1 정합 시 Hero / SamplesSection / SampleCard / Footnote 의 카피·디자인·reveal wrap 변경 발생. 본 mission-section spec 의 책임 = Mission 섹션 콘텐츠·시각만.

### 5.3 reveal 애니메이션 결합

본 spec 는 *섹션 콘텐츠와 위치* 만 닫음. 각 child element 의 `useReveal()` wrap + stagger delay 는 `2026-05-14-scroll-reveal-design.md` 의 §4 delay 표가 SOT.

구현 결과 = 본 spec §3 의 *구조* + scroll-reveal spec §5 의 *reveal wrap* 결합. tile 의 `data-testid` + reveal 의 `ref` / `className` / `style` / `data-reveal` = 같은 `<article>` 에 공존, 무충돌.

---

## 6. Acceptance criteria

- `MissionSection` 컴포넌트가 LandingPage 의 Hero 다음 + Samples 직전 위치에 렌더
- eyebrow `왜 만들었나 · Problem` · h2 후반 em 처리 · bento 4 tile 의 num · unit · label · 위치 · 색이 §2 SOT 1:1
- ≥880px 에서 좌상 hero tile 이 우상보다 와이드 (1.55fr / 1fr)
- 880~520px 에서 2×2 균등 grid, 모든 tile 동일 폭
- <520px 에서 1col stack, num typography 축소
- 각 tile 우상 모서리에 `01 / 02 / 03 / 04` index 표시
- closing row 의 좌 본문 + 우 출처 chip 정렬 (flex justify-between flex-wrap)
- 모든 텍스트 contrast 4.5:1+ : white on ink-900 = 16:1 · white on cta-700 = 7:1 · ink-700 on paper = 11:1
- 320px 폭에서 가로 스크롤 0
- `data-testid="page-landing"` / `"hero-cta"` / `"upload-zone"` 보존 (기존 e2e 무영향)
- 신규 testid: `<section data-testid="mission-section">` wrapper + `<article data-testid="mission-tile-01..04">` 각 tile. LandingPage.test.tsx 의 노출 확인 = `getByTestId('mission-section')`. MissionSection.test.tsx 의 tile 별 num/unit/label 검증 = `mission-tile-NN` scope 내

---

## 7. Out of scope

- 스크롤 reveal 애니메이션 (`useReveal` wrap + delay) → scroll-reveal spec
- Hero 카피 · CTA · Numbers strip · SamplesSection · Footnote 변경 → 본 spec 미포함 (모두 보존)
- 다른 wedge (임대차 / 가맹) 의 Mission 콘텐츠 — 본 spec 는 근로계약 wedge 만
- 별도 `/about` 페이지 — 본 spec 폐기 (M-1)
- i18n / 다국어 — 한국어 단일
- 출처 클릭 시 외부 링크 — 본 spec 미포함 (텍스트 만)
