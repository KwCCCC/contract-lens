import { Check, Loader2 } from "lucide-react";

import { STAGE_LABEL_FALLBACK } from "@/i18n/stage-labels";
import { cn } from "@/lib/utils";

import type { AnalyzeState, JobStage, ProgressItem } from "./state";

export type StageProgressState = Extract<
  AnalyzeState,
  { status: "streaming" | "cancel_requested" | "tier1_fake" }
>;

type Props = {
  state: StageProgressState;
  onCancel?: (() => void) | undefined;
  cancelling?: boolean | undefined;
  tier1?: boolean | undefined;
};

const STAGE_ORDER: JobStage[] = [
  "queued",
  "format_conversion",
  "validate_post_conversion",
  "parsing",
  "extracting",
  "classifying",
  "retrieving",
  "comparing",
  "assembling",
];

export function StageProgress({ state, onCancel, cancelling, tier1 }: Props) {
  const currentStageIdx = STAGE_ORDER.indexOf(state.stage);
  return (
    <div className="max-w-2xl mx-auto bg-white border border-slate-200 rounded-lg shadow-card p-8">
      <Header state={state} tier1={tier1} />
      <ul className="space-y-1.5 mt-6">
        {STAGE_ORDER.map((s, i) => {
          const status: RowStatus =
            i < currentStageIdx ? "done" : i === currentStageIdx ? "running" : "pending";
          return (
            <StageRow
              key={s}
              stage={s}
              label={STAGE_LABEL_FALLBACK[s]}
              status={status}
              state={state}
            />
          );
        })}
      </ul>
      <Footer onCancel={onCancel} cancelling={cancelling} tier1={tier1} />
    </div>
  );
}

type RowStatus = "pending" | "running" | "done";

function StageRow({
  stage,
  label,
  status,
  state,
}: {
  stage: JobStage;
  label: string;
  status: RowStatus;
  state: StageProgressState;
}) {
  const expanded = status === "running";
  const baseAttrs = {
    "data-testid": `stage-row-${stage}`,
    "data-expanded": expanded ? "true" : "false",
    "data-status": status,
  } as const;

  if (status === "pending") {
    return (
      <li
        {...baseAttrs}
        className="flex items-center gap-3 px-3 py-2"
      >
        <span className="w-5 h-5 rounded-full border-2 border-slate-200 inline-flex items-center justify-center">
          <span className="w-1.5 h-1.5 rounded-full bg-slate-400" />
        </span>
        <span className="text-sm text-slate-400">{label}</span>
      </li>
    );
  }
  if (status === "done") {
    return (
      <li
        {...baseAttrs}
        className="flex items-center gap-3 px-3 py-2"
      >
        <Check className="w-5 h-5 text-emerald-600" />
        <span className="text-sm text-slate-500 line-through">{label}</span>
      </li>
    );
  }

  const itemsTotal = "itemsTotal" in state ? state.itemsTotal : null;
  const itemsDone = "itemsDone" in state ? state.itemsDone : null;
  const hasProgress = itemsTotal !== null && itemsDone !== null;
  const percent = hasProgress && itemsTotal > 0
    ? Math.round((itemsDone / itemsTotal) * 100)
    : 0;

  return (
    <li
      {...baseAttrs}
      className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3"
    >
      <div className="flex items-center gap-3 mb-2">
        <Loader2 className="w-5 h-5 text-blue-600 animate-spin shrink-0" />
        <span className="font-semibold text-slate-900 text-sm">{label}</span>
        {itemsTotal !== null && (
          <span className="ml-auto text-xs text-slate-500 tabular-nums">
            {itemsDone ?? 0}/{itemsTotal}
          </span>
        )}
      </div>
      {stage === "retrieving" && <ItemDrilldown items={state.progress} />}
      {hasProgress && (
        <div className="mt-2 h-1.5 bg-blue-100 rounded-full overflow-hidden">
          <div
            className={cn(
              "h-full bg-blue-600 rounded-full transition-all duration-200",
            )}
            style={{ width: `${percent}%` }}
          />
        </div>
      )}
    </li>
  );
}

function ItemDrilldown({ items }: { items: ProgressItem[] }) {
  if (!items || items.length === 0) return null;
  let running: ProgressItem | undefined;
  for (let i = items.length - 1; i >= 0; i--) {
    if (items[i]!.status === "running") {
      running = items[i]!;
      break;
    }
  }
  const done = items.filter((p) => p.status === "done");
  const recentDone = done[done.length - 1];

  if (!running && !recentDone) return null;

  return (
    <ul
      data-testid="item-drilldown"
      className="ml-8 space-y-1 text-xs max-h-32 overflow-hidden"
    >
      {recentDone && (
        <li className="flex items-center gap-2">
          <Check className="w-3 h-3 text-emerald-600" />
          <span className="text-slate-500">{recentDone.label} — 검색 완료</span>
        </li>
      )}
      {running && (
        <li className="flex items-center gap-2">
          <Loader2 className="w-3 h-3 text-blue-600 animate-spin" />
          <span className="text-slate-900 font-medium">{running.label} — Rerank 중</span>
        </li>
      )}
    </ul>
  );
}

function Header({
  state,
  tier1,
}: {
  state: StageProgressState;
  tier1?: boolean | undefined;
}) {
  const fileName =
    "fileName" in state && state.fileName ? state.fileName : "업로드한 파일";
  return (
    <div className="text-center">
      <div className="text-xs font-semibold text-blue-700 uppercase tracking-wider mb-1">
        분석 진행 중
        {tier1 && (
          <span className="text-slate-400 normal-case font-normal">
            {" "}(이미 분석된 결과 확인 중)
          </span>
        )}
      </div>
      <h2 className="text-xl font-bold text-slate-900">{fileName}</h2>
    </div>
  );
}

function Footer({
  onCancel,
  cancelling,
  tier1,
}: {
  onCancel?: (() => void) | undefined;
  cancelling?: boolean | undefined;
  tier1?: boolean | undefined;
}) {
  return (
    <div className="mt-6 flex items-center justify-between text-xs text-slate-500 pt-4 border-t border-slate-100">
      <span>
        {tier1
          ? "이미 분석된 결과 확인 중 (Upstage AI 미송신)"
          : "위탁 고지: Upstage AI 송신 중"}
      </span>
      {onCancel && !tier1 && (
        <button
          type="button"
          onClick={onCancel}
          disabled={cancelling}
          data-testid="stage-cancel-button"
          className="text-slate-700 hover:text-red-600 font-medium disabled:opacity-50"
        >
          {cancelling ? "취소 중..." : "분석 취소"}
        </button>
      )}
    </div>
  );
}
