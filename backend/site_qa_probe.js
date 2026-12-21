/* Flagship v2 sayt QA probi (Playwright + real pixels).
 *
 * Ishlatish:
 *   node site_qa_probe.js --url http://127.0.0.1:PORT/index.html --out evidence_dir
 *        [--flows flows.json]
 *
 * Tekshiradi (1440x900, 768x1024, 390x844):
 *  - console / page / network xatolari (favicon.ico dan tashqari)
 *  - gorizontal overflow va o'ng chetga chiqib ketgan interaktiv elementlar
 *  - rasmlar: complete && naturalWidth >= 400, takroriy src yo'q
 *  - to'liq scroll passidan keyin opacity:0 da qolib ketgan reveal yo'q
 *  - kesilgan tugma/sarlavha matni (so'z o'rtasidan) va siqilgan tugmalar
 *  - WCAG kontrast (body >= 4.5, display >= 3.0)
 *  - WebGL canvas: aktiv piksellar > 2000, kadrlar orasidagi delta,
 *    chetga kesilish (edge clipping) evristikasi
 *  - ekran rasmlari: desktop_hero/mid/3d, tablet_hero, mobile_hero
 *  - ixtiyoriy `--flows`: real klik stsenariylari
 *
 * Chiqish: stdout oxirgi qatorida bitta JSON; muvaffaqiyatsizlikda exit 1.
 */
'use strict';

const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { chromium } = require('playwright');

function arg(name, fallback) {
  const index = process.argv.indexOf('--' + name);
  if (index === -1) return fallback;
  return process.argv[index + 1] || fallback;
}

function decodePng(dataUrl) {
  if (!dataUrl || dataUrl.indexOf('data:image/png;base64,') !== 0) return null;
  const buf = Buffer.from(dataUrl.slice('data:image/png;base64,'.length), 'base64');
  let pos = 8;
  let width = 0;
  let height = 0;
  let bitDepth = 0;
  let colorType = 0;
  const idat = [];
  while (pos + 8 <= buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString('ascii', pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (type === 'IHDR') {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      bitDepth = data[8];
      colorType = data[9];
    } else if (type === 'IDAT') {
      idat.push(data);
    } else if (type === 'IEND') {
      break;
    }
    pos += 12 + len;
  }
  if (bitDepth !== 8 || colorType !== 6 || !width || !height) return null;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const bpp = 4;
  const stride = width * bpp;
  const out = Buffer.alloc(width * height * bpp);
  let prev = Buffer.alloc(stride);
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)];
    const line = raw.subarray(y * (stride + 1) + 1, y * (stride + 1) + 1 + stride);
    const cur = Buffer.alloc(stride);
    for (let x = 0; x < stride; x++) {
      const a = x >= bpp ? cur[x - bpp] : 0;
      const b = prev[x];
      const c = x >= bpp ? prev[x - bpp] : 0;
      let val = line[x];
      if (filter === 1) val = (val + a) & 255;
      else if (filter === 2) val = (val + b) & 255;
      else if (filter === 3) val = (val + ((a + b) >> 1)) & 255;
      else if (filter === 4) {
        const p = a + b - c;
        const pa = Math.abs(p - a);
        const pb = Math.abs(p - b);
        const pc = Math.abs(p - c);
        const pr = pa <= pb && pa <= pc ? a : (pb <= pc ? b : c);
        val = (val + pr) & 255;
      }
      cur[x] = val;
    }
    cur.copy(out, y * stride);
    prev = cur;
  }
  return { width, height, rgba: out };
}

