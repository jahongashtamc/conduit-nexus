# Dizayn spec — Stomatologiya 24

> Conduit sayt generatori yaratdi. Manba: `"Stomatologiya 24" klinikasi uchun sayt: implantlar, pomba yanarliqlash, narxlar va aloqa, telefon +998 90 123 45 67`

## 1. Yo'nalish
- Soha: **Klinika** (`default`)
- Tuzilma varianti: **immersive** (bo'limlar tartibi)
- Aniq taklif (talabdan): **implantlar, pomba yanarliqlash**
- Uslub: zamonaviy, minimal, katta tipografiya, yumshoq soyalar
- Tarmoq: bitta sahifa (`index.html`), tashqi JS kutubxonasi yo'q

## 2. Rang tokenlari
| Token | Qiymat | CSS |
| --- | --- | --- |
| `bg` | `#F7FAF9` | `var(--bg)` |
| `surface` | `#FFFFFF` | `var(--surface)` |
| `ink` | `#102A33` | `var(--ink)` |
| `muted` | `#4C6470` | `var(--muted)` |
| `line` | `rgba(16,42,51,0.12)` | `var(--line)` |
| `accent` | `#0F766E` | `var(--accent)` |
| `accent_ink` | `#FFFFFF` | `var(--accent_ink)` |
| `accent2` | `#7C9A8F` | `var(--accent2)` |
| `glow1` | `rgba(15,118,110,0.18)` | `var(--glow1)` |
| `glow2` | `rgba(124,154,143,0.16)` | `var(--glow2)` |

## 3. Tipografiya
- Sarlavha: **Plus Jakarta Sans**, `clamp(2.6rem, 6vw, 4.4rem)`, `letter-spacing: -0.025em`
- Matn: **Inter**, `16px / 1.65`, rang `--muted`
- Shkala: 1.25 nisbat (h3 → h2 → h1)

## 4. Shakl va masofa
- Radius: `20px` (karta), `999px` (tugma)
- Bo'lim orasi: `clamp(64px, 9vw, 112px)`
- Konteyner: `min(1160px, 100% - 40px)`
- Grid: 3 ustun → 980px da 2 → 720px da 1

## 5. Komponentlar
- `btn` / `btn-primary` / `btn-ghost` (hover: -2px ko'tarilish)
- `card` (ikonka + sarlavha + matn), `work` (16:10 nisbatli muqova)
- `plan` (narx kartasi, `featured` varianti), `faq` (`details`), `quote`

## 6. Kontent tuzilishi
- **Steril protokol** — Har bir asbob alohida qadoqlanadi va nazoratdan o'tadi.
- **Tajribali jamoa** — Shifokorlar har yili xalqaro malaka oshirishdan o'tadi.
- **Aniq vaqt** — Qabul oldindan rejalashtiriladi — kutish 10 daqiqadan oshmaydi.

## 7. Kirish imkoniyati
- Semantik teglar, `aria-label`, `:focus-visible` konturi
- `prefers-reduced-motion` qo'llab-quvvatlanadi
- Kontrast: matn `--muted` fonda 4.5:1 dan yuqori

## 8. 3D qatlam (super sayt)
- Hero: `<canvas class="scene3d">` — raw WebGL (tashqi kutubxona yo'q), `assets/scene3d.js`
- Qatlamlar: ikosaedr (20 uchburchak), orbital halqa (`LINE_LOOP`), yulduz maydoni (`gl.POINTS`)
- Yorug'lik: `--accent` va `--accent-2` aralashmasi + rim yorug'lik
- Xatti-harakat: sekin aylanish, sichqoncha parallaksi, scroll'da kamera yaqinlashuvi (dolly)
- Scroll-reveal: bo'limlar `.reveal` bilan yumshoq paydo bo'ladi (`IntersectionObserver`)
- To'xtatish: `IntersectionObserver` (ko'rinmasa pauza) + `visibilitychange`
- Fallback: WebGL yo'q bo'lsa CSS gradient (`.scene-fallback`); `prefers-reduced-motion` da bitta statik kadr
- Kartalar: `--tilt-x/--tilt-y` bilan yengil 3D burilish (faqat `hover: hover`)
