import { expect, test } from "@playwright/test";

test("home loads with 계약돋보기 title", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/계약돋보기/);
});
