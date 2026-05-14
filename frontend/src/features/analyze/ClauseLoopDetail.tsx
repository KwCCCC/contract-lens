import { LoopConversation } from "./LoopConversation";
import { LoopTopology } from "./LoopTopology";
import type { CellSlice } from "./agentState";

export function ClauseLoopDetail({ cell }: { cell: CellSlice | null }) {
  if (cell === null) {
    return (
      <div className="md-detail" data-testid="clause-loop-detail">
        <p className="text-sm text-slate-500">조항을 선택하면 검토 과정이 표시됩니다.</p>
      </div>
    );
  }
  return (
    <div className="md-detail" data-testid="clause-loop-detail">
      <div className="topology-head" style={{ marginBottom: 8 }}>
        <span className="eyebrow">{cell.title}</span>
        {cell.rewrite_attempts > 0 && (
          <span className="topology-meta">개선 {cell.rewrite_attempts}회</span>
        )}
      </div>
      <LoopTopology cell={cell} />
      <div style={{ marginTop: 10 }}>
        <LoopConversation turns={cell.loop_turns} />
      </div>
    </div>
  );
}
