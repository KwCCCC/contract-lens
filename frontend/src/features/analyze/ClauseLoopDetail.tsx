import { LoopConversation } from "./LoopConversation";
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
      <LoopConversation cell={cell} />
    </div>
  );
}
