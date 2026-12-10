/* 3D sayt regressiya probe'i (55/60-bo'lim).
 *
 * Ishlatish:  node site3d_probe.js <index.html yo'li>
 * Ixtiyoriy:  STRICT=1  -> muammo bo'lsa exit code 1
 *
 * Tekshiradi: WebGL konteksti, kadrlar harakati, gorizontal overflow,
 * console xatolar, scroll-reveal, scroll dolly (kadrlar to'xtamaydi),
 * prefers-reduced-motion (statik kadr) va WebGL yo'q holatdagi fallback.
 * Playwright `backend/node_modules` dan olinadi, shuning uchun skript
 * `backend` papkasidan ishga tushirilishi kerak.
 */
const path = require('path');
const { chromium } = require('playwright');

const STRICT = process.env.STRICT === '1';
const target = process.argv[2];
if (!target) {
  console.error('index.html yo\'li berilmadi');
  process.exit(2);
}
const url = 'file:///' + path.resolve(target).replace(/\\/g, '/');

(async () => {
  const browser = await chromium.launch();
  const out = { url, live: null, reduced: null, fallback: null, errors: [] };

  async function open(options) {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, ...options });
    page.on('pageerror', (err) => out.errors.push('pageerror: ' + String(err.message).slice(0, 160)));
    page.on('console', (msg) => { if (msg.type() === 'error') out.errors.push('console: ' + msg.text().slice(0, 160)); });
    await page.goto(url, { waitUntil: 'load' });
    await page.waitForTimeout(1800);
    return page;
  }

  // 1) Oddiy rejim: kadrlar, overflow, scroll-reveal va scroll dolly
  {
    const page = await open();
    out.live = await page.evaluate(() => {
      const canvas = document.querySelector('canvas.scene3d');
      return {
        canvas: !!canvas,
        webgl: canvas ? canvas.dataset.webgl === '1' : false,
        frames: canvas ? Number(canvas.dataset.frames || 0) : 0,
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        tiltCards: document.querySelectorAll('.tilt').length,
        revealTotal: document.querySelectorAll('.reveal').length,
        revealVisible: document.querySelectorAll('.reveal.is-visible').length,
        revealFlag: document.documentElement.dataset.reveal || '',
      };
    });
    // Scroll: dolly harakatlanishi kerak (kadrlar va scroll dolly birga)
    await page.evaluate(() => window.scrollTo(0, 900));
    await page.waitForTimeout(700);
    const after = await page.evaluate(() => {
      const canvas = document.querySelector('canvas.scene3d');
      return {
        frames: canvas ? Number(canvas.dataset.frames || 0) : 0,
        revealVisible: document.querySelectorAll('.reveal.is-visible').length,
      };
    });
    out.live.framesAfterScroll = after.frames;
    out.live.revealVisibleAfterScroll = after.revealVisible;
    await page.close();
  }

  // 2) prefers-reduced-motion: statik kadr
  {
    const page = await open({ reducedMotion: 'reduce' });
    const first = await page.evaluate(() => Number((document.querySelector('canvas.scene3d') || {}).dataset?.frames || 0));
    await page.waitForTimeout(900);
    const second = await page.evaluate(() => Number((document.querySelector('canvas.scene3d') || {}).dataset?.frames || 0));
    out.reduced = { framesFirst: first, framesSecond: second, static: first === second };
    await page.close();
  }

  // 3) WebGL yo'q: fallback gradient ko'rinadi
  {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    await page.addInitScript(() => {
      const original = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (type, ...rest) {
        if (String(type).indexOf('webgl') === 0) { return null; }
        return original.call(this, type, ...rest);
      };
    });
    await page.goto(url, { waitUntil: 'load' });
    await page.waitForTimeout(1200);
    out.fallback = await page.evaluate(() => {
      const canvas = document.querySelector('canvas.scene3d');
      const fallback = document.querySelector('.scene-fallback');
      return {
        canvasHidden: canvas ? canvas.hasAttribute('hidden') : false,
        fallbackVisible: fallback ? getComputedStyle(fallback).display !== 'none' : false,
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      };
    });
    await page.close();
  }

  await browser.close();
  console.log(JSON.stringify(out, null, 2));

  const problems = [];
  if (!out.live.canvas) { problems.push('canvas yo\'q'); }
  if (!out.live.webgl) { problems.push('WebGL ishlamadi'); }
  if (out.live.frames < 2) { problems.push('kadrlar harakatlanmadi'); }
  if (out.live.framesAfterScroll <= out.live.frames) { problems.push('scroll dolly kadrlari to\'xtadi'); }
  if (out.live.overflow !== 0) { problems.push('gorizontal overflow: ' + out.live.overflow); }
  // Scroll-reveal faqat 3D (super sayt) sahifalarda kutiladi; oddiy saytda 0 bo'lishi mumkin.
  if (out.live.revealTotal && out.live.revealVisibleAfterScroll < 1) { problems.push('scroll-reveal ishlamadi'); }
  if (!out.reduced.static) { problems.push('reduced-motion statik emas'); }
  if (!out.fallback.canvasHidden || !out.fallback.fallbackVisible) { problems.push('fallback ishlamadi'); }
  if (out.errors.length) { problems.push('xatolar: ' + out.errors.length); }

  if (problems.length) {
    console.error('YIQILDI: ' + problems.join('; '));
    if (STRICT) { process.exitCode = 1; }
  } else {
    console.log('OK: 3D sahna, reduced-motion va fallback tekshirildi');
  }
})().catch((err) => {
  console.error(JSON.stringify({ error: String(err).slice(0, 300) }));
  process.exit(1);
});
