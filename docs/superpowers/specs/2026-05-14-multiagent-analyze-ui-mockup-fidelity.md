# 2026-05-14 — Multi-agent Analyze UI Mockup Fidelity (Successor)

기존 spec `2026-05-14-multiagent-analyze-ui-design.md` 의 successor. mockup `_mockup-multiagent-integrated-v3.html` 의 CSS/DOM 구조를 1:1 transcribe. 기존 spec 의 추상 명세 (§1-9) 는 폐기, 본 spec 이 모든 컴포넌트의 mockup-1:1 fidelity 책임.

SSOT:
- 시각 + DOM 구조 + CSS class 이름 + Tailwind 매핑 = `docs/superpowers/specs/_mockup-multiagent-integrated-v3.html`
- 좌표 stress test = `_mockup-multiagent-integrated-v2.html` (320/480/720/1080 desync 0 결과)

Decision history: `docs/superpowers/plans/DECISIONS.md` D-87

---

## 1. Successor scope

본 spec 가 기존 spec 을 대체:

- 기존 §1 (U-1~U-9 결정) → §2-9 의 mockup 1:1 명세로 대체. **U-5 결정 (N/M progress 미표시) 폐기** — D-87.
- 기존 §2-7 추상 명세 → 본 spec §2-§9 + §10 acceptance 로 덮어씀.

이미 머지된 16 task implementation (commit `9ef8482 ~ 5eaeea9`) + CORS cherry-pick (`22ecc0e`) 위에 mockup 1:1 보정 작업.

---

## 2. AnalyzePage page-head (신설)

mockup §`.page-head` (line 84-117, 560-571).

**DOM 구조:**

```tsx
<div data-testid="page-head" className="page-head">
  <div>
    <div className="eyebrow">
      <span className="liveblip" />
      분석 진행 중 · MULTI-AGENT HARNESS
    </div>
    <h1>{fileName}</h1>
    {fileMeta && <div className="filename mono">{fileMeta}</div>}
  </div>
  <button data-testid="stage-cancel-button" className="cancel-btn" onClick={onCancel}>
    분석 취소
  </button>
</div>
```

**Tailwind 매핑:**

- container: `flex items-end justify-between gap-6 mb-7 pb-[22px] border-b border-slate-200`
- eyebrow: `text-[10.5px] font-semibold tracking-[0.22em] uppercase text-slate-500 mb-2 flex items-center gap-2.5`
- liveblip: `w-1.5 h-1.5 rounded-full bg-blue-600` + global keyframes `liveblip 1.6s ease-out infinite`
- h1: `text-[26px] font-bold tracking-[-0.025em] text-slate-900 m-0`
- filename mono: `text-[12.5px] text-slate-500 mt-1.5 tracking-[0.01em] tabular-nums`
- cancel-btn: `bg-transparent border border-slate-300 text-slate-600 text-[13px] font-medium px-3.5 py-2 rounded-full hover:text-red-700 hover:border-red-100 hover:bg-red-50 disabled:opacity-50`

`fileName` = `state.fileName ?? "업로드한 파일"` (기존 StageProgress Header 의 로직 이식).
`fileMeta` = backend 가 cache_key / sha256 / size 를 emit 안 함 → 본 spec 에서는 **렌더하지 않음** (mockup fixture 텍스트는 미모방).

**cancel button 이동**: StageProgress 카드 내부 footer 의 cancel button 제거. page-head 우측으로 이동. `data-testid="stage-cancel-button"` 식별자는 그대로 (기존 e2e 호환).

---

## 3. Stage rail v2 (horizontal dot rail)

mockup §`.stage-rail` (line 132-222, 573-593).

**DOM 구조 (StageProgress 전면 재작성):**

```tsx
<div className="stage-rail">
  <div className="stage-rail-head">
    <span className="eyebrow stage-rail-title">pipeline</span>
    <PrepChip state={state} />
    <span className="stage-rail-progress mono">
      <strong>{idx + 1}</strong> / 6 · {state.stage}
    </span>
  </div>
  <div className="stage-row">
    {DISPLAYED_STAGES.map((s, i) => {
      const status = computeStatus(i, currentIdx);
      return (
        <div
          key={s}
          data-testid={`stage-row-${s}`}
          data-status={status}
          className={`step-cell ${status}`}
        >
          <div className="dot" />
          <div className="lbl">{SHORT_LABEL[s]}</div>
        </div>
      );
    })}
  </div>
</div>
```

