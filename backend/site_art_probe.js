// 62-bo'lim: rasm qatlami vizual tekshiruvi (showcase + CTA).
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const target = process.argv[2] || 'http://127.0.0.1:8000/static/sites/kapitan-coffee/index.html';
  const out = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  await page.goto(target, { waitUntil: 'load' });
  await page.waitForTimeout(1200);

  await page.locator('#ishlar').scrollIntoViewIfNeeded();
  await page.waitForTimeout(900);
  await page.screenshot({ path: path.join(out, '62-art-showcase.png') });

  await page.locator('#aloqa').scrollIntoViewIfNeeded();
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(out, '62-art-cta.png') });

  const imgs = await page.evaluate(() =>
    Array.from(document.images).map((i) => ({
      src: i.getAttribute('src'),
      alt: i.getAttribute('alt'),
      ok: i.complete && i.naturalWidth > 0,
      w: i.naturalWidth,
      h: i.naturalHeight,
    }))
  );
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth
  );
  const result = {
    images: imgs.length,
    broken: imgs.filter((i) => !i.ok),
    dims: imgs.map((i) => [i.src, i.w, i.h]),
    overflow,
    errors,
  };
  console.log(JSON.stringify(result, null, 2));
  await browser.close();
  if (imgs.some((i) => !i.ok) || overflow > 0 || errors.length) process.exitCode = 1;
})();
