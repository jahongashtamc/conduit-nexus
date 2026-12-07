const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OUT = path.resolve(__dirname, '..', 'workspaces', 'ui_check');
fs.mkdirSync(OUT, { recursive: true });

const probe = () => {
  const cs = getComputedStyle(document.documentElement);
  const body = getComputedStyle(document.body);
  return {
    theme: document.documentElement.dataset.theme || (document.documentElement.classList.contains('dark') ? 'dark' : 'light'),
    colorScheme: cs.colorScheme,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
    tokens: {
      surface0: cs.getPropertyValue('--surface-0').trim(),
      accent: cs.getPropertyValue('--accent-primary').trim(),
      accentHover: cs.getPropertyValue('--accent-hover').trim(),
      focusRing: cs.getPropertyValue('--focus-ring').trim(),
      passSoft: cs.getPropertyValue('--status-pass-soft').trim(),
    },
    body: { background: body.backgroundColor, color: body.color, font: body.fontFamily.split(',')[0] },
    title: document.title,
  };
};

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const context = page.context();
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
  page.on('pageerror', (e) => errors.push('pageerror: ' + String(e).slice(0, 200)));

  await page.goto('http://127.0.0.1:3000/', { waitUntil: 'load', timeout: 45000 });
  await page.waitForTimeout(3500);
  const dark = await page.evaluate(probe);
  await page.screenshot({ path: path.join(OUT, 'dark.png'), fullPage: false });

  await page.evaluate(() => localStorage.setItem('conduit-theme', 'light'));
  await context.addCookies([
    { name: 'conduit-theme', value: 'light', url: 'http://127.0.0.1:3000/' },
  ]);
  await page.reload({ waitUntil: 'load' });
  await page.waitForTimeout(2500);
  const light = await page.evaluate(probe);
  await page.screenshot({ path: path.join(OUT, 'light.png'), fullPage: false });

  await browser.close();
  console.log(JSON.stringify({ dark, light, consoleErrors: errors, shots: [path.join(OUT, 'dark.png'), path.join(OUT, 'light.png')] }, null, 2));
})().catch((e) => { console.error('FAIL', e.message); process.exit(1); });
