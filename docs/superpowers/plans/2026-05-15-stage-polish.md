# 분석 단계 폴리쉬 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 분석 페이지의 (1) 에이전트 4 라벨 이름 변경, (2) Document Reading + Extraction 디테일 패널 motion 추가.

**Architecture:** 두 트랙은 독립 — Track 1 은 `frontend/src/i18n/agent-labels.ts` 의 4 entry 와 두 테스트 픽스처만, Track 2 는 `globals.css` 에 keyframe 5개 추가 + `DocumentReadingDetail.tsx` / `ExtractionDetail.tsx` 두 컴포넌트에 motion 클래스 적용. 새 의존성 0.

**Tech Stack:** TypeScript, React, Vite, Vitest, Tailwind CSS, 프로젝트 `al-*` keyframe 네이밍 규약.

**Spec:** `docs/superpowers/specs/2026-05-15-stage-polish-design.md`

**Working directory:** `/Users/kwcheon/upstage-hakathon/.claude/worktrees/analyze-page-redesign` (모든 셸 명령은 이 워크트리 루트 기준. `cd frontend && pnpm <cmd>`)

---

## Task 1: 에이전트 4 라벨 이름 변경

`AGENT_LABEL` 의 `name` 필드 4개를 변경하고 영향 받는 두 테스트 픽스처도 갱신한다.

**Files:**
- Modify: `frontend/src/i18n/agent-labels.ts`
- Modify: `frontend/src/i18n/__tests__/labels.test.ts`
- Modify: `frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx`

---

- [ ] **Step 1: 테스트 단언 갱신 (failing)**

`frontend/src/i18n/__tests__/labels.test.ts` — 기존 `expect(AGENT_LABEL.a.name).toBe("기준 검토")` / `expect(AGENT_LABEL.judge.name).toBe("종합 검토")` 두 단언을 다음으로 교체. 동시에 b/verifier 도 명시적으로 단언해 4개 다 커버:

```ts
expect(AGENT_LABEL.a.name).toBe("기준 검토 에이전트");
expect(AGENT_LABEL.b.name).toBe("사례 검토 에이전트");
expect(AGENT_LABEL.judge.name).toBe("종합 검토 에이전트");
expect(AGENT_LABEL.verifier.name).toBe("분석 내용 검증 에이전트");
```

`frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx` line 31-32 의 두 `expect(text).toContain(...)` 단언을 다음으로 교체:
```tsx
expect(text).toContain("기준 검토 에이전트");
expect(text).toContain("분석 내용 검증 에이전트");
```

---

- [ ] **Step 2: 테스트 실패 확인**

Run:
```
cd frontend && pnpm test src/i18n/__tests__/labels.test.ts src/features/analyze/__tests__/ClauseTrace.test.tsx
```

Expected: FAIL — 새 이름들과 단언이 어긋남.

---

- [ ] **Step 3: `agent-labels.ts` 의 name 4개 변경**

`frontend/src/i18n/agent-labels.ts` 의 `AGENT_LABEL` 객체를 다음으로 교체 (`role` 필드는 유지):

```ts
export const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a: { name: "기준 검토 에이전트", role: "표준계약서 대조" },
  b: { name: "사례 검토 에이전트", role: "판례·업종 통계" },
  judge: { name: "종합 검토 에이전트", role: "결론 정리" },
  verifier: { name: "분석 내용 검증 에이전트", role: "법률 표현 검사" },
};
```

---

- [ ] **Step 4: 잔존 하드코딩 점검**

Run:
```
git grep -n "기준 검토\|사례 검토\|종합 검토\|표현 점검" -- frontend/src
```

