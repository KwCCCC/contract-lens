import { useEffect, useRef, useState } from "react";

import { useQueryClient } from "@tanstack/react-query";
import { Check, FileText, UploadCloud, X } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { api } from "@/api/client";
import { ProblemError } from "@/api/problem";
import type { ConfigResponse, SampleDetail, SampleMeta } from "@/api/queries";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { errorMessage } from "@/i18n/errors";
import { cn } from "@/lib/utils";

export type UploadModalProps = {
  open: boolean;
  onClose: () => void;
  config: ConfigResponse;
};

function getExt(name: string): string {
  const idx = name.lastIndexOf(".");
  return idx < 0 ? "" : name.slice(idx).toLowerCase();
}

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function makeValidationError(title: string): ProblemError {
  return new ProblemError({
    type: "about:blank",
    title,
    status: 422,
    code: "validation_error",
  });
}

export function UploadModal({ open, onClose, config }: UploadModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ProblemError | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const controllerRef = useRef<AbortController | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const navigate = useNavigate();
  const qc = useQueryClient();

  useEffect(() => () => controllerRef.current?.abort(), []);

  function clientValidate(f: File): ProblemError | null {
    const ext = getExt(f.name);
    if (!config.allowed_extensions.includes(ext)) {
      return makeValidationError(`지원하지 않는 확장자입니다 (${ext || "확장자 없음"})`);
    }
    if (f.size > config.max_upload_mb * 1024 * 1024) {
      return makeValidationError(`최대 ${config.max_upload_mb}MB 까지 업로드 가능합니다`);
    }
    return null;
  }

  function applyFile(next: File | null) {
    setFile(next);
    if (next) {
      setError(clientValidate(next));
    } else {
      setError(null);
    }
  }

  function onFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    applyFile(e.target.files?.[0] ?? null);
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    if (isSubmitting) return;
    const dropped = e.dataTransfer.files?.[0] ?? null;
    if (dropped) applyFile(dropped);
  }

  async function onSubmit() {
    if (isSubmitting) return;
    if (!file || !consent) return;
    const clientErr = clientValidate(file);
    if (clientErr) {
      setError(clientErr);
      return;
    }
    setIsSubmitting(true);
    setError(null);
    const controller = new AbortController();
    controllerRef.current = controller;
    try {
      const result = await api.POST("/api/v1/jobs", {
        body: { file, consent_acknowledged: true } as unknown as {
          file: string;
          consent_acknowledged: boolean;
        },
        bodySerializer(body) {
          const fd = new FormData();
          const b = body as unknown as { file: File; consent_acknowledged: boolean };
          fd.append("file", b.file);
          fd.append("consent_acknowledged", String(b.consent_acknowledged));
          return fd;
        },
        signal: controller.signal,
      });
      const data = result.data!;
      try {
        sessionStorage.setItem(`job_${data.job_id}_filename`, file.name);
      } catch {
        /* sessionStorage 제한 환경 무시 */
      }
      if (data.status === "done" && data.report_id && data.report) {
        const reportId = data.report_id;
        qc.setQueryData(["report", reportId], data.report);
        // cache hit 시 prebaked sample 매칭 확인 → 매칭되면 recorded_replay UI 로
        let matchedSampleId: string | null = null;
        let matchedReportId: string = reportId;
        try {
          const samples = await qc.fetchQuery<SampleMeta[]>({
            queryKey: ["samples"],
            queryFn: async () => {
              const { data: list } = await api.GET("/api/v1/samples");
              return list!;
            },
            staleTime: 0,
          });
          // report_id 매칭 우선 → 실패 시 file 이름 기반 fallback (예: sample-1-normal.pdf → sample-1-normal)
          const fileBase = file.name.replace(/\.[^.]+$/, "");
          const match =
            samples.find((s) => s.prebaked_report_id === reportId) ??
            samples.find((s) => s.id === fileBase);
          if (match) {
            const detail = await qc.fetchQuery<SampleDetail>({
              queryKey: ["sample", match.id],
              queryFn: async () => {
                const { data: d } = await api.GET("/api/v1/samples/{sample_id}", {
                  params: { path: { sample_id: match.id } },
                });
                return d!;
              },
              staleTime: 0,
            });
            if (detail?.sse_recording && match.prebaked_report_id) {
              matchedSampleId = match.id;
              matchedReportId = match.prebaked_report_id;
              // sample 의 prebaked_report_id 키로도 report 데이터 등록 (recorded_replay 이후 /report 이동 시 사용)
              qc.setQueryData(["report", matchedReportId], data.report);
            }
          }
        } catch {
          /* sample 매칭 실패 시 tier1_fake fallback */
        }
        if (matchedSampleId) {
          navigate(`/analyze/sample-${matchedSampleId}`, {
            replace: true,
            state: {
              recordedReplay: true,
              sampleId: matchedSampleId,
              reportId: matchedReportId,
              fileName: file.name,
            },
          });
        } else {
          navigate(`/analyze/${data.job_id}`, {
            replace: true,
            state: { tier1: true, reportId, fileName: file.name },
          });
        }
      } else {
        navigate(`/analyze/${data.job_id}`, { replace: true });
      }
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      if ((e as Error)?.name === "AbortError") return;
      if (e instanceof ProblemError) {
        setError(e);
      } else {
        setError(
          new ProblemError({
            type: "about:blank",
            title: (e as Error)?.message || "업로드 실패",
            status: 0,
            code: "network_error",
          }),
        );
      }
      setIsSubmitting(false);
    }
  }

  const submitDisabled = isSubmitting || !file || !consent || error !== null;
  const disabledHint = !file
    ? "파일 선택 + 동의 후 활성화됩니다"
    : !consent
      ? "동의 후 활성화됩니다"
      : null;
  const extLabel = config.allowed_extensions
    .map((e) => e.replace(/^\./, "").toUpperCase())
    .join(" · ");

  return (
    <Dialog open={open} onOpenChange={(o) => !o && !isSubmitting && onClose()}>
      <DialogContent className="max-w-md" aria-describedby={undefined}>
        <DialogHeader>
          <DialogTitle className="text-xl">계약서 업로드</DialogTitle>
        </DialogHeader>

        <input
          ref={inputRef}
          data-testid="file-input"
          type="file"
          accept={config.allowed_extensions.join(",")}
          onChange={onFileChange}
          disabled={isSubmitting}
          className="sr-only"
        />

        {!file ? (
          <label
            htmlFor={undefined}
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              if (!isSubmitting) setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
            className={cn(
              "block rounded-xl p-6 text-center cursor-pointer transition-colors",
              "border-2 border-dashed",
              dragOver
                ? "border-cta-500 bg-cta-500/10 ring-4 ring-cta-500/15"
                : "border-ink-300 hover:bg-cta-500/5",
            )}
          >
            <div
              className={cn(
                "mx-auto w-11 h-11 rounded-full flex items-center justify-center transition-colors",
                dragOver ? "bg-cta-500 text-white" : "bg-cta-500/10 text-cta-600",
              )}
            >
              <UploadCloud className="w-5 h-5" />
            </div>
            <p className="mt-3 text-sm font-medium text-ink-900">
              {dragOver ? (
                "여기에 파일을 놓으세요"
              ) : (
                <>
                  파일을 끌어 놓거나 <span className="text-cta-700 underline underline-offset-2">클릭</span>해 선택
                </>
              )}
            </p>
            <p className="mt-1 text-xs text-ink-400">
              {extLabel} / 최대 {config.max_upload_mb}MB / {config.max_pages}페이지
            </p>
          </label>
        ) : (
          <div
            className={cn(
              "rounded-xl border bg-ink-100/40 p-3 flex items-center gap-3",
              error ? "border-risk-red/30 bg-risk-red/5" : "border-ink-200",
            )}
          >
            <div className="w-10 h-12 rounded-md bg-paper border border-ink-200 flex items-center justify-center text-cta-600 shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium text-ink-900 truncate" data-testid="selected-file-name">
                {file.name}
              </p>
              <p className="text-xs text-ink-400 mt-0.5 tabular-nums">
                {formatBytes(file.size)} · {getExt(file.name).replace(/^\./, "").toUpperCase() || "FILE"}
              </p>
            </div>
            <button
              type="button"
              onClick={() => applyFile(null)}
              disabled={isSubmitting}
              aria-label="파일 제거"
              className="text-ink-400 hover:text-risk-red hover:bg-risk-red/10 rounded-md p-1.5 shrink-0 disabled:opacity-50"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        <label
          className={cn(
            "flex items-start gap-3 rounded-lg border px-3 py-3 cursor-pointer transition-colors mt-3",
            consent
              ? "border-cta-500 bg-cta-500/10"
              : "border-ink-200 bg-paper hover:bg-ink-100/40",
            isSubmitting && "opacity-60 cursor-not-allowed",
          )}
        >
          <input
            data-testid="consent-checkbox"
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            disabled={isSubmitting}
            className="sr-only"
          />
          <span
            className={cn(
              "mt-0.5 inline-flex items-center justify-center w-5 h-5 rounded border-2 shrink-0 transition-colors",
              consent
                ? "border-cta-500 bg-cta-500 text-white"
                : "border-ink-300 bg-paper",
            )}
            aria-hidden
          >
            {consent && <Check className="w-3 h-3" strokeWidth={3} />}
          </span>
          <span className="text-[13px] leading-snug text-ink-700">
            업로드 파일이 분석을 위해{" "}
            <strong className="font-semibold text-ink-900">Upstage AI</strong> 의 Document Parse · Information Extract · Solar Pro 3 에 송신되는 것에 동의합니다.
            <span className={cn("block mt-1 text-[11px]", consent ? "text-cta-700" : "text-ink-400")}>
              원문은 분석 후 즉시 폐기되며, 비교 통계 외 저장되지 않습니다.
            </span>
          </span>
        </label>

        {error && (
          <div
            data-testid="upload-error"
            role="alert"
            className="mt-3 rounded-md border border-risk-red/30 bg-risk-red/5 px-3 py-2 text-sm text-risk-red"
          >
            {errorMessage(error)}
          </div>
        )}

        <div className="mt-4">
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={onClose} disabled={isSubmitting}>
              취소
            </Button>
            <Button onClick={onSubmit} disabled={submitDisabled}>
              {isSubmitting ? "업로드 중..." : "분석 시작"}
            </Button>
          </div>
          {disabledHint && !isSubmitting && (
            <p className="mt-2 text-[11px] text-ink-400 text-right">{disabledHint}</p>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
