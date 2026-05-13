import { expect, test } from "@playwright/test";

const CONFIG_BODY = {
  allowed_extensions: [".pdf"],
  api_base_prefix: "/api/v1",
  max_pages: 30,
  max_upload_mb: 10,
};

const JOB_ID = "job_mode_b_demo";
const REPORT_ID = "rpt_mode_b_demo";

const REPORT_FIXTURE = {
  id: REPORT_ID,
  created_at: "2026-05-14T00:00:00Z",
  contract_type_label: "근로계약서",
  risk_summary: {
    level: "low",
    total_clauses: 1,
    red_count: 0,
    amber_count: 0,
    green_count: 1,
    score: 5,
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
      source_text: "월 300만원",
      paragraphs: [{ text: "월 300만원", marks: [] }],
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

function sseBody(events: Array<{ event: string; data: object }>): string {
  return events.map((e) => `event: ${e.event}\ndata: ${JSON.stringify(e.data)}\n\n`).join("");
}

test("Mode B: PDF 업로드 → SSE 9 stage → opt_in_redirect 후 ReportPage", async ({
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
    const stages: Array<[string, string]> = [
      ["queued", "분석 요청 접수"],
      ["format_conversion", "포맷 변환"],
      ["validate_post_conversion", "변환 검증"],
      ["parsing", "문서 파싱"],
      ["extracting", "정보 추출"],
      ["classifying", "조항 분류"],
      ["retrieving", "표준/판례 검색"],
      ["comparing", "비교 분석"],
      ["assembling", "리포트 조립"],
    ];
    const events = stages.map(([stage, stage_label]) => ({
      event: "stage",
      data: { type: "stage", stage, stage_label },
    }));
    events.push({
      event: "done",
      data: {
        type: "done",
        report_id: REPORT_ID,
        report: null,
      } as unknown as { stage: string; stage_label: string },
    });
    return route.fulfill({
      status: 200,
      headers: {
        "content-type": "text/event-stream",
        "cache-control": "no-cache",
      },
      body: sseBody(events),
    });
  });

  await page.route(`**/api/v1/reports/${REPORT_ID}`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(REPORT_FIXTURE),
    }),
  );

  await page.goto("/");
  await page.getByTestId("hero-cta").click();

  const fileInput = page.getByTestId("file-input");
  await fileInput.setInputFiles({
    name: "demo.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4\n%mock pdf\n"),
  });
  await page.getByTestId("consent-checkbox").check();
  await page.getByRole("button", { name: "분석 시작" }).click();

  await expect(page).toHaveURL(new RegExp(`/report/${REPORT_ID}$`), {
    timeout: 15_000,
  });
});
