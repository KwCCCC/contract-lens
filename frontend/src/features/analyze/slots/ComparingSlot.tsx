import { useEffect, useRef, useState } from "react";

import { ClauseList } from "../ClauseList";
import { ClauseLoopDetail } from "../ClauseLoopDetail";
import { LoopTopology } from "../LoopTopology";
import type { AgentSlice, CellSlice } from "../agentState";

function latestDoneId(cells: CellSlice[]): string | null {
  let id: string | null = null;
  for (const c of cells) {
    if (c.status === "done") id = c.cell_id;
  }
  return id ?? cells[0]?.cell_id ?? null;
}

function elapsedSeconds(cell: CellSlice): number {
  const total = (Object.values(cell.agents) as AgentSlice[]).reduce(
    (sum, a) => sum + (a.duration_ms ?? 0),
    0,
  );
  return total / 1000;
}

export function ComparingSlot({ cells }: { cells: CellSlice[] }) {
  const [userSelectedId, setUserSelectedId] = useState<string | null>(null);
  const autoId = latestDoneId(cells);
  const selectedId = userSelectedId ?? autoId;

  const idsKey = cells.map((c) => c.cell_id).join(",");
  const prevIdsKey = useRef(idsKey);
  useEffect(() => {
    if (prevIdsKey.current !== idsKey) {
      prevIdsKey.current = idsKey;
      if (userSelectedId && !cells.some((c) => c.cell_id === userSelectedId)) {
        setUserSelectedId(null);
      }
    }
  }, [idsKey, userSelectedId, cells]);

  const selectedCell = cells.find((c) => c.cell_id === selectedId) ?? null;

  if (cells.length === 0) {
    return (
      <div className="stage-card" data-testid="slot-comparing">
        <div className="sc-title">표준·판례 대조</div>
        <div className="sc-sub">조항을 검토할 준비를 하는 중입니다.</div>
      </div>
    );
  }

  const elapsed = selectedCell ? elapsedSeconds(selectedCell) : 0;
  const metaText = selectedCell
    ? `${selectedCell.title} 검토${elapsed > 0 ? ` · 경과 ${elapsed.toFixed(1)}s` : ""} · 4 에이전트`
    : null;
  const rewriteAttempts = selectedCell?.rewrite_attempts ?? 0;
  const footRight = `${
    rewriteAttempts > 0 ? `개선 loop ${rewriteAttempts}회 · ` : ""
  }위탁 고지 · Upstage AI 송신 중`;

  return (
    <div className="deluxe" data-testid="slot-comparing">
      <div className="topology" style={{ paddingBottom: 4 }}>
        <div className="topology-head">
          <span className="eyebrow">표준·판례 대조</span>
          {metaText && <span className="topology-meta">{metaText}</span>}
        </div>
        {selectedCell && <LoopTopology cell={selectedCell} />}
      </div>
      <div className="md-bar">
        <ClauseList cells={cells} selectedId={selectedId} onSelect={setUserSelectedId} />
        <ClauseLoopDetail cell={selectedCell} />
      </div>
      <div className="deluxe-foot">
        <span>4 에이전트 · 행동 → 판단 → 검증 → 개선</span>
        <span>{footRight}</span>
      </div>
    </div>
  );
}
