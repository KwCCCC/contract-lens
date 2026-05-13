import { useNavigate } from "react-router-dom";

import type { SampleMeta } from "@/api/queries";
import { useReveal } from "@/lib/useReveal";

type Props = {
  sample: SampleMeta;
  delay?: number;
};

function extractRiskCount(risk_summary: string): number {
  const m = risk_summary.match(/(\d+)/);
  return m?.[1] ? parseInt(m[1], 10) : 0;
}

export function SampleCard({ sample, delay = 0 }: Props) {
  const navigate = useNavigate();
  const reveal = useReveal<HTMLButtonElement>({ delay });
  const disabled = !sample.prebaked_report_id;
  const riskN = extractRiskCount(sample.risk_summary);

  return (
    <button
      ref={reveal.ref}
      type="button"
      data-testid={`sample-card-${sample.id}`}
      onClick={() => {
        if (sample.prebaked_report_id) {
          navigate(`/report/${sample.prebaked_report_id}`);
        }
      }}
      disabled={disabled}
      style={reveal.style}
      data-reveal={reveal["data-reveal"]}
      className={`${reveal.className} bg-white border border-ink-100 rounded-[14px] px-[22px] py-6 text-left transition-[transform,box-shadow,border-color] duration-200 hover:-translate-y-[3px] hover:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.18)] hover:border-ink-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta-500 disabled:opacity-50 disabled:cursor-not-allowed`}
    >
      <span className="inline-flex items-center gap-1.5 bg-cta-50 text-cta-700 border border-cta-200 rounded-full px-[10px] py-[3px] text-[11px] font-semibold tracking-[0.02em] mb-[14px]">
        근로계약
      </span>
      <h3 className="text-[17px] font-bold tracking-[-0.015em] leading-[1.4] text-ink-900 mb-2 break-keep">
        {sample.title}
      </h3>
      <p className="text-[13px] text-ink-500 leading-[1.6] mb-5 break-keep">
        {sample.description}
      </p>
      <div className="flex justify-between items-center pt-[14px] border-t border-ink-100 text-[12px] text-ink-400">
        <span>{sample.industry}</span>
        <span className="text-ink-900 font-bold">
          위험
          <span className="bg-ink-50 px-2 py-[2px] rounded-[4px] text-[11px] ml-1 font-bold">
            {riskN}
          </span>
        </span>
      </div>
    </button>
  );
}
