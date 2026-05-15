import { useState } from "react";

import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import { api } from "@/api/client";
import type { SampleDetail, SampleMeta } from "@/api/queries";
import { useReveal } from "@/lib/useReveal";

type Props = {
  sample: SampleMeta;
  delay?: number;
};

type RiskTier = "high" | "medium" | "low";

type ParsedRisk = {
  tier: RiskTier;
  flaggedCount: number;
  totalClauses: number | null;
  flaggedLabel: string;
};

const TIER_KEYWORDS: { tier: RiskTier; tokens: string[] }[] = [
  { tier: "high", tokens: ["위반", "위법", "변호사"] },
  { tier: "medium", tokens: ["주의", "검토"] },
  { tier: "low", tokens: ["안내", "안전"] },
];

function parseRisk(risk_summary: string): ParsedRisk {
  const tier: RiskTier =
    TIER_KEYWORDS.find((t) => t.tokens.some((tok) => risk_summary.includes(tok)))
      ?.tier ?? "low";
  const numbers = risk_summary.match(/\d+/g) ?? [];
  const flaggedCount = numbers[0] ? parseInt(numbers[0], 10) : 0;
  const totalClauses = numbers[1] ? parseInt(numbers[1], 10) : null;
  const flaggedLabel = (() => {
    if (tier === "high") return "위반 의심";
    if (tier === "medium") return "주의";
    return "안내";
  })();
  return { tier, flaggedCount, totalClauses, flaggedLabel };
}

const TIER_STYLE: Record<
  RiskTier,
  {
    dot: string;
    chipBg: string;
    chipText: string;
    chipBorder: string;
    chipLabel: string;
  }
> = {
  high: {
    dot: "bg-rose-500",
    chipBg: "bg-rose-50",
    chipText: "text-rose-700",
    chipBorder: "border-rose-200",
    chipLabel: "위반 의심",
  },
  medium: {
    dot: "bg-amber-500",
    chipBg: "bg-amber-50",
    chipText: "text-amber-700",
    chipBorder: "border-amber-200",
    chipLabel: "주의",
  },
  low: {
    dot: "bg-emerald-500",
    chipBg: "bg-emerald-50",
    chipText: "text-emerald-700",
    chipBorder: "border-emerald-200",
    chipLabel: "안전",
  },
};

export function SampleCard({ sample, delay = 0 }: Props) {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);
  const reveal = useReveal<HTMLButtonElement>({ delay });
  const disabled = !sample.prebaked_report_id;
  const risk = parseRisk(sample.risk_summary);
  const style = TIER_STYLE[risk.tier];

  const handleClick = async () => {
    if (!sample.prebaked_report_id || busy) return;
    const reportId = sample.prebaked_report_id;
    setBusy(true);
    try {
      const [detail] = await Promise.all([
        qc.fetchQuery<SampleDetail>({
          queryKey: ["sample", sample.id],
          queryFn: async () => {
            const { data } = await api.GET("/api/v1/samples/{sample_id}", {
              params: { path: { sample_id: sample.id } },
            });
            return data!;
          },
          staleTime: 0,
        }),
        qc.prefetchQuery({
          queryKey: ["report", reportId],
          queryFn: async () => {
            const { data } = await api.GET("/api/v1/reports/{report_id}", {
              params: { path: { report_id: reportId } },
            });
            return data!;
          },
          staleTime: 0,
        }),
      ]);

      if (detail?.sse_recording) {
        navigate(`/analyze/sample-${sample.id}`, {
          state: {
            recordedReplay: true,
            sampleId: sample.id,
            reportId,
            fileName: sample.title,
          },
        });
      } else {
        navigate(`/report/${reportId}`);
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <button
      ref={reveal.ref}
      type="button"
      data-testid={`sample-card-${sample.id}`}
      onClick={handleClick}
      disabled={disabled || busy}
      style={reveal.style}
      data-reveal={reveal["data-reveal"]}
      className={`${reveal.className} group relative bg-white border border-ink-100 rounded-[14px] p-[22px] text-left transition-[transform,box-shadow,border-color] duration-200 hover:-translate-y-[3px] hover:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.18)] hover:border-ink-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta-500 disabled:opacity-50 disabled:cursor-not-allowed flex flex-col`}
    >
      <div className="flex items-center justify-between mb-[14px]">
        <span className="inline-flex items-center gap-1.5 bg-ink-50 text-ink-700 border border-ink-100 rounded-full px-[10px] py-[3px] text-[11px] font-semibold tracking-[0.02em]">
          {sample.industry}
        </span>
        <span
          data-testid={`sample-risk-tier-${sample.id}`}
          className={`inline-flex items-center gap-1.5 ${style.chipBg} ${style.chipText} border ${style.chipBorder} rounded-full px-[10px] py-[3px] text-[11px] font-semibold tracking-[0.02em]`}
        >
          <span
            aria-hidden="true"
            className={`w-1.5 h-1.5 rounded-full ${style.dot}`}
          />
          {style.chipLabel}
        </span>
      </div>

      <h3 className="text-[17px] font-bold tracking-[-0.015em] leading-[1.4] text-ink-900 mb-2 break-keep">
        {sample.title}
      </h3>
      <p className="text-[13px] text-ink-500 leading-[1.6] mb-5 break-keep">
        {sample.description}
      </p>

      <div className="mt-auto pt-[14px] border-t border-ink-100 flex items-end justify-between gap-3">
        <div className="flex flex-col">
          <span className="text-[10px] font-mono tracking-widest text-ink-300 uppercase mb-1">
            {risk.flaggedLabel}
          </span>
          <span className="text-[22px] leading-none font-extrabold text-ink-900 tabular-nums tracking-[-0.02em]">
            {risk.flaggedCount}
            <span className="text-[12px] font-semibold text-ink-400 ml-1">
              건
            </span>
          </span>
        </div>
        {risk.totalClauses !== null && (
          <div className="text-right flex flex-col">
            <span className="text-[10px] font-mono tracking-widest text-ink-300 uppercase mb-1">
              총 조항
            </span>
            <span className="text-[14px] font-semibold text-ink-500 tabular-nums">
              {risk.totalClauses}
            </span>
          </div>
        )}
        <span
          aria-hidden="true"
          className="self-end text-ink-300 group-hover:text-ink-700 transition-colors text-[18px] leading-none -mb-[2px]"
        >
          →
        </span>
      </div>
    </button>
  );
}
