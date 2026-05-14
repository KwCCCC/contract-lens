import type { CellSlice } from "./agentState";
import { ANALYZE_STAGE_ORDER, type AnalyzeStage, stageStatus } from "./analyze-stages";
import { StageRow } from "./StageRow";
import type { JobStage } from "./state";

interface Props {
  stage: JobStage;
  itemsDone: number | null;
  itemsTotal: number | null;
  cells: CellSlice[];
}

const DONE_CHIP: Record<AnalyzeStage, string> = {
  reading: "3페이지 · 표 2개 · 도장 1개",
  extracting: "핵심 항목 6개 · 개인정보 5건 보호",
  classifying: "12개 조항 분류",
  retrieving: "조항별 근거 매칭 완료",
  comparing: "12개 조항 검토 완료",
  assembling: "",
};

export function StageList({ stage, itemsDone, itemsTotal, cells }: Props) {
  return (
    <div data-testid="stage-list" className="flex flex-col">
      {ANALYZE_STAGE_ORDER.map((s, i) => {
        const status = stageStatus(s, stage);
        const doneChip = DONE_CHIP[s];
        return (
          <StageRow
            key={s}
            stage={s}
            status={status}
            itemsDone={itemsDone}
            itemsTotal={itemsTotal}
            cells={cells}
            {...(doneChip ? { doneChip } : {})}
            isLast={i === ANALYZE_STAGE_ORDER.length - 1}
          />
        );
      })}
    </div>
  );
}
