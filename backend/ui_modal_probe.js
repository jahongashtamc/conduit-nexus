const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message.slice(0, 120)));
  await page.goto('http://127.0.0.1:3000/', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(3500);

  const modalBefore = await page.locator('[role="dialog"][aria-label="AI agentni tanlash"]').count();
  await page.keyboard.press('Escape');
  await page.waitForTimeout(600);
  const modalAfter = await page.locator('[role="dialog"][aria-label="AI agentni tanlash"]').count();
  let click = 'ok';
  try {
    await page.getByRole('button', { name: 'Miya', exact: true }).first().click({ timeout: 4000 });
  } catch (err) {
    click = 'fail:' + err.message.split('\n')[0].slice(0, 60);
  }
  await page.waitForTimeout(800);
  const brainVisible = await page.getByText('Miya & Yurak').count().catch(() => 0);

  const out = { modalBefore, modalAfter, click, brainVisible, errors };
  require('fs').writeFileSync('..\\workspaces\\ui_menu_probe\\modal.json', JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out));
  await browser.close();
})();
