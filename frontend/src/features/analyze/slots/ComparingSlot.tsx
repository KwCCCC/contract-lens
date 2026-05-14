import { useEffect, useRef, useState } from "react";

import { ClauseList } from "../ClauseList";
import { ClauseLoopDetail } from "../ClauseLoopDetail";
import type { CellSlice } from "../agentState";

function latestDoneId(cells: CellSlice[]): string | null {
  let id: string | null = null;
  for (const c of cells) {
    if (c.status === "done") id = c.cell_id;
  }
  return id ?? cells[0]?.cell_id ?? null;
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

  return (
    <div className="deluxe" data-testid="slot-comparing">
      <div className="topology" style={{ paddingBottom: 4 }}>
        <span className="eyebrow">
          표준·판례 대조 · {cells.filter((c) => c.status === "done").length}/{cells.length} 조항
        </span>
      </div>
      <div className="md-bar">
        <ClauseList cells={cells} selectedId={selectedId} onSelect={setUserSelectedId} />
        <ClauseLoopDetail cell={selectedCell} />
      </div>
    </div>
  );
}
