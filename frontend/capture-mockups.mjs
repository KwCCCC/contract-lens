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
  "01-upload.html": "section.hero .cta-row",
};

const PROD_URL = "https://contract-magnifier-frontend.vercel.app/";
const SCALE = 2;
const VW = 1280;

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
    await page.setViewportSize({ width: VW, height: cutY });
    await page.screenshot({ path: resolve(tmpDir, "01-upload-top.png"), fullPage: false });
  } else if (html === "07-report.html") {
    // mockup 부분만 tmp 에 저장 (compose 단계에서 production 카드 이어붙임)
    await page.screenshot({ path: resolve(tmpDir, "07-report-top.png"), fullPage: true });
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

  // "이 계약서, 이미 서명하셨나요?" 카드 top y 좌표
  const cutY = await page.evaluate(() => {
    const headings = [...document.querySelectorAll("*")].filter(
      (el) => el.children.length === 0 && el.textContent?.trim() === "이 계약서, 이미 서명하셨나요?",
    );
    if (!headings.length) return null;
    let card = headings[0];
    for (let i = 0; i < 6 && card.parentElement; i++) {
      card = card.parentElement;
      if (card.offsetWidth > 600) break;
    }
    const r = card.getBoundingClientRect();
    return Math.max(0, Math.floor(r.top + window.scrollY - 24));
  });

  if (cutY == null) {
    console.warn("'이 계약서, 이미 서명하셨나요?' 카드 못 찾음 — 07-report.png 그대로 둠");
  } else {
    await page.screenshot({ path: resolve(tmpDir, "07-report-prod.png"), fullPage: true });
    writeFileSync(resolve(tmpDir, "07-report-cut.txt"), String(cutY * SCALE));
    console.log("captured prod report, cutY(css px)=", cutY);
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
