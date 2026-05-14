import {
  DISPLAY_STAGE_LABEL,
  DISPLAY_STAGE_ORDER,
  toDisplayStage,
  type DisplayStage,
} from "@/i18n/stage-labels";

import type { CellSlice } from "./agentState";
import { ComparingSlot } from "./slots/ComparingSlot";
import { DocumentReadingSlot } from "./slots/DocumentReadingSlot";
import { EvidenceMatchingSlot } from "./slots/EvidenceMatchingSlot";
import { ExtractionSlot } from "./slots/ExtractionSlot";
import { ReportAssemblySlot } from "./slots/ReportAssemblySlot";
import type { JobStage } from "./state";

interface Props {
  stage: JobStage;
  itemsDone: number | null;
  itemsTotal: number | null;
  cells: CellSlice[];
}

function SideCard({ stage, kind }: { stage: DisplayStage; kind: "done" | "todo" }) {
  return (
    <div className={`conveyor-side ${kind}`}>
      <div className="cs-name">{DISPLAY_STAGE_LABEL[stage]}</div>
      <div className="cs-state">{kind === "done" ? "완료" : "대기"}</div>
    </div>
  );
}

function ActiveSlot({
  display,
  itemsDone,
  itemsTotal,
  cells,
}: {
  display: DisplayStage;
  itemsDone: number | null;
  itemsTotal: number | null;
  cells: CellSlice[];
}) {
  switch (display) {
    case "reading":
      return <DocumentReadingSlot />;
    case "extracting":
      return <ExtractionSlot />;
    case "matching":
      return <EvidenceMatchingSlot itemsDone={itemsDone} itemsTotal={itemsTotal} />;
    case "comparing":
      return <ComparingSlot cells={cells} />;
    case "assembling":
      return <ReportAssemblySlot />;
    case "prep":
      return <DocumentReadingSlot />;
    case "done":
      return <ReportAssemblySlot />;
  }
}

export function StageConveyor({ stage, itemsDone, itemsTotal, cells }: Props) {
  const display = toDisplayStage(stage);
  // prep folds visually into "문서 읽기"; done sits past the end so all stages read as 완료
  const activeIndex =
    display === "prep"
      ? 0
      : display === "done"
        ? DISPLAY_STAGE_ORDER.length
        : DISPLAY_STAGE_ORDER.indexOf(display);
  const doneStages = DISPLAY_STAGE_ORDER.slice(0, Math.max(activeIndex, 0));
  const todoStages = DISPLAY_STAGE_ORDER.slice(activeIndex + 1);

  return (
    <div data-testid="stage-conveyor">
      <div className="conveyor">
        {doneStages.map((s) => (
          <span key={s} style={{ display: "flex", alignItems: "center" }}>
            <SideCard stage={s} kind="done" />
            <span className="conveyor-arrow">→</span>
          </span>
        ))}
        <span className="conveyor-arrow live">→</span>
        <div className="slot" style={{ flex: "none", width: 560, maxWidth: "70%" }}>
          <div className="slot-pin">현재 단계 · 고정</div>
          <div className="slot-frame">
            <ActiveSlot
              display={display}
              itemsDone={itemsDone}
              itemsTotal={itemsTotal}
              cells={cells}
            />
          </div>
        </div>
        {todoStages.map((s) => (
          <span key={s} style={{ display: "flex", alignItems: "center" }}>
            <span className="conveyor-arrow">→</span>
            <SideCard stage={s} kind="todo" />
          </span>
        ))}
      </div>
    </div>
  );
}
