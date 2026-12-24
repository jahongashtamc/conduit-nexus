/**
 * 96.4: ChatPanel "Video yuklash" jonli tekshiruvi.
 *
 * Ishlatish: cd backend && node ui_chat_upload_probe.js
 * STRICT=1 -> birorta tekshiruv yiqilsa exit 1.
 *
 * Tekshiradi:
 *  - ChatPanel'da "Video yuklash" tugmasi va yashirin file input bor;
 *  - fayl haqiqiy UI orqali `/api/inputs` ga yuklanadi, chip nom/hajm ko'rsatadi;
 *  - bo'sh draft default prompt bilan to'ldiriladi;
 *  - olib tashlash chip'ni yashiradi;
 *  - Send xabarni `Kirish fayli: <abs path>` bilan yuboradi, vazifa prompti ham
 *    shu yo'lni oladi, fayl `workspaces/_inputs/` da yotadi;
 *  - 1280 enida chip bilan gorizontal overflow yo'q;
 *  - oxirida probe chat'i va yuklangan nusxalar tozalanadi.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const BASE = process.env.CONDUIT_UI || 'http://127.0.0.1:3000/';
const STRICT = process.env.STRICT === '1';
const OUT_DIR = path.join(__dirname, '..', 'workspaces', 'ui_sections_probe');
const INPUTS_DIR = path.join(__dirname, '..', 'workspaces', '_inputs');
const CLIP = path.join(INPUTS_DIR, '_accept_clip.mp4');
const PROBE_TITLE = '96-probe video yuklash';

const checks = [];
function check(name, ok, detail) {
  checks.push({ name, ok: Boolean(ok), detail: detail === undefined ? '' : detail });
  console.log(`${ok ? 'OK  ' : 'FAIL'} ${name}${detail !== undefined ? ' :: ' + JSON.stringify(detail) : ''}`);
}

function ensureClip() {
  fs.mkdirSync(INPUTS_DIR, { recursive: true });
  if (fs.existsSync(CLIP) && fs.statSync(CLIP).size > 1000) return CLIP;
  const local = path.join(INPUTS_DIR, 'accept_clip.mp4');
  if (fs.existsSync(local) && fs.statSync(local).size > 1000) {
    fs.copyFileSync(local, CLIP);
    return CLIP;
  }
  let ffmpegOk = false;
  try {
    const result = spawnSync(
      'ffmpeg',
      ['-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=640x360:rate=24', '-t', '2', '-pix_fmt', 'yuv420p', CLIP],
      { encoding: 'utf8' }
    );
    ffmpegOk = result.status === 0 && fs.existsSync(CLIP) && fs.statSync(CLIP).size > 1000;
  } catch {}
  if (!ffmpegOk) {
    // CI runnerda ffmpeg bo'lmasa: minimal legaMP4 (ftyp + mdat) — yuklash probesiga yetarli.
    fs.writeFileSync(
      CLIP,
      Buffer.from([
        0x00, 0x00, 0x00, 0x18, 0x66, 0x74, 0x79, 0x70, 0x69, 0x73, 0x6f, 0x6d, 0x00, 0x00, 0x00, 0x00,
        0x69, 0x73, 0x6f, 0x6d, 0x69, 0x73, 0x6f, 0x31,
        0x00, 0x00, 0x00, 0x08, 0x6d, 0x64, 0x61, 0x74,
      ])
    );
  }
  return CLIP;
}

async function listInputNames(page) {
  return page.evaluate(async () => {
    const res = await fetch('/api/inputs');
    const data = await res.json().catch(() => ({}));
    return (data.inputs || []).map((item) => item.name);
  });
}

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const clip = ensureClip();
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

  await page.goto(BASE, { waitUntil: 'load' });
  await page.waitForTimeout(2000);
  await skipModal();

  // ------------------------------------------------------------------ 1. seed: toza probe chat
  const seeded = await page.evaluate(async (title) => {
    const req = async (url, opts) => {
      const res = await fetch(url, opts);
      return { ok: res.ok, status: res.status, body: await res.json().catch(() => null) };
    };
    const json = { 'Content-Type': 'application/json' };
    const list = await req('/api/chats');
    for (const c of list.body?.chats || []) {
      if (String(c.title || '').startsWith('96-probe')) {
        await fetch('/api/chats/' + c.id, { method: 'DELETE' });
      }
    }
    const created = await req('/api/chats', {
      method: 'POST',
      headers: json,
      body: JSON.stringify({ engine: 'opencode', title }),
    });
    const renamed = await req(`/api/chats/${created.body.id}`, {
      method: 'PATCH',
      headers: json,
      body: JSON.stringify({ title }),
    });
    const inputs = await req('/api/inputs');
    return {
      chatId: created.body?.id,
      title: renamed.body?.title,
      inputsBefore: (inputs.body?.inputs || []).map((item) => item.name),
    };
  }, PROBE_TITLE);
  check('seed: probe chat yaratildi', Boolean(seeded.chatId) && seeded.title === PROBE_TITLE, { chatId: seeded.chatId, title: seeded.title });

  // ------------------------------------------------------------------ 2. reload -> Chat tab
  await page.reload({ waitUntil: 'load' });
  await page.waitForTimeout(2500);
  await skipModal();
  await page.getByRole('tab', { name: /^Chat$/i }).click();
  await page.waitForTimeout(700);

  const uploadBtn = page.locator('[data-testid=chat-upload]');
  const uploadAria = (await uploadBtn.getAttribute('aria-label')) || '';
  check('ChatPanel: "Video yuklash" tugmasi bor', (await uploadBtn.count()) === 1 && /video/i.test(uploadAria), uploadAria);

  const fileInput = page.locator('[data-testid=chat-upload-input]');
  const acceptAttr = (await fileInput.getAttribute('accept')) || '';
  check(
    'file input: video/audio/rasm/3D turlari',
    acceptAttr.includes('video/*') && acceptAttr.includes('audio/*') && acceptAttr.includes('image/*') && acceptAttr.includes('.glb') && acceptAttr.includes('.fbx'),
    acceptAttr
  );

  const textarea = page.locator('[data-testid=chat-input]');
  check('toza chat: draft bo\'sh', (await textarea.inputValue()).trim() === '');

  // ------------------------------------------------------------------ 3. yuklash #1 + chip + default prompt
  await fileInput.setInputFiles(clip);
  const chip = page.locator('[data-testid=chat-attachment]');
  await chip.waitFor({ timeout: 25000 });
  const chipText1 = ((await chip.innerText()) || '').replace(/\s+/g, ' ').trim();
  const names1 = await listInputNames(page);
  const fresh1 = names1.filter((name) => !seeded.inputsBefore.includes(name));
  const uploaded1 = fresh1.find((name) => chipText1.includes(name)) || fresh1[0] || '';
  check('yuklash: chip fayl nomini ko\'rsatadi', Boolean(uploaded1) && chipText1.includes(uploaded1), chipText1);
  check('yuklash: chip hajmni KB ko\'rsatadi', /\d+\s*KB/.test(chipText1), chipText1);
  check('yuklash: fayl _inputs da paydo bo\'ldi', fresh1.length === 1 && fs.existsSync(path.join(INPUTS_DIR, uploaded1)), fresh1);

  const draft1 = await textarea.inputValue();
  check(
    'bo\'sh draft default prompt bilan to\'ldi',
    draft1.startsWith('Yuklangan klipdan qisqa montaj qil: ') && draft1.includes(uploaded1),
    draft1
  );

  // ------------------------------------------------------------------ 4. 1280 enida chip bilan overflow
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.waitForTimeout(500);
  const narrow = await page.evaluate(() => ({
    w: window.innerWidth,
    doc: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  check(
    '1280x720 chip bilan: gorizontal overflow yo\'q',
    narrow.doc <= narrow.w + 1 && narrow.body <= narrow.w + 1,
    narrow
  );
  await page.screenshot({ path: path.join(OUT_DIR, '96-01-1280-chip.png') });
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.waitForTimeout(500);

  // ------------------------------------------------------------------ 5. olib tashlash -> chip yo'qoladi
  await page.locator('[data-testid=chat-attachment-remove]').click();
  await page.waitForTimeout(300);
  check('olib tashlash: chip yo\'qoldi', (await chip.count()) === 0);

  // ------------------------------------------------------------------ 6. yuklash #2 (draft tozalangan)
  await textarea.fill('');
  await fileInput.setInputFiles(clip);
  await chip.waitFor({ timeout: 25000 });
  const chipText2 = ((await chip.innerText()) || '').replace(/\s+/g, ' ').trim();
  const names2 = await listInputNames(page);
  const fresh2 = names2.filter((name) => !seeded.inputsBefore.includes(name) && name !== uploaded1);
  const uploaded2 = fresh2.find((name) => chipText2.includes(name)) || fresh2[0] || '';
  check('qayta yuklash: yangi nusxa nomi (unique)', Boolean(uploaded2) && uploaded2 !== uploaded1 && chipText2.includes(uploaded2), { uploaded1, uploaded2, chipText2 });

  const draft2 = await textarea.inputValue();
  check(
    'qayta yuklash: default prompt yangi nom bilan',
    draft2.startsWith('Yuklangan klipdan qisqa montaj qil: ') && draft2.includes(uploaded2),
    draft2
  );

  const sendBtn = page.locator('[data-testid=chat-send]');
  check('Send tugmasi faol', await sendBtn.isEnabled());

  // ------------------------------------------------------------------ 7. yuborish -> xabar + vazifa prompti
  await sendBtn.click();
  await page.waitForFunction(
    () => {
      const panel = document.querySelector('[data-testid=right-panel]');
      return Boolean(panel && panel.innerText.includes('Kirish fayli: '));
    },
    null,
    { timeout: 40000 }
  );

  // Xabar darhol qo'shiladi, task_id esa /api/tasks javobidan keyin PATCH bo'ladi.
  // Shuning uchun xabar task_id va vazifa prompti paydo bo'lguncha API'dan poll qilamiz.
  const readVerified = () => page.evaluate(async (chatId) => {
    const chat = await (await fetch('/api/chats/' + chatId)).json().catch(() => ({}));
    const msg = (chat.messages || []).find((m) => String(m.content || '').includes('Kirish fayli: '));
    if (!msg) return { found: false };
    const tail = String(msg.content).split('Kirish fayli: ')[1] || '';
    const filePath = tail.split('\n')[0].trim();
    let task = null;
    if (msg.task_id) {
      const detail = await (await fetch('/api/tasks/' + msg.task_id)).json().catch(() => ({}));
      task = detail.task || null;
    }
    return {
      found: true,
      content: msg.content,
      path: filePath,
      taskId: msg.task_id || null,
      prompt: task ? task.prompt : null,
      agent: task ? task.target_agent : null,
      status: task ? task.status : null,
    };
  }, seeded.chatId);

  let verified = await readVerified();
  const verifyUntil = Date.now() + 60000;
  while ((!verified.taskId || !verified.prompt) && Date.now() < verifyUntil) {
    await page.waitForTimeout(500);
    verified = await readVerified();
  }

  check('xabar: chat xabarida `Kirish fayli:` yo\'li bor', verified.found && verified.path.endsWith(uploaded2), verified.path || '');
  check('xabar: yo\'l absolyut va `_inputs` ichida', Boolean(verified.path) && path.isAbsolute(verified.path) && verified.path.toLowerCase().includes('_inputs'), verified.path || '');
  check('vazifa: xabarga task_id biriktirildi', Boolean(verified.taskId), verified.taskId);
  check(
    'vazifa: prompt `Kirish fayli: <path>` bilan',
    Boolean(verified.prompt) && String(verified.prompt).includes('Kirish fayli: ' + verified.path),
    verified.prompt || ''
  );
  check('fayl: diskda mavjud va hajmi klip bilan bir xil', fs.existsSync(verified.path) && fs.statSync(verified.path).size === fs.statSync(clip).size, verified.path || '');

  const afterSend = await page.evaluate(() => {
    const chipEl = document.querySelector('[data-testid=chat-attachment]');
    const inputEl = document.querySelector('[data-testid=chat-input]');
    const panel = document.querySelector('[data-testid=right-panel]');
    return {
      chipGone: !chipEl,
      draft: inputEl ? inputEl.value : null,
      panelHasPath: Boolean(panel && panel.innerText.includes('Kirish fayli: ')),
    };
  });
  check('yuborilgach: chip yo\'q, draft toza, xabar panelda', afterSend.chipGone && afterSend.draft === '' && afterSend.panelHasPath, afterSend);
  await page.screenshot({ path: path.join(OUT_DIR, '96-02-sent.png') });

  check('pageerror yo\'q', pageErrors.length === 0, pageErrors);

  // ------------------------------------------------------------------ 8. tozalash
  // Fon vazifasi kirish faylini o'qiyotgan bo'lishi mumkin (Windows'da unlink EBUSY):
  // avval vazifa yakunini kutamiz (yoki 90s), keyin o'chiramiz.
  if (verified && verified.taskId) {
    const finalStatuses = new Set(['PASS', 'FAIL', 'BLOCKED']);
    const taskUntil = Date.now() + 90000;
    while (Date.now() < taskUntil) {
      const status = await page.evaluate(async (taskId) => {
        const detail = await (await fetch('/api/tasks/' + taskId)).json().catch(() => ({}));
        return detail.task ? String(detail.task.status || '') : '';
      }, verified.taskId);
      if (finalStatuses.has(status.toUpperCase())) break;
      await page.waitForTimeout(1000);
    }
  }

  const deleted = await page.evaluate(async (chatId) => {
    const res = await fetch('/api/chats/' + chatId, { method: 'DELETE' });
    return res.ok;
  }, seeded.chatId);
  check('tozalash: probe chat o\'chirildi', deleted);

  const uploadedNames = [uploaded1, uploaded2].filter(Boolean);
  let removed = 0;
  for (const name of uploadedNames) {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      try {
        const target = path.join(INPUTS_DIR, name);
        if (fs.existsSync(target)) {
          fs.unlinkSync(target);
          removed += 1;
        }
        break;
      } catch (e) {
        if (attempt === 4) console.log('unlink xatosi: ' + name + ' :: ' + e.message);
        await new Promise((resolve) => setTimeout(resolve, 400));
      }
    }
  }
  check('tozalash: yuklangan nusxalar o\'chirildi', removed === uploadedNames.length, { removed, uploadedNames });

  const failed = checks.filter((c) => !c.ok);
  const summary = { total: checks.length, failed: failed.length, checks, errors: pageErrors, chatId: seeded.chatId, uploaded: uploadedNames };
  fs.writeFileSync(path.join(OUT_DIR, 'chat_upload_result.json'), JSON.stringify(summary, null, 2), 'utf-8');
  console.log(`\nSUMMARY: ${checks.length - failed.length}/${checks.length} passed`);
  if (failed.length) console.log('FAILED: ' + failed.map((f) => f.name).join(' | '));

  await browser.close();
  if (failed.length && STRICT) process.exit(1);
})().catch((e) => {
  console.error('FATAL', e);
  process.exit(1);
});
