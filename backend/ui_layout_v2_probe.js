/**
 * 93.3–93.6: layout v2 jonli tekshiruvi (ChatSidebar, Chat|Terminal, 3D dok).
 *
 * Ishlatish: cd backend && node ui_layout_v2_probe.js
 * STRICT=1 -> birorta tekshiruv yiqilsa exit 1.
 *
 * Tekshiradi:
 *  - chap ustun (ChatSidebar) 232px, yig'ilganda 56px, reloaddan keyin saqlanishi;
 *  - o'ng panel Chat|Terminal tablari, kenglik drag 300..720, Ctrl+` terminalga o'tishi,
 *    terminal WS sessiyasi tab almashganda uzilmasligi;
 *  - markazdagi "3D ko'rinish" doki: 300px standart, 36px yig'iq (3D unmount),
 *    drag 120..640, 3D aylanishi/Pauza, Render tabi;
 *  - chat oqimi: xabar -> vazifa -> task_id xabarga birikadi, chat reloadda saqlanadi.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');
const TASK_ID = process.env.PROBE_TASK_ID || 'task_7b2486e5';
const PROBE_TITLE = '93-probe stul';

const checks = [];
function check(name, ok, detail) {
  checks.push({ name, ok: Boolean(ok), detail: detail === undefined ? '' : detail });
  console.log(`${ok ? 'OK  ' : 'FAIL'} ${name}${detail !== undefined ? ' :: ' + JSON.stringify(detail) : ''}`);
}

async function boxOf(page, selector) {
  const el = page.locator(selector).first();
  if ((await el.count()) === 0) return null;
  return el.boundingBox();
}

async function dragBy(page, selector, dx, dy) {
  const b = await boxOf(page, selector);
  if (!b) throw new Error('drag elementi topilmadi: ' + selector);
  const cx = b.x + b.width / 2;
  const cy = b.y + b.height / 2;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  const steps = 12;
  for (let i = 1; i <= steps; i++) {
    await page.mouse.move(cx + (dx * i) / steps, cy + (dy * i) / steps);
    await page.waitForTimeout(15);
  }
  await page.mouse.up();
  await page.waitForTimeout(250);
}

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  await context.addInitScript(() => {
    localStorage.setItem('conduit-theme', 'dark');
    localStorage.setItem('conduit-engine', 'opencode');
    localStorage.setItem('conduit-launch-agent', 'opencode');
  });
  const page = await context.newPage();
  const pageErrors = [];
  page.on('pageerror', (e) => pageErrors.push(String(e.message || e).slice(0, 200)));

  const skipModal = async () => {
    const skip = page.getByRole('button', { name: /Keyinroq|Later/i }).first();
    if (await skip.count()) await skip.click({ timeout: 2000 }).catch(() => {});
  };

  // ------------------------------------------------------------------ 1. seed
  await page.goto(BASE, { waitUntil: 'load' });
  await page.waitForTimeout(2000);
  await skipModal();

  const seeded = await page.evaluate(async (taskId) => {
    const req = async (url, opts) => {
      const res = await fetch(url, opts);
      return { ok: res.ok, status: res.status, body: await res.json().catch(() => null) };
    };
    const json = { 'Content-Type': 'application/json' };
    const list = await req('/api/chats');
    for (const c of list.body?.chats || []) {
      const title = String(c.title || '');
      if (!title || title.startsWith('93-probe') || title.startsWith('93-rail')) {
        await fetch('/api/chats/' + c.id, { method: 'DELETE' });
      }
    }
    const created = await req('/api/chats', { method: 'POST', headers: json, body: JSON.stringify({ engine: 'opencode' }) });
    const chatId = created.body.id;
    const msg = await req(`/api/chats/${chatId}/messages`, {
      method: 'POST',
      headers: json,
      body: JSON.stringify({ content: '3D stul modelini yaratib render qil' }),
    });
    const attach = await req(`/api/chats/${chatId}/messages/${msg.body.message.id}`, {
      method: 'PATCH',
      headers: json,
      body: JSON.stringify({ task_id: taskId }),
    });
    const renamed = await req(`/api/chats/${chatId}`, {
      method: 'PATCH',
      headers: json,
      body: JSON.stringify({ title: '93-probe stul' }),
    });
    return {
      chatId,
      autoTitle: msg.body?.chat?.title,
      task: attach.body?.message?.task,
      title: renamed.body?.title,
    };
  }, TASK_ID);
  check('seed: chat yaratildi + avto-sarlavha birinchi xabardan', seeded.autoTitle === '3D stul modelini yaratib render qil', seeded.autoTitle);
  check('seed: xabarga task_id biriktirildi + task qisqartmasi', seeded.task && seeded.task.task_id === TASK_ID, seeded.task && seeded.task.status);
  check('seed: PATCH title', seeded.title === PROBE_TITLE, seeded.title);

  // ------------------------------------------------------------------ 2. reload
  await page.reload({ waitUntil: 'load' });
  await page.waitForTimeout(2500);
  await skipModal();

  const sidebarBox = await boxOf(page, '[data-testid=chat-sidebar]');
  const rightBox = await boxOf(page, '[data-testid=right-panel]');
  check('chap ustun standart kengligi 232', sidebarBox && Math.round(sidebarBox.width) === 232, sidebarBox && Math.round(sidebarBox.width));
  check('o\u2018ng panel standart kengligi 420', rightBox && Math.round(rightBox.width) === 420, rightBox && Math.round(rightBox.width));
  check('o\u2018ng panel standart tab = terminal', (await page.locator('[data-testid=right-panel]').getAttribute('data-tab')) === 'terminal');

  const chatRow = page.locator('[data-testid=chat-sidebar] button').filter({ hasText: PROBE_TITLE }).first();
  check('chat ro\u2018yxatda (reloaddan keyin saqlangan)', (await chatRow.count()) > 0);

  // Sahifa yuklanganda eng yuqoridagi chat ochiladi -> currentTask = TASK_ID -> dokda model.
  await page.locator('[data-testid=result-dock] canvas').waitFor({ timeout: 20000 }).catch(() => {});
  const dockBox0 = await boxOf(page, '[data-testid=result-dock]');
  check('dok standart balandligi 300', dockBox0 && Math.round(dockBox0.height) === 300, dockBox0 && Math.round(dockBox0.height));
  check('dokda 3D canvas bor (model yuklandi)', (await page.locator('[data-testid=result-dock] canvas').count()) === 1);
  const dockText0 = await page.locator('[data-testid=result-dock]').innerText().catch(() => '');
  check('dokda triangle soni ko\u2018rinadi', /\d+\s*tri/.test(dockText0), (dockText0.match(/\d[\d,]*\s*tri/) || [''])[0]);

  await page.screenshot({ path: path.join(OUT_DIR, '93-01-1920-default.png') });

  // ------------------------------------------------------------------ 3. aylanish / Pauza
  const canvas = page.locator('[data-testid=result-dock] canvas').first();
  await page.waitForTimeout(400);
  const rotA = await canvas.screenshot();
  await page.waitForTimeout(700);
  const rotB = await canvas.screenshot();
  check('3D model aylanadi (auto-rotate)', Buffer.compare(rotA, rotB) !== 0);

  await page.locator('[data-testid=result-dock]').getByRole('button', { name: /Pauza/i }).first().click();
  await page.waitForTimeout(300);
  const pauseA = await canvas.screenshot();
  await page.waitForTimeout(700);
  const pauseB = await canvas.screenshot();
  check('Pauza aylanishni to\u2018xtatadi', Buffer.compare(pauseA, pauseB) === 0);

  await page.locator('[data-testid=result-dock]').getByRole('button', { name: /Ijro/i }).first().click();
  await page.waitForTimeout(200);
  const playA = await canvas.screenshot();
  await page.waitForTimeout(700);
  const playB = await canvas.screenshot();
  check('Ijro aylanishni qayta boshlaydi', Buffer.compare(playA, playB) !== 0);

  // ------------------------------------------------------------------ 4. dok yig'ilish/ochilish
  const dockToggle = page.locator('[data-testid=result-dock] button[aria-expanded]').first();
  await dockToggle.click();
  await page.waitForTimeout(300);
  const dockCollapsedBox = await boxOf(page, '[data-testid=result-dock]');
  check('dok yig\u2018ilgan balandligi 36', dockCollapsedBox && Math.round(dockCollapsedBox.height) === 36, dockCollapsedBox && Math.round(dockCollapsedBox.height));
  check('yig\u2018iqda 3D komponent unmount (canvas yo\u2018q)', (await page.locator('[data-testid=result-dock] canvas').count()) === 0);
  check('yig\u2018iqda data-collapsed=1', (await page.locator('[data-testid=result-dock]').getAttribute('data-collapsed')) === '1');
  await page.screenshot({ path: path.join(OUT_DIR, '93-02-dock-collapsed.png') });

  await dockToggle.click();
  await page.locator('[data-testid=result-dock] canvas').waitFor({ timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(300);
  const dockExpandedBox = await boxOf(page, '[data-testid=result-dock]');
  check('dok qayta ochildi (300) va 3D qaytdi', dockExpandedBox && Math.round(dockExpandedBox.height) === 300 && (await page.locator('[data-testid=result-dock] canvas').count()) === 1, dockExpandedBox && Math.round(dockExpandedBox.height));

  // ------------------------------------------------------------------ 5. dok drag chegaralari
  await dragBy(page, '[data-testid=result-dock] [role=separator]', 0, -500);
  let h = Math.round((await boxOf(page, '[data-testid=result-dock]')).height);
  check('dok drag yuqori chegara 640', h === 640, h);
  await dragBy(page, '[data-testid=result-dock] [role=separator]', 0, 900);
  h = Math.round((await boxOf(page, '[data-testid=result-dock]')).height);
  check('dok drag pastki chegara 120', h === 120, h);
  await dragBy(page, '[data-testid=result-dock] [role=separator]', 0, -180);
  h = Math.round((await boxOf(page, '[data-testid=result-dock]')).height);
  check('dok drag 300 ga qaytdi', h === 300, h);

  // ------------------------------------------------------------------ 6. Render tabi
  await page.locator('[data-testid=result-dock]').getByRole('tab', { name: /Render/i }).click();
  await page.waitForTimeout(800);
  const renderImg = page.locator('[data-testid=result-dock] img').first();
  const renderOk = (await renderImg.count()) > 0
    ? await renderImg.evaluate((el) => ({ src: el.getAttribute('src') || '', w: el.naturalWidth, h: el.naturalHeight }))
    : null;
  check('Render tabida render.png yuklandi', renderOk && renderOk.src.includes('/api/artifacts/file') && renderOk.w > 0, renderOk);
  await page.screenshot({ path: path.join(OUT_DIR, '93-03-dock-render.png') });
  await page.locator('[data-testid=result-dock]').getByRole('tab', { name: '3D', exact: true }).click();
  await page.locator('[data-testid=result-dock] canvas').waitFor({ timeout: 15000 }).catch(() => {});
  check('3D tabiga qaytish', (await page.locator('[data-testid=result-dock] canvas').count()) === 1);

  // ------------------------------------------------------------------ 7. terminal tabi + sessiya saqlanishi
  await page.getByRole('tab', { name: /Terminal/i }).click();
  await page.waitForTimeout(800);
  const xterm = page.locator('.xterm').first();
  const termVisible0 = await xterm.isVisible().catch(() => false);
  check('Terminal tabi: xterm ko\u2018rinadi', termVisible0);
  const textBefore = ((await xterm.innerText().catch(() => '')) || '').trim();
  await page.locator('[data-testid=right-panel]').getByRole('button', { name: /conduit list/i }).click().catch(() => {});
  await page.waitForTimeout(6000);
  const textAfterList = ((await xterm.innerText().catch(() => '')) || '').trim();
  check('terminal buyruqqa chiqish berdi (conduit list)', textAfterList.length > textBefore.length, { before: textBefore.length, after: textAfterList.length });

  await page.getByRole('tab', { name: /^Chat$/i }).click();
  await page.waitForTimeout(700);
  const termVisibleChat = await xterm.isVisible().catch(() => false);
  check('Chat tabida terminal yashirin', termVisibleChat === false);
  // Ctrl+` — terminalga qaytish
  await page.keyboard.press('Control+Backquote');
  await page.waitForTimeout(500);
  const tabAfterShortcut = await page.locator('[data-testid=right-panel]').getAttribute('data-tab');
  const termVisibleAfter = await xterm.isVisible().catch(() => false);
  check('Ctrl+` terminal tabiga o\u2018tkazadi', tabAfterShortcut === 'terminal' && termVisibleAfter, tabAfterShortcut);
  const textAfterReturn = ((await xterm.innerText().catch(() => '')) || '').trim();
  check('terminal matni saqlangan (WS uzilmagan)', textAfterReturn.includes(textAfterList.slice(0, 40)), { len: textAfterReturn.length });

  // ------------------------------------------------------------------ 8. Chat paneli ko'rinishi
  await page.getByRole('tab', { name: /^Chat$/i }).click();
  await page.waitForTimeout(700);
  const chatPanelText = await page.locator('[data-testid=right-panel]').innerText();
  check('ChatPanel: xabar va PASS holati ko\u2018rinadi', chatPanelText.includes('3D stul modelini yaratib render qil') && chatPanelText.includes('PASS'), chatPanelText.includes('PASS'));
  check('ChatPanel: target_agent ko\u2018rinadi', chatPanelText.includes('sculptor'));
  await page.screenshot({ path: path.join(OUT_DIR, '93-04-chat-tab.png') });

  // ------------------------------------------------------------------ 9. chat nomini UI orqali o'zgartirish
  const row = page.locator('[data-testid=chat-sidebar] div.group').filter({ hasText: PROBE_TITLE }).first();
  await row.hover();
  await row.getByRole('button', { name: /Nomini o/i }).click();
  // Tahrir rejimida sarlavha matni input ichida bo'ladi — inputni butun paneldan qidiramiz.
  const nameInput = page.locator('[data-testid=chat-sidebar] input[aria-label="Chat nomi"]');
  await nameInput.waitFor({ timeout: 5000 });
  await nameInput.fill('93-probe qayta nomlandi');
  await nameInput.press('Enter');
  await page.waitForTimeout(900);
  const renamedApi = await page.evaluate(async (id) => {
    const r = await fetch('/api/chats/' + id);
    return (await r.json()).title;
  }, seeded.chatId);
  check('UI orqali nom o\u2018zgartirish PATCH bo\u2018ldi', renamedApi === '93-probe qayta nomlandi', renamedApi);

  // ------------------------------------------------------------------ 10. "+ Yangi chat" va o'chirish
  const countChats = async () => page.evaluate(async () => ((await (await fetch('/api/chats')).json()).chats || []).length);
  const beforeNew = await countChats();
  await page.locator('[data-testid=chat-sidebar]').getByRole('button', { name: /Yangi chat/i }).first().click();
  await page.waitForTimeout(900);
  const afterNew = await countChats();
  check('"+ Yangi chat" chat yaratadi', afterNew === beforeNew + 1, { before: beforeNew, after: afterNew });

  // Bo'sh chatni o'chiramiz (hover -> trash -> tasdiqlash)
  const emptyRow = page.locator('[data-testid=chat-sidebar] div.group').filter({ hasText: 'Nomsiz chat' }).first();
  await emptyRow.hover();
  await emptyRow.getByRole('button', { name: /^O\u2018chirish$/ }).first().click();
  await page.waitForTimeout(200);
  await emptyRow.getByRole('button', { name: /tasdiqlash/i }).click();
  await page.waitForTimeout(900);
  const afterDelete = await countChats();
  check('chatni o\u2018chirish ishlaydi', afterDelete === beforeNew, { before: beforeNew, after: afterDelete });

  // ------------------------------------------------------------------ 11. chap ustun: yig'ish + reload + drag
  await page.locator('[data-testid=chat-sidebar]').getByRole('button', { name: /Panelni yig/i }).click();
  await page.waitForTimeout(400);
  let sb = await boxOf(page, '[data-testid=chat-sidebar]');
  check('chap ustun yig\u2018ilganda 56px', sb && Math.round(sb.width) === 56, sb && Math.round(sb.width));
  check('yig\u2018iq rejimda faqat ikonkalar (yangi chat tugmasi bor)', (await page.locator('[data-testid=chat-sidebar]').getByRole('button', { name: /Yangi chat/i }).count()) > 0);
  await page.screenshot({ path: path.join(OUT_DIR, '93-05-sidebar-collapsed.png') });

  await page.reload({ waitUntil: 'load' });
  await page.waitForTimeout(2200);
  await skipModal();
  sb = await boxOf(page, '[data-testid=chat-sidebar]');
  check('yig\u2018ilgan holat reloaddan keyin saqlanadi (56)', sb && Math.round(sb.width) === 56, sb && Math.round(sb.width));

  await page.locator('[data-testid=chat-sidebar]').getByRole('button', { name: /Chatlar panelini ochish/i }).click();
  await page.waitForTimeout(400);
  sb = await boxOf(page, '[data-testid=chat-sidebar]');
  check('yig\u2018ilgan panel qayta ochiladi (232)', sb && Math.round(sb.width) === 232, sb && Math.round(sb.width));

  await dragBy(page, '[data-testid=chat-sidebar] [role=separator]', 200, 0);
  sb = await boxOf(page, '[data-testid=chat-sidebar]');
  check('chap ustun drag 360 chegarasi', sb && Math.round(sb.width) === 360, sb && Math.round(sb.width));
  await dragBy(page, '[data-testid=chat-sidebar] [role=separator]', -100, 0);
  sb = await boxOf(page, '[data-testid=chat-sidebar]');
  check('chap ustun drag 260', sb && Math.round(sb.width) === 260, sb && Math.round(sb.width));
  await dragBy(page, '[data-testid=chat-sidebar] [role=separator]', -400, 0);
  sb = await boxOf(page, '[data-testid=chat-sidebar]');
  check('chap ustun drag 56 ga tushadi (yig\u2018iladi)', sb && Math.round(sb.width) === 56, sb && Math.round(sb.width));
  await page.locator('[data-testid=chat-sidebar]').getByRole('button', { name: /Chatlar panelini ochish/i }).click();
  await page.waitForTimeout(300);

  // ------------------------------------------------------------------ 12. o'ng panel drag
  await dragBy(page, '[data-testid=right-panel] [role=separator]', -120, 0);
  let rb = await boxOf(page, '[data-testid=right-panel]');
  check('o\u2018ng panel drag +120 = 540', rb && Math.round(rb.width) === 540, rb && Math.round(rb.width));
  await dragBy(page, '[data-testid=right-panel] [role=separator]', 900, 0);
  rb = await boxOf(page, '[data-testid=right-panel]');
  check('o\u2018ng panel pastki chegara 300', rb && Math.round(rb.width) === 300, rb && Math.round(rb.width));
  await dragBy(page, '[data-testid=right-panel] [role=separator]', -800, 0);
  rb = await boxOf(page, '[data-testid=right-panel]');
  check('o\u2018ng panel yuqori chegara 720', rb && Math.round(rb.width) === 720, rb && Math.round(rb.width));
  await dragBy(page, '[data-testid=right-panel] [role=separator]', 300, 0);
  rb = await boxOf(page, '[data-testid=right-panel]');
  check('o\u2018ng panel 420 ga qaytdi', rb && Math.round(rb.width) === 420, rb && Math.round(rb.width));

  // ------------------------------------------------------------------ 13. chat -> vazifa -> task_id (UI orqali)
  await page.getByRole('tab', { name: /^Chat$/i }).click();
  await page.waitForTimeout(500);
  const chatTextBefore = await page.locator('[data-testid=right-panel]').innerText();
  const textarea = page.locator('textarea[aria-label="Xabar"]');
  await textarea.fill('93 probe: qisqa sinov vazifasi');
  await textarea.press('Enter');
  let sentTaskId = null;
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    await page.waitForTimeout(1000);
    sentTaskId = await page.evaluate(async (id) => {
      const r = await fetch('/api/chats/' + id);
      if (!r.ok) return null;
      const d = await r.json();
      const withTask = (d.messages || []).filter((m) => m.task_id);
      const last = withTask[withTask.length - 1];
      return last && last.content.includes('93 probe') ? last.task_id : null;
    }, seeded.chatId);
    if (sentTaskId) break;
  }
  check('UI xabari vazifa yaratdi va task_id xabarga yozildi', Boolean(sentTaskId), sentTaskId);
  const chatTextAfter = await page.locator('[data-testid=right-panel]').innerText();
  check('ChatPanel yangi xabarni ko\u2018rsatdi', chatTextAfter.length > chatTextBefore.length && chatTextAfter.includes('93 probe: qisqa sinov vazifasi'));
  if (sentTaskId) {
    await page.evaluate(() => fetch('/api/kill-all', { method: 'POST' }).catch(() => null));
    await page.waitForTimeout(400);
  }

  // ------------------------------------------------------------------ 14. 1280x720 skrinshotlar
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.waitForTimeout(900);
  const viewportState = await page.evaluate(() => ({
    innerWidth: window.innerWidth,
    docScroll: document.documentElement.scrollWidth,
    bodyScroll: document.body.scrollWidth,
  }));
  check('1280x720: gorizontal overflow yo\u2018q', viewportState.docScroll <= viewportState.innerWidth + 1 && viewportState.bodyScroll <= viewportState.innerWidth + 1, viewportState);

  // 3D ochiq (dok 300)
  await page.screenshot({ path: path.join(OUT_DIR, '93-06-1280-3d-open.png') });
  // 3D yig'iq
  await page.locator('[data-testid=result-dock] button[aria-expanded]').first().click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(OUT_DIR, '93-07-1280-3d-collapsed.png') });
  await page.locator('[data-testid=result-dock] button[aria-expanded]').first().click();
  await page.waitForTimeout(400);
  // Terminal tabi
  await page.getByRole('tab', { name: /Terminal/i }).click();
  await page.waitForTimeout(700);
  await page.screenshot({ path: path.join(OUT_DIR, '93-08-1280-terminal.png') });
  // Chat tabi
  await page.getByRole('tab', { name: /^Chat$/i }).click();
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(OUT_DIR, '93-09-1280-chat.png') });
  // Chap ustun yig'ilgan
  await page.locator('[data-testid=chat-sidebar]').getByRole('button', { name: /Panelni yig/i }).click();
  await page.waitForTimeout(400);
  const sb1280 = await boxOf(page, '[data-testid=chat-sidebar]');
  check('1280x720: chap ustun yig\u2018iq 56', sb1280 && Math.round(sb1280.width) === 56, sb1280 && Math.round(sb1280.width));
  await page.screenshot({ path: path.join(OUT_DIR, '93-10-1280-sidebar-collapsed.png') });

  check('pageerror yo\u2018q', pageErrors.length === 0, pageErrors);

  const failed = checks.filter((c) => !c.ok);
  const summary = { total: checks.length, failed: failed.length, checks, errors: pageErrors, seeded };
  fs.writeFileSync(path.join(OUT_DIR, 'layout_v2_result.json'), JSON.stringify(summary, null, 2), 'utf-8');
  console.log(`\nSUMMARY: ${checks.length - failed.length}/${checks.length} passed`);
  if (failed.length) console.log('FAILED: ' + failed.map((f) => f.name).join(' | '));

  await browser.close();
  if (failed.length && STRICT) process.exit(1);
})().catch((e) => {
  console.error('FATAL', e);
  process.exit(1);
});