Expected:
- agent-labels.ts 의 새 이름 4개 (이 자체는 컨벤션상 단일 소스)
- labels.test.ts 의 새 단언 4개
- ClauseTrace.test.tsx 의 새 단언 2개
- 그 외 어디에도 "기준 검토" / "사례 검토" / "종합 검토" / "표현 점검" 의 옛 형태가 남아있지 않아야 함. 만약 남아있으면 그 위치도 같은 패턴으로 갱신 (예: `git grep` 결과에 별 파일/컴포넌트가 등장하면 그 컴포넌트가 라벨을 하드코딩하고 있다는 뜻 — `AGENT_LABEL` 을 import 해 사용하도록 리팩토링 권장. 다만 본 워크트리에는 검색 시점에 그런 위치가 없음을 확인. 발견되면 단순 문자열 교체로 진행).

---

- [ ] **Step 5: 테스트 통과 확인 + 게이트**

Run:
```
cd frontend && pnpm test src/i18n/__tests__/labels.test.ts src/features/analyze/__tests__/ClauseTrace.test.tsx
cd frontend && pnpm test
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```

Expected: 모두 그린.

---

- [ ] **Step 6: 커밋**

```
git add frontend/src/i18n/agent-labels.ts frontend/src/i18n/__tests__/labels.test.ts frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx
git commit -m "feat(analyze): 에이전트 4 라벨 이름 변경 (... 에이전트 / 분석 내용 검증 에이전트)"
```

---

## Task 2: globals.css 에 신규 keyframe 5개 + `prefers-reduced-motion` 가드 추가

motion 의 CSS 기반을 먼저 깔아둔다. 이 task 만으로는 UI 시각 변화 없음 — 다음 task 들이 클래스를 적용한다.

**Files:**
- Modify: `frontend/src/globals.css`

---

- [ ] **Step 1: keyframe 5개 추가**

`frontend/src/globals.css` 의 기존 `@keyframes al-checkdraw { to { stroke-dashoffset: 0; } }` (line ~229) 블록 직후, 그리고 클래스 정의(`.al-pulse-ring::after` 가 시작되는 line ~232) 직전에 다음을 추가:

```css
@keyframes al-line-draw {
  0%   { transform: scaleX(0); opacity: 0.25; }
  100% { transform: scaleX(1); opacity: 1;    }
}
@keyframes al-table-pulse {
  0%, 60%, 100% { background: hsl(var(--cta-700) / 0.20); }
  72%           { background: hsl(var(--cta-700) / 0.55); }
}
@keyframes al-scan {
  0%   { transform: translateY(0);    opacity: 0; }
  8%   { opacity: 1; }
  92%  { opacity: 1; }
  100% { transform: translateY(78px); opacity: 0; }
}
@keyframes al-typing {
  0%   { content: ""; }
  25%  { content: "."; }
  50%  { content: ".."; }
  75%  { content: "..."; }
  100% { content: ""; }
}
@keyframes al-mask-wipe-text {
  0%, 30%  { opacity: 1; }
  40%, 90% { opacity: 0; }
  100%     { opacity: 1; }
}
@keyframes al-mask-wipe-mask {
  0%, 30%  { clip-path: inset(0 100% 0 0); }
  50%, 95% { clip-path: inset(0 0     0 0); }
  100%     { clip-path: inset(0 100% 0 0); }
}
```

---

- [ ] **Step 2: 클래스 정의 추가**

같은 파일의 기존 `.al-badgepop { animation: al-badgepop 0.4s ease-out; }` (line ~258) 다음 줄부터 다음을 추가:

