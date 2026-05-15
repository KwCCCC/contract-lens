import type { CellSlice } from "../agentState";
import { ClauseTrace } from "../ClauseTrace";
import { doneCellLabel, doneCellOutcome, splitCells } from "../comparingView";

interface Props {
  cells: CellSlice[];
  itemsDone: number | null;
  itemsTotal: number | null;
}

const DONE_VISIBLE = 4;

const COMPLETED_BADGE =
  "al-badgepop text-[9.5px] font-bold text-risk-green bg-riskBg-green border border-emerald-100 rounded-sm px-2 py-0.5";

const FAILED_BADGE =
  "al-badgepop text-[9.5px] font-bold text-ink-500 bg-ink-100 border border-ink-300/40 rounded-sm px-2 py-0.5";

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-[10px] uppercase tracking-wide text-ink-400 mt-3 mb-1.5">{children}</div>
  );
}

function DoneRow({ cell }: { cell: CellSlice }) {
  const outcome = doneCellOutcome(cell);
  const label = doneCellLabel(outcome);
  return (
    <div className="flex items-center justify-between text-[11.5px] py-1.5 border-b border-ink-200/60 text-ink-700">
      <span>{cell.title}</span>
      <span className={outcome === "failed" ? FAILED_BADGE : COMPLETED_BADGE}>{label}</span>
    </div>
  );
}

export function ComparingDetail({ cells, itemsDone, itemsTotal }: Props) {
  const total = itemsTotal ?? 0;
  const doneN = itemsDone ?? 0;
  const ratio = total > 0 ? Math.min(1, Math.max(0, doneN / total)) : 0;

  const header = (
    <div className="flex items-baseline justify-between">
      <span className="text-[13px] font-bold text-ink-900">표준계약서·판례 대조</span>
      {itemsTotal != null && (
        <span className="text-[11.5px] text-cta-700 font-bold num-mono">
          {doneN} / {total} 조항{cells.length > 0 ? " · 동시 3" : ""}
        </span>
      )}
    </div>
  );

  const progressBar = (
    <div
      className="relative h-[3px] rounded-full bg-ink-100 overflow-hidden mt-2.5 mb-1"
      role="progressbar"
      aria-valuenow={itemsTotal != null ? doneN : undefined}
      aria-valuemin={itemsTotal != null ? 0 : undefined}
      aria-valuemax={itemsTotal != null ? total : undefined}
    >
      <div
        className="absolute inset-y-0 left-0 rounded-full bg-cta-700 transition-[width] duration-500 ease-out"
        style={{ width: `${ratio * 100}%` }}
      />
      <div
        aria-hidden
        className="absolute inset-y-0 w-[38%] -skew-x-12 bg-white/45"
        style={{ animation: "al-sheen 1.6s ease-in-out infinite" }}
      />
    </div>
  );

  // tier1_fake — cells 없음. 진행률만.
  if (cells.length === 0) {
    return (
      <div data-testid="stage-detail-comparing">
        {header}
        {progressBar}
        <div className="text-[11px] text-ink-500 mt-1">조항을 검토할 준비를 하는 중입니다.</div>
      </div>
    );
  }

  const { done, inflight, queued } = splitCells(cells);
  const doneVisible = done.slice(-DONE_VISIBLE);
  const doneHidden = done.length - doneVisible.length;

  return (
    <div data-testid="stage-detail-comparing">
      {header}
      {progressBar}

      {done.length > 0 && (
        <div data-testid="comparing-section-done">
          <SectionLabel>완료</SectionLabel>
          {doneHidden > 0 && (
            <div className="text-[11px] text-ink-400 py-1 border-b border-ink-200/60">
              외 {doneHidden}개 완료
            </div>
          )}
          {doneVisible.map((c) => (
            <DoneRow key={c.cell_id} cell={c} />
          ))}
        </div>
      )}

      {inflight.length > 0 && (
        <div data-testid="comparing-section-inflight">
          <SectionLabel>검토 중 · {inflight.length}</SectionLabel>
          <div className="flex flex-col gap-2">
            {inflight.map((c) => (
              <ClauseTrace key={c.cell_id} cell={c} />
            ))}
          </div>
        </div>
      )}

      {queued.length > 0 && (
        <div data-testid="comparing-section-queued">
          <SectionLabel>대기</SectionLabel>
          <div className="text-[11.5px] text-ink-400 py-1.5">
            {queued.map((c) => c.title).join(", ")} — {queued.length}개 조항 대기 중
          </div>
        </div>
      )}
    </div>
  );
}
