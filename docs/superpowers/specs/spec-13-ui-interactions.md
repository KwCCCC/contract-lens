# Spec 13 — UI Interactions

계약돋보기 frontend 의 *도메인 패턴 컴포넌트* + *micro-interaction* + *페이지 시각 baseline* 의 단일 진실 공급원. spec-11 (design system) 의 토큰 / primitive 12종 위에서 spec-12 (frontend architecture) 가 박은 페이지·hook·reducer boundary 의 *내부* 를 채운다. `demo/index.html` 의 인터랙션 시안을 토큰화·체계화하여 React + Tailwind 코드로 옮기는 게 본 spec 의 결과물.

본 spec 가 닫는 범위:
- 도메인 컴포넌트 4종 (RiskCard / ComparisonGrid + ComparisonRow / AnchoredClause) 의 props · 시각 · 인터랙션 (DistributionBar / PrecedentBox 폐기 — §8)
- 좌측 원본 viewer 표시 방식 (D-1) — 텍스트 재구성 + data-clause 매핑
- 4단 비교 펼침 인터랙션 (D-3) — 단일 open accordion + hover sync + 펼침 시 자동 scroll + 정렬 모드 (위험순/조항순) + 페이지 점프
- StageProgress (D-4) — Vertical list (`<Task>` 패턴) + item drilldown + cancel/Upstage 라벨
- Tier 1 fake stream curve (D-4-ε) — 15초 사실적 분배 + 실제 report.clauses 기반 item label + useTierOneFakeStream 본체
- LandingPage 시각 (D-5) — Upload-first hero + 보조 Sample
- AppShell / Header / Footer 의 sticky 동작 + 분석 시작 CTA 위치
- OptInModal 사전 경고 시각
- 종결 화면 6종 (CancelledScreen / ErrorScreen / GoneScreen / ReconnectFailScreen / NotFoundPage / ReportInlineEphemeral)
- ReportPage 의 hero summary card 4종 + 변호사 종합 CTA 패널 + 면책 footer

위임 (본 spec 가 닫지 않는 범위):
- 디자인 토큰 / primitive 12종 / Pretendard subset → spec-11
- 분석 lifecycle reducer 12 status / SSE 구독 / opt-in 흐름 / navigation 정책 → spec-12
- API endpoint / SSE event payload / ProblemDetails / error_code namespace → spec-10
- pipeline 본체 / SSE 발송 시점 / OptInStore / restore_report_for_live → spec-8
- PII 마스킹 / 위탁 고지 텍스트 본체 → spec-5
- ReportResponse 본체 schema (Comparisons / Standard·Precedent·StatCell / ClauseCard / RiskSummary) → spec-9 §7.1 단일 진실. 본 spec 은 소비만
- test runner / lint / format → spec-16

선행 spec 보정 trigger (본 spec 가 발생시킴, 후속 plan 단계 진입 시 적용):
- **spec-3 §3.2** `samples` 테이블: `risk_summary: TEXT NOT NULL` 컬럼 추가 (LandingPage 의 sample 카드가 "위험 3건 / 상이 4건" 식 prebaked 라벨 표시에 필요. spec-13 §11.3 의 SampleCard 시각 의존)
- **spec-10 §7.x** `SamplesListResponse.items[]` 에 `risk_summary` 필드 추가 (D-5 의 sample card 시각화)
- **spec-12 §5.3** navigation 표 ReportPage 의 inline 404/410 안내 → 본 spec §13.4 의 GoneScreen / NotFoundPage 시각과 정합 (페이지 유지, navigate 안 함)

(spec-3 §3.3 의 paragraphs[].marks[].severity 는 spec-9 §7.1 ReportResponse 본체로 닫혔으므로 본 spec 의 trigger 에서 제거.)

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | 좌측 원본 viewer 표시 방식 | **텍스트 재구성** (clean_report.clauses 를 React 가 `<p data-clause="c13">` 으로 재구성, `<mark>` 인라인 하이라이트). 데모 (`demo/index.html`) 와 정합. PDF.js 직접 렌더 / 하이브리드 모두 기각 — Mode B raw upload 가 spec-5 정책으로 폐기되므로 새로고침 후 PDF 표시 불가. Mode A samples 도 동일 표시로 사용자 일관성. 표·도장 시각 손실은 `clauses[].metadata.has_table / has_stamp` 라벨 ("표 1개 포함") 로 보완 |
| D-2 | 도메인 컴포넌트 boundary | **Fine-grained 4종 분리** — `RiskCard` (accordion summary + cta) / `ComparisonGrid` (3단 펼침 본체 = 표준 / 판례 / 통계) + `ComparisonRow` sub-component / `AnchoredClause` (좌측 원본 paragraph 1개). 옛 `DistributionBar` / `PrecedentBox` 는 spec-9 contract 변화로 폐기 (§8). Compound (RiskCard.* namespace) / Coarse (단일 흡수) 모두 기각 |
| D-3 | 4단 비교 펼침 인터랙션 | **단일 open + uni-directional sync**. 카드 hover → 좌측 anchor 노란 배경 (200ms fade). 카드 클릭 → 다른 카드 자동 닫힘 + 좌측 자동 scroll + 페이지 점프 (현재 페이지 ≠ clause.page 이면). 좌측 스크롤은 우측에 영향 없음. 정렬 모드 = 위험순 (red→amber→green→default) / 조항순 (clause.id ascending). 정렬 토글 시 모든 카드 닫힘. 다중 open (B) / scroll spy (C) 모두 기각 — narrative 단순화 + 정렬 모드 충돌 회피. Radix Accordion (`type=single`, `collapsible`) 위에 구현 |
| D-4 | 분석 진행률 UI + Tier 1 fake stream curve | (1) **Vertical list (`<Task>` 패턴)** — 9 stage 세로, done 은 line-through + check, running 은 cta blue 배경 카드 + item drilldown 인라인. Linear stepper (A) / Hybrid (C) 모두 기각 — 좁은 화면 글자 압박 + 데모 narrative 단순. (2) **Tier 1 fake stream = 15초 사실적 분배** (parsing 22% / extracting 15% / classifying 6% / retrieving 35% / comparing 12% / 기타 합 10%). 9-12초 (UX 권고 하한) 보다 길게 — Tier 2 실측이 큰 문서 18-25초 범위라 일관성 ↑. (3) **item label source = 실제 `report.clauses` 기반** — page asc 자연 순서 prefetch (spec-12 D-2 의 `queryClient.setQueryData`) 해 순서대로 reveal. 고정 fake list 기각. (4) **Tier 1 위탁 라벨 분기** = "이미 분석된 결과 확인 중 (Upstage AI 미송신)" 로 표시. (5) **Tier 1 cancel 버튼 비활성** (이미 완료된 결과) |
| D-5 | LandingPage 시각 | **Upload-first** — hero 직하에 큰 dashed border 업로드 zone (`border-2 border-dashed border-cta-700`), 클릭 시 UploadModal open. 그 아래 보조 section `또는 사전 분석된 샘플로 체험` 으로 Mode A 진입 3 카드. 헤더 우측 분석 시작 CTA = "내 계약서 업로드" (hero 의 업로드 zone 으로 scrollIntoView). Sample-first (A) / 동등 split (C) 모두 기각 — 차별화 narrative 우선 + 보조 Sample 이 라이브 실패 fallback 역할 자연 |

각 결정의 옵션 비교 및 기각 이유는 `.superpowers/brainstorm/.../d{1..5}-*.html` mockup 에 보존. 본 문서는 결과만.

---

## 2. 컴포넌트 인벤토리

### 2.1 도메인 컴포넌트 5종 (본 spec 가 닫음)

| 컴포넌트 | 위치 | 사용처 | 의존 |
|---|---|---|---|
| `RiskCard` | `src/features/report/RiskCard.tsx` | ReportPage 우측 리스트 / AnalyzePage `tier1_fake` reveal target | Radix Accordion + shadcn Badge + cva variants (severity: red/amber/green/default) |
| `ComparisonGrid` | `src/features/report/ComparisonGrid.tsx` | RiskCard 펼침 본체 (4단: 내 계약 / 표준 / 통계 / 판례) | shadcn Card + ComparisonRow sub-component |
| `AnchoredClause` | `src/features/report/AnchoredClause.tsx` | ReportPage / AnalyzePage `tier1_fake` 의 좌측 원본 paragraph | `<p data-clause="...">` + `<mark>` 인라인 |

### 2.2 페이지 / 영역 컴포넌트

| 컴포넌트 | 위치 | 시각 결정 위치 |
|---|---|---|
| `LandingPage` | `src/features/landing/LandingPage.tsx` | §11 (D-5) |
| `SamplesGrid` / `SampleCard` | `src/features/samples/` | §11.3 |
| `UploadModal` | `src/features/landing/UploadModal.tsx` | §12 (시각 + 입력 검증 UX) |
| `OptInModal` | `src/features/analyze/OptInModal.tsx` | §13.1 |
| `StageProgress` | `src/features/analyze/StageProgress.tsx` | §9 (D-4) |
| `ReconnectingSpinner` / `ReconnectFailScreen` | `src/features/analyze/` | §13.3 |
| `CancelledScreen` / `ErrorScreen` / `GoneScreen` | `src/features/analyze/` | §13.4 |
| `ReportInlineEphemeral` | `src/features/analyze/` | §13.6 |
| `ReportInlineWithOptIn` | `src/features/analyze/` | §13.1 |
| `ReportPage` | `src/features/report/ReportPage.tsx` | §6 ~ §8 |
| `AppShell` / `Header` / `Footer` / `NotFoundPage` | `src/components/layout/` | §14 + §13.5 |

### 2.3 컴포넌트 의존 그래프