function analyseSnapshot(png) {
  if (!png) return { pixels: 0, active: 0, bbox: null, borderMass: 0 };
  const { width, height, rgba } = png;
  let active = 0;
  let minX = width;
  let minY = height;
  let maxX = -1;
  let maxY = -1;
  let border = 0;
  const marginX = Math.max(2, Math.round(width * 0.015));
  const marginY = Math.max(2, Math.round(height * 0.015));
  for (let y = 0; y < height; y += 2) {
    for (let x = 0; x < width; x += 2) {
      const alpha = rgba[(y * width + x) * 4 + 3];
      if (alpha > 24) {
        active++;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        if (x < marginX || x > width - marginX || y < marginY || y > height - marginY) border++;
      }
    }
  }
  return {
    pixels: Math.ceil(width / 2) * Math.ceil(height / 2),
    active,
    bbox: active ? { x: minX, y: minY, w: maxX - minX, h: maxY - minY } : null,
    borderMass: active ? border / active : 0,
  };
}

function diffSnapshots(first, second) {
  if (!first || !second || first.rgba.length !== second.rgba.length) return { changed: 0, delta: false };
  const a = first.rgba;
  const b = second.rgba;
  let changed = 0;
  for (let i = 0; i < a.length; i += 16) { // har 4-pikselda bir marta tekshiramiz
    if (Math.abs(a[i] - b[i]) > 8 || Math.abs(a[i + 1] - b[i + 1]) > 8 ||
        Math.abs(a[i + 2] - b[i + 2]) > 8 || Math.abs(a[i + 3] - b[i + 3]) > 16) {
      changed++;
    }
  }
  return { changed, delta: changed > 20 };
}

async function scrollPass(page) {
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const total = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
    const step = Math.max(240, Math.round(window.innerHeight * 0.55));
    for (let y = 0; y <= total; y += step) {
      window.scrollTo(0, y);
      await sleep(110);
    }
    window.scrollTo(0, total);
    await sleep(600);
    window.scrollTo(0, 0);
    await sleep(200);
  });
}

