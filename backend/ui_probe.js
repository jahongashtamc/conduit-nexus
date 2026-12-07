const { chromium } = require("playwright");

// Tema hydration tekshiruvi: tema endi cookie'dan serverda qo'llanadi.
(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const phaseErrors = { dark: [], light: [] };
  let phase = "dark";
  page.on("pageerror", (e) => phaseErrors[phase].push("pageerror: " + e.message.split("\n")[0]));
  page.on("console", (m) => {
    if (m.type() === "error") phaseErrors[phase].push("console: " + m.text().slice(0, 160));
  });

  const state = () =>
    page.evaluate(() => ({
      dataTheme: document.documentElement.dataset.theme || null,
      cookie: (document.cookie.match(/(?:^|;\s*)conduit-theme=([^;]+)/) || [])[1] || null,
      bg: getComputedStyle(document.body).backgroundColor,
    }));

  await context.clearCookies();
  await page.goto("http://127.0.0.1:3000/", { waitUntil: "load" });
  await page.evaluate(() => localStorage.removeItem("conduit-theme"));
  await page.reload({ waitUntil: "load" });
  await page.waitForTimeout(2500);
  const darkState = await state();

  phase = "light";
  await context.addCookies([
    { name: "conduit-theme", value: "light", url: "http://127.0.0.1:3000/" },
  ]);
  await page.reload({ waitUntil: "load" });
  await page.waitForTimeout(2500);
  const lightState = await state();

  // Toggle bosilganda cookie ham yozilishi kerak
  const beforeToggle = await state();
  await page.getByTitle(/tema|theme/i).first().click();
  await page.waitForTimeout(600);
  const afterToggle = await state();

  console.log(
    JSON.stringify({ darkState, lightState, beforeToggle, afterToggle, phaseErrors }, null, 2)
  );
  await browser.close();
})().catch((e) => {
  console.error("FATAL", e.message);
  process.exit(1);
});
