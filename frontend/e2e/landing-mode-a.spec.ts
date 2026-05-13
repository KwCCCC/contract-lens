import { expect, test } from "@playwright/test";

const SAMPLES_FIXTURE = [
  {
    id: "sample-1-normal",
    title: "스타트업 백엔드 정규직 (정상)",
    industry: "IT",
    description: "표준에 부합하는 정규직 계약서 예시",
    risk_summary: "안내 1-2건",
    prebaked_report_id: "rpt_sample-1-normal",
    display_order: 1,
  },
];

const REPORT_FIXTURE = {
  id: "rpt_sample-1-normal",
  created_at: "2026-05-13T00:00:00Z",
  contract_type_label: "근로계약서",
  risk_summary: {
    level: "low",
    total_clauses: 3,
    red_count: 0,
    amber_count: 1,
    green_count: 2,
    score: 10,
    lawyer_cta: false,
  },
  clauses: [
    {
      id: "c1",
      clause_order: 1,
      page: 1,
      dimension_keys: ["wage"],
      severity: "green",
      summary: "임금",
      source_text: "월 250만원",
      paragraphs: [{ text: "월 250만원", marks: [] }],
      commentary_text: "표준 부합",
      comparisons: {
        standard: { relevant: false },
        precedent: { relevant: false },
        stat: { relevant: false },
      },
      metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    },
  ],
};

test("Mode A: SampleCard click → ReportPage 렌더링", async ({ page }) => {
  await page.route("**/api/v1/config", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        allowed_extensions: [".pdf"],
        api_base_prefix: "/api/v1",
        max_pages: 30,
        max_upload_mb: 10,
      }),
    }),
  );
  await page.route("**/api/v1/samples", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(SAMPLES_FIXTURE),
    }),
  );
  await page.route("**/api/v1/reports/rpt_sample-1-normal", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(REPORT_FIXTURE),
    }),
  );

  await page.goto("/");
  await expect(page.getByTestId("samples-section")).toBeVisible();
  await page.getByTestId("sample-card-sample-1-normal").click();
  await expect(page).toHaveURL(/\/report\/rpt_sample-1-normal/);
});
