import type { components } from "@/api/openapi";
import { OptInModal } from "@/features/analyze/OptInModal";
import type { AnalyzeState } from "@/features/analyze/state";

import { ReportLayout } from "./ReportLayout";

type OptInPendingState = Extract<AnalyzeState, { status: "opt_in_pending" }>;
type ReportResponse = components["schemas"]["ReportResponse"];

type Props = {
  state: OptInPendingState;
  onAnswer: (v: boolean) => void;
  pending: boolean;
};

export function ReportInlineWithOptIn({ state, onAnswer, pending }: Props) {
  const report = state.reportInline as unknown as ReportResponse;
  return (
    <>
      <div className="max-w-[1440px] mx-auto px-6 py-8">
        <ReportLayout report={report} />
      </div>
      <OptInModal
        fileName={state.fileName}
        completedAt={state.completedAt}
        onAnswer={onAnswer}
        pending={pending}
      />
    </>
  );
}
