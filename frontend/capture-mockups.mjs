import { chromium } from "@playwright/test";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { readdirSync, writeFileSync } from "node:fs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const demoDir = resolve(__dirname, "../docs/mockups/demo");
const tmpDir = resolve(__dirname, "../docs/mockups/.tmp");
import { mkdirSync } from "node:fs";
mkdirSync(tmpDir, { recursive: true });

const htmls = readdirSync(demoDir)
  .filter((f) => f.endsWith(".html"))
  .sort();

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: { width: 1280, height: 800 },
  deviceScaleFactor: 2,
});

const cropSelectors = {
  "01-upload.html": { selector: "section.hero .cta-row", out: "01-upload-top.png", buffer: 32 },
  "07-report.html": { selector: ".risk-card", out: "07-report-top.png", buffer: 24 },
};

const PROD_URL = "https://contract-magnifier-frontend.vercel.app/";
const SCALE = 2;
const VW = 1280;

for (const html of htmls) {
  const page = await ctx.newPage();
  const url = "file://" + resolve(demoDir, html);
  await page.goto(url, { waitUntil: "networkidle" });
  const png = html.replace(/\.html$/, ".png");

  if (html === "07-report.html") {
    // 좌측 계약서 원본 박스를 우측 risk-list 높이에 맞춰 잘라 잔여 텍스트 제거
    await page.evaluate(() => {
      const right = document.querySelector(".risk-list");
      const left = document.querySelector("aside .clause-viewer");
      if (right && left) {
        const h = right.getBoundingClientRect().height;
        left.style.maxHeight = `${Math.ceil(h)}px`;
        left.style.overflow = "hidden";
      }
    });
  }

  const crop = cropSelectors[html];
  if (crop) {
    const cutY = await page.evaluate(({ selector, buffer }) => {
      const els = document.querySelectorAll(selector);
      const el = els[els.length - 1];
      if (!el) return 0;
      const r = el.getBoundingClientRect();
      return Math.ceil(r.top + window.scrollY + r.height + buffer);
    }, crop);
    await page.setViewportSize({ width: VW, height: cutY });
    await page.screenshot({ path: resolve(tmpDir, crop.out), fullPage: false });

    // 07-report: risk-list 의 좌표/폭 export (CTA 패널 paste 위치 정렬용)
    if (html === "07-report.html") {
      const box = await page.evaluate(() => {
        const el = document.querySelector(".risk-list");
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { left: r.left + window.scrollX, width: r.width };
      });
      if (box) {
        writeFileSync(
          resolve(tmpDir, "07-report-risklist.json"),
          JSON.stringify({ left: box.left * SCALE, width: box.width * SCALE }),
        );
      }
    }
  } else {
    await page.screenshot({ path: resolve(demoDir, png), fullPage: true });
  }
  console.log("captured", png);
  await page.close();
}

// production 제품 소개 페이지 (/product) fullPage 캡처
{
  const page = await ctx.newPage();
  await page.goto(PROD_URL + "product", { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    let last = -1;
    for (let i = 0; i < 60; i++) {
      window.scrollBy(0, 600);
      await sleep(150);
      if (window.scrollY === last) break;
      last = window.scrollY;
    }
    window.scrollTo(0, 0);
    await sleep(500);
  });
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(800);
  await page.screenshot({
    path: resolve(demoDir, "08-product.png"),
    fullPage: true,
  });
  console.log("captured 08-product.png");
  await page.close();
}

// production sample 리포트 (첫 번째 sample-card click → fullPage) 캡처
{
  const page = await ctx.newPage();
  await page.goto(PROD_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    let last = -1;
    for (let i = 0; i < 60; i++) {
      window.scrollBy(0, 600);
      await sleep(120);
      if (window.scrollY === last) break;
      last = window.scrollY;
    }
    window.scrollTo(0, 0);
    await sleep(500);
  });

  const card = page.locator('[data-testid^="sample-card-"]').first();
  await card.waitFor({ state: "visible", timeout: 10000 });
  await card.click();
  await page.waitForURL(/\/(report|analyze)/, { timeout: 15000 });
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(2500);

  // 분석 진행 중이면 끝날 때까지 대기 (max 30s)
  await page.waitForFunction(
    () => !document.body.innerText.includes("분석 중"),
    { timeout: 30000 },
  ).catch(() => {});
  await page.waitForTimeout(1000);

  // lazy 컴포넌트/이미지 강제 로드
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    let last = -1;
    for (let i = 0; i < 80; i++) {
      window.scrollBy(0, 800);
      await sleep(150);
      if (window.scrollY === last) break;
      last = window.scrollY;
    }
    window.scrollTo(0, 0);
    await sleep(800);
  });
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(1000);

  const panel = page.locator('[data-testid="admin-cta-panel"]');
  if ((await panel.count()) === 0) {
    console.warn("admin-cta-panel 못 찾음 — 07-report.png 그대로 둠");
  } else {
    await panel.first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(500);
    await panel.first().screenshot({ path: resolve(tmpDir, "07-report-cta.png") });
    console.log("captured admin-cta-panel");
  }
  await page.close();
}

// production 페이지의 "끌어 놓기 힌트 아래" 부분 캡처
{
  const page = await ctx.newPage();
  await page.goto(PROD_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);

  // lazy 컴포넌트/이미지 강제 로드: 페이지 끝까지 스크롤 → 다시 위로
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    let last = -1;
    for (let i = 0; i < 40; i++) {
      window.scrollBy(0, 600);
      await sleep(150);
      if (window.scrollY === last) break;
      last = window.scrollY;
    }
    window.scrollTo(0, 0);
    await sleep(500);
  });
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(800);

  const cutY = await page.evaluate(() => {
    const all = [...document.querySelectorAll("*")];
    const label = all.find(
      (el) =>
        el.children.length === 0 &&
        el.textContent?.trim() === "정부 표준계약서 조항",
    );
    if (!label) return null;
    let row = label;
    while (row.parentElement && row.parentElement.children.length < 4) {
      row = row.parentElement;
    }
    const numberItem = row;
    const numbersRow = numberItem.parentElement ?? numberItem;
    const r = numbersRow.getBoundingClientRect();
    return Math.max(0, Math.floor(r.top + window.scrollY - 16));
  });

  if (cutY == null) {
    throw new Error('production 페이지에서 "정부 표준계약서 조항" 못 찾음');
  }

  await page.screenshot({ path: resolve(tmpDir, "01-upload-prod.png"), fullPage: true });
  writeFileSync(resolve(tmpDir, "01-upload-cut.txt"), String(cutY * SCALE));
  console.log("captured prod, cutY(css px)=", cutY);
  await page.close();
}

await browser.close();