async function collectLayout(page) {
  return page.evaluate(() => {
    const parse = (value) => {
      const match = String(value || '').match(/rgba?\(([^)]+)\)/);
      if (!match) return null;
      const parts = match[1].split(',').map((part) => parseFloat(part));
      return { r: parts[0], g: parts[1], b: parts[2], a: parts.length > 3 ? parts[3] : 1 };
    };
    const lum = (rgb) => {
      const channel = (value) => {
        const v = value / 255;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
      };
      return 0.2126 * channel(rgb.r) + 0.7152 * channel(rgb.g) + 0.0722 * channel(rgb.b);
    };
    const ratio = (a, b) => {
      const la = lum(a);
      const lb = lum(b);
      return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
    };
    const composite = (fg, bg) => ({
      r: Math.round(fg.r * fg.a + bg.r * (1 - fg.a)),
      g: Math.round(fg.g * fg.a + bg.g * (1 - fg.a)),
      b: Math.round(fg.b * fg.a + bg.b * (1 - fg.a)),
      a: 1,
    });
    const effectiveBg = (element) => {
      let node = element;
      let stack = [];
      while (node && node.nodeType === 1) {
        const bg = parse(getComputedStyle(node).backgroundColor);
        if (bg && bg.a > 0.01) stack.push(bg);
        if (stack.length && stack[stack.length - 1].a >= 0.99) break;
        node = node.parentElement;
      }
      if (!stack.length) return null;
      let color = { r: 255, g: 255, b: 255, a: 1 };
      for (let i = stack.length - 1; i >= 0; i--) color = composite(stack[i], color);
      return stack[stack.length - 1].a >= 0.6 ? color : null;
    };
    const visible = (element) => {
      const style = getComputedStyle(element);
      if (style.display === 'none' || style.visibility === 'hidden') return false;
      if (parseFloat(style.opacity || '1') < 0.05) return false;
      const rect = element.getBoundingClientRect();
      return rect.width > 1 && rect.height > 1;
    };
    const vw = window.innerWidth;
    const vh = window.innerHeight;

    // 1. Rasmlar
    const images = Array.from(document.querySelectorAll('img')).map((img) => ({
      src: img.getAttribute('src') || '',
      complete: img.complete,
      naturalWidth: img.naturalWidth,
      naturalHeight: img.naturalHeight,
      display: getComputedStyle(img).display,
      rendered: img.offsetParent !== null,
    }));
    const srcs = images.map((img) => img.src);
    const duplicateSrc = Array.from(new Set(srcs.filter((src, i) => srcs.indexOf(src) !== i)));
    const brokenImages = images
      .filter((img) => img.rendered && (!img.complete || img.naturalWidth < 400))
      .map((img) => img.src);

    // 2. Overflow
    const overflow = Math.max(
      document.documentElement.scrollWidth - document.documentElement.clientWidth,
      document.body.scrollWidth - document.body.clientWidth
    );

    // 3. Kesilgan / chiqib ketgan interaktiv elementlar
    const clipped = [];
    document.querySelectorAll('a, button, input, select, textarea').forEach((el) => {
      if (!visible(el)) return;
      const rect = el.getBoundingClientRect();
      if (rect.right > vw + 1.5 || rect.left < -1.5) {
        clipped.push({ tag: el.tagName.toLowerCase(), text: (el.textContent || '').trim().slice(0, 40), left: Math.round(rect.left), right: Math.round(rect.right) });
      }
    });

    // 4. Kesilgan matn (so'z o'rtasidan) va siqilgan tugmalar
    const truncated = [];
    const squeezed = [];
    const checkText = (el) => {
      if (!visible(el)) return;
      const text = (el.textContent || '').replace(/\s+/g, ' ').trim();
      if (!text || text.length < 3) return;
      const last = text.split(' ')[text.length ? text.split(' ').length - 1 : 0];
      if (last && last.length === 1 && /[A-Za-zÀ-ÿА-Яа-я]/.test(last)) {
        truncated.push({ tag: el.tagName.toLowerCase(), text: text.slice(0, 70) });
      }
    };
    document.querySelectorAll('h1, h2, h3, a.btn, button.btn, .btn, .plan strong').forEach((el) => {
      checkText(el);
      if (el.classList.contains('btn') && visible(el)) {
        if (el.scrollWidth > el.clientWidth + 4) squeezed.push((el.textContent || '').trim().slice(0, 50));
      }
    });

    // 5. Reveal opacity: 0 da qolib ketmaganmi
    const stuck = [];
    document.querySelectorAll('.reveal, [data-reveal]').forEach((el) => {
      const style = getComputedStyle(el);
      if (parseFloat(style.opacity || '1') < 0.05) {
        stuck.push({ tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 60) });
      }
    });

    // 6. Kontrast
    const contrastFails = [];
    const contrastChecked = { count: 0 };
    const textEls = document.querySelectorAll('h1, h2, h3, p, li, a, button, span, strong, summary, dd, dt, label, figcaption');
    const seen = new Set();
    textEls.forEach((el) => {
      if (seen.has(el) || !visible(el)) return;
      // Faqat bevosita matn tugunlari bor elementlar
      const ownText = Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ').trim();
      if (ownText.length < 2) return;
      if (el.closest('.motion-toggle') || el.closest('.nav-links')) return;
      const rect = el.getBoundingClientRect();
      if (rect.bottom < 0 || rect.top > document.documentElement.scrollHeight) return;
      const style = getComputedStyle(el);
      const fg = parse(style.color);
      const bg = effectiveBg(el);
      if (!fg || !bg || fg.a < 0.5) return;
      seen.add(el);
      contrastChecked.count++;
      const merged = fg.a < 1 ? composite(fg, bg) : fg;
      const value = ratio(merged, bg);
      const size = parseFloat(style.fontSize || '14');
      const bold = parseInt(style.fontWeight || '400', 10) >= 700;
      const display = /^H[1-3]$/.test(el.tagName) || size >= 24 || (size >= 18.66 && bold);
      const need = display ? 3.0 : 4.5;
      if (value + 0.04 < need) {
        contrastFails.push({
          tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 40),
          text: ownText.slice(0, 40), ratio: Math.round(value * 100) / 100, need,
        });
      }
    });

    return {
      images: { count: images.length, broken: brokenImages, duplicates: duplicateSrc },
      overflow,
      clipped: clipped.slice(0, 8),
      truncated: truncated.slice(0, 8),
      squeezed: squeezed.slice(0, 6),
      stuckReveal: stuck.slice(0, 8),
      contrast: { checked: contrastChecked.count, fails: contrastFails.slice(0, 10) },
      viewport: { width: vw, height: vh, scrollHeight: document.documentElement.scrollHeight },
    };
  });
}

