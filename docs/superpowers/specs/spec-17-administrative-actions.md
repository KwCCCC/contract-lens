# spec-17 — 행정 처리 도움 패키지

분석 리포트에서 발견된 위험을 사용자가 직접 행정 처리로 해결할 수 있도록, 계약 서명 전/후로 나뉜 5 시나리오의 표준 양식·절차 안내를 제공한다. 문서는 AI 가 직접 작성하지 않고, 사용자가 빈칸을 채우면 AI 가 표준 양식·구조에 맞게 자동 정리한다. 변호사 추천 UI 는 전면 폐기되며 본 기능이 그 자리를 대체한다.

- **행정 처리 5 시나리오**: 계약 전 (수정 요구 / 협상 도움 / 신고) · 계약 후 (조항 무효 주장 / 재협상) — §2.1
- **수익 모델**: B2C 직접결제 (Freemium) — 분석은 무료, 시나리오별 차등 가격 (무료 ~ 9,900원)
- **문서 생성 방식**: 빈칸 채우기 → AI 표준 양식 자동 정리. AI 직접 작성·문서 종류 선택 금지 (변호사법 §109 / 행정사법 §35 / 공인노무사법 §27 회피)
- **Upstage 라인**: Solar Pro 3 만 사용. IE / Document Parse / Embed 의 추가 호출은 향후 확장
- **법적 안전 라인**: 양식·절차 안내 + 일반 법률 지식 전달만 제공, 사안 적용·평가·예측 거절

의존: spec-9 (위험 dimension), spec-10 (api-contract), spec-11 (design-system), spec-12 (frontend-architecture), spec-13 (ui-interactions), spec-15 (domain-knowledge)
영향 (sync 필요): spec-9 / spec-10 / spec-12 / spec-13 / spec-15 (변호사 UI 폐기)

---

## §1 Decision log

| # | 결정 | 채택 안 |
|---|---|---|
| D-1 | 수익 모델 | Freemium 단계별 결제 — 분석 무료 + 행정 처리 시나리오 유료 |
| D-2 | 기능 범위 | 행정 처리 5 시나리오 (계약 전 3 / 계약 후 2). 단일 임금체불 케이스에서 확장 |
| D-3 | 가격 | 시나리오별 차등 — 조항 수정 요청서 5,000원 / 시정 요구 내용증명·재협상 9,900원 / 협상 도움·신고 무료 |
| D-4 | 진입점 = AdminCTAPanel | 옵션 1 — 리포트 추천 + 전/후 토글 분기 + browse 행. 옵션 2 (5 시나리오 평면 메뉴) / 옵션 3 (단일 추천) 미채택 |
| D-10 | Upstage 라인 | Solar Pro 3 only. IE/Parse/Embed 추가 호출은 향후 확장 |
| D-11 | 변호사 추천 UI | 전면 폐기. 본 기능이 대체 |
| D-12 | 향후 확장 후보 | B (IE 헤더 자동 채움) / D (증빙 PDF 패키징) / E (사례 RAG) |
| D-13 | 문서 생성 방식 | 빈칸 채우기 → AI 표준 양식 자동 정리. AI 직접 작성·문서 종류 선택 금지 |
| D-14 | 카드 CTA·시나리오 링크 | "준비 중" 비활성 — 세부 페이지가 5 시나리오 구조로 재설계되기 전까지. 토글·browse 분기 전환만 인터랙티브 |
| D-15 | AdminCTAPanel 노출 룰 | non-green (red/amber) 조항 ≥ 1. 체불 dimension 한정 룰 폐기 — 5 시나리오가 전체 위험에 걸림 |
| D-16 | 카드 추천 분기 | 분기별 고정 추천 1개 (계약 전 → 조항 수정 요청서, 계약 후 → 시정 요구 내용증명). dimension 별 세분 라우팅은 세부 페이지 재설계로 위임 |

---

## §2 기능 범위

### §2.1 행정 처리 5 시나리오

