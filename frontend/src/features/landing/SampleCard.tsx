import { useNavigate } from "react-router-dom";

import type { SampleMeta } from "@/api/queries";

type Severity = "red" | "amber" | "green";

function parseSeverity(sample: SampleMeta): Severity {
  // 1) risk_summary 텍스트 우선 (운영 데이터는 한국어 안내 문장)
  if (/변호사|위법|위반|red|high/i.test(sample.risk_summary)) return "red";
  if (/검토|주의|상이|amber|medium/i.test(sample.risk_summary)) return "amber";
  if (/안내|부합|정상|green|low/i.test(sample.risk_summary)) return "green";

  // 2) id suffix fallback
  if (/violation|illegal|high/i.test(sample.id)) return "red";
  if (/warn|caution|medium/i.test(sample.id)) return "amber";
  return "green";
}

const SEVERITY_LABEL: Record<Severity, string> = {
  red: "위법 의심",
  amber: "주의",
  green: "표준 부합",
};

const SEVERITY_DOT: Record<Severity, string> = {
  red: "bg-risk-red",
  amber: "bg-risk-amber",
  green: "bg-risk-green",
};

const SEVERITY_TEXT: Record<Severity, string> = {
  red: "text-risk-red",
  amber: "text-risk-amber",
  green: "text-risk-green",
};

type Props = {
  sample: SampleMeta;
  index: number;
};

export function SampleCard({ sample, index }: Props) {
  const navigate = useNavigate();
  const severity = parseSeverity(sample);
  const disabled = !sample.prebaked_report_id;

  return (
    <button
      type="button"
      data-testid={`sample-card-${sample.id}`}
      onClick={() => {
        if (sample.prebaked_report_id) {
          navigate(`/report/${sample.prebaked_report_id}`);
        }
      }}
      disabled={disabled}
      className="group relative bg-white p-7 sm:p-8 text-left transition-colors hover:bg-paper focus:outline-none focus-visible:bg-paper focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-cta-500 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      <div className="flex items-center justify-between mb-7">
        <span className="font-mono text-[10px] tracking-[0.24em] text-ink-300 uppercase">
          Case · 0{index + 1}
        </span>
        <span
          className={`inline-flex items-center gap-1.5 text-[11px] font-semibold ${SEVERITY_TEXT[severity]}`}
        >
          <span
            className={`w-1.5 h-1.5 rounded-full ${SEVERITY_DOT[severity]}`}
          />
          {SEVERITY_LABEL[severity]}
        </span>
      </div>

      <h3 className="text-[20px] font-extrabold text-ink-900 leading-snug tracking-[-0.01em] mb-2.5 group-hover:text-cta-700 transition-colors break-keep">
        {sample.title}
      </h3>
      <p className="text-[13px] text-ink-500 leading-relaxed mb-8 min-h-[2.5rem] break-keep">
        {sample.description}
      </p>

      <div className="flex items-end justify-between pt-5 border-t border-ink-100">
        <div>
          <div className="font-mono text-[10px] text-ink-300 tracking-widest uppercase">
            업종
          </div>
          <div className="text-[13px] text-ink-700 mt-0.5 font-medium">
            {sample.industry}
          </div>
        </div>
        <div className="inline-flex items-center gap-1.5 text-[12px] font-semibold text-ink-900 group-hover:gap-2.5 transition-all">
          리포트 보기
          <ArrowIcon className="w-3.5 h-3.5" />
        </div>
      </div>
    </button>
  );
}

function ArrowIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 14 14"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
      fill="none"
    >
      <path
        d="M2 7h10m0 0-4-4m4 4-4 4"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
