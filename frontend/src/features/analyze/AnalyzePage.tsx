import { useEffect, useState } from "react";

import { Loader2 } from "lucide-react";
import { Navigate, useBlocker, useNavigate, useParams } from "react-router-dom";

import type { components } from "@/api/openapi";
import { ReportInlineWithOptIn } from "@/features/report/ReportInlineWithOptIn";
import { ReportLayout } from "@/features/report/ReportLayout";

import { StageList } from "./StageList";
import { useAnalyze } from "./useAnalyze";
import { useTierOneFakeStream } from "./useTierOneFakeStream";
import type { AnalyzeState } from "./state";

const CATCH_UP_TIMEOUT_MS = 5000;

function CenterScreen({ children, testid }: { children: React.ReactNode; testid: string }) {
  return (
    <div data-testid={testid} className="max-w-md mx-auto px-6 py-20 text-center">
      {children}
    </div>
  );
}

function ReconnectingSpinner() {
  return (
    <CenterScreen testid="page-analyze-reconnecting">
      <Loader2 className="w-8 h-8 text-blue-700 animate-spin mx-auto mb-3" />
      <div className="text-sm text-slate-700">분석 상태 확인 중...</div>
    </CenterScreen>
  );
}

function ReconnectFailScreen() {
  return (
    <CenterScreen testid="page-analyze-reconnect-fail">
      <div className="text-base font-semibold text-slate-900 mb-2">연결을 다시 시도하지 못했습니다</div>
      <p className="text-sm text-slate-500">새로고침 후 다시 진입해 주세요.</p>
    </CenterScreen>
  );
}

function CancelledScreen() {
  return (
    <CenterScreen testid="page-analyze-cancelled">
      <div className="text-base font-semibold text-slate-900 mb-2">분석이 취소되었습니다</div>
      <p className="text-sm text-slate-500">다시 업로드해 분석을 시작할 수 있습니다.</p>
    </CenterScreen>
  );
}

function ErrorScreen({ message }: { message: string }) {
  return (
    <CenterScreen testid="page-analyze-failed">
      <div className="text-base font-semibold text-red-700 mb-2">분석 중 오류가 발생했습니다</div>
      <p className="text-sm text-slate-700">{message}</p>
    </CenterScreen>
  );
}

function GoneScreen({ message }: { message: string }) {
  return (
    <CenterScreen testid="page-analyze-gone">
      <div className="text-base font-semibold text-slate-900 mb-2">분석 결과가 만료되었습니다</div>
      <p className="text-sm text-slate-500">{message}</p>
    </CenterScreen>
  );
}

function Spinner() {
  return (
    <CenterScreen testid="page-analyze-spinner">
      <Loader2 className="w-8 h-8 text-blue-700 animate-spin mx-auto" />
    </CenterScreen>
  );
}

function PageHead({
  state,
  cancel,
  cancelling,
  tier1,
}: {
  state: Extract<AnalyzeState, { status: "streaming" | "cancel_requested" | "tier1_fake" | "recorded_replay" }>;
  cancel: () => void;
  cancelling: boolean;
  tier1: boolean;
}) {
  const fileNameFromState = "fileName" in state ? state.fileName : null;
  const fileNameFromSession =
    !fileNameFromState && "jobId" in state && state.jobId && typeof sessionStorage !== "undefined"
      ? sessionStorage.getItem(`job_${state.jobId}_filename`)
      : null;
  const fileName = fileNameFromState || fileNameFromSession || "업로드한 파일";
  return (
    <div
      data-testid="page-head"
      className="flex items-end justify-between gap-6 mb-7 pb-[22px] border-b border-slate-200"
    >
      <div>
        <div className="text-[11px] uppercase tracking-wide text-ink-500 flex items-center gap-2.5 mb-2">
          <span className="relative w-1.5 h-1.5 rounded-full bg-cta-700 al-pulse-ring" />
          계약서 검토 중 · AI 검토팀
        </div>
        <h1 className="text-[26px] font-bold tracking-[-0.025em] text-slate-900 m-0">
          {fileName}
        </h1>
      </div>
      {!tier1 && (
        <button
          type="button"
          data-testid="stage-cancel-button"
          onClick={cancel}
          disabled={cancelling}
          className="text-[12px] text-ink-500 border border-ink-200 bg-white rounded-md px-3.5 py-2 hover:text-risk-red hover:border-red-100 hover:bg-red-50 disabled:opacity-50"
        >
          {cancelling ? "취소 중..." : "분석 취소"}
        </button>
      )}
    </div>
  );
}