계약서에서 발견된 위험을, 계약 서명 전/후로 나뉜 5 시나리오로 처리한다. 각 시나리오의 산출 문서는 빈칸 채우기 → AI 표준 양식 자동 정리 방식으로 만든다 (D-13).

| ID | 분기 | 시나리오 | 산출 문서 | 가격 |
|---|---|---|---|---|
| `pre-amend` | 계약 전 | 수정 요구 | 조항 수정 요청서 / 협상 레터 | 5,000원 |
| `pre-negotiate` | 계약 전 | 협상 도움 | 표준 조항 제안 가이드 | 무료 |
| `pre-report` | 계약 전 | 신고 | 계약서 미교부·표준 미준수 신고서 | 무료 |
| `post-void` | 계약 후 | 조항 무효 주장 | 시정 요구 내용증명 | 9,900원 |
| `post-renegotiate` | 계약 후 | 재협상 | 변경 합의서 / 부속합의서 | 9,900원 |

진입 카드 (§3) 는 5 시나리오 전부를 노출한다 — 계약 전/후 분기별 추천 1개를 hero 로, 나머지를 browse 로. 각 시나리오의 세부 페이지 (빈칸 입력 → 문서 생성) 는 §10 으로 위임된 상태이며, 그동안 카드의 모든 시나리오 진입은 "준비 중" 으로 노출된다 (D-14).

### §2.2 무료 / 유료 경계

- 분석 리포트 화면 자체는 무료 (기존 모델 유지)
- 행정 처리 시나리오별 산출 문서가 유료 leg — 세부 페이지 재설계 (§10) 에서 결제·문서 생성 확정

### §2.3 명시적 비기능

- AI 의 문서 본문 자동 작성 (Drafter) — 행정사법 §35 위반 위험으로 미채택. 본문·문구는 사용자 입력
- AI 의 문서 종류 선택·법률 판단 — 변호사법 §109 위반 위험으로 미채택
- 사례 RAG (노동위 결정문 인용) — 향후 확장 (E)
- 행정사·노무사 매칭 송출 — 알선 라인 회피로 미채택
- 변호사 추천·송출 — D-11 로 폐기

채택된 문서 생성 방식은 D-13 — 사용자가 빈칸을 채우면 AI 는 그 입력을 표준 양식·구조에 맞게 정리만 한다 (작성·선택 아님).

---

## §3 진입점 — AdminCTAPanel (옵션 1)

리포트 하단의 진입 카드. 5 시나리오 중 계약 전/후 분기별 추천 1개를 hero 로, 나머지를 browse 로 노출한다. mock: `_mockup-spec-17-card-final.html`

### §3.1 위치

ReportLayout 오른쪽 article 컬럼, RiskList 펼침 영역 직후 (변호사 추천 UI 자리 그대로).

### §3.2 노출 룰

- `report.clauses` 에 non-green (red 또는 amber) 조항이 1건 이상 → 카드 표시
- 0건이면 `return null` — 패널 자체가 사라짐
- 체불 dimension 한정 룰 (`LABOR_WAGE_DIMENSIONS`) 폐기. 5 시나리오는 위약금·해고·경업금지 등 전체 위험에 걸리므로 일반화

### §3.3 카드 구조

단일 border 컨테이너 (`rounded-[14px]`, slate-200 border, 기존 shadow) 안에 3 영역 세로 스택:

1. **전/후 토글 바** — 상단, ink-50 배경, 하단 border
   - 라벨 "이 계약서, 이미 서명하셨나요?" + 힌트 "서명 전/후에 따라 할 수 있는 행정 처리가 달라집니다"
   - 토글 `[아직 — 계약 전]` / `[네 — 계약 후]`. 기본값 = 계약 전
   - 선택 상태 = 컴포넌트 로컬 state (서버·localStorage 저장 안 함)
   - 전환 시 추천 본문 + browse 행 즉시 swap

