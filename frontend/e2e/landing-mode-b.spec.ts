import { test } from "@playwright/test";

test.skip("Mode B: upload → AnalyzePage SSE → ReportPage (staging T-S3)", async () => {
  // backend 가동 + SSE stream 필요. D-83 staging T-S3 (chromium + backend) 에서 활성화.
  // skeleton: 업로드 → POST /api/v1/jobs (mode B = report:null, status:queued)
  //  → GET /api/v1/jobs/{id}/events SSE 9 stage → done → navigate(/report/{report_id})
});
