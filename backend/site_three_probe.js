// three.js sahna probesi (77-bo'lim).
// Ishlatish: cd backend && node site_three_probe.js [url]
// URL berilmasa: http://127.0.0.1:8000/static/sites/kapitan-coffee/index.html
const { chromium } = require('playwright');

(async () => {
  const url = process.argv[2] || 'http://127.0.0.1:8000/static/sites/kapitan-coffee/index.html';
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 200)); });

  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(2500);

  const first = await page.evaluate(() => {
    const c = document.querySelector('canvas.scene3d');
    if (!c) return null;
    return {
      three: c.dataset.three || '',
      variant: c.dataset.variant || '',
      frames: Number(c.dataset.frames || 0),
      progress: Number(c.dataset.scrollProgress || 0),
      hasLib: typeof window.THREE === 'object',
    };
  });

  await page.evaluate(() => window.scrollTo(0, 900));
  await page.waitForTimeout(1200);

  const second = await page.evaluate(() => {
    const c = document.querySelector('canvas.scene3d');
    if (!c) return null;
    return {
      frames: Number(c.dataset.frames || 0),
      progress: Number(c.dataset.scrollProgress || 0),
    };
  });

  await browser.close();

  const fail = [];
  if (!first) fail.push('canvas.scene3d topilmadi');
  else {
    if (first.three !== '1') fail.push('three.js sahna ishga tushmadi (dataset.three != 1)');
    if (!first.hasLib) fail.push('window.THREE yuklanmadi');
    if (!first.variant) fail.push('data-variant yo\u2018q');
    if (first.frames < 10) fail.push('frames juda kam: ' + first.frames);
    if (!second || second.frames <= first.frames) fail.push('scroll\u2019da kadrlar oshmadi');
    if (!second || second.progress <= first.progress) fail.push('scrollProgress oshmadi');
  }
  if (errors.length) fail.push(...errors);

  const out = { url, first, second, errors, fail };
  console.log(JSON.stringify(out, null, 2));
  console.log(fail.length ? 'YIQILDI: ' + fail.join('; ') : 'OK: three.js sahna ishlaydi (frames, scroll, variant)');
  process.exit(fail.length ? 1 : 0);
})();
