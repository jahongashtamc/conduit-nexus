#!/usr/bin/env node
/**
 * B2: studiyadagi "Tuzilma" muharriri (blok qo'shish/tartiblash + saqlash).
 *
 * Ishlatish (backend va frontend ishlab turishi shart):
 *   cd backend && STRICT=1 node ui_sites_spec_probe.js
 *
 * Tekshiradi: Saytlar -> karta -> Tuzilma -> blokni pastga surish -> Saqlash ->
 * serverdagi HTML tartibi yuborilgan bloklar tartibiga mos kelishi.
 */
const { chromium } = require('playwright');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const API = process.env.CONDUIT_API || 'http://127.0.0.1:8000';
const STRICT = process.env.STRICT === '1';

async function main() {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await context.addInitScript(() => {
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
    localStorage.setItem('conduit-theme', 'dark');
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (error) => errors.push(`pageerror: ${error.message}`));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(`console: ${message.text()}`);
  });

  const result = { errors, created: null, opened: false, moved: false, saved: false, order: [], fail: [] };

  try {
    await page.goto(BASE, { waitUntil: 'domcontentloaded' });
    await page.waitForTimeout(1200);

    // Test saytini API orqali tayyorlaymiz (proxy token qo'shadi).
    result.created = await page.evaluate(async (api) => {
      const response = await fetch('/api/sites', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ goal: 'B2 UI sinov: gul dokoni, buketlar, yetkazib berish, narxlar', measure: false }),
      });
      const data = await response.json();
      return response.ok ? data.slug : `xato:${response.status}:${JSON.stringify(data).slice(0, 120)}`;
    }, API);

    // Bo'limlar menyusi -> Saytlar.
    await page.getByRole('button', { name: "Bo'limlar menyusi" }).click({ timeout: 5000 });
    await page.getByRole('button', { name: /^Saytlar/ }).click({ timeout: 5000 });
    await page.waitForTimeout(1500);

    const structureButtons = page.getByRole('button', { name: /^Tuzilma:/ });
    await structureButtons.first().waitFor({ timeout: 8000 });
    await structureButtons.first().click({ timeout: 5000 });
    await page.getByRole('dialog').waitFor({ timeout: 5000 });
    result.opened = await page.getByRole('dialog').isVisible();

    const before = await page.getByRole('dialog').locator('li span.flex-1').allInnerTexts();
    // Ikkinchi blokni pastga suramiz (tartib o'zgarganini tekshirish uchun).
    await page.getByRole('dialog').getByRole('button', { name: 'Pastga' }).nth(1).click({ timeout: 4000 });
    const after = await page.getByRole('dialog').locator('li span.flex-1').allInnerTexts();
    result.moved = JSON.stringify(before) !== JSON.stringify(after);

    await page.getByRole('dialog').getByRole('button', { name: 'Saqlash' }).click({ timeout: 5000 });
    await page.waitForTimeout(2500);
    result.saved = (await page.getByRole('dialog').count()) === 0;

    // Serverdagi HTML tartibini tekshiramiz.
    result.order = await page.evaluate(async (slug) => {
      const spec = await (await fetch(`/api/sites/${slug}/spec`)).json();
      const html = await (await fetch(`/static/sites/${slug}/index.html`)).text();
      const marks = {
        hero: 'class="hero ',
        stats: 'class="stats-band"',
        features: 'id="imkoniyatlar"',
        showcase: 'id="ishlar"',
        pricing: 'id="narxlar"',
        quote: 'class="quote',
        faq: 'id="savollar"',
        cta: 'class="cta"',
      };
      const found = (spec.blocks || []).filter((name) => marks[name] && html.indexOf(marks[name]) >= 0);
      const positions = {};
      found.forEach((name) => { positions[name] = html.indexOf(marks[name]); });
      const serverOrder = found.slice().sort((a, b) => positions[a] - positions[b]);
      return { blocks: spec.blocks, serverOrder };
    }, result.created);

    result.deleted = await page.evaluate(async (slug) => {
      const response = await fetch(`/api/sites/${slug}`, { method: 'DELETE' });
      return response.status;
    }, result.created);

    if (!result.opened) result.fail.push('muharrir ochilmadi');
    if (!result.moved) result.fail.push('blok tartibi o\'zgarmadi');
    if (!result.saved) result.fail.push('saqlash yopilmadi');
    const expected = (result.order.blocks || []).filter((name) => (result.order.serverOrder || []).includes(name));
    if (JSON.stringify(expected) !== JSON.stringify(result.order.serverOrder)) {
      result.fail.push(`HTML tartibi spec bilan mos emas: ${JSON.stringify(result.order)}`);
    }
    if (errors.length) result.fail.push(`xatolar: ${errors.join(' | ')}`);
  } catch (error) {
    result.fail.push(`xato: ${error.message}`);
  } finally {
    await browser.close();
  }

  console.log(JSON.stringify(result, null, 2));
  if (STRICT && result.fail.length) {
    console.error(`YIQILDI: ${result.fail.join('; ')}`);
    process.exit(1);
  }
  console.log('OK: Tuzilma muharriri bloklarni tartiblaydi va sayt qayta yig\'iladi');
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