**`SHORT_LABEL` mapping** (mockup §line 586-591 의 lbl 텍스트):

```ts
const SHORT_LABEL: Record<JobStage, string> = {
  parsing: "parsing",
  extracting: "extract",
  classifying: "classify",
  retrieving: "retrieve",
  comparing: "comparing",
  assembling: "assemble",
  // prep 은 chip 으로 통합, lbl 미사용
};
```

**Tailwind / global CSS 매핑:**

- stage-rail: `bg-white border border-slate-200 rounded-[14px] px-[22px] py-[18px] mb-[18px] shadow-[0_1px_0_rgba(15,23,42,0.03)]`
- stage-rail-head: `flex items-center gap-3 mb-4`
- stage-rail-title (eyebrow): 위 §2 eyebrow 와 동일 (`tracking-[0.22em] uppercase text-[10.5px] font-semibold text-slate-500`)
- stage-rail-progress: `ml-auto text-xs text-slate-700 tracking-[0.02em] tabular-nums` + `strong`: `text-slate-900 font-bold`
- stage-row: `grid grid-cols-6 items-center gap-0 relative` + global `::before` connector line
- step-cell: `flex flex-col items-center gap-2 relative z-10`
- step-cell .dot: `w-[18px] h-[18px] rounded-full bg-white border-[1.5px] border-slate-300 grid place-items-center`
- step-cell.done .dot: `bg-emerald-700 border-emerald-700`
- step-cell.active .dot: `bg-slate-900 border-slate-900 shadow-[0_0_0_4px_rgba(15,23,42,0.08)]` + `::after` (pulse white 8px)
- step-cell .lbl: `text-[11px] font-medium text-slate-400 tracking-[0.02em]`
- step-cell.done .lbl: `text-slate-500`
- step-cell.active .lbl: `text-slate-900 font-bold`

**globals.css 추가 keyframes / pseudo:**

```css
@keyframes liveblip {
  0% { box-shadow: 0 0 0 0 rgba(2,132,199,0.45); }
  100% { box-shadow: 0 0 0 10px rgba(2,132,199,0); }
}
.liveblip { animation: liveblip 1.6s ease-out infinite; }

@keyframes ipulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(0.7); }
}
.stage-row { position: relative; }
.stage-row::before {
  content: ""; position: absolute;
  left: 14px; right: 14px; top: 9px;
  height: 1px; background: #E2E8F0;
  z-index: 0;
}
.step-cell.active .dot::after {
  content: ""; width: 8px; height: 8px;
  border-radius: 50%; background: #fff;
  animation: ipulse 1.4s ease-in-out infinite;
}
```

**ProgressCounter 폐기** — head 의 `stage-rail-progress` 가 동일 정보 노출.

**기존 cancel button** (StageProgress.tsx 의 Footer) **제거** — page-head 로 이동 (§2).

**기존 data-testid 보존:**
- `stage-row-{stage}` (각 step-cell)
- `prep-chip` (PrepChip 그대로)
- `stage-cancel-button` → page-head 로 이동 (§2)

---

## 4. Topology v2

mockup §`.topology` (line 224-560 의 CSS + line 595-678 의 DOM) 1:1 transcribe.

**DOM 신규 head + SVG defs:**

