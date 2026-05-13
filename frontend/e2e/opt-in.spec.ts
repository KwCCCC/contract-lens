import { expect, test } from "@playwright/test";

const CONFIG_BODY = {
  allowed_extensions: [".pdf"],
  api_base_prefix: "/api/v1",
  max_pages: 30,
  max_upload_mb: 10,
};

const JOB_ID = "job_opt_in_demo";
const REPORT_ID = "rpt_opt_in_demo";

const REPORT_FIXTURE = {
  id: REPORT_ID,
  created_at: "2026-05-14T00:00:00Z",
  contract_type_label: "근로계약서",
  risk_summary: {
    level: "medium",
    total_clauses: 1,
    red_count: 0,
    amber_count: 1,
    green_count: 0,
    score: 35,
    lawyer_cta: false,
  },
  clauses: [
    {
      id: "c1",
      clause_order: 1,
      page: 1,
      dimension_keys: ["wage"],
      severity: "amber",
      summary: "임금",
      source_text: "월 200만원",
      paragraphs: [{ text: "월 200만원", marks: [] }],
      commentary_text: "최저임금 근접",
      comparisons: {
        standard: { relevant: false },
        precedent: { relevant: false },
        stat: { relevant: false },
      },
      metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    },
  ],
};

function sseBody(events: Array<{ event: string; data: object }>): string {
  return events.map((e) => `event: ${e.event}\ndata: ${JSON.stringify(e.data)}\n\n`).join("");
}

test("Opt-in: SSE done inline → modal → '저장하고 보기' → POST → ReportPage", async ({
  page,
}) => {
  await page.route("**/api/v1/config", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(CONFIG_BODY),
    }),
  );
  await page.route("**/api/v1/samples", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([]),
    }),
  );

  await page.route("**/api/v1/jobs", (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    return route.fulfill({
      status: 202,
      contentType: "application/json",
      body: JSON.stringify({
        job_id: JOB_ID,
        status: "queued",
        report_id: null,
        report: null,
      }),
    });
  });

  await page.route(`**/api/v1/jobs/${JOB_ID}/events`, (route) => {
    const events = [
      { event: "stage", data: { type: "stage", stage: "parsing", stage_label: "문서 파싱" } },
      { event: "stage", data: { type: "stage", stage: "comparing", stage_label: "비교 분석" } },
      {
        event: "done",
        data: {
          type: "done",
          report_id: null,
          report: REPORT_FIXTURE,
        },
      },
    ];
    return route.fulfill({
      status: 200,
      headers: {
        "content-type": "text/event-stream",
        "cache-control": "no-cache",
      },
      body: sseBody(events),
    });
  });

  let optInBody: { opt_in?: boolean } | null = null;
  await page.route(`**/api/v1/jobs/${JOB_ID}/opt-in`, async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    optInBody = JSON.parse(route.request().postData() ?? "{}");
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ report_id: REPORT_ID }),
    });
  });

  await page.route(`**/api/v1/reports/${REPORT_ID}`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(REPORT_FIXTURE),
    }),
  );

  page.on("dialog", (d) => d.accept());

  await page.goto("/");
  await page.getByTestId("hero-cta").click();

  await page.getByTestId("file-input").setInputFiles({
    name: "opt-in-demo.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4\n%mock pdf\n"),
  });
  await page.getByTestId("consent-checkbox").check();
  await page.getByRole("button", { name: "분석 시작" }).click();

  const saveButton = page.getByRole("button", { name: "저장하고 보기" });
  await expect(saveButton).toBeVisible({ timeout: 15_000 });

  await saveButton.click();

  await expect(page).toHaveURL(new RegExp(`/report/${REPORT_ID}$`), {
    timeout: 10_000,
  });
  expect(optInBody).toEqual({ opt_in: true });
});
