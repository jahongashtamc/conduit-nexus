# Dizayn spec — Zafar Osh Markazi

> Conduit sayt generatori yaratdi. Manba: `Zafar Osh Markazi uchun sayt: milliy taomlar, osh, narxlar, yetkazib berish`

## 1. Yo'nalish
- Soha: **Restoran** (`restaurant`)
- Tuzilma varianti: **immersive** (bo'limlar tartibi)
- Aniq taklif (talabdan): **milliy taomlar, osh, yetkazib berish**
- Uslub: zamonaviy, minimal, katta tipografiya, yumshoq soyalar
- Tarmoq: bitta sahifa (`index.html`), tashqi JS kutubxonasi yo'q

## 2. Rang tokenlari
| Token | Qiymat | CSS |
| --- | --- | --- |
| `bg` | `#FAF5EC` | `var(--bg)` |
| `surface` | `#FFFDF8` | `var(--surface)` |
| `ink` | `#1F2A20` | `var(--ink)` |
| `muted` | `#6E7568` | `var(--muted)` |
| `line` | `rgba(31,42,32,0.12)` | `var(--line)` |
| `accent` | `#1F5138` | `var(--accent)` |
| `accent_ink` | `#F7F3E8` | `var(--accent_ink)` |
| `accent2` | `#B07C2E` | `var(--accent2)` |
| `glow1` | `rgba(201,154,71,0.24)` | `var(--glow1)` |
| `glow2` | `rgba(31,81,56,0.14)` | `var(--glow2)` |

## 3. Tipografiya
- Sarlavha: **Playfair Display**, `clamp(2.6rem, 6vw, 4.4rem)`, `letter-spacing: -0.025em`
- Matn: **Inter**, `16px / 1.65`, rang `--muted`
- Shkala: 1.25 nisbat (h3 → h2 → h1)

## 4. Shakl va masofa
- Radius: `22px` (karta), `999px` (tugma)
- Bo'lim orasi: `clamp(64px, 9vw, 112px)`
- Konteyner: `min(1160px, 100% - 40px)`
- Grid: 3 ustun → 980px da 2 → 720px da 1

## 5. Komponentlar
- `btn` / `btn-primary` / `btn-ghost` (hover: -2px ko'tarilish)
- `card` (ikonka + sarlavha + matn), `work` (16:10 nisbatli muqova)
- `plan` (narx kartasi, `featured` varianti), `faq` (`details`), `quote`

## 6. Kontent tuzilishi
- **Mavsumiy mahsulot** — Har kuni bozordan keltiriladigan yangi sabzavot va go'sht. Muzlatilgan yarim tayyor mahsulot yo'q.
- **Ochiq oshxona** — Taom tayyorlanishini ko'z bilan ko'rish mumkin — jarayon yashirin emas.
- **Tantanalar** — To'y, tug'ilgan kun va korporativ kechalar uchun 120 kishilik alohida zal.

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