```
ReportPage
├── HeroSummary (총 조항 / 표준 / 통계 / 판례 4 metric card)
├── TwoPaneLayout
│   ├── LeftPane: ClauseViewer
│   │   ├── PageNavBar
│   │   └── AnchoredClause × N  (data-clause + <mark>)
│   └── RightPane: RiskList
│       ├── SortToggle (위험순 / 조항순)
│       └── RiskCard × N
│           ├── RiskCardHeader (Badge + 제목 + 부가)
│           └── ComparisonGrid (펼침 시)
│               ├── MyQuoteBlock
│               ├── StandardCompareBlock
│               ├── StatisticsCompareBlock
│               └── (stat cell — ComparisonRow 내부, distribution 시각 없음)
└── LawyerCTAPanel (변호사 종합 검토 권장)
```

---

## 3. 데이터 source — ReportResponse interface (spec-9 §7.1 단일 진실)

본체 = spec-9 §7.1, 위치 = spec-10 §7.1 (`backend/src/app/api/models/report.py`). 본 spec 의 컴포넌트는 이 contract 를 *소비* 한다. TS 측 타입은 `openapi-typescript` + `json-schema-to-typescript` 자동 생성 (spec-12 §4.2).

요약 (TS 형태):

```typescript
type ReportResponse = {
  id: string;
  created_at: string;                          // ISO datetime
  contract_type_label: string | null;          // "근로계약서"
  risk_summary: RiskSummary;                   // hero/summary 라인 source
  clauses: ClauseCard[];                       // red/amber 만 (옵션 Q drop, green 미노출)
};

type RiskSummary = {
  level: 'low' | 'medium' | 'high';
  total_clauses: number;                       // IE 추출 전체 (사실 기술 조항 포함)
  red_count: number;                           // 시각 노출 카드
  amber_count: number;                         // 시각 노출 카드
  green_count: number;                         // 시각 미노출, summary 라인 source
  score: number;                               // red×3 + amber×1
  lawyer_cta: boolean;                         // level !== 'low'
};

type ClauseCard = {
  id: string;
  clause_order: number;
  page: number;
  dimension_keys: string[];                    // spec-15 §4 의 10 dimension 중 N개
  severity: 'red' | 'amber' | 'green';         // green 은 clauses[] 미포함 (옵션 Q drop)
  summary: string;                             // 카드 헤더 한 줄
  source_text: string;                         // 좌측 원본 anchor + 우측 my_clause_quote
  paragraphs: Paragraph[];                     // AnchoredClause 본문
  commentary_text: string;                     // 카드 본문 (변호사 톤 비교 해설)
  comparisons: Comparisons;                    // 4단 비교 셀 (표준 / 판례 / 통계)
  metadata: ClauseMetadata;                    // 표 / 도장 / 손글씨
};

type Paragraph = { text: string; marks: Mark[] };
type Mark = { text_span: string; severity: 'red' | 'amber' | 'green' };
type ClauseMetadata = { has_table: boolean; has_stamp: boolean; has_handwriting: boolean };

type Comparisons = { standard: StandardCell; precedent: PrecedentCell; stat: StatCell };

type StandardCell  = { relevant: boolean; reason?: string; diff_text?: string; source_id?: string; source_url?: string; source_title?: string; contract_type?: string };
type PrecedentCell = { relevant: boolean; reason?: string; diff_text?: string; source_id?: string; source_url?: string; court?: string; decided_at?: string; case_number?: string };
type StatCell      = { relevant: boolean; reason?: string; diff_text?: string; source_id?: string; source_url?: string; value_label?: string; industry?: string; year?: number };
```

`parties` 는 ReportResponse 의 필드 *아님* — PendingOptIn 의 별개 메모리 필드 (PII leak 회피, spec-10 §12.3). `restore_for_live(report, parties_mapping)` walker 가 호출 시점에 주입 (spec-8 §7.2, spec-9 §7.4).

**시각 노출 정책 (옵션 Q)**: `clauses[]` 에는 red/amber 만 포함. green 카드는 backend 가 drop, `risk_summary.green_count` 로만 표현 (§15.1 summary 라인 컴포넌트의 source).

**미가용 셀**: ComparisonCell.relevant = false + reason ("해당 표준조항 미가용" 등) 노출. spec-13 §7 ComparisonGrid 가 분기.

**DistributionBar 폐기**: spec-9 StatCell 에 distribution 필드 부재 (spec-15 §3.3 의 "자의적 가공 금지" 룰과 정합). stat 비교는 diff_text 한 문장만 노출.

---

## 4. AnchoredClause + ClauseViewer (D-1 본체)

### 4.1 AnchoredClause

```tsx
// src/features/report/AnchoredClause.tsx
type Props = { clause: Clause; activeClauseId: string | null };

export function AnchoredClause({ clause, activeClauseId }: Props) {
  const isActive = activeClauseId === clause.id;
  return (
    <div className="mt-5 first:mt-0">
      <p className="font-semibold mb-2 text-ink-900">{clause.label}</p>
      {clause.paragraphs.map((p, i) => (
        <p
          key={i}
          className="clause-anchor"
          data-clause={clause.id}
          data-active={isActive ? 'true' : 'false'}
        >
          {renderParagraphWithMarks(p)}
        </p>
      ))}
      <ClauseMetadataBadges metadata={clause.metadata} />
    </div>
  );
}

function renderParagraphWithMarks(p: Paragraph): React.ReactNode {
  // marks 를 span 위치 기준 정렬 후 split — text 를 [before, <mark>, after] 시퀀스로
  // marks 없으면 p.text 반환
  // <mark className={SEVERITY_MARK_CLASS[m.severity]}>...</mark>
}

const SEVERITY_MARK_CLASS = {
  red:   'bg-red-50 text-risk-red font-semibold px-1 rounded',
  amber: 'bg-amber-50 text-risk-amber font-semibold px-1 rounded',
  green: 'bg-emerald-50 text-risk-green font-semibold px-1 rounded',
};
```

`globals.css` 의 `.clause-anchor` 룰 (spec-11 §4.4 motion 토큰 + reduced-motion 가드 자동 적용):

```css
.clause-anchor {
  transition: background-color 200ms var(--ease-out, cubic-bezier(0.16, 1, 0.3, 1));
  padding: 2px 4px;
  margin: -2px -4px;
  border-radius: 3px;
}
.clause-anchor[data-active="true"] { background-color: #FEF3C7; }
```

### 4.2 ClauseMetadataBadges

표 / 도장 / 손글씨 metadata 가 있을 때만 표시 — 텍스트 재구성의 시각 손실 보완.

```tsx
function ClauseMetadataBadges({ metadata }: { metadata: Clause['metadata'] }) {
  const items = [
    metadata.has_table && '표 1개 포함',
    metadata.has_stamp && '도장 확인됨',
    metadata.has_handwriting && '손글씨 특약 포함',
  ].filter(Boolean) as string[];
  if (items.length === 0) return null;
  return (
    <div className="mt-1 flex gap-1.5">
      {items.map(t => (
        <span key={t} className="text-[10px] text-ink-500 bg-slate-100 px-1.5 py-0.5 rounded">{t}</span>
      ))}
    </div>
  );
}
```

### 4.3 ClauseViewer + 페이지 네비

```tsx
// src/features/report/ClauseViewer.tsx
type Props = { clauses: Clause[]; activeClauseId: string | null; currentPage: number; onPageChange: (p: number) => void };

export function ClauseViewer({ clauses, activeClauseId, currentPage, onPageChange, totalPageCount }: Props & { totalPageCount: number }) {
  const containerRef = useRef<HTMLDivElement>(null);
  // 현재 페이지의 clauses 만 필터
  const visible = clauses.filter(c => c.page === currentPage);
  // navigation 은 *clauses 가 존재하는 unique page* 만. 빈 page 통과 회피
  const pages = useMemo(
    () => Array.from(new Set(clauses.map(c => c.page))).sort((a, b) => a - b),
    [clauses]
  );
  const currentIdx = pages.indexOf(currentPage);
  const prevPage = currentIdx > 0 ? pages[currentIdx - 1] : null;
  const nextPage = currentIdx >= 0 && currentIdx < pages.length - 1 ? pages[currentIdx + 1] : null;

  // active clause 변경 시 자체 컨테이너 scroll. useLayoutEffect = DOM mutation 후 / paint 전 실행 →
  // 새 currentPage 의 DOM mount 직후 race 없이 scroll. 다른 page 의 clause 가 active 면 querySelector
  // 가 null 반환 → onPageJump 가 별도로 currentPage 갱신 → effect 재실행 → target 찾고 scroll.
  useLayoutEffect(() => {
    if (!activeClauseId || !containerRef.current) return;
    const target = containerRef.current.querySelector<HTMLElement>(`.clause-anchor[data-clause="${activeClauseId}"]`);
    if (!target) return;
    const offset = target.offsetTop - containerRef.current.offsetTop - 20;
    containerRef.current.scrollTo({ top: offset, behavior: 'smooth' });
  }, [activeClauseId, currentPage]);

  return (
    <div>
      <PageNavBar currentPage={currentPage} prevPage={prevPage} nextPage={nextPage}
                  totalPageCount={totalPageCount} onChange={onPageChange} />
      <div ref={containerRef}
           className="bg-white border border-slate-200 rounded-lg shadow-card px-6 py-5
                      max-h-[640px] overflow-y-auto text-[13px] leading-7 text-ink-900"
           data-clause-viewer>
        <div className="text-center text-xs text-ink-500 mb-4 num-mono">— {currentPage} —</div>
        {visible.map(c => <AnchoredClause key={c.id} clause={c} activeClauseId={activeClauseId} />)}
      </div>
    </div>
  );
}
```

페이지 네비:

