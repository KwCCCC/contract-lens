import { ReportLayout } from "@/features/report/ReportLayout";

import { SAMPLE_4_B_MOCK } from "./sample4BMock";

export function Sample4BShowcasePage() {
  return (
    <section data-testid="page-report" data-state="loaded">
      <div className="max-w-5xl mx-auto px-6 py-12 sm:py-16">
        <ReportLayout report={SAMPLE_4_B_MOCK} />
      </div>
    </section>
  );
}
