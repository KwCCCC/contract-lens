import { chromium } from "@playwright/test";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { readdirSync } from "node:fs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const demoDir = resolve(__dirname, "../docs/mockups/demo");

const htmls = readdirSync(demoDir)
  .filter((f) => f.endsWith(".html"))
  .sort();

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: { width: 1280, height: 800 },
  deviceScaleFactor: 2,
});

const cropSelectors = {
  "01-upload.html": "section.hero .cta-row",
};

for (const html of htmls) {
  const page = await ctx.newPage();
  const url = "file://" + resolve(demoDir, html);
  await page.goto(url, { waitUntil: "networkidle" });
  const png = html.replace(/\.html$/, ".png");

  const cropSelector = cropSelectors[html];
  if (cropSelector) {
    const cutY = await page.evaluate((sel) => {
      const el = document.querySelector(sel);
      if (!el) return 0;
      const r = el.getBoundingClientRect();
      return Math.ceil(r.top + window.scrollY + r.height + 32);
    }, cropSelector);
    await page.setViewportSize({ width: 1280, height: cutY });
    await page.screenshot({ path: resolve(demoDir, png), fullPage: false });
  } else {
    await page.screenshot({ path: resolve(demoDir, png), fullPage: true });
  }
  console.log("captured", png);
  await page.close();
}

await browser.close();