```tsx
type PageNavBarProps = {
  currentPage: number;
  prevPage: number | null;
  nextPage: number | null;
  totalPageCount: number;
  onChange: (p: number) => void;
};

function PageNavBar({ currentPage, prevPage, nextPage, totalPageCount, onChange }: PageNavBarProps) {
  return (
    <div className="flex items-center justify-between mb-3">
      <h2 className="text-sm font-semibold text-ink-700 uppercase tracking-wider">계약서 원본</h2>
      <div className="flex items-center gap-2 text-xs text-ink-500">
        <button disabled={prevPage === null} onClick={() => prevPage !== null && onChange(prevPage)}
                className="hover:text-ink-900 px-2 py-1 rounded hover:bg-slate-100 disabled:opacity-40">←</button>
        <span className="num-mono">{currentPage} / {totalPageCount}</span>
        <button disabled={nextPage === null} onClick={() => nextPage !== null && onChange(nextPage)}
                className="hover:text-ink-900 px-2 py-1 rounded hover:bg-slate-100 disabled:opacity-40">→</button>
      </div>
    </div>
  );
}
```

`totalPageCount = report.metadata.page_count` (전체 문서 페이지 수). prev/next 는 *clauses 가 있는 unique pages* 만 jump. sparse 한 빈 페이지를 통과하지 않음.

페이지 자동 점프 룰 (D-3 의 sync 와 결합): RiskCard 펼침 시 `currentPage !== clause.page` 면 `onPageChange(clause.page)` 호출 후 scroll. ReportPage 가 page state 보유.

### 4.4 multi-page clause 처리

한 clause 가 페이지 14-15 에 걸치는 경우, expected schema 는 *clause 별 단일 page* 라 가정. backend (spec-9) 가 페이지 split 시 clause-id 도 분할 (`c13_p14`, `c13_p15`). 본 spec 는 *단일 page* 만 처리.

---

## 5. SortToggle + 정렬 룰 (D-3 의 부수)

```tsx
type SortMode = 'severity' | 'clause_order';

function SortToggle({ mode, onChange }: { mode: SortMode; onChange: (m: SortMode) => void }) {
  return (
    <div className="flex items-center gap-1.5 text-xs">
      <button onClick={() => onChange('severity')}
              className={cn("px-2.5 py-1 rounded-md", mode === 'severity' ? "bg-ink-900 text-white" : "text-ink-700 hover:bg-slate-100")}>
        위험순
      </button>
      <button onClick={() => onChange('clause_order')}
              className={cn("px-2.5 py-1 rounded-md", mode === 'clause_order' ? "bg-ink-900 text-white" : "text-ink-700 hover:bg-slate-100")}>
        조항순
      </button>
    </div>
  );
}

const SEVERITY_ORDER: Record<'red' | 'amber', number> = { red: 0, amber: 1 };

function sortClauseCards(clauses: ClauseCard[], mode: SortMode): ClauseCard[] {
  if (mode === 'severity') {
    return [...clauses].sort((a, b) =>
      SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity]
      || a.clause_order - b.clause_order);
  }
  // clause_order asc (계약서 등장 순)
  return [...clauses].sort((a, b) => a.clause_order - b.clause_order);
}
```

정렬 토글 시 모든 RiskCard 의 open state 가 초기화 — Radix Accordion 의 `value` controlled 로 ReportPage 가 보유.

---

## 6. RiskCard (D-2 + D-3 본체)

### 6.1 시각 + cva variants

```tsx
// src/features/report/RiskCard.tsx
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';
import { Badge } from '@/components/ui/badge';
import { ComparisonGrid } from './ComparisonGrid';
import { cva } from 'class-variance-authority';

const cardVariants = cva(
  "group bg-white border rounded-lg shadow-card hover:shadow-cardHover transition-shadow duration-base",
  {
    variants: {
      severity: {
        red:   "border-slate-200 data-[state=open]:border-risk-red/30 data-[state=open]:shadow-cardHover",
        amber: "border-slate-200 data-[state=open]:border-risk-amber/30 data-[state=open]:shadow-cardHover",
      },
    },
    defaultVariants: { severity: 'amber' },
  }
);

// spec-9 옵션 Q: clauses[] 는 red/amber 만. green/default 분기 폐기.
type Props = {
  clause: ClauseCard;
  onHover: (id: string | null) => void;
};

const BADGE_LABEL: Record<'red' | 'amber', string> = {
  red:   '판례상 위험',
  amber: '표준과 상이',
};

export function RiskCard({ clause, onHover }: Props) {
  return (
    <AccordionItem value={clause.id} className={cardVariants({ severity: clause.severity })}
                   onMouseEnter={() => onHover(clause.id)}
                   onMouseLeave={() => onHover(null)}>
      <AccordionTrigger className="px-5 py-4 flex items-start gap-3">
        <Badge intent={`risk${capitalize(clause.severity)}`}>{BADGE_LABEL[clause.severity]}</Badge>
        <div className="flex-1 min-w-0 text-left">
          <span className="font-semibold text-ink-950">제{clause.clause_order}조</span>
          <p className="text-sm text-ink-500 mt-1">{clause.summary}</p>
        </div>
      </AccordionTrigger>
      <AccordionContent className="border-t border-slate-100 px-5 py-5">
        <ComparisonGrid clause={clause} />
      </AccordionContent>
    </AccordionItem>
  );
}
```

shadcn Accordion 의 `data-state="open"` 활용. cva variants 는 spec-11 D-6 패턴.

### 6.2 RiskList + accordion sync controller

```tsx
// src/features/report/RiskList.tsx
import { Accordion } from '@/components/ui/accordion';

// spec-9 옵션 Q: clauses[] 는 red/amber 만 보유. 본 컴포넌트의 prop = clauses (ClauseCard[]).
type Props = {
  clauses: ClauseCard[];
  onActiveClauseChange: (id: string | null) => void;
  onPageJump: (page: number) => void;
};

export function RiskList({ clauses, onActiveClauseChange, onPageJump }: Props) {
  const [openId, setOpenId] = useState<string | null>(null);
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [sortMode, setSortMode] = useState<SortMode>('severity');
  const sorted = useMemo(() => sortClauseCards(clauses, sortMode), [clauses, sortMode]);

  useEffect(() => {
    onActiveClauseChange(openId ?? hoverId);
  }, [openId, hoverId, onActiveClauseChange]);

  const handleSortChange = (m: SortMode) => { setSortMode(m); setOpenId(null); setHoverId(null); };

  const handleOpenChange = (value: string | undefined) => {
    const nextOpen = value ?? null;
    setOpenId(nextOpen);
    if (nextOpen) {
      const clause = clauses.find(c => c.id === nextOpen);
      if (clause) onPageJump(clause.page);
    }
  };

  // 빈 리스트 = 위반 0건 (RiskSummaryLine 의 "위반 0" 라인이 컨텍스트). 안내 패널 노출.
  if (sorted.length === 0) {
    return (
      <div className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-6 text-center">
        <p className="text-sm text-risk-green font-semibold">표준에 부합하는 계약입니다.</p>
        <p className="text-xs text-ink-500 mt-1">red / amber 카드 없음 — 위반 의심 조항이 검출되지 않았습니다.</p>
      </div>
    );
  }

  return (
    <>
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-ink-700 uppercase tracking-wider">조항별 분석 결과</h2>
        <SortToggle mode={sortMode} onChange={handleSortChange} />
      </div>
      <Accordion type="single" collapsible value={openId ?? undefined} onValueChange={handleOpenChange}>
        <ul className="space-y-2.5">
          {sorted.map(clause => (
            <li key={clause.id}>
              <RiskCard clause={clause} onHover={setHoverId} />
            </li>
          ))}
        </ul>
      </Accordion>
    </>
  );
}

// scroll 은 ClauseViewer §4.3 의 useLayoutEffect 가 자체 처리.
```

핵심 보장:
- `type="single" collapsible` — Radix 가 단일 open 강제 (D-3)
- `value` controlled — ReportPage 가 sortMode 변경 시 null 로 reset
- hover 와 open 의 active 우선순위 명확 — open 이 우선, 없으면 hover
- 페이지 점프 후 다음 frame 에 scroll — 페이지 DOM mount 보장

### 6.3 ReportLayout — 3개 페이지 공유 inner

ReportPage / ReportInlineWithOptIn / ReportInlineEphemeral 모두 동일한 inner (HeroSummary + TwoPaneLayout + RiskList + LawyerCTAPanel) 를 가져야 하므로 `ReportLayout` 으로 추출. 자체 state (activeClauseId / currentPage) 보유.

```tsx
// src/features/report/ReportLayout.tsx
type Props = { report: ReportResponse };

export function ReportLayout({ report }: Props) {
  const [activeClauseId, setActiveClauseId] = useState<string | null>(null);
  // lazy initializer — cache hit 시 첫 render 부터 정확한 page. 빈 viewer flash 회피
  const [currentPage, setCurrentPage] = useState<number>(() => report.clauses[0]?.page ?? 1);

  // 다른 report 로 instance 재사용 시 reset
  useEffect(() => {
    if (report.clauses.length > 0) setCurrentPage(report.clauses[0].page);
  }, [report.report_id]);

  // spec-9 ReportResponse 에 metadata.page_count 부재 — clauses 에서 derive.
  const totalPageCount = useMemo(
    () => Math.max(1, ...report.clauses.map(c => c.page)),
    [report.clauses]
  );

  return (
    <>
      <HeroSummary report={report} />
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 mt-8">
        <aside className="lg:col-span-5">
          <div className="sticky top-20">
            <ClauseViewer
              clauses={report.clauses}
              activeClauseId={activeClauseId}
              currentPage={currentPage}
              onPageChange={setCurrentPage}
              totalPageCount={totalPageCount}
            />
          </div>
        </aside>
        <article className="lg:col-span-7">
          <RiskList
            clauses={report.clauses}
            onActiveClauseChange={setActiveClauseId}
            onPageJump={setCurrentPage}
          />
          <LawyerCTAPanel riskSummary={report.risk_summary} />
        </article>
      </section>
    </>
  );
}
```

### 6.4 ReportPage — Wrapper