```css
/* done 페이지 라인이 좌→우로 그려진 듯 */
.al-line-draw { transform-origin: left center; animation: al-line-draw 1.4s ease-out backwards; }
/* 표 셀 배경 한 박자 깜박 */
.al-table-pulse { animation: al-table-pulse 2.4s ease-in-out infinite; }
/* running 페이지 위 OCR 스캐너 라인 위→아래 */
.al-scan { animation: al-scan 1.6s linear infinite; }
/* pending 필드 점 타이핑 (… 반복). 빈 span 의 ::after 가 점 사이클 출력 */
.al-typing::after { content: ""; display: inline-block; animation: al-typing 1.4s steps(4) infinite; }
/* 마스킹 wipe — 평문 → ███ 트랜지션 루프. 부모 span 안에 .plain (평문) + ::before (평문 오버레이) + ::after (마스크 오버레이) 셋이 교대 */
.al-mask-wipe { position: relative; display: inline-block; overflow: hidden; }
.al-mask-wipe > .plain { visibility: hidden; }
.al-mask-wipe::before {
  content: attr(data-plain);
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: hsl(var(--ink-900));
  background: hsl(var(--paper));
  letter-spacing: normal;
  animation: al-mask-wipe-text 4s ease-in-out infinite;
}
.al-mask-wipe::after {
  content: attr(data-mask);
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: hsl(var(--risk-red));
  background: hsl(var(--risk-bg-red));
  letter-spacing: 0.16em;
  clip-path: inset(0 100% 0 0);
  animation: al-mask-wipe-mask 4s ease-in-out infinite;
}
```

---

- [ ] **Step 3: `prefers-reduced-motion: reduce` 가드 추가**

같은 파일의 기존 `@media (prefers-reduced-motion: reduce) { mark.is-cued { background: var(--mark-strong, transparent); } }` (line ~190) 블록의 본문에 추가하거나, 별도 `@media` 블록으로 파일 끝(`}` 닫힘 후)에 다음을 부착:

```css
@media (prefers-reduced-motion: reduce) {
  .al-line-draw,
  .al-table-pulse,
  .al-scan,
  .al-typing::after,
  .al-mask-wipe::before,
  .al-mask-wipe::after { animation: none !important; }
  .al-line-draw { transform: none; opacity: 1; }
  .al-typing::after { content: "..."; }
  .al-mask-wipe::before { opacity: 0; }
  .al-mask-wipe::after  { clip-path: inset(0 0 0 0); }
}
```

(reduce 모드: motion 끄고 종결 상태 — 마스크는 보이게, typing 은 "..." 정지, line 은 즉시 노출)

---

- [ ] **Step 4: 게이트**

Run:
```
cd frontend && pnpm lint
cd frontend && pnpm typecheck
cd frontend && pnpm test
```

Expected: 모두 그린. (이 task 만으로는 기능 변화 없음 — UI 클래스 적용은 Task 3/4)

---

- [ ] **Step 5: 커밋**

```
git add frontend/src/globals.css
git commit -m "feat(analyze): globals.css 에 al-line-draw / al-table-pulse / al-scan / al-typing / al-mask-wipe keyframe 추가"
```

---

## Task 3: DocumentReadingDetail.tsx motion 적용

페이지 sequential reveal + 라인 좌→우 draw + 표 셀 pulse + running 페이지 위 OCR 스캐너 라인 추가.

**Files:**
- Modify: `frontend/src/features/analyze/stages/DocumentReadingDetail.tsx`

테스트는 추가 단언 1개만 (스캐너 라인 존재). 기존 page-thumb 테스트는 그대로 그린이어야 함.

---

- [ ] **Step 1: 기존 테스트 파일 확인 (선택)**

`frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx` 가 존재하면 단언 구조를 읽고, 없으면 신규 생성. 둘 다 가능한 경로라, 우선 다음 명령으로 확인:

```
ls frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx 2>/dev/null && echo EXISTS || echo MISSING
```

- EXISTS 면 Step 2 의 단언 추가 위치를 그 파일 안으로
- MISSING 면 Step 2 에서 새 파일 생성

---

- [ ] **Step 2: 스캐너 라인 존재 단언 추가 (failing)**

EXISTS 경로 (기존 테스트 파일 끝에 추가):
```tsx
  test("running 페이지에 OCR 스캐너 라인 오버레이가 존재", () => {
    const { container } = render(<DocumentReadingDetail />);
    expect(container.querySelector(".al-scan")).not.toBeNull();
  });
```

MISSING 경로 (새 파일 `frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx`):
```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DocumentReadingDetail } from "../stages/DocumentReadingDetail";

describe("DocumentReadingDetail", () => {
  test("running 페이지에 OCR 스캐너 라인 오버레이가 존재", () => {
    const { container } = render(<DocumentReadingDetail />);
    expect(container.querySelector(".al-scan")).not.toBeNull();
  });
});
```

