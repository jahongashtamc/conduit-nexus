const { chromium } = require('playwright');

const TABS = ['Studiya', 'Agentlar', 'Miya', 'Xotira', 'Artefakt', 'Ilovalar', 'Jonli', 'Dalil', 'Natija', 'Hisobot', 'Yadro', 'Evolyusiya'];

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await ctx.addInitScript(() => {
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message.slice(0, 120)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 120)); });
  page.on('crash', () => errors.push('PAGE CRASH'));

  await page.goto('http://127.0.0.1:3000/', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(3000);

  await page.evaluate(() => {
    window.__long = [];
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) window.__long.push(Math.round(e.duration));
      }).observe({ entryTypes: ['longtask'] });
    } catch (e) { /* unsupported */ }
  });

  const report = [];
  for (let round = 1; round <= 3; round += 1) {
    for (const tab of TABS) {
      const started = Date.now();
      let clicked = 'ok';
      try {
        await page.getByRole('button', { name: tab, exact: true }).first().click({ timeout: 4000 });
      } catch (err) {
        clicked = 'fail:' + err.message.split('\n')[0].slice(0, 60);
      }
      const clickMs = Date.now() - started;
      const alive = await Promise.race([
        page.evaluate(() => new Promise((r) => requestAnimationFrame(() => r(true)))),
        new Promise((r) => setTimeout(() => r(false), 3000)),
      ]).catch(() => false);
      const heap = await page.evaluate(() => (performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : -1));
      const nodes = await page.evaluate(() => document.querySelectorAll('*').length);
      const long = await page.evaluate(() => (window.__long || []).slice(-3));
      report.push({ round, tab, clicked, clickMs, alive, heapMB: heap, nodes, long });
      if (!alive) {
        await page.screenshot({ path: `..\\workspaces\\ui_menu_probe\\freeze_r${round}_${tab}.png` }).catch(() => {});
      }
    }
  }

  require('fs').writeFileSync('..\\workspaces\\ui_menu_probe\\sequence.json', JSON.stringify({ report, errors }, null, 2));
  console.log('rows', report.length, 'errors', errors.length);
  await browser.close();
})();