```tsx
// src/features/report/ReportPage.tsx
export function ReportPage() {
  const { reportId } = useParams<{ reportId: string }>();
  const { data: report, isLoading, error } = useReport(reportId!);

  if (isLoading) return <ReportPageSkeleton />;
  if (error) return <InlineReportError error={error} />;  // §13.5

  return (
    <div className="max-w-7xl mx-auto px-6 py-8">
      <ReportLayout report={report} />
      <DisclaimerFooter />
    </div>
  );
}
```

---

## 7. ComparisonGrid (spec-9 §7.1 contract — ClauseCard 단위)

```tsx
// src/features/report/ComparisonGrid.tsx
export function ComparisonGrid({ clause }: { clause: ClauseCard }) {
  const { standard, precedent, stat } = clause.comparisons;
  // spec-13 §3 의 옵션 Q: clauses[] 는 red/amber 만. green/default 분기 없음.
  const showLawyerCta = clause.severity === 'red' || clause.severity === 'amber';

  return (
    <div className="space-y-4">
      {/* 내 계약 본문 — 항상 표시 */}
      <MyQuoteBlock quote={clause.source_text} commentary={clause.commentary_text} />

      <ComparisonRow severity="green"  label="표준 대비"      cell={standard} />
      <ComparisonRow severity="red"    label="판례 대비"      cell={precedent} />
      <ComparisonRow severity="amber"  label="시장 통계 대비"  cell={stat} />

      {showLawyerCta && <LawyerLinkCta dimensionKeys={clause.dimension_keys} />}
    </div>
  );
}
```

`green` 카드는 backend (spec-9) 가 drop 하므로 본 컴포넌트는 도달하지 않음. `relevant=false` 셀은 ComparisonRow 안에서 reason 라벨 노출 (다음 절).

### 7.1 ComparisonRow (재사용 sub-component)

```tsx
type Cell = StandardCell | PrecedentCell | StatCell;
type Props = {
  severity: 'red' | 'amber' | 'green';      // row 시각 톤만 결정 (자료 종류별 고정)
  label: string;                             // "표준 대비" / "판례 대비" / "시장 통계 대비"
  cell: Cell;
};

const ROW_TONE = {
  red:   { bg: 'bg-red-50/50',     border: 'border-red-100',     dot: 'bg-risk-red',   text: 'text-risk-red' },
  amber: { bg: 'bg-amber-50/50',   border: 'border-amber-100',   dot: 'bg-risk-amber', text: 'text-risk-amber' },
  green: { bg: 'bg-emerald-50/50', border: 'border-emerald-100', dot: 'bg-risk-green', text: 'text-risk-green' },
};

export function ComparisonRow({ severity, label, cell }: Props) {
  const t = ROW_TONE[severity];

  // 미가용 셀 — reason 라벨 노출 (spec-15 §5.2 톤)
  if (!cell.relevant) {
    return (
      <div className="rounded-md p-4 border bg-slate-50 border-slate-200">
        <div className="flex items-center gap-2 text-xs font-semibold text-ink-500 mb-1">
          <span className="w-1.5 h-1.5 rounded-full bg-ink-400"></span>{label}
        </div>
        <p className="text-sm text-ink-500 italic">{cell.reason ?? '자료 미가용'}</p>
      </div>
    );
  }

  return (
    <div className={cn("rounded-md p-4 border", t.bg, t.border)}>
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className={cn("flex items-center gap-2 text-xs font-semibold", t.text)}>
          <span className={cn("w-1.5 h-1.5 rounded-full", t.dot)}></span>{label}
        </div>
        {cell.source_url && (
          <a href={cell.source_url} target="_blank" rel="noreferrer"
             className="text-xs text-ink-500 inline-flex items-center gap-1 underline decoration-dotted decoration-ink-400 underline-offset-2 hover:decoration-cta-700 hover:text-cta-700">
            {sourceLabel(cell)}
            <ExternalLinkIcon className="w-3 h-3" />
          </a>
        )}
      </div>
      <div className="text-sm text-ink-900 leading-6">
        {renderBodyWithEmphasis(cell.diff_text ?? '')}
      </div>
    </div>
  );
}

// 셀 타입별 source 라벨 (TS narrowing)
function sourceLabel(cell: Cell): string {
  if ('court' in cell && cell.court) return `${cell.court}${cell.case_number ? ' ' + cell.case_number : ''}`;
  if ('value_label' in cell && cell.value_label) return `${cell.value_label}${cell.year ? ` (${cell.year})` : ''}`;
  if ('source_title' in cell && cell.source_title) return cell.source_title;
  return '원문 확인';
}
```

`diff_text` 안에 backend 가 `**숫자**` 마크다운으로 강조 표기. `renderBodyWithEmphasis` 가 split 후 `<span className="font-semibold">`.

---

## 8. (구) DistributionBar / PrecedentBox — 통합·폐기

### 8.1 DistributionBar — 폐기

spec-9 StatCell 에 distribution / my_value 필드 부재 (spec-15 §3.3 "자의적 가공 금지" 룰 + 대부분 dataset 이 평균/총계만 발표). stat 비교는 §7.1 의 ComparisonRow 안 `diff_text` 한 문장으로 노출. 가로 bar 분포 시각은 향후 확장 (분포 형태 dataset 한정).

### 8.2 PrecedentBox — ComparisonRow 통합

별도 컴포넌트 폐기. §7.1 의 ComparisonRow (severity=red, label="판례 대비", cell=PrecedentCell) 가 동일 시각 패턴 제공. source_url / court / case_number / decided_at 은 `sourceLabel(cell)` 헬퍼가 narrowing.

도메인 컴포넌트 5종 (§1 D-2) 인벤토리에서 DistributionBar / PrecedentBox 제거. 남는 도메인 컴포넌트:

- RiskCard
- ComparisonGrid
- ComparisonRow (sub-component)
- AnchoredClause

---

## 9. StageProgress (D-4 본체)

### 9.1 시각

```tsx
// src/features/analyze/StageProgress.tsx
import type { AnalyzeState } from './state';

type Props = { state: Extract<AnalyzeState, { status: 'streaming' | 'cancel_requested' | 'tier1_fake' }>;
               onCancel?: () => void; cancelling?: boolean; tier1?: boolean };

const STAGE_ORDER: JobStage[] = [
  'queued', 'format_conversion', 'validate_post_conversion', 'parsing',
  'extracting', 'classifying', 'retrieving', 'comparing', 'assembling',
];

export function StageProgress({ state, onCancel, cancelling, tier1 }: Props) {
  const currentStageIdx = STAGE_ORDER.indexOf(state.stage);
  return (
    <div className="max-w-2xl mx-auto bg-white border border-slate-200 rounded-lg shadow-card p-8">
      <Header state={state} tier1={tier1} />
      <ul className="space-y-1.5 mt-6">
        {STAGE_ORDER.map((s, i) => (
          <StageRow key={s}
                    stage={s}
                    label={STAGE_LABEL_FALLBACK[s]}
                    status={i < currentStageIdx ? 'done' : i === currentStageIdx ? 'running' : 'pending'}
                    progress={state}
          />
        ))}
      </ul>
      <Footer onCancel={onCancel} cancelling={cancelling} tier1={tier1} />
    </div>
  );
}
```

### 9.2 StageRow — pending / running / done 3 상태

```tsx
function StageRow({ stage, label, status, progress }: ...) {
  if (status === 'pending') {
    return (
      <li className="flex items-center gap-3 px-3 py-2">
        <span className="w-5 h-5 rounded-full border-2 border-ink-200 inline-flex items-center justify-center">
          <span className="w-1.5 h-1.5 rounded-full bg-ink-400"></span>
        </span>
        <span className="text-sm text-ink-400">{label}</span>
      </li>
    );
  }
  if (status === 'done') {
    return (
      <li className="flex items-center gap-3 px-3 py-2">
        <CheckIcon className="w-5 h-5 text-risk-green" />
        <span className="text-sm text-ink-500 line-through">{label}</span>
      </li>
    );
  }
  // running — 현재 stage 만 expand
  return (
    <li className="bg-cta-700/5 border border-cta-700/20 rounded-lg px-4 py-3">
      <div className="flex items-center gap-3 mb-2">
        <SpinnerIcon className="w-5 h-5 text-cta-700 animate-spin shrink-0" />
        <span className="font-semibold text-ink-900 text-sm">{label}</span>
        {progress.itemsTotal !== null && (
          <span className="ml-auto text-xs text-ink-500 num-mono">{progress.itemsDone ?? 0}/{progress.itemsTotal}</span>
        )}
      </div>
      {stage === 'retrieving' && <ItemDrilldown progress={progress} />}
      {progress.itemsTotal !== null && progress.itemsDone !== null && (
        <div className="mt-2 h-1.5 bg-cta-700/10 rounded-full overflow-hidden">
          <div className="h-full bg-cta-700 rounded-full transition-all duration-fast"
               style={{ width: `${Math.round((progress.itemsDone / progress.itemsTotal) * 100)}%` }} />
        </div>
      )}
    </li>
  );
}
```

### 9.3 ItemDrilldown — retrieving 의 item progress 인라인

```tsx
function ItemDrilldown({ progress }: { progress: AnalyzeState extends { progress: infer P } ? P : never }) {
  if (!progress.progress || progress.progress.length === 0) return null;
  const running = progress.progress.findLast((p: ProgressItem) => p.status === 'running');
  const recentDone = progress.progress.filter((p: ProgressItem) => p.status === 'done').slice(-1)[0];

  return (
    <ul className="ml-8 space-y-1 text-xs max-h-32 overflow-hidden">
      {recentDone && (
        <li className="flex items-center gap-2">
          <CheckIcon className="w-3 h-3 text-risk-green" />
          <span className="text-ink-500">{recentDone.label} — 검색 완료</span>
        </li>
      )}
      {running && (
        <li className="flex items-center gap-2">
          <SpinnerIcon className="w-3 h-3 text-cta-700 animate-spin" />
          <span className="text-ink-900 font-medium">{running.label} — Rerank 중</span>
        </li>
      )}
    </ul>
  );
}
```

