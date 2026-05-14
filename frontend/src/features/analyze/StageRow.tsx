import { cn } from "@/lib/utils";

import type { CellSlice } from "./agentState";
import { ANALYZE_STAGE_LABEL, type AnalyzeStage, type StageStatus } from "./analyze-stages";
import { StageDot } from "./StageDot";
import { AssemblyDetail } from "./stages/AssemblyDetail";
import { ClassifyDetail } from "./stages/ClassifyDetail";
import { ComparingDetail } from "./stages/ComparingDetail";
import { DocumentReadingDetail } from "./stages/DocumentReadingDetail";
import { ExtractionDetail } from "./stages/ExtractionDetail";
import { RetrievalDetail } from "./stages/RetrievalDetail";

interface Props {
  stage: AnalyzeStage;
  status: StageStatus;
  itemsDone: number | null;
  itemsTotal: number | null;
  cells: CellSlice[];
  doneChip?: string;
  isLast: boolean;
}

function StageDetail({ stage, itemsDone, itemsTotal, cells }: Props) {
  switch (stage) {
    case "reading":
      return <DocumentReadingDetail />;
    case "extracting":
      return <ExtractionDetail />;
    case "classifying":
      return <ClassifyDetail />;
    case "retrieving":
      return <RetrievalDetail itemsDone={itemsDone} itemsTotal={itemsTotal} />;
    case "comparing":
      return <ComparingDetail cells={cells} itemsDone={itemsDone} itemsTotal={itemsTotal} />;
    case "assembling":
      return <AssemblyDetail />;
  }
}

export function StageRow(props: Props) {
  const { stage, status, doneChip, isLast } = props;
  const label = ANALYZE_STAGE_LABEL[stage];
  return (
    <div data-testid={`stage-row-${stage}`} className="flex gap-3">
      <div className="flex flex-col items-center pt-px">
        <StageDot status={status} drawCheck={status === "done"} />
        {!isLast && (
          <div
            className={cn(
              "w-px flex-1 my-1 min-h-3.5 rounded-full transition-colors duration-500",
              status === "done" ? "bg-risk-green" : "bg-ink-200",
            )}
          />
        )}
      </div>
      <div className="flex-1 pb-3">
        <div className="flex items-center gap-2.5 min-h-[21px]">
          <span
            className={cn(
              "text-[14.5px] transition-colors",
              status === "active" && "font-semibold text-cta-700",
              status === "done" && "font-semibold text-ink-900",
              status === "pending" && "font-medium text-ink-400",
            )}
          >
            {label}
          </span>
          {status === "done" && doneChip && (
            <span className="al-badgepop text-[11px] text-ink-700 bg-muted rounded-md px-2 py-0.5">
              {doneChip}
            </span>
          )}
        </div>
        {status === "active" && (
          <div className="al-breathe mt-3 bg-white border border-ink-200 rounded-lg p-4 shadow-card">
            <StageDetail {...props} />
          </div>
        )}
      </div>
    </div>
  );
}
