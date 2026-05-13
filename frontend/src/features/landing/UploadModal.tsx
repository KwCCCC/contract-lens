import { useEffect, useRef, useState } from "react";

import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import { api } from "@/api/client";
import { ProblemError } from "@/api/problem";
import type { ConfigResponse } from "@/api/queries";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { errorMessage } from "@/i18n/errors";

export type UploadModalProps = {
  open: boolean;
  onClose: () => void;
  config: ConfigResponse;
};

function getExt(name: string): string {
  const idx = name.lastIndexOf(".");
  return idx < 0 ? "" : name.slice(idx).toLowerCase();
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
  const controllerRef = useRef<AbortController | null>(null);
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

  function onFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const next = e.target.files?.[0] ?? null;
    setFile(next);
    if (next) {
      const err = clientValidate(next);
      setError(err);
    } else {
      setError(null);
    }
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
        qc.setQueryData(["report", data.report_id], data.report);
        navigate(`/analyze/${data.job_id}`, {
          replace: true,
          state: { tier1: true, reportId: data.report_id, fileName: file.name },
        });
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

  return (
    <Dialog open={open} onOpenChange={(o) => !o && !isSubmitting && onClose()}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>계약서 업로드</DialogTitle>
          <DialogDescription>
            {config.allowed_extensions.join(", ")} · 최대 {config.max_upload_mb}MB · {config.max_pages}페이지
          </DialogDescription>
        </DialogHeader>

        <label className="block mt-3 text-sm text-slate-700">
          <span className="block mb-1">계약서 파일</span>
          <input
            data-testid="file-input"
            type="file"
            accept={config.allowed_extensions.join(",")}
            onChange={onFileChange}
            disabled={isSubmitting}
            className="block w-full text-sm"
          />
        </label>

        <label className="flex items-start gap-2 text-sm text-slate-700 mt-3 cursor-pointer">
          <input
            data-testid="consent-checkbox"
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            disabled={isSubmitting}
            className="mt-1"
          />
          <span>
            업로드 파일이 분석을 위해 <strong className="font-semibold">Upstage AI</strong> 의 Document Parse · Information Extract · Solar Pro 3 에 송신되는 것에 동의합니다.
          </span>
        </label>

        {error && (
          <div
            data-testid="upload-error"
            role="alert"
            className="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
          >
            {errorMessage(error)}
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={isSubmitting}>
            취소
          </Button>
          <Button onClick={onSubmit} disabled={submitDisabled}>
            {isSubmitting ? "업로드 중..." : "분석 시작"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
