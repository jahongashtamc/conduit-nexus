/**
 * Terminal jonli tekshiruvi: WS ulanish -> buyruq yozish -> chiqish ko'rinishi.
 *
 * Ishlatish: cd backend && node ui_terminal_probe.js
 * STRICT=1 -> muammo bo'lsa exit 1.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');
const MARK = 'conduit-term-' + Date.now().toString(36);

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
  const wsInfo = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('websocket', (ws) => {
    wsInfo.push({ url: ws.url().replace(/token=[^&]*/, 'token=***'), status: 'open' });
    ws.on('socketerror', (e) => wsInfo.push({ url: ws.url(), error: String(e) }));
    ws.on('close', () => wsInfo.push({ url: ws.url().replace(/token=[^&]*/, 'token=***'), status: 'closed' }));
  });

  await page.goto(BASE, { waitUntil: 'load' });
  await page.waitForTimeout(2000);
  const skip = page.getByRole('button', { name: /Keyinroq|Later/i }).first();
  if (await skip.count()) await skip.click({ timeout: 2000 }).catch(() => {});

  // Terminal konteynerini topamiz va fokus beramiz.
  const term = page.locator('.xterm').first();
  const termCount = await term.count();
  if (termCount) {
    await term.click({ position: { x: 80, y: 60 } }).catch(() => {});
  }
  await page.waitForTimeout(1200);

  await page.keyboard.type(`echo ${MARK}`, { delay: 25 });
  await page.keyboard.press('Enter');

  // Chiqishni kutamiz: xterm matni ichida MARK ko'rinishi kerak.
  let seen = false;
  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    await page.waitForTimeout(700);
    const text = await page.locator('.xterm').first().innerText().catch(() => '');
    // Torroq terminalda qator o'rtasida bo'linishi mumkin — bo'shliqlarsiz solishtiramiz.
    if (text.replace(/\s+/g, '').includes(MARK)) {
      seen = true;
      break;
    }
  }

  const shot = path.join(OUT_DIR, '09-terminal.png');
  await page.screenshot({ path: shot });
  const result = {
    termCount,
    mark: MARK,
    echoSeen: seen,
    ws: wsInfo,
    errors,
    screenshot: shot,
  };
  console.log(JSON.stringify(result, null, 2));

  await browser.close();
  if (!seen) {
    console.error('YIQILDI: terminal buyruqqa javob bermadi');
    if (STRICT) process.exit(1);
  } else {
    console.log('OK: terminal buyruq qabul qildi va chiqish qaytdi');
  }
})().catch((e) => {
  console.error(e);
  if (STRICT) process.exit(1);
});
