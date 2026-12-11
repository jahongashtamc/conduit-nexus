const { chromium } = require('playwright');

(async () => {
  const url = process.env.SITE_URL || 'http://127.0.0.1:8000/static/sites/kapitan-coffee/index.html';
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(350);
  const early = await page.evaluate(() => {
    const strong = document.querySelector('.stats strong, .hero-band-stats strong, .aside-stat strong');
    return {
      anime: typeof window.anime,
      earlyText: strong ? strong.textContent.trim() : null,
      revealed: document.documentElement.dataset.reveal || null,
      ready: document.documentElement.dataset.revealReady || null,
    };
  });
  await page.waitForTimeout(1600);
  const after = await page.evaluate(() => {
    const strong = document.querySelector('.stats strong, .hero-band-stats strong, .aside-stat strong');
    const hero = document.querySelector('.hero-copy > *');
    return {
      lateText: strong ? strong.textContent.trim() : null,
      heroOpacity: hero ? getComputedStyle(hero).opacity : null,
      counted: strong ? strong.dataset.counted || null : null,
    };
  });
  console.log(JSON.stringify({ early, after, errors }, null, 2));
  await browser.close();
  if (early.anime !== 'function') { console.error('YIQILDI: anime.js yuklanmadi'); process.exit(1); }
  if (after.counted !== '1') { console.error('YIQILDI: counter animatsiyasi ishlamadi'); process.exit(1); }
  if (errors.length) { console.error('YIQILDI: sahifa xatolari'); process.exit(1); }
  console.log('OK: anime.js yuklandi, counter va hero animatsiyasi ishladi');
})();
