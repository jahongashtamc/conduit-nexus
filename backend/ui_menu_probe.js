const { chromium } = require('playwright');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const OUT = process.env.OUT || 'ui_menu_probe_result.json';
// CI'da vaqt cheklangan: hamma tugmani emas, birinchi N tasini bosib ko'ramiz.
const LIMIT = Number(process.env.MAX_TARGETS || 60);
const STRICT = process.env.STRICT === '1';

async function alive(page, ms = 4000) {
  try {
    return await Promise.race([
      page.evaluate(() => new Promise((r) => requestAnimationFrame(() => r('alive')))),
      new Promise((_, rej) => setTimeout(() => rej(new Error('raf-timeout')), ms)),
    ]);
  } catch (err) {
    return 'freeze:' + err.message;
  }
}

async function labels(page) {
  return page.evaluate(() => {
    const seen = [];
    for (const el of document.querySelectorAll('button, [role="tab"]')) {
      const t = (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40);
      if (!t) continue;
      if (el.disabled) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 4 || r.height < 4) continue;
      if (seen.some((s) => s.text === t)) continue;
      seen.push({ text: t, y: Math.round(r.y), x: Math.round(r.x) });
    }
    return seen;
  });
}

(async () => {
  const browser = await chromium.launch();
  const results = [];
  const SEED = () => {
    try {
      localStorage.setItem('conduit-engine', 'opencode');
      localStorage.setItem('conduit-launch-agent', 'opencode');
    } catch (e) { /* private mode */ }
  };
  const page0 = await browser.newPage();
  await page0.addInitScript(SEED);
  await page0.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page0.waitForTimeout(3500);
  const all = await labels(page0);
  await page0.close();

  const targets = all.slice(0, LIMIT);
  for (const t of targets) {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await ctx.addInitScript(SEED);
    const page = await ctx.newPage();
    const errors = [];
    let crashed = false;
    page.on('pageerror', (e) => errors.push('pageerror: ' + e.message.slice(0, 160)));
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 160));
    });
    page.on('crash', () => { crashed = true; });
    try {
      await page.goto(BASE, { waitUntil: 'domcontentloaded' });
      await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(1500);
      // Ichki yuklanishda ochiladigan "agentni tanlash" modali sahifani qoplaydi.
      await page.keyboard.press('Escape');
      await page.waitForTimeout(300);
      const targetBtn = page.getByRole('button', { name: t.text, exact: false }).first();
      let ok = false;
      try {
        await targetBtn.waitFor({ state: 'visible', timeout: 2500 });
        await targetBtn.click({ timeout: 5000 });
        ok = true;
      } catch (firstErr) {
        // Quick-site chiplari 'Jonli' brauzer bo'limida yashaydi — uni ochib qayta tekshiramiz.
        const jonli = page.getByRole('button', { name: 'Jonli', exact: true }).first();
        if ((await jonli.count()) > 0) {
          await jonli.click();
          await page.waitForTimeout(1500);
        }
        try {
          await targetBtn.waitFor({ state: 'visible', timeout: 8000 });
          await targetBtn.click({ timeout: 5000 });
          ok = true;
        } catch (secondErr) {
          if ((await targetBtn.count()) === 0) {
            results.push({ label: t.text, skipped: true, reason: `sahifada "${t.text}" tugmasi topilmadi`, errors, crashed });
          } else {
            results.push({ label: t.text, clickError: String(secondErr).slice(0, 200), errors, crashed, skipped: false });
          }
          await ctx.close();
          process.stdout.write('.');
          continue;
        }
      }
      if (!ok) {
        results.push({ label: t.text, clickError: "tugma bosilmadi", errors, crashed, skipped: false });
        await ctx.close();
        process.stdout.write('.');
        continue;
      }
      const overlay = await page.evaluate(() => {
        const el = document.elementFromPoint(window.innerWidth / 2, window.innerHeight / 2);
        return el ? el.tagName + ':' + String(el.className).slice(0, 70) : null;
      });
      const before = await alive(page);
      await page.waitForTimeout(1500);
      const after = await alive(page);
      let shot = null;
      if (after !== 'alive' || crashed) {
        shot = `workspaces/ui_menu_probe/${t.text.replace(/[^a-z0-9]+/gi, '_').slice(0, 30)}.png`;
        await page.screenshot({ path: shot }).catch(() => {});
      }
      results.push({ label: t.text, overlay, before, after, crashed, errors, shot });
    } catch (err) {
      let dbg = null;
      try {
        const fs = require('fs');
        const shotDir = require('path').join(__dirname, 'workspaces', 'ui_menu_probe');
        fs.mkdirSync(shotDir, { recursive: true });
        await page.screenshot({ path: require('path').join(shotDir, 'fail_' + t.text.replace(/[^a-z0-9]+/gi, '_').slice(0, 30) + '.png') }).catch(() => {});
        dbg = await page.evaluate((label) => {
          const allBtns = Array.from(document.querySelectorAll('button')).map(b => b.innerText.trim()).filter(Boolean).slice(0, 50);
          const els = Array.from(document.querySelectorAll('button, [role="tab"]'))
            .filter(el => (el.innerText || '').trim().replace(/\s+/g, ' ') === label);
          return { allBtns, matches: els.map(el => {
            const r = el.getBoundingClientRect();
            const center = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
            return { text: el.innerText, disabled: el.disabled, rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)], coveredBy: center ? center.tagName + (center.className ? '.' + String(center.className).slice(0, 40) : '') : null };
          }), html: document.documentElement.innerHTML.slice(0, 20000) };
        }, t.text);
      } catch (e) { dbg = String(e); }
      results.push({ label: t.text, clickError: String(err).slice(0, 200), errors, crashed, debug: dbg });
    }
    await ctx.close();
    process.stdout.write('.');
  }
  require('fs').writeFileSync(OUT, JSON.stringify({ targets: targets.length, results }, null, 2));
  await browser.close();
  console.log('\nwritten', OUT);
  console.log('MENU_PROBE_RESULTS', JSON.stringify({ targets: targets.length, results }));

  // STRICT: CI shu rejimda ishlaydi — bitta ham "o'lik" klik bo'lsa yiqiladi.
  const bad = results.filter((r) => r.skipped ? false : (r.clickError || r.crashed || (r.after !== undefined && r.after !== 'alive')));
  const total = results.filter((r) => !r.skipped).length;
  console.log(`natija: ${total - bad.length}/${total} ok`);
  if (STRICT && (targets.length === 0 || bad.length > 0)) {
    console.error('YIQILDI:', JSON.stringify(bad.slice(0, 5), null, 2));
    process.exitCode = 1;
  }
})();
