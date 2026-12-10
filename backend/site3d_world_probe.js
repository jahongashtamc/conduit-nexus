/* 61-bo'lim jonli tekshiruv: to'liq ekran 3D dunyo + scroll-kamera.
   Ishlatish: cd backend && STRICT=1 node site3d_world_probe.js <sayt-url>
   (masalan http://127.0.0.1:8000/static/sites/kapitan-coffee/index.html)
   Tekshiradi: canvas fixed/100vw, WebGL, obyekt qatlamlari, scroll progress,
   kamera yo'li kadrlari, gorizontal toshish, JS xatolari. */
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const URL = process.argv[2];
const OUT = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });

  await page.goto(URL, { waitUntil: 'networkidle' });
  await page.waitForTimeout(2500);

  const probe = async () => page.evaluate(() => {
    const canvas = document.querySelector('canvas.scene3d');
    const rect = canvas ? canvas.getBoundingClientRect() : null;
    const style = canvas ? getComputedStyle(canvas) : null;
    const section = document.querySelector('main > section');
    const secStyle = section ? getComputedStyle(section) : null;
    return {
      canvas: canvas ? 1 : 0,
      dataScene: canvas ? canvas.dataset.scene : null,
      webgl: canvas ? canvas.dataset.webgl : null,
      frames: canvas ? Number(canvas.dataset.frames || 0) : 0,
      objects: canvas ? Number(canvas.dataset.objects || 0) : 0,
      progress: canvas ? canvas.dataset.scrollProgress : null,
      position: style ? style.position : null,
      rect: rect ? { w: Math.round(rect.width), h: Math.round(rect.height), top: Math.round(rect.top) } : null,
      viewport: { w: window.innerWidth, h: window.innerHeight },
      sectionBg: secStyle ? secStyle.backgroundColor : null,
      bodyClass: document.body.className,
      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      h1: (document.querySelector('h1') || {}).textContent || '',
      scrollY: Math.round(window.scrollY),
    };
  });

  const top = await probe();
  await page.screenshot({ path: path.join(OUT, '61-world-hero.png') });

  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight * 0.45));
  await page.waitForTimeout(1400);
  const mid = await probe();
  await page.screenshot({ path: path.join(OUT, '61-world-mid.png') });

  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  await page.waitForTimeout(1200);
  const bottom = await probe();
  await page.screenshot({ path: path.join(OUT, '61-world-footer.png') });

  await browser.close();

  const fail = [];
  if (!top.canvas) fail.push('canvas yo\'q');
  if (top.dataScene !== 'world') fail.push('data-scene world emas');
  if (top.position !== 'fixed') fail.push('canvas fixed emas: ' + top.position);
  if (!top.rect || Math.abs(top.rect.w - top.viewport.w) > 4 || Math.abs(top.rect.h - top.viewport.h) > 4) {
    fail.push('canvas viewportni qoplamaydi');
  }
  if (top.webgl !== '1') fail.push('WebGL konteksti yo\'q');
  if (top.frames < 10) fail.push('kadrlar juda kam: ' + top.frames);
  if (top.objects < 10) fail.push('obyektlar kam: ' + top.objects);
  if (Number(mid.progress) <= Number(top.progress)) fail.push('scroll progress o\'smadi');
  if (mid.frames <= top.frames) fail.push('scroll kamera kadrlari to\'xtadi');
  if (top.overflow !== 0) fail.push('gorizontal toshish: ' + top.overflow);
  if (errors.length) fail.push('JS xatolari: ' + errors.slice(0, 2).join(' | '));

  const out = { top, mid, bottom, errors, screenshots: ['61-world-hero.png', '61-world-mid.png', '61-world-footer.png'], fail };
  console.log(JSON.stringify(out, null, 2));
  if (process.env.STRICT === '1' && fail.length) {
    console.error('YIQILDI: ' + fail.join('; '));
    process.exit(1);
  }
})();