### 9.4 Header (Tier 1 / Tier 2 라벨 분기)

```tsx
function Header({ state, tier1 }: { state: ...; tier1?: boolean }) {
  const fileName = 'fileName' in state ? state.fileName : '업로드한 파일';
  return (
    <div className="text-center">
      <div className="text-xs font-semibold text-cta-700 uppercase tracking-wider mb-1">
        분석 진행 중{tier1 && <span className="text-ink-400 normal-case font-normal"> (이미 분석된 결과 확인 중)</span>}
      </div>
      <h2 className="text-xl font-bold text-ink-950">{fileName}</h2>
    </div>
  );
}
```

### 9.5 Footer (cancel + 위탁 라벨)

```tsx
function Footer({ onCancel, cancelling, tier1 }: { ... }) {
  return (
    <div className="mt-6 flex items-center justify-between text-xs text-ink-500 pt-4 border-t border-slate-100">
      <span>{tier1 ? '이미 분석된 결과 확인 중 (Upstage AI 미송신)' : '위탁 고지: Upstage AI 송신 중'}</span>
      {onCancel && !tier1 && (
        <button onClick={onCancel} disabled={cancelling}
                className="text-ink-700 hover:text-risk-red font-medium disabled:opacity-50">
          {cancelling ? '취소 중...' : '분석 취소'}
        </button>
      )}
    </div>
  );
}
```

### 9.6 STAGE_LABEL_FALLBACK — server label 미수신 시 fallback

```typescript
// src/i18n/stage-labels.ts (server 와 정합, hardcoded)
export const STAGE_LABEL_FALLBACK: Record<JobStage, string> = {
  queued:                    "분석 요청 접수",
  format_conversion:         "문서 형식 변환 중",
  validate_post_conversion:  "변환 무결성 검증 중",
  parsing:                   "표·조항 구조 인식 중",
  extracting:                "근로 조건 항목 추출 중",
  classifying:               "조항 토픽 분류 중",
  retrieving:                "표준조항·판례·업종 통계 매칭 중",
  comparing:                 "표준·판례 대비 차이 해석 중",
  assembling:                "분석 리포트 정리 중",
  done:                      "분석 완료",
};
```

spec-10 §5.1.1 의 `STAGE_LABELS` 와 1:1 정합. SSE event 의 `stage_label` 이 *우선*, fallback 으로 사용. Tier 1 fake stream 은 server label 없으므로 fallback 만 사용.

---

## 10. useTierOneFakeStream (D-4-ε 본체)

spec-12 §3.6 의 hook 본체. timing curve + reveal 시퀀스 구체화.

```tsx
// src/features/analyze/useTierOneFakeStream.ts
import { useEffect, useRef } from 'react';
import type { Dispatch } from 'react';
import type { AnalyzeState, AnalyzeEvent } from './state';
import { STAGE_LABEL_FALLBACK } from '@/i18n/stage-labels';

const TIER1_TOTAL_SECONDS = 15;

// 9 stage 의 비율 — D-4 의 사실적 분배. 합 = 1.0
const STAGE_PROPORTION: Record<JobStage, number> = {
  queued:                    0.025,
  format_conversion:         0.040,
  validate_post_conversion:  0.020,
  parsing:                   0.220,
  extracting:                0.150,
  classifying:               0.060,
  retrieving:                0.350,
  comparing:                 0.120,
  assembling:                0.015,
  done:                      0,
};

const TICK_INTERVAL_MS = 100;

export function useTierOneFakeStream(state: AnalyzeState, dispatch: Dispatch<AnalyzeEvent>) {
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (state.status !== 'tier1_fake') return;

    const totalMs = TIER1_TOTAL_SECONDS * 1000;
    const stageEndMs: Record<JobStage, number> = computeCumulative();
    // retrieving 의 item source = clauses 의 자연 순서 (page asc, id asc).
    // clauses 는 backend 가 severity desc 정렬일 수 있어 retrieving narrative 와 부정합 가능 — page asc 재정렬.
    const sortedClauses = [...state.reportInline.clauses].sort(
      (a, b) => a.page - b.page || naturalCompare(a.id, b.id)
    );
    const totalItems = sortedClauses.length;
    let elapsedMs = 0;
    let currentStage: JobStage = 'queued';

    intervalRef.current = setInterval(() => {
      elapsedMs += TICK_INTERVAL_MS;

      if (elapsedMs >= totalMs) {
        dispatch({ type: 'TIER1_FAKE_DONE' });
        if (intervalRef.current) clearInterval(intervalRef.current);
        return;
      }

      // 현재 stage 계산
      const nextStage = stageAtMs(elapsedMs, stageEndMs);
      if (nextStage !== currentStage) {
        currentStage = nextStage;
        dispatch({
          type: 'TIER1_FAKE_TICK',
          stage: nextStage,
          stageLabel: STAGE_LABEL_FALLBACK[nextStage],
        });
      }

      // retrieving stage 일 때만 item progress dispatch
      if (currentStage === 'retrieving') {
        // 빈 clauses edge case — item dispatch 없이 stage label 만 (위 stage change 로 이미 dispatch됨)
        if (totalItems === 0) return;
        const stageStart = stageEndMs.classifying;
        const stageMs = stageEndMs.retrieving - stageStart;
        const stageProgress = (elapsedMs - stageStart) / stageMs;
        const itemsDone = Math.floor(stageProgress * totalItems);
        const currentIdx = Math.min(itemsDone, totalItems - 1);
        const prevIdx = currentIdx > 0 ? currentIdx - 1 : null;

        // 직전 item 을 done 으로 마무리 (ItemDrilldown 의 "검색 완료" 라벨 표시 source).
        // reducer 의 mergeProgress 가 id 기준 in-place update → running → done 전이 자연.
        if (prevIdx !== null) {
          dispatch({
            type: 'TIER1_FAKE_TICK',
            stage: 'retrieving',
            stageLabel: STAGE_LABEL_FALLBACK.retrieving,
            item: { id: sortedClauses[prevIdx].id, label: sortedClauses[prevIdx].label, status: 'done' },
            itemsDone,
            itemsTotal: totalItems,
          });
        }
        // 현재 item running
        dispatch({
          type: 'TIER1_FAKE_TICK',
          stage: 'retrieving',
          stageLabel: STAGE_LABEL_FALLBACK.retrieving,
          item: { id: sortedClauses[currentIdx].id, label: sortedClauses[currentIdx].label, status: 'running' },
          itemsDone,
          itemsTotal: totalItems,
        });
        // 같은 currentIdx 에서 tick 이 반복되어도 mergeProgress 가 in-place update → React diff 0 비용.
        // 별도 dedup 가드 미도입 (코드 단순 우선).
      }
    }, TICK_INTERVAL_MS);

    return () => {
      if (intervalRef.current) { clearInterval(intervalRef.current); intervalRef.current = null; }
    };
  }, [state.status === 'tier1_fake' ? state.reportId : null, dispatch]);
}

function computeCumulative(): Record<JobStage, number> {
  const order: JobStage[] = ['queued', 'format_conversion', 'validate_post_conversion',
    'parsing', 'extracting', 'classifying', 'retrieving', 'comparing', 'assembling'];
  const totalMs = TIER1_TOTAL_SECONDS * 1000;
  let acc = 0;
  const result = {} as Record<JobStage, number>;
  order.forEach(s => {
    acc += STAGE_PROPORTION[s] * totalMs;
    result[s] = acc;
  });
  result.done = acc;
  return result;
}

function stageAtMs(elapsedMs: number, stageEndMs: Record<JobStage, number>): JobStage {
  const order: JobStage[] = ['queued', 'format_conversion', 'validate_post_conversion',
    'parsing', 'extracting', 'classifying', 'retrieving', 'comparing', 'assembling'];
  for (const s of order) if (elapsedMs < stageEndMs[s]) return s;
  return 'assembling';
}
```

핵심 보장:
- `clearInterval` cleanup — unmount race 안전
- `TIER1_FAKE_DONE` dispatch → reducer 가 `tier1_redirect` 로 전환 → AnalyzePage useEffect 가 `/report/{reportId}` navigate (spec-12 §3.7)
- retrieving 단계의 item label = 실제 `clauses[]` 의 자연 순서 (page asc) → "제13조" 같은 의미 라벨 (`clause_order` source)
- `clauses` 가 빈 배열 (위반 0건 — green 만) 이면 item drilldown 0 — UI 는 stage label 만 표시. carded N=0 (`analysis_no_clauses`) 은 별개 에러 분기
- prefers-reduced-motion 은 spec-11 §4.4 의 global guard 로 자동 처리 (spin / progress transition 무력화)

---

## 11. LandingPage (D-5 본체)

### 11.1 Hero + 업로드 zone

```tsx
// src/features/landing/LandingPage.tsx
export function LandingPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const config = useConfig();
  const { data: samples, isLoading: isSamplesLoading } = useSamples();

  return (
    <main className="max-w-6xl mx-auto px-6 py-12">
      <Hero onUploadClick={() => setUploadOpen(true)} />
      <SamplesSection samples={samples ?? []} isLoading={isSamplesLoading} />
      <UploadModal open={uploadOpen} onClose={() => setUploadOpen(false)} config={config} />
    </main>
  );
}

function Hero({ onUploadClick }: { onUploadClick: () => void }) {
  return (
    <section className="text-center mb-10">
      <div className="text-xs font-semibold text-cta-700 uppercase tracking-wider mb-2">
        연고전 AI 해커톤 2026 · Business Track
      </div>
      <h1 className="text-display text-ink-950 mb-3">내 계약서, 표준과 얼마나 다를까?</h1>
      <p className="text-base text-ink-500 max-w-xl mx-auto mb-8">
        정부 표준계약서 · 시장 통계 · 판례 DB 와 비교해 차이점만 30초 안에 리포트. 위법 판단 없음.
      </p>

      <div onClick={onUploadClick}
           className="max-w-xl mx-auto bg-white border-2 border-dashed border-cta-700 rounded-xl p-10
                      hover:bg-cta-700/5 cursor-pointer transition-colors duration-base
                      focus-within:ring-2 focus-within:ring-cta-700"
           role="button" tabIndex={0}
           onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && onUploadClick()}>
        <UploadIcon className="w-12 h-12 text-cta-700 mx-auto mb-3" strokeWidth={1.75} />
        <div className="text-base font-semibold text-ink-900 mb-1">파일을 끌어 놓거나 클릭해 업로드</div>
        <p className="text-xs text-ink-500">
          {SUPPORTED_EXT_LABEL(config)} · 최대 {config.max_upload_mb}MB · {config.max_pages}페이지
        </p>
        <button className="mt-4 text-sm font-medium bg-cta-700 text-white px-6 py-2.5 rounded-md hover:bg-cta-600">
          계약서 선택
        </button>
      </div>
    </section>
  );
}
```

