import { expect, test } from "@playwright/test";

test.use({ viewport: { width: 375, height: 812 } });

test("Mobile 375px: landing + SamplesSection 1-column rendering", async ({ page }) => {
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
      body: JSON.stringify([
        {
          id: "sample-1-normal",
          title: "스타트업 정규직",
          industry: "IT",
          description: "정상",
          risk_summary: "안내 1-2건",
          prebaked_report_id: "rpt_sample-1-normal",
          display_order: 1,
        },
        {
          id: "sample-2-warn",
          title: "카페 알바",
          industry: "외식",
          description: "주의",
          risk_summary: "검토 권장 3-4건",
          prebaked_report_id: "rpt_sample-2-warn",
          display_order: 2,
        },
        {
          id: "sample-3-violation",
          title: "IT 외주",
          industry: "IT",
          description: "위법 의심",
          risk_summary: "변호사 상담 권장 5-6건",
          prebaked_report_id: "rpt_sample-3-violation",
          display_order: 3,
        },
      ]),
    }),
  );

  await page.goto("/");
  await expect(page.getByTestId("upload-zone")).toBeVisible();
  await expect(page.getByTestId("samples-section")).toBeVisible();

  // 모바일 viewport 에서 SampleCard 들이 1 column 으로 stack 되는지 검증 (geometry)
  const card1 = page.getByTestId("sample-card-sample-1-normal");
  const card2 = page.getByTestId("sample-card-sample-2-warn");
  await expect(card1).toBeVisible();
  await expect(card2).toBeVisible();
  const box1 = await card1.boundingBox();
  const box2 = await card2.boundingBox();
  expect(box1).not.toBeNull();
  expect(box2).not.toBeNull();
  // 1 column = card2 의 y 가 card1 의 y + height 이상 (아래로 stack)
  if (box1 && box2) {
    expect(box2.y).toBeGreaterThanOrEqual(box1.y + box1.height - 10);
  }
});
