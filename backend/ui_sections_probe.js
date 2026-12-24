// Bo'limlar menyusi (≡) regressiya tekshiruvi: har bir bo'limga menyudan
// o'tish, klik kechikishi, DOM hajmi va uzoq vazifalar (longtask) o'lchanadi.
//
// Ishlatish: node ui_sections_probe.js
//   CONDUIT_UI=http://127.0.0.1:3000/  STRICT=1  ROUNDS=3
//
// STRICT=1 bo'lsa: biror bo'lim ochilmasa yoki longtask 1500ms dan oshsa
// jarayon exit code 1 bilan tugaydi (CI uchun).

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const ROUNDS = Number(process.env.ROUNDS || 3);
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');

const SECTIONS = [
  'Evolyusiya',
  'Agentlar',
  "Agent tarmog'i",
  'Miya',
  'Xotira',
  'Artefakt',
  'Ilovalar',
  'Studiya',
];

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await ctx.addInitScript(() => {
    window.__longTasks = [];
    try {
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          window.__longTasks.push(Math.round(entry.duration));
        }
      }).observe({ entryTypes: ['longtask'] });
    } catch {
      /* longtask qo'llanmasa jim o'tadi */
    }
    if (!localStorage.getItem('conduit-engine')) {
      localStorage.setItem('conduit-engine', 'opencode');
      localStorage.setItem('conduit-launch-agent', 'opencode');
    }
  });

  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e.message || e).slice(0, 200)));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 200));
  });

  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(2500);
  // Ichki yuklanishda ochiladigan "agentni tanlash" modali ≡ tugmasini qoplaydi.
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);

  const menuButton = page.getByRole('button', { name: "Bo'limlar menyusi" });
  const results = [];

  for (let round = 1; round <= ROUNDS; round++) {
    for (const label of SECTIONS) {
      const started = Date.now();
      let clickError = null;
      try {
        // Har safar ≡ tugmasini bosamiz (menyu yopilgan/ochiq holatdan boshlanishi mumkin).
        let opened = false;
        for (let attempt = 0; attempt < 3 && !opened; attempt++) {
          await menuButton.click({ timeout: 8000 });
          try {
            await page.locator('nav[aria-label="Bo\'limlar menyusi"]').waitFor({ state: 'visible', timeout: 6000 });
            opened = true;
          } catch {}
        }
        if (!opened) throw new Error('menyu ochilmadi');
        const item = page.getByRole('button', { name: label, exact: true });
        await item.waitFor({ state: 'visible', timeout: 8000 });
        const clicked = await page.evaluate((label) => {
          const el = Array.from(document.querySelectorAll('button')).find(
            (b) => (b.innerText || '').trim() === label
          );
          if (!el) return false;
          el.click();
          return true;
        }, label);
        if (!clicked) throw new Error('element topilmadi');
        await page.waitForTimeout(500);
      } catch (err) {
        let dbg = null;
        try {
          dbg = await page.evaluate(() => {
            const nav = document.querySelector('nav[aria-label="Bo\'limlar menyusi"]');
            const hamb = document.querySelector('button[aria-label="Bo\'limlar menyusi"]');
            return {
              hambVisible: hamb ? !!hamb.offsetParent : null,
              hambExpanded: hamb ? hamb.getAttribute('aria-expanded') : null,
              navPresent: !!nav,
              navVisible: nav ? !!nav.offsetParent : null,
              bodyClass: document.body.className,
              allBtns: Array.from(document.querySelectorAll('button')).map(b => b.getAttribute('aria-label') || b.innerText).filter(Boolean).slice(0, 40),
            };
          });
        } catch (e) { dbg = String(e); }
        clickError = String(err.message || err).split('\n')[0].slice(0, 160) + ' | dbg=' + JSON.stringify(dbg);
      }
      const nodes = await page.evaluate(() => document.querySelectorAll('*').length);
      const menuClosed = await page
        .locator('nav[aria-label="Bo\'limlar menyusi"]')
        .count()
        .then((n) => n === 0)
        .catch(() => false);
      results.push({
        round,
        label,
        ms: Date.now() - started,
        nodes,
        menuClosed,
        clickError,
      });
    }
  }

  const longTasks = await page.evaluate(() => window.__longTasks || []);
  await ctx.close();
  await browser.close();

  const failed = results.filter((r) => r.clickError || !r.menuClosed);
  const worstLong = longTasks.length ? Math.max(...longTasks) : 0;
  const payload = {
    base: BASE,
    rounds: ROUNDS,
    total: results.length,
    ok: results.length - failed.length,
    failed,
    worstLongTaskMs: worstLong,
    longTasks,
    errors,
    results,
  };
  const outFile = path.join(OUT_DIR, 'result.json');
  fs.writeFileSync(outFile, JSON.stringify(payload, null, 2), 'utf8');

  console.log(`${payload.ok}/${payload.total} bo'lim ochildi; eng uzun longtask: ${worstLong}ms; xato: ${errors.length}`);
  console.log('natija:', outFile);
  if (failed.length) {
    console.error('YIQILDI:', failed.map((f) => `${f.label}#${f.round}=${f.clickError || 'menyu yopilmadi'}`).join(' | '));
  }
  if (STRICT && (failed.length > 0 || results.length === 0 || worstLong > 1500)) {
    process.exitCode = 1;
  }
}

main().catch((err) => {
  console.error('probe crashed:', err);
  process.exitCode = 1;
});