### 11.2 SamplesSection — Mode A entry (보조)

```tsx
function SamplesSection({ samples, isLoading }: { samples: SampleListItem[]; isLoading: boolean }) {
  if (!isLoading && samples.length === 0) return null;
  return (
    <section className="border-t border-slate-200 pt-8 mt-10">
      <div className="text-center mb-5">
        <span className="text-caption text-ink-500">또는 사전 분석된 샘플로 체험</span>
      </div>
      <div className="grid grid-cols-3 gap-4 max-w-3xl mx-auto">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => <SampleCardSkeleton key={i} />)
          : samples.map(s => <SampleCard key={s.id} sample={s} />)}
      </div>
    </section>
  );
}

function SampleCardSkeleton() {
  return (
    <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
      <Skeleton className="h-3 w-20 mb-2" />
      <Skeleton className="h-5 w-32 mb-1" />
      <Skeleton className="h-3 w-40" />
    </div>
  );
}
```

`Skeleton` 은 spec-11 D-5 의 primitive 12종 중 하나 (shadcn skeleton).

### 11.3 SampleCard

```tsx
// src/features/samples/SampleCard.tsx
type Props = { sample: SampleListItem };

const SEVERITY_FROM_SUMMARY: Record<string, 'red' | 'amber' | 'green'> = {
  '판례상 위험': 'red', '통계와 상이': 'amber', '표준 일치': 'green',
};

export function SampleCard({ sample }: Props) {
  const navigate = useNavigate();
  // sample.risk_summary = "판례상 위험 3건" 식 (spec-3 §3.2 추가 컬럼 — 본 spec trigger)
  const severity = parseSeverity(sample.risk_summary);

  return (
    <button onClick={() => navigate(`/report/${sample.prebaked_report_id}`)}
            className="bg-white border border-slate-200 rounded-lg p-5 shadow-card hover:shadow-cardHover
                       transition-shadow duration-base text-left focus:outline-none focus:ring-2 focus:ring-cta-700">
      <Badge intent={`risk${capitalize(severity)}`}>{sample.risk_summary}</Badge>
      <div className="font-bold text-ink-950 mt-2 mb-1">{sample.title}</div>
      <p className="text-xs text-ink-500">{sample.description}</p>
      <div className="mt-3 text-xs text-cta-700">분석 결과 보기 →</div>
    </button>
  );
}
```

`prebaked_report_id` 클릭은 `/report/...` push navigate — spec-12 §5.3 의 Mode A push 룰.

---

## 12. UploadModal — double-submit + 파일 검증 UX

spec-12 §7.2 의 reducer 흐름 (`isSubmitting` + `AbortController` + unmount cleanup) 위에 *시각 + 사전 검증* 만 채운다.

```tsx
// src/features/landing/UploadModal.tsx
type Props = { open: boolean; onClose: () => void; config: ConfigResponse };

export function UploadModal({ open, onClose, config }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ProblemError | null>(null);
  const controllerRef = useRef<AbortController | null>(null);
  const navigate = useNavigate();
  const qc = useQueryClient();

  useEffect(() => () => controllerRef.current?.abort(), []);

  // 클라이언트 사전 검증 — server 422 / 413 / 415 회피
  const clientValidate = (f: File): string | null => {
    const ext = f.name.toLowerCase().slice(f.name.lastIndexOf('.'));
    if (!config.supported_extensions.includes(ext)) return `지원하지 않는 확장자입니다 (${ext})`;
    if (f.size > config.max_upload_mb * 1024 * 1024) return `최대 ${config.max_upload_mb}MB 까지 업로드 가능합니다`;
    return null;
  };

  async function onSubmit() {
    if (isSubmitting || !file || !consent) return;
    const clientErr = clientValidate(file);
    if (clientErr) {
      setError({ detail: { type: 'about:blank', title: clientErr, status: 422, code: 'validation_error' } } as ProblemError);
      return;
    }
    setIsSubmitting(true);
    setError(null);
    const controller = new AbortController();
    controllerRef.current = controller;
    try {
      const { data } = await api.POST('/api/v1/jobs', {
        body: { file, consent_acknowledged: true } as any,
        signal: controller.signal,
      });
      sessionStorage.setItem(`job_${data!.job_id}_filename`, file.name);
      if (data!.status === 'done') {
        qc.setQueryData(['report', data!.report_id!], data!.report);
        navigate(`/analyze/${data!.job_id}`, {
          replace: true,
          state: { tier1: true, reportId: data!.report_id!, fileName: file.name },
        });
      } else {
        navigate(`/analyze/${data!.job_id}`, { replace: true });
      }
    } catch (e) {
      if ((e as Error).name === 'AbortError') return;
      setError(e as ProblemError);
      setIsSubmitting(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => !o && !isSubmitting && onClose()}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>계약서 업로드</DialogTitle>
          <DialogDescription>
            {SUPPORTED_EXT_LABEL(config)} · 최대 {config.max_upload_mb}MB · {config.max_pages}페이지
          </DialogDescription>
        </DialogHeader>

        <FilePicker file={file} onChange={setFile} accept={config.supported_extensions.join(',')} />
        <ConsentCheckbox checked={consent} onChange={setConsent} />

        {error && <InlineErrorBanner message={errorMessage(error)} />}

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={isSubmitting}>취소</Button>
          <Button onClick={onSubmit} disabled={isSubmitting || !file || !consent}>
            {isSubmitting ? '업로드 중...' : '분석 시작'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

### 12.1 ConsentCheckbox — 위탁 고지 inline

```tsx
function ConsentCheckbox({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="flex items-start gap-2 text-sm text-ink-700 mt-3 cursor-pointer">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)}
             className="mt-1 accent-cta-700" />
      <span>
        업로드 파일이 분석을 위해 <strong className="font-semibold">Upstage AI</strong> 의 Document Parse · Information Extract · Solar Pro 3 에 송신되는 것에 동의합니다.
        분석 직후 raw 파일은 자동 폐기됩니다. <a href="#" className="underline text-cta-700">자세히</a>
      </span>
    </label>
  );
}
```

위탁 고지 본체 텍스트는 spec-5 §9 의 결정에 따라 추후 조정 가능.

---

## 13. 종결 화면 + 모달 + 부가 화면

### 13.1 OptInModal

분석 완료 후 사용자가 raw 결과 영구 보존 여부 결정. spec-5 §9.5 의 사전 경고 + spec-12 §3.7 의 useBlocker 와 정합.

```tsx
// src/features/analyze/OptInModal.tsx
type Props = { fileName: string; completedAt: Date; onAnswer: (v: boolean) => void; pending: boolean };

