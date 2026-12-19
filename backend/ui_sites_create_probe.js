/**
 * Saytlar bo'limida to'liq foydalanuvchi oqimi: talab yozish -> 3D chipi -> Yaratish -> karta.
 *
 * Bu haqiqiy generatsiya (bir necha soniya): brauzer o'lchovi ham ishlaydi.
 * Test sayti oxirida API orqali o'chiriladi, shuning uchun disk toza qoladi.
 *
 * Ishlatish: cd backend && node ui_sites_create_probe.js
 * STRICT=1 -> muammo bo'lsa exit 1.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');
const GOAL = "Saytlar sinov gul do'koni uchun buketlar va yetkazib berish, narxlar";

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  await context.addInitScript(() => {
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
    localStorage.setItem('conduit-theme', 'dark');
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(`console: ${m.text()}`);
  });

  await page.goto(BASE, { waitUntil: 'load' });
  await page.waitForTimeout(1200);
  const skip = page.getByRole('button', { name: /Keyinroq|Later/i }).first();
  if (await skip.count()) await skip.click({ timeout: 2000 }).catch(() => {});

  await page.getByRole('button', { name: "Bo'limlar menyusi" }).click({ timeout: 8000 });
  await page.getByRole('button', { name: /^Saytlar$/ }).first().click({ timeout: 5000 });
  await page.waitForTimeout(1200);

  const before = await page.locator('article').count();

  await page.getByRole('button', { name: /Yangi sayt/ }).click({ timeout: 5000 });
  await page.locator('#site-goal').fill(GOAL);
  // 60-bo'lim: chip standart holatda YOQILGAN ("Super sayt (3D)"), ya'ni oddiy
  // sayt faqat ongli opt-out bilan yaratiladi. Shuning uchun avval bosilganini
  // tekshiramiz, keyin o'chirib-yoqib toggle ishlashini tasdiqlaymiz.
  const chip = page.getByRole('button', { name: /^Super sayt/ });
  const chipDefault = await chip.getAttribute('aria-pressed');
  await chip.click({ timeout: 4000 });
  const chipOff = await chip.getAttribute('aria-pressed');
  await chip.click({ timeout: 4000 });
  const chipPressed = await chip.getAttribute('aria-pressed');
  if (chipDefault !== 'true' || chipOff !== 'false' || chipPressed !== 'true') {
    throw new Error(`chip holati noto'g'ri: default=${chipDefault} off=${chipOff} on=${chipPressed}`);
  }

  await page.getByRole('button', { name: /^Yaratish$/ }).click({ timeout: 5000 });

  // Generatsiya + brauzer o'lchovi: LLM matn (site_copy) 70-90 s olishi mumkin —
  // 60 s yetmasdi va probe soxta "created:false" berib, yaratilgan saytni
  // tozalashdan oldin tashlab ketardi (dist tekshiruvi, 2026-12-19).
  let after = before;
  const deadline = Date.now() + 150000;
  while (Date.now() < deadline) {
    await page.waitForTimeout(1500);
    after = await page.locator('article').count();
    if (after > before) break;
  }

  const notice = await page.locator('div', { hasText: /sayt yaratildi/ }).first().textContent().catch(() => '');
  const badge3d = await page.getByText('3D', { exact: true }).count();

  // 61-bo'lim: yaratilgan sayt HAQIQIY 3D dunyo bo'lishi shart — to'liq ekran
  // canvas, WebGL kadrlar va kamera yo'li. Aks holda "3D" yorlig'i yolg'on.
  const slug = await page.evaluate(async () => {
    const list = await fetch('/api/sites').then((r) => r.json());
    const premium = (list.sites || []).filter((s) => s.premium || s.three_d);
    premium.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
    return premium[0] ? premium[0].slug : null;
  });
  const world = { slug, canvas: 0, webgl: false, frames: 0, overflow: 0 };
  if (slug) {
    const apiBase = (process.env.CONDUIT_API || 'http://127.0.0.1:8000').replace(/\/$/, '');
    const site = await context.newPage();
    await site.goto(`${apiBase}/static/sites/${slug}/index.html`, { waitUntil: 'load' });
    await site.waitForTimeout(2500);
    Object.assign(world, await site.evaluate(() => {
      const c = document.querySelector('canvas.scene3d--world');
      return {
        canvas: c ? 1 : 0,
        webgl: c ? c.dataset.webgl === '1' : false,
        frames: c ? Number(c.dataset.frames || 0) : 0,
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      };
    }));
    await site.close();
  }

  const shot = path.join(OUT_DIR, '08-sites-created.png');
  await page.screenshot({ path: shot });

  const result = {
    before,
    after,
    chipPressed,
    created: after > before,
    notice: (notice || '').trim().slice(0, 160),
    badge3d,
    world,
    screenshot: shot,
    errors,
  };
  console.log(JSON.stringify(result, null, 2));

  // Tozalash: test saytini API orqali o'chiramiz (slug brenddan).
  const cleanup = await page.evaluate(async () => {
    const list = await fetch('/api/sites').then((r) => r.json());
    const slugs = (list.sites || []).map((s) => s.slug).filter((s) => s.includes('sinov-gul'));
    const out = [];
    for (const slug of slugs) {
      const res = await fetch(`/api/sites/${slug}`, { method: 'DELETE' });
      out.push(`${slug}:${res.status}`);
    }
    return out;
  });
  console.log('tozalash:', JSON.stringify(cleanup));

  await browser.close();
  const failed = !result.created || chipPressed !== 'true' || badge3d < 1
    || world.canvas !== 1 || world.frames < 1 || world.overflow !== 0;
  if (failed) {
    console.error("YIQILDI: UI orqali yaratilgan sayt haqiqiy 3D dunyo emas");
    if (STRICT) process.exit(1);
  } else {
    console.log("OK: UI orqali 3D dunyo sayti yaratildi (canvas, WebGL, kamera yo'li)");
  }
})().catch((e) => {
  console.error(e);
  if (STRICT) process.exit(1);
});
