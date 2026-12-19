/**
 * AI Dvigatel chiplari orqali terminalda boshqa CLI agentni ochish tekshiruvi.
 *
 * 58-bo'lim: chip bosilganda `launch_agent` yuborilardi, lekin PTY qayta
 * ochilmagani uchun agent almashish "Prompt kutilmadi" bilan tugardi va
 * o'rnatilmagan CLI'lar jimgina hech narsa qilmasdi.
 *
 * STRICT=1 -> muammo bo'lsa exit 1.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');
const MARK = 'engine-term-' + Date.now().toString(36);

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

  const termText = async () => {
    return (await page.locator('.xterm').first().innerText().catch(() => '')) || '';
  };
  // xterm uzun qatorni ekran kengligida bo'ladi: "CLI to\npilmadi". Shuning
  // uchun matnni tekshirishdan oldin bo'sh joylarga keltiramiz.
  const flat = (text) => text.replace(/\s+/g, ' ');

  await page.goto(BASE, { waitUntil: 'load' });
  await page.waitForTimeout(2000);
  const skip = page.getByRole('button', { name: /Keyinroq|Later/i }).first();
  if (await skip.count()) await skip.click({ timeout: 2000 }).catch(() => {});

  // 0) Toza sessiya: serverdagi scrollback va oldingi TUI matni aralashmasin
  //    (aks holda "launched" soxta musbat bo'ladi).
  const cleanSession = page.getByRole('button', { name: /Yangi sessiya/i }).first();
  if (await cleanSession.count()) {
    await cleanSession.click({ timeout: 3000 }).catch(() => {});
    await page.waitForTimeout(3000);
  }

  // 93.3: dvigatel tanlagichi endi ChatSidebar pastidagi dropdown ichida.
  // Ro'yxatni ochish uchun trigger tugmasini bosamiz (idempotent: ochiq bo'lsa yopiladi).
  const engineTrigger = page.locator('[data-testid=engine-select]').first();
  const openEngineMenu = async () => {
    const expanded = await engineTrigger.getAttribute('aria-expanded').catch(() => null);
    if (expanded !== 'true') {
      await engineTrigger.click({ timeout: 3000 }).catch(() => {});
      await page.waitForTimeout(400);
    }
  };

  // 1) O'rnatilmagan CLI: aniq xabar bo'lishi kerak.
  await openEngineMenu();
  const missingChip = page.getByRole('option', { name: 'codex_cli', exact: true }).first();
  const missingChipCount = await missingChip.count();
  let missingMessage = false;
  let textAfterMissing = '';
  if (missingChipCount) {
    await missingChip.click({ timeout: 3000 }).catch(() => {});
    await page.waitForTimeout(3000);
    textAfterMissing = await termText();
    // Qator o'rtasida bo'linishi mumkin ("CLI to" + "pilmadi"), shuning uchun
    // bo'shliqlar butunlay olib tashlanadi.
    missingMessage = /CLItopilmadi/i.test(textAfterMissing.replace(/\s+/g, ''));
  }

  // 2) O'rnatilgan agent: TUI ochilishi, "Prompt kutilmadi" bo'lmasligi.
  //    CI'da opencode o'rnatilmagan bo'lishi mumkin — u holda aniq xabar
  //    kutiladi (TUI emas), shuning uchun mavjudlik API'dan aniqlanadi.
  let opencodeAvailable = true;
  try {
    const status = await page.evaluate(async () => {
      const r = await fetch('/api/engine/status');
      return r.ok ? await r.json() : null;
    });
    if (status && Array.isArray(status.available)) {
      opencodeAvailable = status.available.includes('opencode');
    }
  } catch (e) {
    // API javob bermasa — TUI tekshiruvi bilan davom etamiz.
  }
  await openEngineMenu();
  const openChip = page.getByRole('option', { name: 'opencode', exact: true }).first();
  await openChip.click({ timeout: 3000 }).catch(() => {});
  await page.keyboard.press('Control+Backquote').catch(() => {}); // 93.4: terminal tabini ochish
  // TUI sekin ishga tushishi mumkin (banner/ASCII logo bir necha soniyada
  // chiziladi) — 30 sekundgacha poll qilamiz, tayyor bo'lishi bilan davom etamiz.
  let afterLaunch = '';
  const launchDeadline = Date.now() + 30000;
  while (Date.now() < launchDeadline) {
    await page.waitForTimeout(2000);
    afterLaunch = await termText();
    const flatNow = flat(afterLaunch);
    if (/opencode|Ask anything|New session|CLItopilmadi/i.test(flatNow)) break;
    if (/Prompt kutilmadi/i.test(flatNow)) break;
  }
  const promptTimeout = /Prompt kutilmadi/i.test(flat(afterLaunch));
  const launched = opencodeAvailable
    ? /opencode|Ask anything|New session/i.test(flat(afterLaunch))
    : /CLItopilmadi/i.test(afterLaunch.replace(/\s+/g, ''));

  // 3) Yangi sessiya: toza shell qaytishi va buyruq ishlashi.
  const newSession = page.getByRole('button', { name: /Yangi sessiya/i }).first();
  await newSession.click({ timeout: 3000 }).catch(() => {});
  await page.waitForTimeout(2500);
  await page.locator('.xterm').first().click({ position: { x: 80, y: 60 } }).catch(() => {});
  await page.keyboard.type(`echo ${MARK}`, { delay: 25 });
  await page.keyboard.press('Enter');
  let echoSeen = false;
  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    await page.waitForTimeout(700);
    if ((await termText()).replace(/\s+/g, '').includes(MARK)) {
      echoSeen = true;
      break;
    }
  }

  const shot = path.join(OUT_DIR, '10-engine-launch.png');
  await page.screenshot({ path: shot });

  const result = {
    missingChipCount,
    missingMessage,
    openChipCount: await openChip.count(),
    opencodeAvailable,
    launched,
    promptTimeout,
    newSessionButton: await newSession.count(),
    echoSeen,
    errors,
    missingPreview: textAfterMissing.slice(-300),
    screenshot: shot,
  };
  console.log(JSON.stringify(result, null, 2));
  await browser.close();

  const ok = missingMessage && launched && !promptTimeout && echoSeen && errors.length === 0;
  if (!ok) {
    console.error('YIQILDI: terminalda agent almashtirish ishlamadi');
    if (STRICT) process.exit(1);
  } else {
    console.log('OK: terminalda agent tanlash, almashish va yangi sessiya ishlaydi');
  }
})().catch((e) => {
  console.error(e);
  if (STRICT) process.exit(1);
});
