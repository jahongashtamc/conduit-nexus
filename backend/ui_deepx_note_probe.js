// TaskComposer DEEPX ogohlantirishini tekshiradi: modal ochiladi, DEEPX tanlanadi,
// ogohlantirish matni ko'rinishini va skrinshotni oladi.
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
  await page.waitForTimeout(400);
  const menuItems = await page.locator('nav[aria-label="Bo\'limlar menyusi"] button').count();
  const menuVisible = await page.locator('nav[aria-label="Bo\'limlar menyusi"]').isVisible().catch(() => false);
  console.log('menu', JSON.stringify({ menuItems, menuVisible }));
  await page.screenshot({ path: path.join(OUT_DIR, 'debug-menu.png') });
  const agentsItem = page.getByRole('button', { name: 'Agentlar', exact: true });
  await agentsItem.waitFor({ state: 'visible', timeout: 5000 });
  await agentsItem.click({ timeout: 5000 });
  await page.waitForTimeout(500);
  const btn = page.getByRole('button', { name: 'Yangi vazifa', exact: true }).first();
  await btn.click({ timeout: 8000 });
  const dialog = page.locator('[role="dialog"]').first();
  await dialog.waitFor({ state: 'visible', timeout: 8000 });

  await dialog.getByRole('button', { name: 'DEEPX' }).click({ timeout: 4000 });
  const note = dialog.getByRole('note');
  const noteVisible = await note.isVisible().catch(() => false);
  const noteText = noteVisible ? (await note.innerText()).replace(/\s+/g, ' ').trim() : '';

  await page.screenshot({ path: path.join(OUT_DIR, '04-composer-deepx.png') });
  console.log(JSON.stringify({ noteVisible, noteText, errors }, null, 2));
  await browser.close();
  if (!noteVisible || !noteText.includes('chetlab')) process.exitCode = 1;
})();
