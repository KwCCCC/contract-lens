import { useQuery } from "@tanstack/react-query";

import { api } from "./client";
import type { components } from "./openapi";
import { ProblemError } from "./problem";

export type ConfigResponse = components["schemas"]["ConfigResponse"];
export type SampleMeta = components["schemas"]["SampleMeta"];
export type SampleDetail = components["schemas"]["SampleDetail"];
export type SseRecording = components["schemas"]["SseRecording"];
export type SseRecordingEvent = components["schemas"]["SseRecordingEvent"];
export type ReportResponse = components["schemas"]["ReportResponse"];

export const CONFIG_FALLBACK: ConfigResponse = {
  allowed_extensions: [".pdf", ".png", ".jpg", ".jpeg", ".tiff"],
  api_base_prefix: "/api/v1",
  max_pages: 100,
  max_upload_mb: 30,
};

export const useSampleDetail = (sampleId: string) =>
  useQuery({
    queryKey: ["sample", sampleId] as const,
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/samples/{sample_id}", {
        params: { path: { sample_id: sampleId } },
      });
      return data!;
    },
    enabled: Boolean(sampleId),
  });

export const useSamples = () =>
  useQuery({
    queryKey: ["samples"] as const,
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/samples");
      return data!;
    },
  });

export const useReport = (reportId: string) =>
  useQuery({
    queryKey: ["report", reportId] as const,
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/reports/{report_id}", {
        params: { path: { report_id: reportId } },
      });
      return data!;
    },
    enabled: Boolean(reportId),
    retry: (count, err) => {
      const status =
        err instanceof ProblemError ? err.detail.status : undefined;
      if (status === 404 || status === 410) return false;
      return count < 1;
    },
  });

export const useConfig = (): ConfigResponse => {
  const { data } = useQuery({
    queryKey: ["config"] as const,
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/config");
      return data!;
    },
    placeholderData: CONFIG_FALLBACK,
    retry: 2,
  });
  return data ?? CONFIG_FALLBACK;
};
