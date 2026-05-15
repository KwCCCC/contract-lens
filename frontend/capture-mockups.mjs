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

for (const html of htmls) {
  const page = await ctx.newPage();
  const url = "file://" + resolve(demoDir, html);
  await page.goto(url, { waitUntil: "networkidle" });
  const png = html.replace(/\.html$/, ".png");
  await page.screenshot({
    path: resolve(demoDir, png),
    fullPage: true,
  });
  console.log("captured", png);
  await page.close();
}

await browser.close();