async function canvasSnapshot(page) {
  return page.evaluate(() => {
    const canvas = document.querySelector('canvas.scene3d');
    if (!canvas) return null;
    let url = '';
    try { url = canvas.toDataURL('image/png'); } catch (err) { return { error: String(err) }; }
    const rect = canvas.getBoundingClientRect();
    return {
      url,
      width: canvas.width,
      height: canvas.height,
      rect: { x: rect.x, y: rect.y, w: rect.width, h: rect.height },
      three: canvas.dataset.three || '',
      scene: canvas.dataset.scene3d || '',
      sceneActive: canvas.dataset.sceneActive || '',
      variant: canvas.dataset.variant || '',
      frames: parseInt(canvas.dataset.frames || '0', 10),
      paused: canvas.dataset.paused || '',
      sceneError: canvas.dataset.sceneError || '',
      off: canvas.classList.contains('scene-off'),
    };
  });
}

async function checkThree(page, viewport, outDir, shotFns) {
  const result = { present: false, ok: true, issues: [] };
  await page.waitForTimeout(500);
  const first = await canvasSnapshot(page);
  if (!first) return result;
  result.present = true;
  if (first.error) {
    result.ok = false;
    result.issues.push('canvas toDataURL xato: ' + first.error);
    return result;
  }
  result.meta = {
    scene: first.scene, sceneActive: first.sceneActive, variant: first.variant,
    width: first.width, height: first.height, rect: first.rect,
  };
  if (first.sceneError) { result.ok = false; result.issues.push('sahna xatosi: ' + first.sceneError); }
  if (first.off || first.rect.w < 10 || first.rect.h < 10) {
    result.ok = false;
    result.issues.push('canvas yashirin yoki o\'lchami 0');
  }
  // Aktiv piksellar va kadrlar (harakatsiz bo'lsa ham birinchi kadr).
  await page.mouse.move(Math.round(viewport.width * 0.5), Math.round(viewport.height * 0.5));
  await page.waitForTimeout(250);
  const snapA = await canvasSnapshot(page);
  await page.waitForTimeout(900);
  const snapB = await canvasSnapshot(page);
  const pngA = decodePng(snapA.url);
  const pngB = decodePng(snapB.url);
  const analysisA = analyseSnapshot(pngA);
  const delta = diffSnapshots(pngA, pngB);
  const framesA = snapA.frames;
  const framesB = snapB.frames;
  result.active_pixels = analysisA.active;
  result.frames = { a: framesA, b: framesB };
  result.animation = { changed_samples: delta.changed, delta: delta.delta || framesB > framesA };
  result.edge = {
    bbox: analysisA.bbox,
    border_mass: Math.round(analysisA.borderMass * 1000) / 1000,
    clipped: analysisA.borderMass > 0.22,
  };
  if (!(analysisA.active > 2000)) {
    result.ok = false;
    result.issues.push('WebGL aktiv piksellar juda kam: ' + analysisA.active);
  }
  if (!result.animation.delta) {
    result.ok = false;
    result.issues.push('WebGL kadrlar orasida harakat yo\'q');
  }
  if (result.edge.clipped) {
    result.ok = false;
    result.issues.push('3D sahna chetga kesilgan (border mass ' + result.edge.border_mass + ')');
  }
  if (first.sceneActive && first.sceneActive !== first.scene) {
    result.ok = false;
    result.issues.push('sahna nomi mos emas: ' + first.sceneActive + ' != ' + first.scene);
  }
  if (shotFns && outDir) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(350);
    await page.screenshot({ path: path.join(outDir, 'desktop_3d.png') });
  }
  result.paused_dataset = snapB.paused;
  return result;
}