```tsx
<div className="topology">
  <div className="topology-head">
    <span className="eyebrow">Multi-agent topology · cell {activeIdx + 1} of {cells.length}</span>
    <div className="topology-meta mono">
      elapsed <strong>{elapsedSec.toFixed(1)}s</strong> · 4 agent
    </div>
  </div>
  <svg className="topo-svg" viewBox="0 0 800 220" preserveAspectRatio="xMidYMid meet" role="img" aria-label="agent topology">
    <defs>
      <symbol id="ic-a" viewBox="0 0 24 24">
        <path d="M12 3v18M3 8h18M5 12l3 6 3-6M13 12l3 6 3-6" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </symbol>
      <symbol id="ic-b" viewBox="0 0 24 24">
        <path d="M4 20V8M10 20V4M16 20v-9M22 20H2" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </symbol>
      <symbol id="ic-j" viewBox="0 0 24 24">
        <path d="M12 3v9M5 7l14 5M5 12l14 5M9 21h6M12 12v9" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </symbol>
      <symbol id="ic-v" viewBox="0 0 24 24">
        <path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7l8-4z" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
        <path d="M8.5 12l2.5 2.5 4.5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </symbol>
      <marker id="arr-emerald" markerWidth="10" markerHeight="10" refX="6" refY="5" orient="auto">
        <path d="M0,0 L8,5 L0,10 z" fill="#047857" />
      </marker>
      <marker id="arr-blue" markerWidth="10" markerHeight="10" refX="6" refY="5" orient="auto">
        <path d="M0,0 L8,5 L0,10 z" fill="#0369A1" />
      </marker>
    </defs>

    {TOPOLOGY.edges.map((e) => (
      <path
        key={e.id}
        data-testid={`topology-edge-${e.id}`}
        data-state={edgeState(cell, e)}
        className="edge"
        d={e.d}
        markerEnd={edgeState(cell, e) === "inflight" ? "url(#arr-blue)" : "url(#arr-emerald)"}
      >
        {edgeState(cell, e) === "inflight" && (
          <animate attributeName="stroke-dashoffset" from="0" to="-20" dur="0.8s" repeatCount="indefinite" />
        )}
      </path>
    ))}

    {(Object.keys(TOPOLOGY.nodes) as AgentId[]).map((id) => {
      const node = TOPOLOGY.nodes[id];
      const state = nodeState(cell, id);
      return (
        <g
          key={id}
          data-testid={`topology-node-${id}`}
          data-state={state}
          className={`node ${id} ${state}`}
          transform={`translate(${node.x} ${node.y})`}
        >
          {state === "running" && <circle className="halo-r2" r="36" />}
          {state === "running" && <circle className="halo-r1" r="48" />}
          <circle className="disc" r="22" />
          <svg x="-10" y="-10" width="20" height="20" overflow="visible" className="icon-letter">
            <use href={`#ic-${node.letter.toLowerCase()}`} />
          </svg>
          {state === "done" && (
            <>
              <circle className="check-bg" cx="17" cy="-17" r="7" fill="#fff" stroke="#059669" strokeWidth="1.5" />
              <path className="check-mark" d="M 14 -17 l 2.2 2.2 l 4 -4" stroke="#059669" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
            </>
          )}
          <text className="name" x="0" y="44" textAnchor="middle">{node.label}</text>
          <text className="role" x="0" y="58" textAnchor="middle">{formatRole(id, cell)}</text>
        </g>
      );
    })}
  </svg>
