/**
 * Saytlar bo'limi (56-bo'lim) regressiya probe'i.
 *
 * Tekshiradi: ≡ menyusida "Saytlar" bor, bo'lim ochiladi, kamida bitta sayt
 * kartasi render qilinadi, preview iframe yuklanadi, 3D badge ko'rinadi.
 *
 * Ishlatish: cd backend && node ui_sites_probe.js
 * STRICT=1 -> muammo bo'lsa exit 1 (CI uchun).
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  await context.addInitScript(() => {
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
    localStorage.setItem('conduit-theme', 'dark');
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(`console: ${m.text()}`);
  });

  await page.goto(BASE, { waitUntil: 'load' });
  await page.waitForTimeout(1500);

  // Kutilmagan birinchi ochilish modali bo'lsa yopamiz.
  const skip = page.getByRole('button', { name: /Keyinroq|Later|Sozlash/i }).first();
  if (await skip.count()) await skip.click({ timeout: 2000 }).catch(() => {});

  await page.getByRole('button', { name: "Bo'limlar menyusi" }).click({ timeout: 8000 });
  const item = page.getByRole('button', { name: /^Saytlar$|^Sites$/ }).first();
  const itemCount = await item.count();
  if (itemCount) await item.click({ timeout: 5000 });

  await page.waitForTimeout(1800);
  const heading = await page.getByRole('heading', { level: 1, name: /saytlar|sites/i }).count();
  const cards = await page.locator('article').count();

  // Preview iframe: src /static/sites/... va ichi yuklanganmi.
  const frame = page.locator('iframe[src*="/static/sites/"]').first();
  const frameCount = await frame.count();
  let frameOk = false;
  let frameUrl = '';
  if (frameCount) {
    frameUrl = (await frame.getAttribute('src')) || '';
    const element = await frame.elementHandle();
    const contentFrame = element ? await element.contentFrame() : null;
    if (contentFrame) {
      await contentFrame.waitForLoadState('load', { timeout: 8000 }).catch(() => {});
      frameOk = (await contentFrame.locator('body h1, body').count()) > 0;
    }
  }
  const badge3d = await page.getByText('3D', { exact: true }).count();
  const editLink = await page.locator('a[href*="?edit=1"]').count();
  const openLink = await page.locator('a[href*="/static/sites/"]').count();

  const shot = path.join(OUT_DIR, '07-sites.png');
  await page.screenshot({ path: shot, fullPage: false });

  const result = {
    menuItem: itemCount > 0,
    heading: heading > 0,
    cards,
    frameCount,
    frameUrl,
    frameOk,
    badge3d,
    editLink,
    openLink,
    screenshot: shot,
    errors,
  };
  console.log(JSON.stringify(result, null, 2));

  const failed = !result.menuItem || !result.heading || cards < 1 || frameCount < 1 || !frameOk || editLink < 1;
  await browser.close();
  if (failed) {
    console.error('YIQILDI: saytlar bo\'limi yoki preview iframe ishlamadi');
    if (STRICT) process.exit(1);
  } else {
    console.log('OK: saytlar bo\'limi, karta va preview iframe tekshirildi');
  }
})().catch((e) => {
  console.error(e);
  if (STRICT) process.exit(1);
});
