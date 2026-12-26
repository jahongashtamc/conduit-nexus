/**
 * 99.5: Birinchi-ishga-tushirish (onboarding) — birinchi vazifa qo‘llanilishi.
 * 101: modal holatga bog'liq yorliqsiz yopiladi (hermes bor/yo'q muhitda bir xil).
 *
 * Ishlatish: cd backend && node ui_onboarding_probe.js
 *   STRICT=1 -> xatolikda exit 1.
 *
 * Qabul-qriyomi (MIYALAR 99.5):
 *  - sahifa ochilganda agent tanlash modali boshqariladi ("Keyinroq sozlash" yoki Escape);
 *  - API orqali: chat yaratiladi, foydalanuvchi xabari saqlanadi, inst_image
 *    orqali qabul-sinovi vazifasi yuboriladi va 120s gacha PASS holatini ko'rsatadi;
 *  - agar chatda task-bearing xabar yo'q bo'lsa, UI'da "Birinchi vazifa" kartasi
 *    ko'rinishi tekshiriladi;
 *  - oxirida probe yaratgan chat o'chiriladi (takroriy yugurishda karta yana ko'rinadi).
 */
const { chromium } = require('playwright');
const fs = require('fs');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const API = 'http://127.0.0.1:8000';
const STRICT = process.env.STRICT === '1';

