// B5: "Ko'rsatkichlar" bo'limi DB'dan hisoblangan raqamlarni ko'rsatishini tekshiradi.
// Ishlatish: cd backend && STRICT=1 node ui_metrics_probe.js
const { chromium } = require('playwright');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe', '73-metrics.png');

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await context.addInitScript(() => {
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (err) => errors.push('pageerror: ' + err.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push('console: ' + msg.text());
  });

  const result = { opened: false, menuOpened: false, cards: 0, rows: 0, apiTotal: null, uiTotal: null, errors, fail: [] };

  try {
    await page.goto(BASE, { waitUntil: 'domcontentloaded' });
    await page.waitForTimeout(2500);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(300);

    const menuButton = page.getByRole('button', { name: /Bo'limlar menyusi|Sections menu/ });
    await menuButton.click({ timeout: 5000 });
    result.menuOpened = true;

    await page.getByRole('button', { name: /Ko.rsatkichlar|Metrics/ }).click({ timeout: 5000 });
    await page.waitForTimeout(1200);
    result.opened = true;

    await page.waitForSelector('table tbody tr', { timeout: 15000 });
    result.cards = await page.locator('main article').count();
    result.rows = await page.locator('table tbody tr').count();

    const api = await page.evaluate(async () => {
      const res = await fetch('/api/metrics?days=30');
      return res.ok ? await res.json() : null;
    });
    if (api && api.summary) {
      result.apiTotal = api.summary.total;
      result.apiPassRate = api.summary.pass_rate;
    }

    const body = await page.locator('body').innerText();
    const nums = (body.match(/\d+/g) || []).map(Number);
    result.uiTotal = result.apiTotal !== null && nums.includes(result.apiTotal) ? result.apiTotal : null;

    await page.screenshot({ path: OUT, fullPage: false });

    if (!result.opened) result.fail.push('metrics bo\'limi ochilmadi');
    if (!result.cards) result.fail.push('umumiy kartalar topilmadi');
    if (!result.rows) result.fail.push('agentlar jadvali bo\'sh');
    if (result.apiTotal === null) result.fail.push('/api/metrics javob bermadi');
    if (result.uiTotal === null) result.fail.push('UI total API bilan mos emas');
    if (errors.length) result.fail.push('konsol xatolari: ' + errors.length);
  } catch (exc) {
    result.fail.push(String(exc && exc.message ? exc.message : exc));
  } finally {
    await browser.close();
  }

  console.log(JSON.stringify(result, null, 2));
  if (STRICT && result.fail.length) {
    console.error('YIQILDI:', result.fail.join(' | '));
    process.exitCode = 1;
  } else if (STRICT) {
    console.log('OK: ko\'rsatkichlar DB API bilan mos, jadval va kartalar ko\'rindi');
  }
})();
