import { useNavigate } from "react-router-dom";

import type { SampleMeta } from "@/api/queries";
import { Badge } from "@/components/ui/badge";

type Severity = "red" | "amber" | "green";

function parseSeverity(label: string): Severity {
  if (/위험|위반|red/i.test(label)) return "red";
  if (/상이|안내|주의|amber/i.test(label)) return "amber";
  return "green";
}

const VARIANT_MAP: Record<Severity, "riskRed" | "riskAmber" | "riskGreen"> = {
  red: "riskRed",
  amber: "riskAmber",
  green: "riskGreen",
};

export function SampleCard({ sample }: { sample: SampleMeta }) {
  const navigate = useNavigate();
  const severity = parseSeverity(sample.risk_summary);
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
      className="bg-white border border-slate-200 rounded-lg p-5 shadow-card hover:shadow-cardHover transition-shadow text-left focus:outline-none focus:ring-2 focus:ring-cta-700 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      <Badge variant={VARIANT_MAP[severity]}>{sample.risk_summary}</Badge>
      <div className="font-bold text-slate-900 mt-2 mb-1">{sample.title}</div>
      <p className="text-xs text-slate-500">{sample.description}</p>
      <div className="mt-3 text-xs text-slate-700">{sample.industry}</div>
      <div className="mt-2 text-xs text-blue-700">분석 결과 보기 →</div>
    </button>
  );
}
