// Loyihalar bo'limi: ≡ menyudan ochiladi, ro'yxat va "Davom etish" ko'rinadi.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  await ctx.addInitScript(() => {
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(BASE, { waitUntil: 'networkidle', timeout: 30000 });

  await page.getByRole('button', { name: "Bo'limlar menyusi" }).click({ timeout: 5000 });
  await page.getByRole('button', { name: 'Loyihalar', exact: true }).click({ timeout: 5000 });
  await page.waitForTimeout(1200);

  const heading = page.getByRole('heading', { name: /loyihalar|projects/i }).first();
  const headingVisible = await heading.isVisible().catch(() => false);
  const cards = await page.locator('article').count();
  const bodyText = (await page.locator('main').first().innerText()).replace(/\s+/g, ' ');
  const hasDemo = bodyText.includes('Demo loyiha (probe)');
  const hasResume = bodyText.includes('Davom etish') || bodyText.includes('Resume');
  const hasPhases = bodyText.includes('scout') && bodyText.includes('designer');

  await page.screenshot({ path: path.join(OUT_DIR, '06-projects.png') });
  console.log(JSON.stringify({ headingVisible, cards, hasDemo, hasResume, hasPhases, errors }, null, 2));
  await browser.close();
  // CI'da baza toza bo'ladi: karta bo'lmasligi normal. Majburiy shart — bo'lim
  // ochilishi va sahifa xatosiz ishlashi. Demo karta bo'lsa, uning tafsilotlari
  // ham to'g'ri ko'rinishi tekshiriladi.
  if (!headingVisible || errors.length) process.exitCode = 1;
  if (cards > 0 && (!hasResume || !hasPhases)) process.exitCode = 1;
})();