const checks = [];
function check(name, ok, detail) {
  checks.push({ name, ok: Boolean(ok), detail: detail === undefined ? '' : detail });
  console.log(`${ok ? 'OK  ' : 'FAIL'} ${name}${detail !== undefined ? ' :: ' + JSON.stringify(detail) : ''}`);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();
  page.on('console', (m) => { if (m.type() === 'error') console.log('PAGE-ERR:', m.text().slice(0, 160)); });

  try {
    // 1. Sahifa ochiladi; birinchi tashrifda agent tanlash modali chiqadi.
    //    101: ilgari bu yerda mahalliy muhitda bo'lgan tugma yorlig'i (dvigatel nomi
    //    + holat so'zi) qotirilgan edi — hermes CLI yo'q CI'da tugma boshqacha
    //    bo'lib, klik 30s timeout berardi. Endi holatga bog'lanmaymiz: boshqa
    //    probelar kabi "Keyinroq sozlash" (topilmasa Escape) bilan yopamiz.
    await page.goto(BASE, { waitUntil: 'load', timeout: 60000 });
    const skip = page.getByRole('button', { name: /Keyinroq|Later|Configure later|Sozlash/i }).first();
    const skipVisible = await skip.waitFor({ state: 'visible', timeout: 3000 }).then(() => true).catch(() => false);
    if (skipVisible) {
      await skip.click({ timeout: 3000 }).catch(() => {});
    } else if ((await page.locator('[role="dialog"]').count()) > 0) {
      await page.keyboard.press('Escape').catch(() => {});
    }
    // 101: Chat tabini ochamiz (standart 'terminal'; ChatPanel — faqat shunda
    //    renderlanadi). Button bosilganda `setRightTab('chat')` bajariladi.
    await page.getByRole('tab', { name: 'Chat' }).first().click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(600);

    // 2. Karta tekshiruvi: chatda task-bearing xabarlar yo'q bo'lsa kartani ko'rsatadi.
    //    Karta React mount bo'lishini kutamiz (onboarding holati yuklanishida kechikishi
    //    mumkin; cold startda /api/onboarding 1s gacha oladi). Bir marta tekshirib
    //    "yo'q" deb yozmaslik — poll orqali tekshiramiz.
    const card = page.getByText('Birinchi vazifa').first();
    let cardVisible = false;
    const cardDeadline = Date.now() + 8000;
    while (Date.now() < cardDeadline) {
      if ((await card.count()) > 0) {
        cardVisible = true;
        break;
      }
      await new Promise((r) => setTimeout(r, 400));
    }
    check('cardVisibleWhenNoTasks', cardVisible, { cardVisible });

    // 3. API orqali birinchi-vazifa qo‘llanilishi (Next proksi x-conduit-token
    //   havolasini solib yuboradi, shuning uchun relative yo'llar).
    const result = await page.evaluate(async () => {
      const t0 = Date.now();
      const post = (path, body) => fetch(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: body ? JSON.stringify(body) : undefined,
      });

      // Chat yaratamiz (engine hermes — joriy faol dvigatel).
      let chatRes;
      try { chatRes = await post('/api/chats', { engine: 'hermes' }); } catch (e) { return { error: 'chat_create: ' + String(e) }; }
      if (!chatRes.ok) return { error: `chat_create HTTP ${chatRes.status}` };
      const chat = await chatRes.json();
      const chatId = chat.id || chat.chat_id;
      if (!chatId) return { error: 'chat id yoq' };

      // Foydalanuvchi xabari saqlanadi (karta ichidagi matn).
      const text = "qabul sinovi: ko'k kvadrat ichida oq doira, 512x512";
      let msgRes;
      try { msgRes = await post(`/api/chats/${chatId}/messages`, { content: text, role: 'user' }); } catch (e) { return { error: 'message: ' + String(e) }; }
      if (!msgRes.ok) return { error: `message HTTP ${msgRes.status}` };
      const msgData = await msgRes.json();
      const messageId = msgData.message?.id || msgData.id;

      // Vazifa yuboriladi.
      let taskRes;
      try { taskRes = await post('/api/tasks', { prompt: text, target_agent: 'inst_image', engine: 'hermes' }); } catch (e) { return { error: 'task_create: ' + String(e) }; }
      if (!taskRes.ok) return { error: `task_create HTTP ${taskRes.status}` };
      const taskData = await taskRes.json();
      const taskId = taskData.task_id;
      if (!taskId) return { error: 'task_id yoq' };

      // Xabar task_id bilan bog'lanadi.
      if (messageId) {
        try { await fetch(`/api/chats/${chatId}/messages/${messageId}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ task_id: taskId }) }); } catch (_) {}
      }

      // 120s gacha PASS holatini kutamiz.
      let status = null;
      const deadline = Date.now() + 120000;
      while (Date.now() < deadline) {
        await new Promise((r) => setTimeout(r, 2500));
        let td;
        try { td = await (await fetch(`/api/tasks/${taskId}`)).json(); } catch (_) { td = {}; }
        const s = String((td && td.task && td.task.status) || td?.status || '').toUpperCase();
        if (s === 'PASS' || s === 'FAIL' || s === 'BLOCKED' || s === 'ERROR' || s === 'INTERRUPTED') {
          status = (s === 'PASS' || s === 'FAIL' || s === 'BLOCKED') ? s : 'FAIL';
          break;
        }
      }
      return { status, seconds: Math.round((Date.now() - t0) / 1000), taskId, chatId };
    });

    console.log('API RESULT:', JSON.stringify(result));
    if (result.error) { check('apiFlow', false, { error: result.error }); process.exit(STRICT ? 1 : 0); return; }
    check('firstTask', result.status === 'PASS', { status: result.status, seconds: result.seconds, taskId: result.taskId });

    // 4. Tozalash: probe o'zi yaratgan chatni o'chiramiz — keyingi yugurishda
    //    "Birinchi vazifa" kartasi yana ko'rinadi (task'li xabar qolib ketmasin).
    if (result.chatId) {
      const removed = await page.evaluate(async (id) => {
        try {
          const r = await fetch(`/api/chats/${id}`, { method: 'DELETE' });
          return r.ok;
        } catch (_) {
          return false;
        }
      }, result.chatId).catch(() => false);
      check('cleanupChat', removed, { chatId: result.chatId });
    }

    fs.mkdirSync('workspaces/ui_onboarding_probe', { recursive: true });
    await page.screenshot({ path: 'workspaces/ui_onboarding_probe/onboarding_probe.png', fullPage: true });
    const ok = result.status === 'PASS';
    process.exit(ok || !STRICT ? 0 : 1);
  } catch (err) {
    console.log('PROBE-ERR:', err.message);
    process.exit(STRICT ? 1 : 0);
  } finally {
    try { await browser.close(); } catch (_) {}
  }
})();