export function OptInModal({ fileName, completedAt, onAnswer, pending }: Props) {
  return (
    <Dialog open>
      <DialogContent className="max-w-md"
                     onPointerDownOutside={(e) => e.preventDefault()}
                     onEscapeKeyDown={(e) => e.preventDefault()}>
        <DialogHeader>
          <DialogTitle>분석 결과를 저장할까요?</DialogTitle>
          <DialogDescription>
            <span className="block text-ink-700 mt-2">파일: <strong>{fileName}</strong></span>
            <span className="block text-ink-500 text-xs num-mono mt-1">분석 완료: {formatDateTime(completedAt)}</span>
          </DialogDescription>
        </DialogHeader>

        {/* 시각 설명만 — 선택 가능 controls 아님. 단일 source = footer 의 2 버튼 */}
        <div className="space-y-3 text-sm text-ink-700 mt-2">
          <OptionExplainer
            label="저장하고 보기"
            description="masked 분석 결과 7일 보존 + 익명 통계 영구 집계. URL 공유·새로고침 가능."
          />
          <OptionExplainer
            label="저장 안 함 (이번만 보기)"
            description="분석 결과는 화면을 떠나면 즉시 폐기됩니다. 새로고침·뒤로가기 시 복원 불가."
            tone="warning"
          />
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onAnswer(false)} disabled={pending}>저장 안 함</Button>
          <Button onClick={() => onAnswer(true)} disabled={pending}>저장하고 보기</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function OptionExplainer({ label, description, tone }: { label: string; description: string; tone?: 'warning' }) {
  return (
    <div className={cn(
      "rounded-md border p-3",
      tone === 'warning' ? "bg-amber-50/50 border-amber-100" : "bg-slate-50 border-slate-200"
    )}>
      <div className={cn("font-semibold text-sm", tone === 'warning' ? "text-risk-amber" : "text-ink-900")}>{label}</div>
      <p className="text-xs text-ink-700 mt-1 leading-5">{description}</p>
    </div>
  );
}
```

ReportInlineWithOptIn 은 ReportLayout (§6.3) + OptInModal 합성. modal 의 Dialog backdrop 이 자동으로 ReportLayout 위에 overlay:

```tsx
// src/features/analyze/ReportInlineWithOptIn.tsx
type Props = { state: Extract<AnalyzeState, { status: 'opt_in_pending' }>;
               onAnswer: (v: boolean) => void; pending: boolean };

export function ReportInlineWithOptIn({ state, onAnswer, pending }: Props) {
  return (
    <>
      <div className="max-w-7xl mx-auto px-6 py-8">
        <ReportLayout report={state.reportInline} />
      </div>
      <OptInModal
        fileName={state.fileName}
        completedAt={state.completedAt}
        onAnswer={onAnswer}
        pending={pending}
      />
    </>
  );
}
```

### 13.2 CenterScreen — 종결 화면 공유 wrapper

종결 화면 6종 (ReconnectingSpinner / ReconnectFailScreen / CancelledScreen / ErrorScreen / GoneScreen / NotFoundPage) 의 공유 컨테이너:

```tsx
// src/components/layout/CenterScreen.tsx
function CenterScreen({ children }: { children: React.ReactNode }) {
  return (
    <div className="max-w-md mx-auto px-6 py-20 text-center">
      {children}
    </div>
  );
}
```

### 13.3 ReconnectingSpinner + ReconnectFailScreen

```tsx
export function ReconnectingSpinner() {
  return (
    <CenterScreen>
      <SpinnerIcon className="w-8 h-8 text-cta-700 animate-spin mx-auto mb-3" />
      <div className="text-sm text-ink-700">분석 상태 확인 중...</div>
    </CenterScreen>
  );
}

export function ReconnectFailScreen() {
  return (
    <CenterScreen>
      <AlertCircleIcon className="w-10 h-10 text-risk-amber mx-auto mb-3" strokeWidth={1.75} />
      <h2 className="text-h2 text-ink-950 mb-1">서버에 연결할 수 없습니다</h2>
      <p className="text-sm text-ink-500 mb-5">잠시 후 다시 시도해주세요.</p>
      <Button onClick={() => location.reload()}>새로고침</Button>
      <Link to="/" className="block mt-3 text-sm text-cta-700">처음으로 돌아가기</Link>
    </CenterScreen>
  );
}
```

### 13.4 CancelledScreen / ErrorScreen / GoneScreen

```tsx
export function CancelledScreen() {
  return (
    <CenterScreen>
      <XCircleIcon className="w-10 h-10 text-ink-400 mx-auto mb-3" strokeWidth={1.75} />
      <h2 className="text-h2 text-ink-950 mb-1">분석이 취소되었습니다</h2>
      <p className="text-sm text-ink-500 mb-5">다른 계약서를 다시 분석해보세요.</p>
      <Link to="/" replace><Button>처음으로</Button></Link>
    </CenterScreen>
  );
}

export function ErrorScreen({ state }: { state: Extract<AnalyzeState, { status: 'failed' }> }) {
  return (
    <CenterScreen>
      <AlertCircleIcon className="w-10 h-10 text-risk-red mx-auto mb-3" strokeWidth={1.75} />
      <h2 className="text-h2 text-ink-950 mb-1">분석 중 오류가 발생했습니다</h2>
      <p className="text-sm text-ink-500 mb-1">{state.message}</p>
      {state.stage && <p className="text-xs text-ink-400 num-mono mb-5">stage: {STAGE_LABEL_FALLBACK[state.stage]}</p>}
      <Link to="/" replace><Button>처음으로</Button></Link>
    </CenterScreen>
  );
}

export function GoneScreen({ state }: { state: Extract<AnalyzeState, { status: 'gone' }> }) {
  return (
    <CenterScreen>
      <ClockIcon className="w-10 h-10 text-ink-400 mx-auto mb-3" strokeWidth={1.75} />
      <h2 className="text-h2 text-ink-950 mb-1">분석 결과가 만료되었습니다</h2>
      <p className="text-sm text-ink-500 mb-5">{state.message}</p>
      <Link to="/" replace><Button>처음으로</Button></Link>
    </CenterScreen>
  );
}
```

### 13.5 NotFoundPage + ReportPage 의 inline 404/410

```tsx
// src/components/layout/NotFoundPage.tsx
export function NotFoundPage() {
  return (
    <CenterScreen>
      <h1 className="text-display text-ink-950 mb-3 num-mono">404</h1>
      <p className="text-base text-ink-500 mb-5">요청한 페이지를 찾을 수 없습니다.</p>
      <Link to="/"><Button>처음으로</Button></Link>
    </CenterScreen>
  );
}

// ReportPage 안 inline (spec-12 §5.4 의 page-유지 정책)
function InlineReportError({ error }: { error: ProblemError }) {
  const status = error.detail.status;
  const code = error.detail.code;
  if (code === 'analysis_no_clauses') {
    return <InlineMessage tone="amber"
                          title="분석 가능한 조항을 찾지 못했습니다"
                          body={error.detail.detail ?? '다른 계약서로 다시 시도해주세요.'} />;
  }
  if (status === 404) return <InlineMessage tone="amber" title="리포트를 찾을 수 없습니다" body="URL 을 다시 확인해주세요." />;
  if (status === 410) return <InlineMessage tone="amber" title="리포트가 만료되었습니다" body={error.detail.title} />;
  return <InlineMessage tone="red" title="오류" body={errorMessage(error)} />;
}
```

### 13.6 ReportInlineEphemeral — opt_in_declined 화면

```tsx
type Props = { state: Extract<AnalyzeState, { status: 'opt_in_declined' }> };

export function ReportInlineEphemeral({ state }: Props) {
  return (
    <div className="max-w-7xl mx-auto px-6 py-8">
      <EphemeralBanner fileName={state.fileName} />
      <ReportLayout report={state.reportInline} />
    </div>
  );
}

function EphemeralBanner({ fileName }: { fileName: string }) {
  return (
    <div className="bg-amber-50/80 border border-amber-200 rounded-lg p-4 mb-6 flex items-start gap-3">
      <ClockIcon className="w-5 h-5 text-risk-amber shrink-0 mt-0.5" strokeWidth={1.75} />
      <div>
        <div className="font-semibold text-ink-900 text-sm">이번만 보는 결과 — 저장되지 않음</div>
        <p className="text-xs text-ink-700 mt-1">
          <strong>{fileName}</strong> 의 분석 결과입니다. 새로고침·뒤로가기·탭 닫기 시 영구 손실됩니다.
        </p>
      </div>
    </div>
  );
}
```

`ReportLayout` 은 §6.3 의 ReportPage 본체와 동일 시각 — 단지 reportId 가 없고 영속 url 도 없음. 같은 컴포넌트 (HeroSummary / TwoPaneLayout / RiskList) 재사용.

---

## 14. AppShell · Header · Footer

### 14.1 AppShell — 라우트 wrapper

```tsx
// src/components/layout/AppShell.tsx
export function AppShell() {
  return (
    <div className="min-h-screen bg-paper flex flex-col">
      <Header />
      <main className="flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}
```

### 14.2 Header

```tsx
export function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const onLogo = () => navigate('/');                  // Mode A 룰: push
  const onUploadCta = () => {
    if (location.pathname === '/') {
      // 같은 페이지면 hero 의 업로드 zone 으로 scroll (또는 modal open)
      document.querySelector('[data-upload-zone]')?.scrollIntoView({ behavior: 'smooth' });
    } else {
      navigate('/');                                    // 다른 페이지면 / 로 push
    }
  };

  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-6 py-3 flex items-center justify-between">
        <button onClick={onLogo} className="flex items-center gap-3 focus:outline-none focus:ring-2 focus:ring-cta-700 rounded">
          <div className="w-8 h-8 rounded bg-ink-900 flex items-center justify-center">
            <SearchIcon className="w-5 h-5 text-white" strokeWidth={2} />
          </div>
          <div className="text-left">
            <div className="font-semibold text-ink-900 leading-tight">계약돋보기</div>
            <div className="text-xs text-ink-500 leading-tight">표준 · 통계 · 판례 비교 분석</div>
          </div>
        </button>
        <Button onClick={onUploadCta} className="bg-cta-700 hover:bg-cta-600 text-white">내 계약서 업로드</Button>
      </div>
    </header>
  );
}
```

데모 라벨 "분석 시작" 은 ReportPage 등 다른 컨텍스트에서 가치 약함 — 직접 "내 계약서 업로드" 로 통일.

### 14.3 Footer

```tsx
export function Footer() {
  return (
    <footer className="border-t border-slate-200 mt-12 py-6 bg-white">
      <div className="max-w-7xl mx-auto px-6">
        <DisclaimerCompact />
        <div className="text-center text-xs text-ink-400 mt-4">
          계약돋보기 · 연고전 AI 해커톤 2026 (Business Track) · 팀 집에가지마
        </div>
      </div>
    </footer>
  );
}

function DisclaimerCompact() {
  return (
    <div className="bg-slate-100 border border-slate-200 rounded p-4 text-xs text-ink-700 leading-6">
      <span className="font-semibold text-ink-900">면책: </span>
      본 서비스는 표준계약서 · 시장 통계 · 판례와의 비교 사실만 제공하며, 위법 여부 또는 개별 사건의 결과에 대한 법률 판단을 내리지 않습니다.
      변호사법 제109조에 따른 법률 자문은 변호사로부터 별도로 받으시기 바랍니다. 변호사 연결은 변협 변호사 검색 페이지로의 무료 송출이며 본 서비스는 별도의 수수료를 수취하지 않습니다.
    </div>
  );
}
```

ReportPage 안 하단 면책 (`DisclaimerFooter`) 은 별도 — 데모 (line 514-524) 의 큰 면책 패널 그대로.

---

## 15. ReportPage — HeroSummary + LawyerCTAPanel

### 15.1 HeroSummary

```tsx
export function HeroSummary({ report }: { report: ReportResponse }) {
  const { risk_summary, contract_type_label } = report;
  return (
    <section>
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4 mb-5">
        <div>
          <div className="text-caption text-cta-700 mb-1.5">분석 완료</div>
          <h1 className="text-h1 text-ink-950">{contract_type_label ?? '계약서 분석 결과'}</h1>
          <RiskSummaryLine summary={risk_summary} />
        </div>
        <UpstageBadges />
      </div>
    </section>
  );
}

// summary 라인 컴포넌트 — spec-9 §1 D-4 + 옵션 Q 의 결과 시각화.
// "총 N 조항 검토 · 위반 X (red+amber) · 부합 Y (green)". green 카드는 시각 노출 0 이지만 본 라인 source.
export function RiskSummaryLine({ summary }: { summary: RiskSummary }) {
  const violation = summary.red_count + summary.amber_count;
  return (
    <p className="text-sm text-ink-700 mt-2 leading-6">
      <span className="font-semibold num-mono">{summary.total_clauses}</span>
      <span className="text-ink-500">개 조항 검토</span>
      <span className="mx-2 text-ink-400">·</span>
      {violation > 0 ? (
        <>
          <span className="text-risk-red font-semibold num-mono">위반 {violation}</span>
          <span className="text-ink-400 mx-1">(</span>
          <span className="text-risk-red num-mono">red {summary.red_count}</span>
          <span className="text-ink-400 mx-1">·</span>
          <span className="text-risk-amber num-mono">amber {summary.amber_count}</span>
          <span className="text-ink-400 mx-1">)</span>
        </>
      ) : (
        <span className="text-risk-green font-semibold">위반 0</span>
      )}
      <span className="mx-2 text-ink-400">·</span>
      <span className="text-risk-green num-mono">부합 {summary.green_count}</span>
    </p>
  );
}

```

(SummaryCard 컴포넌트 폐기 — 본 spec 의 4 metric card 가 RiskSummaryLine 단일 라인으로 통합되어 더 이상 필요 없음.)

### 15.2 LawyerCTAPanel

```tsx
function LawyerCTAPanel({ riskSummary }: { riskSummary: RiskSummary }) {
  if (!riskSummary.lawyer_cta) return null;
  const riskCount = riskSummary.red_count + riskSummary.amber_count;
  return (
    <div className="mt-6 bg-gradient-to-b from-slate-50 to-white border border-slate-200 rounded-lg p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="font-semibold text-ink-950">위험 조항 {riskCount}건 — 변호사 종합 검토 권장</h3>
          <p className="text-sm text-ink-500 mt-1">분석된 위험을 변호사가 확인하면 평균 검토료 30~50만 원 수준.</p>
        </div>
        <a href="https://www.koreanbar.or.kr/" target="_blank" rel="noreferrer"
           className="shrink-0 inline-flex items-center gap-1.5 text-sm font-medium bg-cta-700 hover:bg-cta-600 text-white px-3.5 py-2 rounded-md">
          변협 변호사 검색
          <ExternalLinkIcon className="w-3.5 h-3.5" />
        </a>
      </div>
    </div>
  );
}
```

§34 (변호사 알선) 회피 — `target="_blank"` 외부 무료 송출, 본 서비스 수수료 0.

---

## 16. 위임 / 향후 확장

| 위임 대상 | 본 spec 가 박은 boundary | 닫는 spec |
|---|---|---|
| 디자인 토큰 / primitive 12종 | `src/components/ui/*` + `globals.css` 의 토큰 | spec-11 |
| 분석 lifecycle reducer / SSE / opt-in 흐름 / navigation 정책 | `src/features/analyze/useAnalyze.ts` 의 호출 site | spec-12 |
| API endpoint / SSE event payload / ProblemDetails | `src/api/*.ts` | spec-10 |
| ReportResponse 본체 schema (Comparisons / Cells / ClauseCard / RiskSummary) | §3 (소비) | spec-9 §7.1 단일 진실 |
| pipeline 본체 / SSE 발송 시점 / OptInStore | server | spec-8 |
| PII 마스킹 / 위탁 고지 텍스트 본체 | §12.1 ConsentCheckbox 의 텍스트 | spec-5 |
| test / lint / format / CI | `package.json` 의 추가 scripts | spec-16 |
| `samples.risk_summary` 컬럼 + ER | DB schema | spec-3 (본 spec 보정 trigger) |

향후 확장 (해커톤 범위 밖):
- 위험순 / 조항순 외 정렬 (페이지순 / 신뢰도순) — `SortMode` 확장만
- PDF.js 도입 시 (다국어 클라이언트 / 도장·표 시각화 가치 ↑) — D-1 의 옵션 A 로 재검토
- micro-interaction 추가 (호버 시 좌측 페이지 미니맵 점멸 등)
- 다국어 (한국어 hardcode → react-i18next) — spec-13 / spec-11 의 텍스트 모두 i18n key 로
- Storybook + visual regression (Chromatic) — spec-11 §10
- 모바일 layout — TwoPaneLayout 가 1-column tab 으로 fallback (현재 미도입)

---

## 17. 본 spec 가 trigger 하는 선행 spec 보정

본 spec 의 결정이 영향을 미치는 spec. 후속 plan 단계 진입 시 적용:

- **spec-3 §3.2** `samples` 테이블: `risk_summary: TEXT NOT NULL` 컬럼 추가 ("판례상 위험 3건" 식. LandingPage SampleCard 시각 의존)
- **spec-3 §3.3** `clauses` 또는 `reports.body` JSON 안: `paragraphs[].marks[].severity` 필드 명시 (red/amber/green). AnchoredClause `<mark>` 인라인 하이라이트 의존. 단 본 결정은 spec-9 (comparison-engine) 가 ReportResponse 본체를 닫을 때 함께 정리될 가능성 높음
- **spec-10 §7.x** `SamplesListResponse.items[]`: `risk_summary: str` 필드 추가
- **spec-10 §X** Clause 의 `metadata: { has_table, has_stamp, has_handwriting }`: AnchoredClause §4.2 의 ClauseMetadataBadges 의존. spec-9 가 ReportResponse 본체에서 결정
- **spec-12 §5.4** ReportPage 의 inline 404/410 → 본 spec §13.4 의 InlineReportError 시각 컴포넌트 명시 (페이지 유지 + 안내 banner)
- **spec-7 / spec-8** retrieving stage 의 SSE ProgressEvent emission 규약: 각 item 의 running 시작 + done 완료 *두 단계 모두* dispatch 명시 필요. ItemDrilldown (§9.3) 의 "검색 완료" + "Rerank 중" 동시 표시 source. backend 가 done 만 emit 하면 Tier 1 fake 시각과 mismatch — running 라벨 항상 빈 상태로 빠짐. 만약 backend 가 emission 패턴 변경 시 spec-13 §9.3 fallback 필요 (ItemDrilldown 의 표시 룰 단순화)

---

## 18. 확정 사항 요약 (한 줄씩)

- **D-1**: 좌측 viewer = **텍스트 재구성** (clean_report.clauses + `<p data-clause="...">` + `<mark severity>` 인라인 하이라이트). PDF.js 미도입. 표·도장·손글씨 손실은 `ClauseMetadataBadges` 라벨로 보완. 페이지 네비는 prev/next 버튼 + clauses[].page 필터. multi-page clause 는 backend 가 분할 (spec-9 가 닫음).
- **D-2**: 도메인 컴포넌트 **4종 fine-grained** — RiskCard / ComparisonGrid (+ ComparisonRow sub-component) / AnchoredClause. 옛 DistributionBar / PrecedentBox 는 spec-9 contract 변화 (StatCell distribution 없음 + ComparisonRow 가 PrecedentCell 통합) 로 폐기.
- **D-3**: 4단 비교 펼침 = **단일 open + uni-directional sync**. Radix Accordion `type="single" collapsible`. hover → 좌측 anchor `data-active`. 펼침 → `onActiveClauseChange` + `onPageJump` + `requestAnimationFrame` 후 `scrollIntoView`. 정렬 모드 = severity (red/amber/green/default) + clause_order. 정렬 토글 시 open 초기화. RiskList 가 open/hover/sortMode state 보유.
- **D-4**: StageProgress = **Vertical list (`<Task>` 패턴)**. 9 stage 세로, done = line-through + check, running = cta blue 배경 카드 + ItemDrilldown 인라인 (retrieving 만 ItemDrilldown 활성). progress bar 보간 = items_done/items_total. STAGE_LABEL_FALLBACK 9종 hardcoded (spec-10 §5.1.1 와 1:1). `tier1` prop 으로 "이미 분석된 결과 확인 중 (Upstage AI 미송신)" + cancel 비활성 분기.
- **D-4-ε**: `useTierOneFakeStream` = **15초 총 시간** + **사실적 분배** (parsing 22% / extracting 15% / classifying 6% / retrieving 35% / comparing 12% / 기타 합 10%). retrieving 의 item source = **`state.reportInline.clauses` 의 자연 순서 (page asc, id asc)** — backend severity desc 정렬을 page asc 로 재정렬. 매 tick 직전 idx done + 현재 idx running 두 번 dispatch (ItemDrilldown "검색 완료" 라벨 source). itemsTotal = clauses.length. TICK_INTERVAL_MS = 100ms. unmount cleanup 의 `clearInterval` 안전. clauses 빈 배열 (위반 0) 이면 stage label 만 표시.
- **D-5**: LandingPage = **Upload-first**. hero 직하 큰 `border-2 border-dashed border-cta-700` 업로드 zone (클릭 → UploadModal open + keyboard `Enter`/`Space` 지원). 보조 SamplesSection (별도 carousel/grid). 헤더 우측 CTA = "내 계약서 업로드" (단일 라벨). 사용자 의도 단일 path narrative.

`STAGE_LABEL_FALLBACK` / `useTierOneFakeStream` / `useAnalyze` / `useReport` / `useConfig` / `analyzeReducer` 등 모든 hook · reducer 의 시그니처는 spec-12 와 정합. spec-12 가 hook signature 의 *외부 표면* 을, 본 spec 가 *내부 본체* 를 닫는다.