2. **추천 시나리오 본문** — 2-col grid (`300px 1fr`)
   - 좌측 hero: 현재 구현된 `AdminCTAPanel.tsx` 시각 그대로 — ink-800 + speckle noise 배경, corner cut·reco-tag 없음. 세로 스택 lede(eyebrow + h3) → hairline divider → 가격 → CTA. 가격+CTA 는 `margin-top: auto` 로 hero 하단 고정
   - 우측: intro 단락 + 체크리스트 3항목 + 면책 footer + 법령 badge
   - CTA = "준비 중" (D-14) — 흰 버튼 형태 유지하되 비활성 (opacity 낮춤 + IBM Plex Mono "준비 중" 라벨, 클릭 무동작)

3. **browse 행** — 하단, slate-50 배경, 상단 border
   - "다른 상황인가요?" 라벨 + 분기별 링크
   - 계약 전: `협상 포인트만 보기 (무료)` · `계약서 미교부 신고 (무료)` · `계약 후 처리 보기 →`
   - 계약 후: `변경 합의서·부속합의서` · `계약 전 처리 보기 →`
   - "계약 전/후 처리 보기 →" = 토글을 반대편으로 전환 (페이지 이동 아님). 활성
   - 협상·신고·재협상 링크 = "준비 중" muted pill, 클릭 무동작

### §3.4 추천 시나리오 분기 콘텐츠

| 분기 | 추천 시나리오 | 가격 | eyebrow 템플릿 | h3 |
|---|---|---|---|---|
| 계약 전 | 조항 수정 요청서 | 5,000원 | "위험 조항 N건을 회사에 알리고 싶다면" | 조항 수정 요청서 만들기 |
| 계약 후 | 시정 요구 내용증명 | 9,900원 | "위험 조항 N건의 시정을 요구한다면" | 시정 요구 내용증명 만들기 |

- N = non-green 조항 수
- 우측 체크리스트 3항목 (문서 생성 방식 D-13 반영):
  1. "위험 N건이 빈칸에 미리 채워진 초안" (계약 전 → 요청서 / 계약 후 → 내용증명)
  2. "내가 빈칸을 채우면 표준 양식으로 자동 정리"
  3. "완성본 .hwp / .pdf 다운로드"
- 면책 footer: "표준 양식과 절차 안내만 제공합니다. 문서 본문 자동 작성·대행은 하지 않으며, 빈칸은 사용자가 직접 채웁니다." + `행정사법 §35` `변호사법 §109` badge

### §3.5 시각 명세