---

- [ ] **Step 3: 테스트 실패 확인**

Run:
```
cd frontend && pnpm test src/features/analyze/__tests__/DocumentReadingDetail.test.tsx
```

Expected: FAIL — `.al-scan` 셀렉터 일치 0건.

---

- [ ] **Step 4: DocumentReadingDetail.tsx motion 적용**

`frontend/src/features/analyze/stages/DocumentReadingDetail.tsx` 의 PAGES 렌더링 블록(현 32-57 라인 `<div className="flex gap-[9px] mb-3"> ... </div>`)을 다음으로 교체:

```tsx
      <div className="flex gap-[9px] mb-3">
        {PAGES.map((p, i) => (
          <div
            key={i}
            data-testid="page-thumb"
            className={[
              "relative overflow-hidden w-[62px] h-20 rounded-[5px] px-1.5 py-[7px] flex flex-col gap-[3.5px] bg-white border transition-colors al-rise",
              p.running
                ? "border-cta-700 shadow-[0_0_0_2px_hsl(var(--cta-700)/0.08)] al-breathe"
                : "border-ink-200",
            ].join(" ")}
            style={{ animationDelay: `${i * 0.15}s` }}
          >
            {p.lines.map((ln, j) => (
              <div
                key={j}
                className={[
                  ln.table
                    ? "bg-cta-700/20 rounded-[2px] h-[9px] al-line-draw al-table-pulse"
                    : "bg-ink-100 rounded-[2px] h-[3px] al-line-draw",
                ].join(" ")}
                style={{ width: ln.w, animationDelay: `${i * 0.15 + j * 0.15}s` }}
              />
            ))}
            {p.running && (
              <div
                aria-hidden
                className="al-scan absolute inset-x-0 top-0 h-[2px] pointer-events-none"
                style={{
                  background:
                    "linear-gradient(180deg, hsl(var(--cta-700) / 0) 0%, hsl(var(--cta-700) / 0.55) 50%, hsl(var(--cta-700) / 0) 100%)",
                  filter: "blur(0.5px)",
                }}
              />
            )}
          </div>
        ))}
      </div>
```

요점:
- 페이지 컨테이너에 `relative overflow-hidden al-rise` 추가 + `animationDelay` 인라인
- 모든 라인에 `al-line-draw` + `animationDelay` 인라인 (페이지·라인 조합 delay)
- 표 라인은 `al-table-pulse` 더해 깜박
- running 페이지에 `al-scan` overlay 한 줄 추가 (gradient 인라인 — globals.css 의 토큰 사용)

---

- [ ] **Step 5: 테스트 통과 확인**

Run:
```
cd frontend && pnpm test src/features/analyze/__tests__/DocumentReadingDetail.test.tsx
```

Expected: PASS — 신규 + 기존 테스트(있다면) 모두 그린.

---

- [ ] **Step 6: 전체 게이트**

Run:
```
cd frontend && pnpm test
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```

Expected: 모두 그린.

---

- [ ] **Step 7: 커밋**

```
git add frontend/src/features/analyze/stages/DocumentReadingDetail.tsx frontend/src/features/analyze/__tests__/DocumentReadingDetail.test.tsx
git commit -m "feat(analyze): DocumentReadingDetail 에 스캐너·라인 draw·표 pulse·페이지 sequential 모션 추가"
```

---

## Task 4: ExtractionDetail.tsx motion 적용 + MaskedValue helper

필드 sequential fade-in + 마스킹 wipe + pending 점 타이핑 + PII 박스 breathe + chip 순차 슬라이드 + shield 링 pulse.

**Files:**
- Modify: `frontend/src/features/analyze/stages/ExtractionDetail.tsx`

테스트는 추가 단언 (data-plain/mask attribute, al-typing span, al-breathe 클래스, al-scan 패턴과 유사).