async function runFlows(page, flows, baseResult) {
  const results = [];
  for (const flow of flows) {
    const record = { name: flow.name || 'flow', ok: true, steps: [], error: '' };
    try {
      await page.goto(flow.url || page.url(), { waitUntil: 'load', timeout: 30000 });
      await page.waitForTimeout(500);
      for (const step of flow.steps || []) {
        try {
          if (step.click) await page.locator(step.click).first().click({ timeout: 5000 });
          if (step.select) await page.locator(step.select).first().selectOption(step.value, { timeout: 5000 });
          if (step.fill) await page.locator(step.fill).first().fill(step.value, { timeout: 5000 });
          if (step.press) await page.keyboard.press(step.press);
          if (step.wait) await page.waitForTimeout(step.wait);
          if (step.expectVisible) {
            const visible = await page.locator(step.expectVisible).first().isVisible();
            if (!visible) throw new Error('ko\'rinmadi: ' + step.expectVisible);
          }
          if (step.expectHidden) {
            const visible = await page.locator(step.expectHidden).first().isVisible();
            if (visible) throw new Error('yopilmadi: ' + step.expectHidden);
          }
          if (step.expectText) {
            const text = (await page.locator(step.expectText.selector).first().innerText()).trim();
            if (text.indexOf(step.expectText.contains) === -1) {
              throw new Error('matn mos emas: "' + text.slice(0, 50) + '" ichida "' + step.expectText.contains + '" yo\'q');
            }
            record.steps.push('text:' + step.expectText.contains);
          }
          if (step.expectFilled) {
            const text = (await page.locator(step.expectFilled.selector).first().innerText()).trim();
            if (!text || text === '0' || text.indexOf('0 so') === 0) throw new Error('bo\'sh qiymat: ' + text);
          }
          if (step.expectNotText) {
            const value = await page.locator(step.expectNotText.selector).first().inputValue();
            if (value.indexOf(step.expectNotText.contains) !== -1) throw new Error('kutilmagan qiymat: ' + value);
          }
          record.steps.push('ok');
        } catch (err) {
          record.ok = false;
          record.error = String(err.message || err).slice(0, 160);
          break;
        }
      }
    } catch (err) {
      record.ok = false;
      record.error = String(err.message || err).slice(0, 160);
    }
    results.push(record);
  }
  return results;
}

