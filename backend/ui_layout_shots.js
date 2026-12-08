// Skrinshotlar: yangi tartib (menyu, studiya, agent tarmog'i) vizual tekshiruvi.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const OUT = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  await ctx.addInitScript(() => {
    if (!localStorage.getItem('conduit-engine')) {
      localStorage.setItem('conduit-engine', 'opencode');
      localStorage.setItem('conduit-launch-agent', 'opencode');
    }
  });
  const page = await ctx.newPage();
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: path.join(OUT, '01-studio.png') });

  await page.getByRole('button', { name: "Bo'limlar menyusi" }).click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(OUT, '02-menu.png') });

  await page.getByRole('button', { name: "Agent tarmog'i", exact: true }).click();
  await page.waitForTimeout(900);
  await page.screenshot({ path: path.join(OUT, '03-network.png') });

  await ctx.close();
  await browser.close();
  console.log('ok');
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