---

- [ ] **Step 1: 기존 테스트 파일 확인**

```
ls frontend/src/features/analyze/__tests__/ExtractionDetail.test.tsx 2>/dev/null && echo EXISTS || echo MISSING
```

EXISTS/MISSING 분기는 Task 3 와 동일 패턴.

---

- [ ] **Step 2: 신규 단언 추가 (failing)**

EXISTS 경로 (기존 파일 끝에 describe 안 추가) 또는 MISSING 경로 (새 파일 생성).

새 파일 시 전체:
```tsx
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ExtractionDetail } from "../stages/ExtractionDetail";

describe("ExtractionDetail motion", () => {
  test("pending 필드 안에 al-typing span 존재", () => {
    const { container } = render(<ExtractionDetail />);
    expect(container.querySelector(".al-typing")).not.toBeNull();
  });

  test("마스킹 필드는 al-mask-wipe + data-plain + data-mask 갖춤", () => {
    const { container } = render(<ExtractionDetail />);
    const masks = Array.from(container.querySelectorAll(".al-mask-wipe"));
    expect(masks.length).toBeGreaterThanOrEqual(2);
    masks.forEach((m) => {
      expect(m.getAttribute("data-plain")).toBeTruthy();
      expect(m.getAttribute("data-mask")).toBeTruthy();
    });
  });

  test("개인정보 알림 박스에 al-breathe 클래스 부여", () => {
    const { container } = render(<ExtractionDetail />);
    const breathe = container.querySelector(".al-breathe");
    expect(breathe).not.toBeNull();
    expect(breathe?.textContent ?? "").toContain("개인정보");
  });
});
```

기존 파일이면 같은 describe 블록 또는 새 describe 로 위 세 케이스 삽입.

---

- [ ] **Step 3: 테스트 실패 확인**

```
cd frontend && pnpm test src/features/analyze/__tests__/ExtractionDetail.test.tsx
```

Expected: FAIL — 세 셀렉터 모두 미존재.

---

- [ ] **Step 4: ExtractionDetail.tsx 재작성**

`frontend/src/features/analyze/stages/ExtractionDetail.tsx` 를 다음으로 교체. (현 파일 87 라인 전체 갱신)

