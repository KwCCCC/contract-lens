import { ProblemError } from "@/api/problem";
import { cn } from "@/lib/utils";
import { errorMessage } from "@/i18n/errors";

type Tone = "red" | "amber";

function InlineMessage({
  tone,
  title,
  body,
}: {
  tone: Tone;
  title: string;
  body: string;
}) {
  return (
    <div
      data-testid="inline-report-error"
      data-tone={tone}
      role="alert"
      className={cn(
        "max-w-xl mx-auto px-6 py-10 text-center rounded-lg border",
        tone === "amber"
          ? "border-amber-200 bg-amber-50 text-amber-900"
          : "border-red-200 bg-red-50 text-red-900",
      )}
    >
      <h2 className="text-base font-semibold mb-2">{title}</h2>
      <p className="text-sm leading-6 text-slate-700">{body}</p>
    </div>
  );
}

export function InlineReportError({ error }: { error: ProblemError }) {
  const status = error.detail.status;
  const code = error.detail.code;
  if (code === "analysis_no_clauses") {
    return (
      <InlineMessage
        tone="amber"
        title="분석 가능한 조항을 찾지 못했습니다"
        body={error.detail.detail ?? "다른 계약서로 다시 시도해주세요."}
      />
    );
  }
  if (status === 404) {
    return (
      <InlineMessage
        tone="amber"
        title="리포트를 찾을 수 없습니다"
        body="URL 을 다시 확인해주세요."
      />
    );
  }
  if (status === 410) {
    return (
      <InlineMessage
        tone="amber"
        title="리포트가 만료되었습니다"
        body={error.detail.title}
      />
    );
  }
  return <InlineMessage tone="red" title="오류" body={errorMessage(error)} />;
}