</div>
```

**`TOPOLOGY` 좌표 SOT** (T7 그대로 유지):

```ts
export const TOPOLOGY = {
  nodes: {
    a:        { x: 140, y: 70,  label: "Analyzer A", letter: "A" },
    b:        { x: 140, y: 150, label: "Analyzer B", letter: "B" },
    judge:    { x: 400, y: 110, label: "Judge",      letter: "J" },
    verifier: { x: 660, y: 110, label: "Verifier",   letter: "V" },
  },
  edges: [
    { id: "a-judge",     from: "a",     to: "judge",    d: "M 162 72 Q 280 88 376 106" },
    { id: "b-judge",     from: "b",     to: "judge",    d: "M 162 148 Q 280 132 376 114" },
    { id: "judge-verifier", from: "judge", to: "verifier", d: "M 424 110 L 636 110" },
  ],
} as const;
```

(mockup §line 628-630 의 edge path 정확히. 기존 T7 의 좌표 미세 보정.)

**`formatRole(id, cell)`** 함수:
- 각 agent 의 role text + done 시 elapsed 추가
  - a done: `"법무 · " + (duration_ms/1000).toFixed(1) + "s"` → e.g. `"법무 · 4.2s"`
  - a running: `"분석 중..."`
  - a pending: `"법무 · 표준"` (default label)
- b: 동일 패턴, `"실무"` prefix
- judge: `"종합"` prefix
- verifier done: `"검사 · X.Xs"`, running: `"검사 중"`, pending: `"법적 해석 검사"`

**Topology CSS** (globals.css 의 기존 `.topology-*` 블록 전면 재작성):

```css
/* topology — mockup v3 1:1 */
.topology {
  padding: 18px 22px 12px;
}
.topology-head {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 8px;
}
.topology-meta { font-size: 11.5px; color: #475569; }
.topology-meta strong { color: #0F172A; font-weight: 700; }
.topo-svg { width: 100%; height: auto; }

.node .disc {
  fill: #fff; stroke: #CBD5E1; stroke-width: 1.6;
  transition: fill 150ms ease, stroke 150ms ease;
}
.node .icon-letter { color: #64748B; transition: color 150ms ease; }
.node.running .disc { fill: #0F172A; stroke: #0F172A; }
.node.running .icon-letter { color: #fff; }
.node.done .disc { fill: #059669; stroke: #059669; }
.node.done .icon-letter { color: #fff; }
.node.judge.done .disc { fill: #0F172A; stroke: #0F172A; }

.node .halo-r1, .node .halo-r2 {
  fill: rgba(15, 23, 42, 0.06);
  animation: topo-halo 1.6s ease-in-out infinite;
}
.node .halo-r2 { animation-delay: 0.3s; }
@keyframes topo-halo {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.12); opacity: 1; }
}

.node text.name {
  font-size: 12px; font-weight: 600; fill: #0F172A;
  font-family: Pretendard, system-ui, sans-serif;
}
.node text.role {
  font-size: 10.5px; fill: #64748B;
  font-family: Pretendard, system-ui, sans-serif;
  letter-spacing: 0.01em;
}
.node.running text.role { fill: #0369A1; }

.edge {
  fill: none; stroke: #CBD5E1; stroke-width: 1.6;
  stroke-dasharray: 4 4;
  transition: stroke 150ms ease, stroke-dasharray 150ms ease;
}
.edge.inflight {
  stroke: #0369A1;
  stroke-dasharray: 6 4;
}
.edge.done {
  stroke: #047857;
  stroke-dasharray: 0;
}
```

기존 T8 의 `.topology-node`, `.topology-edge` (kebab) 셀렉터는 폐기 — mockup 의 `.node`, `.edge` (mockup CSS 그대로) 채택. `data-testid` 는 `topology-node-{id}`, `topology-edge-{id}` 유지.

**cell-resetting 250ms 역재생 로직** (T8 의 cell 전환 cue) 보존 — 단 selector 를 mockup class 명에 맞춤:
```css
.topo-svg.cell-resetting .node .disc,
.topo-svg.cell-resetting .node .icon-letter,
.topo-svg.cell-resetting .node text,
.topo-svg.cell-resetting .edge {
  transition-duration: 250ms;
}
```

---

## 5. CellPager v2 — cell-bar 헤드

mockup §`.cell-bar` (line 680-693 + CSS 부근).

**DOM:**

```tsx
<div data-testid="cell-bar" className="cell-bar">
  <div className="cb-title">
    {activeCell.title}
    <small>{activeCell.clause_ref}</small>
  </div>
  <div ref={containerRef} data-testid="cell-pager" className="cell-chips">
    {cells.map((c, i) => {
      const status = i === activeIndex ? "active" : c.status === "done" ? "done" : "pending";
      return (
        <div
          key={c.cell_id}
          data-testid={`cell-chip-${i}`}
          data-status={status}
          className={`cell-chip ${status}`}
        >
          <span className="marker" />
          {i + 1}
        </div>
      );
    })}
  </div>
</div>
```

**Tailwind / global CSS:**

- cell-bar: `flex items-center gap-4 px-5 py-3 border-y border-slate-100 bg-slate-50/40`
- cb-title: `flex-1 text-[13.5px] font-semibold text-slate-900 leading-tight` + `small`: `block text-[11px] font-normal text-slate-500 mt-0.5 tracking-[0.01em]`
- cell-chips: `flex gap-1.5 overflow-x-auto py-1 max-w-[40%]` (overflow 가로 스크롤)
- cell-chip: `inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs border tabular-nums flex-none`
  - active: `bg-blue-50 border-slate-700 text-slate-900 font-semibold`
  - done: `bg-white border-slate-200 text-slate-500`
  - pending: `bg-white border-slate-200 text-slate-400`
- marker: `w-1.5 h-1.5 rounded-full`
  - active: `bg-blue-500`
  - done: `bg-emerald-700`
  - pending: `bg-slate-300`

`activeCell.title` 과 `activeCell.clause_ref` 는 backend 의 CELL_STARTED event 의 enriched payload (`item_label` → title, `item_substep` → clause_ref) 에서 옴.

기존 CellPager 의 `data-testid="cell-pager"` 식별자는 chip strip container 에 유지 (e2e 호환). cell-bar 컨테이너에 `data-testid="cell-bar"` 신설.

---

## 6. AgentBubble v2

mockup §`.msg-row`, `.avatar-wrap`, `.bubble`, `.subtrail`, `.bubble-body` (line 701-845 + 각 CSS).

**DOM:**

```tsx
<div
  data-testid={`agent-bubble-${agentId}`}
  data-status={agent.status}
  className="msg-row"
>
  <div className={`avatar-wrap ${agentId} ${agent.status === "running" ? "active" : ""}`}>
    <div className="avatar-halo ring1" />
    <div className="avatar-halo ring2" />
    <div className="avatar">
      <AgentIcon agentId={agentId} />
    </div>
  </div>
  <div className="bubble">
    <div className="bubble-head">
      <span className="bubble-name">{name}</span>
      <span className="bubble-role">{role}</span>
      <span className="bubble-ts mono">{tsText}</span>
    </div>
    {agent.subtasks.length > 0 && (
      <ul className="subtrail">
        {agent.subtasks.map((s) => (
          <li key={s.id} className={s.status === "running" ? "running" : ""}>
            <span className={`ico ${s.status === "done" ? "ico-done" : "ico-run"}`}>
              {s.status === "done" ? <Check size={10} strokeWidth={3} /> : <Loader2 size={14} className="animate-spin" />}
            </span>
            <span className="sub-label">{s.label}</span>
            {s.status === "done" && s.duration_ms !== undefined && (
              <span className="miniprog"><strong>{s.duration_ms}ms</strong></span>
            )}
            {s.status === "running" && s.current !== undefined && s.total !== undefined && (
              <span className="miniprog"><strong>{s.current}</strong> / {s.total}</span>
            )}
          </li>
        ))}
      </ul>
    )}
    {agent.status === "done" && agent.message ? (
      <div
        data-testid={`agent-bubble-body-${agentId}`}
        className={`bubble-body ${agentId === "judge" ? "judge" : ""}`}
      >
        <MessageBody body={agent.message} />
      </div>
    ) : agent.status === "running" ? (
      <div className="bubble-body">
        <span className="typing-dots"><span /><span /><span /></span>
      </div>
    ) : agent.status === "done" ? (
      <div
        data-testid={`agent-bubble-placeholder-${agentId}`}
        className="bubble-body placeholder"
      >
        <Loader2 size={12} className="animate-spin" /> 결과 정리 중...
      </div>
    ) : null}
    {agent.status === "done" && agent.message && (
      <span
        data-testid={`agent-bubble-check-${agentId}`}
        className="bubble-check"
      >
        <Check size={10} strokeWidth={3} /> 완료
      </span>
    )}
  </div>
</div>
```

**`AGENT_LABEL` (기존 유지):**

```ts
const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a:        { name: "Analyzer A", role: "법무 · 표준" },
  b:        { name: "Analyzer B", role: "실무 · 통계+판례" },
  judge:    { name: "Judge",      role: "종합 판단" },
  verifier: { name: "Verifier",   role: "법적 해석 검사" },
};
```

**`tsText`:** `agent.duration_ms` 가 있으면 `"+" + (ms/1000).toFixed(1) + "s"`, 없으면 `"..."`.

**`AgentIcon` component:** mockup §line 706/744/782/820 의 inline SVG path 4종 그대로 export.

**CSS (globals.css — 전면 재작성):**

```css
/* AgentBubble — mockup v3 1:1 */
.msg-row {
  display: grid; grid-template-columns: 56px 1fr;
  gap: 14px; margin-bottom: 12px;
}
.avatar-wrap {
  position: relative; width: 48px; height: 48px;
  display: grid; place-items: center;
}
.avatar-halo {
  position: absolute; inset: 0;
  border-radius: 50%; border: 1px solid #E2E8F0;
  opacity: 0;
  pointer-events: none;
}
.avatar-wrap.active .avatar-halo.ring1 {
  opacity: 1;
  animation: bubble-halo 1.6s ease-out infinite;
}
.avatar-wrap.active .avatar-halo.ring2 {
  opacity: 1;
  animation: bubble-halo 1.6s ease-out infinite 0.3s;
}
@keyframes bubble-halo {
  0% { transform: scale(1); opacity: 0.5; }
  100% { transform: scale(1.4); opacity: 0; }
}
.avatar {
  position: relative; z-index: 1;
  width: 36px; height: 36px;
  border-radius: 50%;
  display: grid; place-items: center;
  color: #fff;
}
.avatar-wrap.a .avatar       { background: #075985; }   /* blue-800 */
.avatar-wrap.b .avatar       { background: #047857; }   /* emerald-700 */
.avatar-wrap.j .avatar,
.avatar-wrap.judge .avatar   { background: #0F172A; }   /* navy-900 */
.avatar-wrap.v .avatar,
.avatar-wrap.verifier .avatar { background: #A16207; }  /* amber-700 */

.bubble {
  background: #fff;
  border: 1px solid #E2E8F0;
  border-radius: 12px;
  padding: 14px;
}
.bubble-head {
  display: flex; align-items: baseline; gap: 8px;
  margin-bottom: 8px;
}
.bubble-name { font-size: 13px; font-weight: 700; color: #0F172A; }
.bubble-role {
  font-size: 11px; color: #64748B;
  padding: 2px 6px; background: #F1F5F9; border-radius: 4px;
}
.bubble-ts {
  margin-left: auto; font-size: 11px; color: #94A3B8;
  font-feature-settings: "tnum", "ss03";
}

.subtrail {
  background: #F8FAFC;
  border: 1px dashed #E2E8F0;
  border-radius: 8px;
  padding: 8px 12px;
  margin-bottom: 10px;
  font-size: 11.5px;
  list-style: none; margin-top: 0; margin-left: 0;
}
.subtrail li {
  display: flex; align-items: center; gap: 8px;
  color: #475569;
  padding: 2px 0;
}
.subtrail li.running { color: #0F172A; font-weight: 600; }
.subtrail .ico {
  display: inline-grid; place-items: center;
  width: 14px; height: 14px; border-radius: 50%;
  flex: 0 0 14px;
}
.subtrail .ico.ico-done { background: #059669; color: #fff; }
.subtrail .ico.ico-run { background: transparent; color: #3B82F6; }
.subtrail .sub-label { flex: 1; }
.subtrail .miniprog { color: #64748B; font-feature-settings: "tnum"; }
.subtrail .miniprog strong { font-weight: 700; color: #0F172A; }

.bubble-body {
  font-size: 12.5px; line-height: 1.6;
  color: #334155; margin-top: 6px;
}
.bubble-body.judge {
  background: #0F172A; color: #fff;
  padding: 10px 12px; border-radius: 8px;
}
.bubble-body.placeholder {
  color: #64748B;
  display: flex; align-items: center; gap: 8px;
}
.bubble-body .ref-d {
  font-weight: 600; color: #0F172A;
}
.bubble-body.judge .ref-d { color: #BAE6FD; }

.typing-dots {
  display: inline-flex; align-items: center; gap: 3px;
}
.typing-dots span {
  width: 5px; height: 5px; border-radius: 50%;
  background: #94A3B8;
  animation: typing-dots 1.2s ease-in-out infinite;
}
.typing-dots span:nth-child(2) { animation-delay: 0.15s; }
.typing-dots span:nth-child(3) { animation-delay: 0.3s; }
@keyframes typing-dots {
  0%, 100% { opacity: 0.3; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-2px); }
}

.bubble-check {
  display: inline-flex; align-items: center; gap: 4px;
  margin-top: 6px;
  font-size: 10.5px; font-weight: 600; color: #047857;
}
```

**U-5 결정 폐기** — `Subtask.current` / `Subtask.total` 활성화. running 행에 `current/total` 표기 (mockup §line 838 의 "3 / 5"). backend 가 `agent_subtask_progress` event 를 emit 하면 표기, 안 emit 하면 미표기 (자연 fallback).

**`MessageBody`** — `body.summary` + `body.recommendation` + raw highlight. 기존 T10 implementation 유지 + `ref-d` span 적용.

---

## 7. DeluxeFoot v2

mockup §`.deluxe-foot` (line 848-856).

**DOM:**

```tsx
<div data-testid="deluxe-foot" className="deluxe-foot">
  <div className="left">
    <span>4 agent harness</span>
    <span>elapsed <strong>{elapsedSec.toFixed(1)}s</strong></span>
    <span>tool calls {toolCallCount}</span>
    <span>{verifierState}</span>
  </div>
  <div className="upstage">위탁 고지 · Upstage AI 송신 중</div>
</div>
```

**CSS:**

```css
.deluxe-foot {
  display: flex; align-items: center; justify-content: space-between;
  padding: 12px 20px;
  border-top: 1px solid #F1F5F9;
  font-size: 11px; color: #64748B;
}
.deluxe-foot .left { display: flex; align-items: center; gap: 16px; }
.deluxe-foot .left strong { color: #0F172A; font-weight: 700; }
.deluxe-foot .upstage { display: inline-flex; align-items: center; gap: 6px; }
```

`toolCallCount` = cells 의 모든 agent 의 subtasks 중 `label` 에 `"tool"` 포함 행 수.
`verifierState` = `cells[activeIndex]?.agents.verifier.status` 기준: `"verifier pending"` / `"verifier running"` / `"verifier done"`.

---

## 8. Pretendard 단일 — IBM Plex Mono import 제거

`frontend/src/globals.css` line 1:

```css
@import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&display=swap");
```

→ **삭제**. Pretendard `@font-face` 가 이미 정의되어 있음 (line 7-45). mono 분위기는 `font-feature-settings: "tnum", "ss03"` + letter-spacing 으로 재현.

T16 acceptance §12 의 실제 통과를 위해 grep 패턴 확장:

```bash
grep -rn "IBM[+ ]Plex[+ ]Mono\|JetBrains[+ ]Mono\|Noto[+ ]Serif[+ ]KR" frontend/src/ frontend/index.html
```

0 hits 여야 함.

---

## 9. Backend cell-level emit

`backend/src/app/services/pipeline.py` 의 comparing stage 내부 loop 에 `_emit_compare_item_start` / `_emit_compare_item_done` 추가. retrieving 패턴 (line 166-204) 그대로 이식:

```python
async def _emit_compare_item_start(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    card: ClassifiedClause,
) -> None:
    new_seq = await _bump_seq(session_factory, job_id)
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=new_seq,
            stage=JobStage.COMPARING,
            item_id=card.clause.id,
            item_label=card.clause.clause_text[:40],
            item_status="running",
            item_substep=_format_clause_ref(card.clause),
        ),
    )


async def _emit_compare_item_done(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    card: ClassifiedClause,
    items_done: int,
    items_total: int,
) -> None:
    new_seq = await _bump_seq(session_factory, job_id)
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=new_seq,
            stage=JobStage.COMPARING,
            item_id=card.clause.id,
            item_status="done",
            items_done=items_done,
            items_total=items_total,
        ),
    )


def _format_clause_ref(clause) -> str:
    # 예: "§6 · 근로시간" — clause.metadata 에서 추출 또는 clause.clause_order 기반
    # 우선 clause.clause_order 만 사용: "§{order}"
    return f"§{clause.clause_order}"
```

호출 위치: `_analyze_with_stage_events` 또는 comparing 처리 loop 안 각 cell 처리 직전/직후.

backend 테스트: `backend/tests/services/test_pipeline.py` 의 comparing event 검증에 item_id / item_label / item_substep 필드 검증 추가.

---

## 10. Acceptance criteria

### Frontend visual fidelity (mockup 1:1)

1. **page-head**: stage rail 위에 별도 영역. eyebrow + liveblip + h1 + cancel-btn. 기존 카드 내부 cancel 제거. `data-testid="page-head"` 와 `data-testid="stage-cancel-button"` 식별자 존재.
2. **stage-rail**: 컴팩트 카드 (padding 18px 22px). head inline (eyebrow `pipeline` + prep-chip + 우측 `N/6 · stage`). body horizontal 6-dot grid + connector line + active 시 ipulse. 6 `data-testid="stage-row-{stage}"` 식별자 보존.
3. **topology**: head (`Multi-agent topology · cell N of M` + elapsed meta). SVG defs 의 agent icon symbol 4종 (ic-a/b/j/v). running 시 halo r1/r2 SVG circle 명시적 노출. done 시 check-bg + check-mark. role text 에 elapsed/상태.
4. **cell-bar**: deluxe panel 안 cell-pager 위에 cell title + small subtitle. `data-testid="cell-bar"`.
5. **AgentBubble v2**: avatar-wrap (halo ring1/ring2 + agent SVG icon path), bubble-head (name + role + ts), subtrail (ico + label + miniprog), bubble-body (judge dark, ref-d highlight, running 시 typing-dots, status=done + no message 시 placeholder).
6. **deluxe-foot**: left inline (4 agent harness + elapsed + tool calls N + verifier state) + right (위탁 고지).
7. **U-5 폐기**: verifier subtrail running 행에 `current/total` 표기 (event 도착 시 정상 표시; emit 없으면 자연 미표기).
8. **IBM Plex Mono 제거**: globals.css line 1 `@import` 삭제. grep `IBM[+ ]Plex[+ ]Mono` 0 hits.

### Functional / backend

9. **backend cell-level emit**: pipeline.py 의 comparing 단계에서 각 cell 시작/종료 시 ProgressEvent (stage=comparing, item_id, item_label, item_status, item_substep) emit.
10. **deluxe panel 본체 노출**: comparing 진입 + 첫 cell_started 도착 → state.cells 채워짐 → Topology + cell-bar + CellPager + 4 AgentBubble + DeluxeFoot 모두 노출. agent_* event 미도착 시 bubble 은 head + role + ts="..." 만 노출, subtrail / body 없음 (pending 상태). placeholder/typing-dots 도 미노출 (status=pending 이므로).

### Regression

11. 기존 16 task acceptance §7 criteria 중 §H (U-5) 와 §G (IBM Plex Mono) 외 10건은 본 fidelity 작업 후에도 통과.
12. `pnpm test`, `pnpm typecheck`, `pnpm lint`, `pnpm build` 모두 green.

---

## 11. Out of scope

- agent_* SSE emit (`agent_started` / `agent_subtask_started` / `agent_subtask_done` / `agent_message` / `agent_done` / `agent_subtask_progress`) — multiagent-harness-design plan 책임. bubble 은 pending 상태로 시각만 확인.
- mockup 의 cache_key / sha256 / file size meta — backend emit 안 함, frontend 에서 렌더 안 함.
- mockup 의 tool call 실제 검출 로직 — subtask label 에 "tool" 문자열 포함 행 단순 count (fixture 수준).
- 분석 결과 (Report) 페이지 fidelity — spec-13 책임.
- 분석 중 refresh 후 cells/agent 진행 상태 복원 — backend cell-level event replay 미지원 (기존 spec §11 그대로). cells=[] + comparing 진입 시 fallback (`<DeluxeReconnectingPlaceholder>`) 분기 유지.
