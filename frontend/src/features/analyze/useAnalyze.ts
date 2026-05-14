import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import { ProblemError } from "@/api/problem";
import { openSseStream } from "@/api/sse";

import { mapSseEventToAction } from "./sseMapper";
import {
  analyzeReducer,
  initialState as idleState,
  type AnalyzeEvent,
  type AnalyzeState,
  type ErrorCode,
  type ReportResponse,
} from "./state";

export type TierOneNavState = {
  tier1: true;
  reportId: string;
  fileName: string;
};

function deriveInitialState(
  jobIdFromUrl: string,
  navState: TierOneNavState | null,
  cachedReport: ReportResponse | null,
): AnalyzeState {
  if (navState?.tier1 && cachedReport) {
    return {
      status: "tier1_fake",
      jobId: jobIdFromUrl,
      reportId: navState.reportId,
      reportInline: cachedReport,
      stage: "queued",
      stageLabel: "분석 요청 접수",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      fileName: navState.fileName,
      completedAt: new Date(),
    };
  }
  if (jobIdFromUrl) {
    return {
      status: "streaming",
      jobId: jobIdFromUrl,
      stage: "queued",
      stageLabel: "재연결 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      isCatchUpPending: true,
      cells: [],
      active_cell_index: null,
      prep_started_at: Date.now(),
      prep_ended_at: null,
      prep_duration_ms: null,
    };
  }
  return idleState;
}

export function useAnalyze(jobIdFromUrl: string) {
  const location = useLocation();
  const queryClient = useQueryClient();
  const navState = (location.state ?? null) as TierOneNavState | null;
  const cachedReport =
    navState?.tier1 && navState.reportId
      ? queryClient.getQueryData<ReportResponse>(["report", navState.reportId]) ?? null
      : null;

  const [state, dispatch] = useReducer(
    analyzeReducer,
    null,
    () => deriveInitialState(jobIdFromUrl, navState, cachedReport),
  );

  const [isOptInSubmitting, setIsOptInSubmitting] = useState(false);
  const isMountedRef = useRef(true);
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const jobIdForSse =
    state.status === "streaming" || state.status === "cancel_requested"
      ? state.jobId
      : null;

  useEffect(() => {
    if (jobIdForSse === null) return;
    const close = openSseStream(
      jobIdForSse,
      (event) => {
        if (!isMountedRef.current) return;
        const result = mapSseEventToAction(event);
        if (result === null) return;
        if (Array.isArray(result)) result.forEach(dispatch);
        else dispatch(result);
      },
      (problem) => {
        if (!isMountedRef.current) return;
        if (problem.detail.code === "gone") {
          dispatch({ type: "GONE", message: problem.detail.title });
        } else {
          dispatch({
            type: "SSE_ERROR",
            code: problem.detail.code as ErrorCode,
            stage: null,
            message: problem.detail.title,
          });
        }
      },
    );
    return close;
  }, [jobIdForSse]);

  const cancel = useCallback(async () => {
    if (state.status !== "streaming") return;
    const targetJobId = state.jobId;
    dispatch({ type: "CANCEL_CLICKED" });
    try {
      await api.POST("/api/v1/jobs/{job_id}/cancel", {
        params: { path: { job_id: targetJobId } },
      });
    } catch {
      // 409 / 404 — SSE 가 곧 CancelledEvent 또는 ErrorEvent 발송
    }
  }, [state]);

  const optIn = useCallback(
    async (value: boolean) => {
      if (state.status !== "opt_in_pending") return;
      const targetJobId = state.jobId;
      setIsOptInSubmitting(true);
      try {
        const { data } = await api.POST("/api/v1/jobs/{job_id}/opt-in", {
          params: { path: { job_id: targetJobId } },
          body: { opt_in: value },
        });
        if (!isMountedRef.current) return;
        if (value) {
          const reportId =
            (data as { report_id?: string } | undefined)?.report_id ?? "";
          dispatch({ type: "OPT_IN_SUBMITTED", reportId });
        } else {
          dispatch({ type: "OPT_IN_DECLINED" });
        }
      } catch (e) {
        if (!isMountedRef.current) return;
        if (e instanceof ProblemError) {
          if (e.detail.status === 410) {
            dispatch({ type: "GONE", message: e.detail.title });
          } else {
            dispatch({
              type: "SSE_ERROR",
              code: e.detail.code as ErrorCode,
              stage: null,
              message: e.detail.title,
            });
          }
        }
      } finally {
        if (isMountedRef.current) setIsOptInSubmitting(false);
      }
    },
    [state],
  );

  return {
    state,
    dispatch: dispatch as (event: AnalyzeEvent) => void,
    cancel,
    optIn,
    isOptInSubmitting,
  };
}