(async () => {
  const url = arg('url', '');
  const outDir = arg('out', '');
  const flowsPath = arg('flows', '');
  if (!url) {
    console.log(JSON.stringify({ ok: false, error: '--url kerak' }));
    process.exit(2);
  }
  if (outDir) fs.mkdirSync(outDir, { recursive: true });
  const flows = flowsPath && fs.existsSync(flowsPath) ? JSON.parse(fs.readFileSync(flowsPath, 'utf8')) : [];

  const report = { ok: true, url, viewports: {}, three_d: null, flows: [], screenshots: [], issues: [] };
  let browser;
  try {
    browser = await chromium.launch();
  } catch (err) {
    console.log(JSON.stringify({ ok: false, skipped: true, reason: 'chromium ishga tushmadi: ' + String(err).slice(0, 200) }));
    process.exit(1);
  }
  const sizes = [
    { name: 'desktop', width: 1440, height: 900, shot: 'desktop_hero.png' },
    { name: 'tablet', width: 768, height: 1024, shot: 'tablet_hero.png' },
    { name: 'mobile', width: 390, height: 844, shot: 'mobile_hero.png' },
  ];
  const allIssues = [];
  try {
    for (const size of sizes) {
      const context = await browser.newContext({ viewport: { width: size.width, height: size.height }, deviceScaleFactor: 1 });
      const page = await context.newPage();
      const consoleErrors = [];
      const pageErrors = [];
      const networkFailures = [];
      page.on('console', (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text().slice(0, 200)); });
      page.on('pageerror', (err) => pageErrors.push(String(err).slice(0, 200)));
      page.on('requestfailed', (req) => {
        if (req.url().indexOf('favicon.ico') !== -1) return;
        networkFailures.push(req.url() + ' :: ' + (req.failure() ? req.failure().errorText : 'failed'));
      });
      page.on('response', (resp) => {
        if (resp.status() >= 400 && resp.url().indexOf('favicon.ico') === -1) {
          networkFailures.push(resp.status() + ' ' + resp.url());
        }
      });
      await page.goto(url, { waitUntil: 'load', timeout: 30000 });
      await page.waitForTimeout(700);
      if (outDir) await page.screenshot({ path: path.join(outDir, size.shot) });
      let three = null;
      if (size.name === 'desktop') {
        three = await checkThree(page, size, outDir, true);
        report.three_d = three;
        if (!three.ok) for (const issue of three.issues) allIssues.push('desktop/3d: ' + issue);
      }
      await scrollPass(page);
      // Reveal transition (600ms) tugashini kutamiz — aks holda tablet/mobile
      // da oxirgi bo'limlar hali opacity:0 bo'lib ko'rinadi.
      await page.waitForTimeout(700);
      if (size.name === 'desktop' && outDir) {
        await page.evaluate(() => window.scrollTo(0, Math.round(document.documentElement.scrollHeight * 0.45)));
        await page.waitForTimeout(500);
        await page.screenshot({ path: path.join(outDir, 'desktop_mid.png') });
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.waitForTimeout(250);
      }
      const layout = await collectLayout(page);
      const viewportIssues = [];
      if (consoleErrors.length) viewportIssues.push('console xatolari: ' + consoleErrors.length);
      if (pageErrors.length) viewportIssues.push('page xatolari: ' + pageErrors.length);
      if (networkFailures.length) viewportIssues.push('tarmoq xatolari: ' + networkFailures.length);
      if (layout.overflow > 1) viewportIssues.push('gorizontal overflow: ' + layout.overflow);
      if (layout.images.broken.length) viewportIssues.push('buzuq rasm: ' + layout.images.broken.join(', ').slice(0, 120));
      if (layout.images.duplicates.length) viewportIssues.push('takroriy rasm: ' + layout.images.duplicates.join(', ').slice(0, 120));
      if (layout.clipped.length) viewportIssues.push('chetga chiqqan interaktiv: ' + layout.clipped.length);
      if (layout.truncated.length) viewportIssues.push('kesilgan matn: ' + layout.truncated.map((t) => t.text).join(' | ').slice(0, 120));
      if (layout.squeezed.length) viewportIssues.push('siqilgan tugma: ' + layout.squeezed.join(' | ').slice(0, 120));
      if (layout.stuckReveal.length) viewportIssues.push('opacity:0 da qolgan reveal: ' + layout.stuckReveal.length);
      if (layout.contrast.fails.length) viewportIssues.push('kontrast xatolari: ' + layout.contrast.fails.length);
      report.viewports[size.name] = {
        size: size.width + 'x' + size.height,
        console_errors: consoleErrors,
        page_errors: pageErrors,
        network_failures: networkFailures,
        ...layout,
        three_d: three,
        issues: viewportIssues,
      };
      for (const issue of viewportIssues) allIssues.push(size.name + ': ' + issue);
      if (outDir) for (const file of [size.shot, ...(size.name === 'desktop' ? ['desktop_mid.png', 'desktop_3d.png'] : [])]) {
        const full = path.join(outDir, file);
        if (fs.existsSync(full) && report.screenshots.indexOf(full) === -1) report.screenshots.push(full);
      }
      if (size.name === 'desktop' && flows.length) {
        report.flows = await runFlows(page, flows, report);
        for (const flow of report.flows) if (!flow.ok) allIssues.push('flow ' + flow.name + ': ' + flow.error);
      }
      await context.close();
    }
  } catch (err) {
    allIssues.push('probe xatosi: ' + String(err && err.message || err).slice(0, 200));
  } finally {
    if (browser) await browser.close();
  }
  report.issues = allIssues;
  report.ok = allIssues.length === 0;
  console.log(JSON.stringify(report));
  process.exit(report.ok ? 0 : 1);
})();
