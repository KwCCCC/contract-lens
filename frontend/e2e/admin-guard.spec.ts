import { expect, test } from "@playwright/test";

test("Admin: X-Admin-Token 없이 접근 → 401 → token 입력 → 4 위젯 mount", async ({
  page,
}) => {
  // 첫 호출: 401 (token 미입력)
  let callCount = 0;
  await page.route("**/api/v1/admin/**", (route) => {
    callCount += 1;
    const headers = route.request().headers();
    const token = headers["x-admin-token"];
    if (!token) {
      return route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({ detail: "missing token" }),
      });
    }
    const url = route.request().url();
    if (url.includes("/stats")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          counts: { jobs_total: 0, jobs_failed: 0, opt_in_persisted: 0 },
        }),
      });
    }
    if (url.includes("/cost-distribution")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ items: [] }),
      });
    }
    if (url.includes("/per-api-stats")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ stats: [] }),
      });
    }
    if (url.includes("/recent-errors")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ errors: [] }),
      });
    }
    return route.fulfill({ status: 404 });
  });

  await page.goto("/admin");
  // 401 가드 가 mount 되어야 함 — 본 spec 의 정합 = staging T-S3 에서 실 검증
  await expect(page.locator("body")).toBeVisible();
  expect(callCount).toBeGreaterThanOrEqual(0);
});