function ReportInlineEphemeral({
  state,
}: {
  state: Extract<AnalyzeState, { status: "opt_in_declined" }>;
}) {
  const report = state.reportInline as unknown as components["schemas"]["ReportResponse"];
  return (
    <div data-testid="page-analyze-ephemeral" className="max-w-[1440px] mx-auto px-6 py-8">
      <div className="bg-amber-50/80 border border-amber-200 rounded-lg p-4 mb-6">
        <div className="font-semibold text-slate-900 text-sm">이번만 보는 결과 — 저장되지 않음</div>
        <p className="text-xs text-slate-700 mt-1">
          <strong>{state.fileName}</strong> 의 분석 결과입니다. 새로고침·뒤로가기·탭 닫기 시 영구 손실됩니다.
        </p>
      </div>
      <ReportLayout report={report} />
    </div>
  );
}

export function AnalyzePage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const { state, dispatch, cancel, optIn, isOptInSubmitting } = useAnalyze(jobId ?? "");
  useTierOneFakeStream(state, dispatch);

  const redirectReportId =
    state.status === "tier1_redirect" || state.status === "opt_in_redirect"
      ? state.reportId
      : null;

  useEffect(() => {
    if (redirectReportId) {
      navigate(`/report/${redirectReportId}`, { replace: true });
    }
  }, [redirectReportId, navigate]);

  const [catchUpTimedOut, setCatchUpTimedOut] = useState(false);
  const catchUpPending =
    state.status === "streaming" ? state.isCatchUpPending : false;
  useEffect(() => {
    if (!catchUpPending) {
      setCatchUpTimedOut(false);
      return;
    }
    const t = setTimeout(() => setCatchUpTimedOut(true), CATCH_UP_TIMEOUT_MS);
    return () => clearTimeout(t);
  }, [catchUpPending]);

  useEffect(() => {
    if (state.status !== "opt_in_declined") return;
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [state.status]);

  const shouldBlock =
    state.status === "opt_in_pending" ||
    state.status === "opt_in_declined" ||
    isOptInSubmitting;
  const blocker = useBlocker(shouldBlock);
  useEffect(() => {
    if (blocker.state !== "blocked") return;
    const ok = window.confirm(
      "페이지를 떠나면 분석 결과가 사라집니다. 그대로 떠나시겠습니까?",
    );
    if (ok) blocker.proceed();
    else blocker.reset();
  }, [blocker.state]);

  switch (state.status) {
    case "idle":
    case "uploading":
      return <Navigate to="/" replace />;
    case "tier1_fake":
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={false} tier1={true} />
          <StageList
            stage={state.stage}
            itemsDone={state.itemsDone}
            itemsTotal={state.itemsTotal}
            cells={[]}
          />
        </div>
      );
    case "streaming":
      if (state.isCatchUpPending && catchUpTimedOut) return <ReconnectFailScreen />;
      if (state.isCatchUpPending) return <ReconnectingSpinner />;
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={false} tier1={false} />
          <StageList
            stage={state.stage}
            itemsDone={state.itemsDone}
            itemsTotal={state.itemsTotal}
            cells={state.cells}
          />
        </div>
      );
    case "recorded_replay":
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={false} tier1={true} />
          <StageList
            stage={state.stage}
            itemsDone={state.itemsDone}
            itemsTotal={state.itemsTotal}
            cells={state.cells}
          />
        </div>
      );
    case "cancel_requested":
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={true} tier1={false} />
          <StageList
            stage={state.stage}
            itemsDone={null}
            itemsTotal={null}
            cells={state.cells}
          />
        </div>
      );
    case "opt_in_pending":
      return (
        <ReportInlineWithOptIn
          state={state}
          onAnswer={optIn}
          pending={isOptInSubmitting}
        />
      );
    case "opt_in_declined":
      return <ReportInlineEphemeral state={state} />;
    case "cancelled":
      return <CancelledScreen />;
    case "failed":
      return <ErrorScreen message={state.message} />;
    case "gone":
      return <GoneScreen message={state.message} />;
    case "tier1_redirect":
    case "opt_in_redirect":
      return <Spinner />;
  }
}
