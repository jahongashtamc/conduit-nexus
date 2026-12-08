const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_menu_probe');
const OUT = path.join(OUT_DIR, 'modal.json');

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message.slice(0, 120)));
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(3500);

  const modalBefore = await page.locator('[role="dialog"][aria-label="AI agentni tanlash"]').count();
  await page.keyboard.press('Escape');
  await page.waitForTimeout(600);
  const modalAfter = await page.locator('[role="dialog"][aria-label="AI agentni tanlash"]').count();
  // 41-bo'lim: bo'limlar endi ≡ ochiladigan menyuda, shuning uchun avval menyuni ochamiz.
  let click = 'ok';
  try {
    await page.getByRole('button', { name: 'Bo\'limlar menyusi' }).click({ timeout: 4000 });
    await page.getByRole('button', { name: 'Miya', exact: true }).first().click({ timeout: 4000 });
  } catch (err) {
    click = 'fail:' + err.message.split('\n')[0].slice(0, 60);
  }
  await page.waitForTimeout(800);
  const brainVisible = await page.getByText('Miya & Yurak').count().catch(() => 0);

  const out = { modalBefore, modalAfter, click, brainVisible, errors };
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.writeFileSync(OUT, JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out));
  await browser.close();

  // STRICT: modal Escape bilan yopilmasa yoki Miya bosilmasa — CI yiqiladi.
  if (STRICT && (modalBefore < 1 || modalAfter !== 0 || click !== 'ok')) {
    console.error('YIQILDI: modal yopilmadi yoki navigatsiya bloklandi');
    process.exitCode = 1;
  }
})();