- 좌측 hero = 현재 구현 `AdminCTAPanel.tsx` 토큰 그대로: `padding: 26px`, `gap: 22px`, ink-800 (#15203A) + 6px speckle noise, amber accent (`#F59E0B` / `#D97706`, 컴포넌트 스코프), 가격 `text-[32px] tabular-nums`, eyebrow `text-[13px]`, h3 `text-[20px] font-extrabold`
- corner cut · "NEXT STEP" reco-tag 없음 (폴리쉬 단계에서 제거 완료된 상태)
- 토글·browse·"준비 중" 라벨 = IBM Plex Mono `text-[8.5-12px]`
- 토글 전환·"준비 중" 상태는 모션 없음 (즉시 전환)

### §3.6 컴포넌트 / 데이터

- `AdminCTAPanel.tsx` — props = `{ report }` 만
- `scenarios.ts` — 5 시나리오 메타 상수 (id, 분기, 이름, 산출 문서, 가격, eyebrow 템플릿, 체크리스트). 카드는 추천 2개 + browse 표시. 세부 페이지 재설계 phase 에서 재사용
- `dimensions.ts` — non-green 조항 전체 대상 `hasContractRisk` / `countContractRisks` (AdminCTAPanel · `dimensions.test.ts` 외 사용처 없음)
- `ReportLayout.tsx` — RiskList 직후 `<AdminCTAPanel report={report} />` 호출 (변호사 추천 UI 자리 그대로)

---

## §4 변호사 추천 UI 폐기

D-11 로 변호사 추천 UI 전면 폐기. 본 spec 의 AdminCTAPanel 이 그 자리를 대체. 영향 항목:

| spec / 위치 | 항목 | 처리 |
|---|---|---|
| spec-9 §7.1 | RiskSummary.lawyer_cta 생성 룰 | 룰 폐기, 필드 제거 |
| spec-10 §7.1 | RiskSummary 스키마 `lawyer_cta: bool` 필드 | 스키마에서 제거 |
| spec-12 / spec-13 | LawyerCTAPanel / LawyerLinkCta 컴포넌트 | 제거 + AdminCTAPanel 신규 |
| spec-13 §15.2 | LawyerCTAPanel risk_summary prop | 폐기, AdminCTAPanel prop 으로 대체 |
| spec-15 | 변호사 송출 정책 절 | 삭제 |
| `frontend/src/features/report/LawyerCTAPanel.tsx` | 컴포넌트 파일 | 제거 |
| `frontend/src/features/report/LawyerLinkCta.tsx` | 컴포넌트 파일 | 제거 |
| 기획서 `contract-magnifier-proposal.pdf` | "변호사 무료 송출 수익 모델" | 별도 처리 (proposal 수정은 본 spec 범위 외, 팀 결정 사항) |

---

## §5 법적 라인

### §5.1 적용 법령

| 법령 | 조항 | 본 spec 와의 관계 |
|---|---|---|
| 변호사법 §109 | 무자격 법률 사무 처리 금지 | AI 가 *문서 종류 선택·법률 판단* 을 제공하면 위반 — 미채택 (§2.3) |
| 행정사법 §35 | 행정사 아닌 자의 행정서류 작성 대행 금지 | 진정서 *본문 자동 작성* 시 위반 — 미채택 (§2.3) |
| 공인노무사법 §27 | 노무사 아닌 자의 노동 행정서류 작성 금지 | 진정서 *본문 자동 작성* 시 위반 — 미채택 (§2.3) |
| 변호사법 §34 | 알선·소개 수수료 금지 | (해당 없음 — 변호사 추천 UI 폐기됨) |

### §5.2 회피 전략

- **양식·절차 안내 only** — 정형 콘텐츠 제공 (행정서류 자체는 행정사법 §35 무관). 본문 작성은 사용자 본인
- **빈칸 채우기 → 정리 only** — AI 는 사용자가 입력한 빈칸을 표준 양식·구조에 맞게 정리만 한다. 문서 본문 작성·문서 종류 선택·법률 판단은 하지 않음 (D-13)
- **사용자 본인 책임** — 양식 다운로드 / 작성 / 발송 / 진정 접수 = 모두 사용자 본인 행위. 우리는 *도구 제공자*

### §5.3 회피 안전성 등급

| 항목 | 등급 | 근거 |
|---|---|---|
| 양식·체크리스트 제공 | 안전 | 정형 콘텐츠, §35 무관 |
| 빈칸 채우기 → 표준 양식 정리 | 안전 | 본문은 사용자 입력, AI 는 구조 정리만 (D-13) |
| 사례 RAG (향후 확장 E) | 회색 | "유사 사례 정보 제공" 으로 한정 시 안전. 확장 시 가드레일 강화 필요 |
| 진정서 자동 작성 (미채택) | 위반 위험 | §35 / §27 라인 직격 |

---

## §6 mock 참조

본 spec 의 결정을 시각으로 비교한 mock HTML:

| 파일 | 목적 |
|---|---|
| `_mockup-spec-17-admin-cta.html` | 진입점 B (AdminCTAPanel 별도) vs C (통합 2 버튼) 비교 — B 채택 |
| `_mockup-spec-17-polished.html` | 분석 페이지 폴리싱 시각 결정 (§8 호환성 매핑 source) |
| `_mockup-spec-17-redesign-entry.html` | 진입 구조 옵션 1/2/3 비교 — 옵션 1 채택 |
| `_mockup-spec-17-card-final.html` | AdminCTAPanel 옵션 1 최종 카드 (전/후 토글 + browse + 준비 중) |

---

## §7 향후 확장 (D-12, MVP 외)

| ID | 항목 | Upstage 활용 | 우선순위 |
|---|---|---|---|
| B | 진정서 헤더 자동 채움 (분석 IE 결과 재활용, 추가 호출 0) | IE (기존 재활용) | 1 (가장 cheap, 큰 가치) |
| D | 증빙 자료 (급여명세·통장사본·근로계약서) 업로드 → 자동 인덱싱 PDF 패키지 | Document Parse 추가 호출 | 2 (실용 가치 강) |
| E | 노동위·고용부 사례 RAG (유사 사례 정보 제공) | Solar Embed | 3 (가드레일 강화 필요) |
| Case+ | Top 1 → Top 3 (부당해고·근로조건 위반) 케이스 확장 | (기존) | 4 (콘텐츠 제작 비용) |
| A | 사용자 작성 진정서 검토 | Parse + IE + Solar | 5 (B 와 일부 중복) |

본 spec 의 모든 결정은 위 확장 추가 시에도 호환되도록 설계 (노출 룰 / 법적 라인 구조).

---

## §8 기존 분석 페이지 호환성 매핑 (plan 단계 React 변환 가이드)

폴리싱 mock (`_mockup-spec-17-polished.html`) 의 시각 결정을 기존 코드 토큰에 그대로 매핑할 수 있도록 정리. mock 의 자체 토큰 (brand-700 / warn-400 등) 은 *시각 검증용 alias* 이며, React 컴포넌트 작성 시 아래 표의 *기존 토큰* 으로 1:1 치환한다.

### §8.1 폰트

| 용도 | 기존 코드 | mock 표기 | 적용 |
|---|---|---|---|
| 본문 / 헤딩 | `font-sans` = Pretendard (`/public/fonts/Pretendard-400~800.woff2`) + Noto Sans KR fallback | Noto Sans KR | Pretendard 적용 (CDN 또는 self-host 그대로) |
| eyebrow 라벨 / 통계 / 날짜 | `font-mono` = IBM Plex Mono | sans 의 `num` | `font-mono text-[10-11px] uppercase tracking-[0.18-0.24em]` 그대로 |
| 본문 weight | 400 / 500 / 600 / 700 / 800 | 동일 | 동일 |

### §8.2 색 토큰

| mock 토큰 | 기존 Tailwind 토큰 (`frontend/tailwind.config.ts`) | HSL / hex |
|---|---|---|
| `ink-950` | `text-ink-900` | hsl(222 47% 11%) ≈ #0F172A |
| `ink-700` | `text-ink-700` | hsl(215 25% 27%) |
| `ink-500` | `text-ink-500` | hsl(222 47% 31%) |
| `ink-200` (border) | `border-slate-200` 또는 `border-ink-200` | hsl(213 27% 84%) |
| `ink-50` (배경) | `bg-paper` | hsl(210 40% 98%) ≈ #f8fafc |
| `brand-700` (CTA) | `bg-cta-500` (primary CTA) / `bg-cta-600` (hover) | hsl(201 96% 32%) ≈ #0369A1 |
| `warn-400` (ctx-label) | `bg-risk-amber` / `text-risk-amber` (필요 시 alpha) | hsl(32 95% 44%) |
| `danger-700` (위험 수) | `text-risk-red` | hsl(0 72% 51%) |
| 위험 카드 배경 | `bg-riskBg-red` / `bg-riskBg-amber` | 기존 토큰 |

**핵심**: mock 의 `brand-700` 은 *시각 placeholder* — 실제는 spec-11 의 Trust & Authority 톤인 `cta-500` (#0369A1) 으로 매핑. `brand-*` 토큰을 새로 만들지 않고 기존 `cta-*` 그대로 사용.

### §8.3 eyebrow / 라벨 / 통계 패턴

기존 `ReportHeader` / `RiskSummaryLine` / `SectionLabel` 의 패턴을 그대로 따른다:

```tsx
<span className="font-mono text-[10px] uppercase tracking-[0.24em] text-ink-300">§02</span>
<span className="font-mono text-[10px] uppercase tracking-[0.18em] text-risk-red">위반</span>
<span className="text-[28px] leading-none font-extrabold tabular-nums tracking-[-0.03em] text-risk-red">3</span>
```

AdminCTAPanel 도 동일 패턴 적용:
- "준비 중" 라벨 등 = `font-mono text-[8.5-12px] uppercase tracking-[0.18em]`
- 가격 "9,900" / 위험 수 num = `tabular-nums tracking-[-0.03em]`

### §8.4 카드 / shadow / radius

기존 `RiskCard` 의 패턴 그대로:
- container: `bg-white border border-slate-200 rounded-lg shadow-card hover:shadow-cardHover transition-shadow`
- AdminCTAPanel: ink-800 hero + amber accent (§3.5). RiskCard 의 border-2 accent variant 미적용
- radius: 기본 `rounded-lg` (= `--radius`). mock 의 `rounded-2xl` 는 `rounded-lg` 로

### §8.5 ReportLayout grid 안 위치

기존:
```tsx
<section className="grid grid-cols-1 lg:grid-cols-12 gap-x-8 gap-y-8">
  <aside className="lg:col-span-5">{/* sticky ClauseViewer */}</aside>
  <article className="lg:col-span-7 space-y-8">
    <div>{/* RiskList */}</div>
    <LawyerCTAPanel ... />   {/* 폐기 */}
  </article>
</section>
```

본 spec 적용 후:
```tsx
<article className="lg:col-span-7 space-y-8">
  <div>{/* RiskList */}</div>
  <AdminCTAPanel report={report} />   {/* 신규, LawyerCTAPanel 자리 그대로 */}
</article>
```

AdminCTAPanel 노출 룰 (non-green 조항 ≥1, §3.2) 미충족 시 `return null` — RiskList 직후 패널 자체가 사라짐.

### §8.6 파일 / 폴더

```
frontend/src/features/admin-actions/
  AdminCTAPanel.tsx              # ReportLayout 안에서 LawyerCTAPanel 자리 대체 (옵션 1 카드)
  scenarios.ts                   # 5 시나리오 메타 상수 — AdminCTAPanel + 세부 페이지 재설계 공용
  dimensions.ts                  # AdminCTAPanel 노출·카운트 룰 (non-green 조항 전체)
  __tests__/
```

기존 `frontend/src/features/report/LawyerCTAPanel.tsx` / `LawyerLinkCta.tsx` 는 제거.

---

## §9 의존·영향 요약

```
spec-17 depends on:
  spec-9 (위험 dimension 매핑 — AdminCTAPanel 노출 룰)
  spec-10 (api-contract)
  spec-11 (design-system — 본 spec 의 시각 명세는 기존 토큰 준수)
  spec-12 (frontend-architecture — AdminCTAPanel 컴포넌트 위치)
  spec-13 (ui-interactions — 패널 인터랙션)
  spec-15 (domain-knowledge — 5 시나리오 절차 정확성)

spec-17 impacts (sync 필요):
  spec-9 §7.1 lawyer_cta 룰 폐기
  spec-10 §7.1 RiskSummary 스키마 lawyer_cta 필드 제거
  spec-12 LawyerCTAPanel / LawyerLinkCta 컴포넌트 제거 + AdminCTAPanel 신규
  spec-13 §15.2 LawyerCTAPanel prop 폐기 + AdminCTAPanel prop 신설
  spec-15 변호사 송출 정책 절 삭제
```

---

## §10 미해결 항목 (세부 페이지 재설계로 위임)

- 세부 페이지의 5 시나리오 재설계 — 미정. 카드 (§3) 의 CTA·시나리오 링크가 "준비 중" 인 이유 (D-14)
- 시나리오별 빈칸 입력 스키마 + AI 표준 양식 정리 프롬프트 — 세부 페이지 재설계 시 확정
- 협상 도움·신고·재협상 3 시나리오의 세부 콘텐츠 — 세부 페이지 재설계 phase
- PG 연동 (결제 / 토큰 발급) — 세부 페이지 재설계 phase
- 패키지 id 발급·만료 token 알고리즘 — 세부 페이지 재설계 phase
