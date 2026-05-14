import { Check, Loader2 } from "lucide-react";

import { STAGE_LABEL_FALLBACK } from "@/i18n/stage-labels";

import type { AnalyzeState, JobStage } from "./state";

export type StageProgressState = Extract<
  AnalyzeState,
  { status: "streaming" | "cancel_requested" | "tier1_fake" }
>;

type Props = { state: StageProgressState };

export const PREP_STAGES: readonly JobStage[] = [
  "queued",
  "format_conversion",
  "validate_post_conversion",
] as const;

const DISPLAYED_STAGES: JobStage[] = [
  "parsing",
  "extracting",
  "classifying",
  "retrieving",
  "comparing",
  "assembling",
];

const SHORT_LABEL: Record<JobStage, string> = {
  queued: "queued",
  format_conversion: "format",
  validate_post_conversion: "validate",
  parsing: "parsing",
  extracting: "extract",
  classifying: "classify",
  retrieving: "retrieve",
  comparing: "comparing",
  assembling: "assemble",
  done: "done",
};

type RowStatus = "pending" | "running" | "done";

export function StageProgress({ state }: Props) {
  const isPrep = PREP_STAGES.includes(state.stage);
  const currentDisplayedIdx = isPrep ? -1 : DISPLAYED_STAGES.indexOf(state.stage);
  return (
    <div className="stage-rail">
      <div className="stage-rail-head">
        <span className="eyebrow">pipeline</span>
        <PrepChip state={state} />
        {!isPrep && currentDisplayedIdx >= 0 && (
          <span className="stage-rail-progress">
            <strong>{currentDisplayedIdx + 1}</strong> / {DISPLAYED_STAGES.length} · {state.stage}
          </span>
        )}
      </div>
      <div className="stage-row">
        {DISPLAYED_STAGES.map((s, i) => {
          const status: RowStatus =
            currentDisplayedIdx === -1
              ? "pending"
              : i < currentDisplayedIdx
              ? "done"
              : i === currentDisplayedIdx
              ? "running"
              : "pending";
          return (
            <div
              key={s}
              data-testid={`stage-row-${s}`}
              data-status={status}
              className={`step-cell ${status === "running" ? "active" : status}`}
              title={STAGE_LABEL_FALLBACK[s]}
            >
              <div className="dot" />
              <div className="lbl">{SHORT_LABEL[s]}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function PrepChip({ state }: { state: StageProgressState }) {
  const isPrep = PREP_STAGES.includes(state.stage);
  const status: "running" | "done" = isPrep ? "running" : "done";
  const activeStage = isPrep ? state.stage : undefined;
  const durationMs = "prep_duration_ms" in state ? state.prep_duration_ms : null;
  const durationLabel = durationMs !== null ? `${(durationMs / 1000).toFixed(1)}s` : "";

  return (
    <span
      data-testid="prep-chip"
      data-status={status}
      data-active-stage={activeStage}
      className={
        "inline-flex items-center gap-2 px-2.5 py-1 rounded-full text-xs " +
        "transition-[background-color,border-color,color] duration-[120ms] " +
        (status === "done"
          ? "bg-emerald-50 border border-emerald-100 text-emerald-700"
          : "bg-slate-50 border border-slate-200 text-slate-500")
      }
    >
      {status === "done" ? (
        <span className="w-4 h-4 rounded-full bg-emerald-700 grid place-items-center">
          <Check className="w-2.5 h-2.5 text-white" strokeWidth={3} />
        </span>
      ) : (
        <Loader2 className="w-3.5 h-3.5 animate-spin" />
      )}
      <span className="font-medium">
        {status === "done" ? "준비 완료" : STAGE_LABEL_FALLBACK[state.stage]}
      </span>
      {status === "done" && durationLabel && (
        <span className="text-emerald-600 font-normal text-[10.5px] tracking-wider">
          {`queued · format · validate · ${durationLabel}`}
        </span>
      )}
    </span>
  );
}
