# Dizayn spec — Byte Doʻkon

> Conduit sayt generatori yaratdi. Manba: `"Byte Doʻkon" uchun oddiy sayt: gaming kompyuter va aksesuarlar do‘koni, katalog, narxlar`

## 1. Yo'nalish
- Soha: **PC va gaming texnika** (`default`)
- Tuzilma varianti: **catalog** (bo'limlar tartibi)
- Aniq taklif (talabdan): **gaming kompyuter va aksesuarlar do‘koni, katalog**
- Uslub: zamonaviy, minimal, katta tipografiya, yumshoq soyalar
- Tarmoq: bitta sahifa (`index.html`), tashqi JS kutubxonasi yo'q

## 2. Rang tokenlari
| Token | Qiymat | CSS |
| --- | --- | --- |
| `bg` | `#0A0B0E` | `var(--bg)` |
| `surface` | `#13151A` | `var(--surface)` |
| `ink` | `#F4F5F7` | `var(--ink)` |
| `muted` | `#A7AEBB` | `var(--muted)` |
| `line` | `rgba(244,245,247,0.12)` | `var(--line)` |
| `accent` | `#FF5500` | `var(--accent)` |
| `accent_ink` | `#0A0B0E` | `var(--accent_ink)` |
| `accent2` | `#9FB4CC` | `var(--accent2)` |
| `glow1` | `rgba(255,85,0,0.28)` | `var(--glow1)` |
| `glow2` | `rgba(159,180,204,0.18)` | `var(--glow2)` |

## 3. Tipografiya
- Sarlavha: **Space Grotesk**, `clamp(2.6rem, 6vw, 4.4rem)`, `letter-spacing: -0.025em`
- Matn: **Inter**, `16px / 1.65`, rang `--muted`
- Shkala: 1.25 nisbat (h3 → h2 → h1)

## 4. Shakl va masofa
- Radius: `16px` (karta), `999px` (tugma)
- Bo'lim orasi: `clamp(64px, 9vw, 112px)`
- Konteyner: `min(1160px, 100% - 40px)`
- Grid: 3 ustun → 980px da 2 → 720px da 1

## 5. Komponentlar
- `btn` / `btn-primary` / `btn-ghost` (hover: -2px ko'tarilish)
- `card` (ikonka + sarlavha + matn), `work` (16:10 nisbatli muqova)
- `plan` (narx kartasi, `featured` varianti), `faq` (`details`), `quote`

## 6. Kontent tuzilishi
- **Stress-test** — Har bir tizim 3 soat yuklama ostida GPU, CPU va harorat bo'yicha tekshiriladi.
- **24 oy kafolat** — Komponentlar rasmiy kafolat bilan, servis shu yerda.
- **Haqiqiy FPS** — Sotib olishdan oldin o'yinlarda o'lchangan FPS jadvali.

## 7. Kirish imkoniyati
- Semantik teglar, `aria-label`, `:focus-visible` konturi
- `prefers-reduced-motion` qo'llab-quvvatlanadi
- Kontrast: matn `--muted` fonda 4.5:1 dan yuqori