```tsx
interface ExtractField {
  key: string;
  value: string;
  masked?: { plain: string; mask: string };
  pending?: boolean;
}

const FIELDS: ExtractField[] = [
  { key: "계약 종류", value: "표준근로계약" },
  { key: "근무 시작일", value: "2024-03-01" },
  { key: "월 급여", value: "2,400,000원" },
  { key: "사용자", value: "", masked: { plain: "홍길동 대표", mask: "█████" } },
  { key: "근로자", value: "", masked: { plain: "김민수", mask: "███" } },
  { key: "근무 장소", value: "추출 중", pending: true },
];

const PII_CHIPS = ["이름 2", "주소 1", "연락처 2"];

function MaskedValue({ plain, mask }: { plain: string; mask: string }) {
  return (
    <span
      data-testid="masked-value"
      className="al-mask-wipe inline-block rounded-sm align-middle"
      data-plain={plain}
      data-mask={mask}
      style={{ minWidth: `${Math.max(plain.length, mask.length) * 0.7 + 0.6}em` }}
    >
      <span className="plain">{plain}</span>
    </span>
  );
}

export function ExtractionDetail() {
  return (
    <div data-testid="stage-detail-extracting">
      <div className="flex items-baseline gap-1.5 mb-0.5">
        <span className="text-[12.5px] font-bold text-ink-700">
          계약 핵심 항목을 정형 데이터로
        </span>
        <span className="text-[9.5px] font-medium text-ink-400">
          Upstage Information Extract
        </span>
      </div>
      <p className="text-[11px] text-ink-500 mt-0.5 mb-3">
        핵심 항목을 뽑고, 개인정보는 Upstage AI 에 보내기 전 가립니다.
      </p>

      <div className="grid grid-cols-3 gap-2 mb-3">
        {FIELDS.map((f, i) => (
          <div
            key={f.key}
            data-testid="extract-field"
            className={[
              "rounded-md px-2.5 py-2 border bg-paper transition-colors al-rise",
              f.pending ? "border-dashed border-ink-200 al-breathe" : "border-ink-200",
            ].join(" ")}
            style={{ animationDelay: `${i * 0.08}s` }}
          >
            <div className="text-[10px] text-ink-400">{f.key}</div>
            <div
              className={[
                "text-[11.5px] font-semibold mt-0.5 leading-tight",
                f.pending ? "text-ink-400" : "text-ink-900",
              ].join(" ")}
            >
              {f.masked ? (
                <MaskedValue plain={f.masked.plain} mask={f.masked.mask} />
              ) : f.pending ? (
                <>
                  {f.value}
                  <span className="al-typing" />
                </>
              ) : (
                f.value
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="bg-amber-50 border border-amber-100 rounded-lg px-3 py-2.5 al-breathe">
        <div className="flex items-center gap-1.5 text-[12px] font-semibold text-risk-amber">
          <span
            aria-hidden
            className="al-pulse-ring relative inline-block w-[10px] h-[10px] rounded-full border-[1.5px] border-risk-amber"
          />
          개인정보 5건을 가린 뒤 분석을 진행합니다
        </div>
        <p className="text-[11px] text-ink-700 mt-1 leading-relaxed">
          이름·주소·연락처는 분석 파이프라인과 Upstage AI 에 전달되기 전 마스킹되고, 리포트를
          만들 때 원래 값으로 복원됩니다.
        </p>
        <div className="flex gap-1.5 mt-2 flex-wrap">
          {PII_CHIPS.map((c, i) => (
            <span
              key={c}
              className="al-rise text-[10px] bg-white border border-amber-100 text-risk-amber rounded-sm px-2 py-0.5"
              style={{ animationDelay: `${0.55 + i * 0.2}s` }}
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

요점:
- `masked` 가 boolean → object `{ plain, mask }` 로 형 변경. 단일 픽스처 두 필드(사용자/근로자)에 평문·마스크 매핑
- `MaskedValue` 컴포넌트: `al-mask-wipe` + `data-plain`/`data-mask` attribute (globals.css 의 ::before/::after 가 attr() 로 읽음)
- pending 필드는 텍스트 뒤 `<span className="al-typing" />` (CSS ::after 가 점 사이클 출력)
- 필드들 `al-rise` + 인라인 delay (`i * 0.08s`)
- PII 알림 박스: `al-breathe` 추가, shield 자리에 기존 `al-pulse-ring` 클래스(globals.css 에 이미 정의됨) 활용 — 새 keyframe 불필요
- chip 들 `al-rise` + 박스 등장 후 delay (`0.55 + i * 0.2s`)

기존 마스킹 빨강 박스 (`bg-red-50 text-risk-red rounded-sm px-1.5 tracking-[0.16em]`) 는 `al-mask-wipe::after` 가 동일 톤으로 렌더하므로 폐기.

---

- [ ] **Step 5: 테스트 통과 확인**

```
cd frontend && pnpm test src/features/analyze/__tests__/ExtractionDetail.test.tsx
```

Expected: PASS.

기존 `extract-field` / `masked-value` testid 단언이 다른 테스트에 있으면 같이 그린이어야 함. (`masked-value` testid 는 위 MaskedValue 컴포넌트가 그대로 유지)

---

- [ ] **Step 6: 전체 게이트**

```
cd frontend && pnpm test
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```

Expected: 모두 그린.

---

- [ ] **Step 7: 커밋**

```
git add frontend/src/features/analyze/stages/ExtractionDetail.tsx frontend/src/features/analyze/__tests__/ExtractionDetail.test.tsx
git commit -m "feat(analyze): ExtractionDetail 에 마스킹 wipe·점 타이핑·필드 sequential·박스 breathe 모션 추가"
```
