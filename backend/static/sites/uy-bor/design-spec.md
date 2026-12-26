# Dizayn spec — Uy Bor

> Conduit sayt generatori yaratdi. Manba: `"Uy Bor" agentligi uchun sayt: Toshkentda kvartira sotish va ijara etish, barcha mahallalar, narxlar, FAQ`

## 1. Yo'nalish
- Soha: **Ko'chmas mulk studiyasi** (`default`)
- Tuzilma varianti: **immersive** (bo'limlar tartibi)
- Aniq taklif (talabdan): **Toshkentda kvartira sotish va ijara etish, barcha mahallalar**
- Uslub: zamonaviy, minimal, katta tipografiya, yumshoq soyalar
- Tarmoq: bitta sahifa (`index.html`), tashqi JS kutubxonasi yo'q

## 2. Rang tokenlari
| Token | Qiymat | CSS |
| --- | --- | --- |
| `bg` | `#F5F1EB` | `var(--bg)` |
| `surface` | `#FFFFFF` | `var(--surface)` |
| `ink` | `#1D2428` | `var(--ink)` |
| `muted` | `#5C6468` | `var(--muted)` |
| `line` | `rgba(29,36,40,0.12)` | `var(--line)` |
| `accent` | `#A47E52` | `var(--accent)` |
| `accent_ink` | `#1B1208` | `var(--accent_ink)` |
| `accent2` | `#1F6F78` | `var(--accent2)` |
| `glow1` | `rgba(164,126,82,0.24)` | `var(--glow1)` |
| `glow2` | `rgba(31,111,120,0.14)` | `var(--glow2)` |

## 3. Tipografiya
- Sarlavha: **Playfair Display**, `clamp(2.6rem, 6vw, 4.4rem)`, `letter-spacing: -0.025em`
- Matn: **Plus Jakarta Sans**, `16px / 1.65`, rang `--muted`
- Shkala: 1.25 nisbat (h3 → h2 → h1)

## 4. Shakl va masofa
- Radius: `14px` (karta), `999px` (tugma)
- Bo'lim orasi: `clamp(64px, 9vw, 112px)`
- Konteyner: `min(1160px, 100% - 40px)`
- Grid: 3 ustun → 980px da 2 → 720px da 1

## 5. Komponentlar
- `btn` / `btn-primary` / `btn-ghost` (hover: -2px ko'tarilish)
- `card` (ikonka + sarlavha + matn), `work` (16:10 nisbatli muqova)
- `plan` (narx kartasi, `featured` varianti), `faq` (`details`), `quote`

## 6. Kontent tuzilishi
- **O'ylangan reja** — Har bir xonadon quyosh tomoni va mebel joylashuvi bilan loyihalangan.
- **Qulay joylashuv** — Metro, maktab va park 10 daqiqalik piyoda yo'lda.
- **Shaffof hujjat** — Kadastr, ruxsatnoma va shartnoma onlayn ko'rinadi.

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
