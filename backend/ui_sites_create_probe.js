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

  // Generatsiya + brauzer o'lchovi: 60 s gacha kutamiz, karta paydo bo'lsin.
  let after = before;
  const deadline = Date.now() + 60000;
  while (Date.now() < deadline) {
    await page.waitForTimeout(1500);
    after = await page.locator('article').count();
    if (after > before) break;
  }

  const notice = await page.locator('div', { hasText: /sayt yaratildi/ }).first().textContent().catch(() => '');
  const badge3d = await page.getByText('3D', { exact: true }).count();
  const shot = path.join(OUT_DIR, '08-sites-created.png');
  await page.screenshot({ path: shot });

  const result = {
    before,
    after,
    chipPressed,
    created: after > before,
    notice: (notice || '').trim().slice(0, 160),
    badge3d,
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
  const failed = !result.created || chipPressed !== 'true' || badge3d < 1;
  if (failed) {
    console.error("YIQILDI: UI orqali sayt yaratilmadi");
    if (STRICT) process.exit(1);
  } else {
    console.log("OK: UI orqali 3D sayt yaratildi va kartada ko'rindi");
  }
})().catch((e) => {
  console.error(e);
  if (STRICT) process.exit(1);
});
