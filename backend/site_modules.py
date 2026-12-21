"""Saytning interaktiv modullari registri (flagship studio v2).

Har bir modul — haqiqiy ishlaydigan vanilla JS komponent (stub emas):
filtrlar, bron modali, savat (promo kod bilan), konfigurator (3D sahnaga
signal beradi), kalkulyatorlar, taymer, svitcherlar, lightbox, terminal.

Xavfsizlik: JS faqat `textContent`/`createElement` ishlatadi (`innerHTML`
yo'q, `eval` yo'q, inline `on*` atributlar yo'q). Barcha matn Python
tomonida `html.escape` qilinadi.
"""
from __future__ import annotations

import html
from typing import Any, Dict, List, Optional, Tuple

MODULE_TITLES: Dict[str, str] = {
    "trip_finder": "Marshrut tanlagich",
    "filter_grid": "Kolleksiya filtri",
    "case_study_filter": "Keyslar filtri",
    "menu_category_filter": "Menyu bo'limlari",
    "track_filter": "Yo'nalish filtri",
    "class_schedule_filter": "Mashg'ulotlar jadvali",
    "floorplan_filter": "Rejalar filtri",
    "lineup_filter": "Ma'ruzachilar filtri",
    "service_selector": "Xizmat tanlash",
    "booking_modal": "Bron qilish",
    "viewing_booking": "Ko'rikka yozilish",
    "test_drive_modal": "Test-drive",
    "table_reservation": "Stol band qilish",
    "appointment_scheduler": "Qabulga yozilish",
    "enrollment_modal": "Kursga yozilish",
    "trial_booking": "Sinov mashg'uloti",
    "brief_intake_modal": "Brif yuborish",
    "cart_drawer": "Savat",
    "wishlist": "Sevimlilar",
    "configurator": "Konfigurator (TDP / PSU)",
    "paint_trim_configurator": "Rang va disk tanlash",
    "variant_picker": "O'lcham va rang",
    "benchmark_bars": "FPS benchmark",
    "fleet_counters": "Avtopark raqamlari",
    "membership_tiers": "A'zolik tariflari",
    "mortgage_calc": "Ipoteka kalkulyatori",
    "roi_fee_calc": "Komissiya kalkulyatori",
    "bmi_goal_calc": "BMI kalkulyatori",
    "range_calc": "Zaxira kalkulyatori",
    "quote_estimator": "Narx estimatori",
    "currency_switch": "Valyuta almashtirish",
    "pricing_toggle": "Oylik / yillik tarif",
    "countdown_timer": "Boshlanishgacha",
    "day_night_toggle": "Kunduz / tun",
    "route_telemetry_card": "Masofa va narx",
    "lightbox": "Galereya",
    "dish_lightbox": "Taom galereyasi",
    "faq_accordion": "Savol-javob",
    "comparison_table": "Taqqoslash",
    "interactive_terminal": "AI terminal",
    "kinetic_marquee": "Yangiliklar lentasi",
    "parallax_banner": "Parallaks banner",
    "lookbook_parallax": "Lookbook",
    "amenities_map": "Infratuzilma xaritasi",
    "doctor_cards": "Shifokorlar",
    "schedule_tabs": "Dastur kunlari",
    "security_matrix": "Xavfsizlik matritsasi",
    "hours_card": "Ish vaqti",
}

_FILTER_DATA: Dict[str, Tuple[str, List[Tuple[str, str, str]]]] = {
    "trip_finder": (
        "Yo'nalishni tanlang",
        [("Ipak yo'li shaharlari", "madaniyat", "7 kun · $980"), ("Chimyon yurishi", "tabiat", "2 kun · $240"),
         ("Issiqko'l sayohati", "tabiat", "4 kun · $520"), ("Qizilqum karvoni", "sarguzasht", "3 kun · $460"),
         ("Buxoro kechalari", "madaniyat", "3 kun · $390")],
    ),
    "filter_grid": (
        "Kolleksiyani filtrlash",
        [("Ipak ko'ylak", "kiyim", "490 000 so'm"), ("Zig'ir kostyum", "kiyim", "1 250 000 so'm"),
         ("Teri sumka", "aksessuar", "890 000 so'm"), ("Kumush uzuk", "zargarlik", "620 000 so'm"),
         ("Kamarlar", "aksessuar", "240 000 so'm")],
    ),
    "case_study_filter": (
        "Loyihalar",
        [("Aurora — brend", "brend", "Identifikatsiya"), ("Parvoz — mahsulot", "mahsulot", "MVP dizayn"),
         ("Nexus — veb", "veb", "Korporativ sayt"), ("Humo — platforma", "mahsulot", "B2B kabinet")],
    ),
    "menu_category_filter": (
        "Menyu",
        [("Tandir oshi", "asosiy", "45 000 so'm"), ("Qo'zi qovurma", "grill", "89 000 so'm"),
         ("Achichuk", "salat", "18 000 so'm"), ("Medovik", "desert", "32 000 so'm"),
         ("Filtr kofe", "ichimlik", "24 000 so'm")],
    ),
    "track_filter": (
        "Yo'nalishlar",
        [("Frontend", "dastur", "24 dars"), ("Grafik dizayn", "dizayn", "20 dars"),
         ("Ma'lumot tahlili", "data", "18 dars"), ("Python", "dastur", "22 dars")],
    ),
    "class_schedule_filter": (
        "Mashg'ulotlar",
        [("Kuch zali", "ertalab", "06:00–09:00"), ("Crossfit", "kech", "18:00–20:00"),
         ("Yoga", "ertalab", "07:30–08:30"), ("Suzish", "kech", "19:00–20:30")],
    ),
    "floorplan_filter": (
        "Rejalar",
        [("2 xonali", "2", "58 m² · 3 qavat"), ("3 xonali", "3", "84 m² · 5 qavat"),
         ("Villa", "4", "220 m² · hovli")],
    ),
    "lineup_filter": (
        "Ma'ruzachilar",
        [("Aziza Rahimova", "ai", "AI amaliyotda"), ("Timur Hasanov", "product", "Mahsulot o'sishi"),
         ("Kamola Saidova", "design", "Dizayn tizimi"), ("Rustam Qodirov", "cloud", "Bulutli arxitektura")],
    ),
    "service_selector": (
        "Xizmatlar",
        [("Tish klinikasi", "davolash", "Konsultatsiya + reja"), ("Kosmetologiya", "estetika", "Teri parvarishi"),
         ("Profilaktika", "profilaktika", "Yillik tekshiruv")],
    ),
}

#: Bron modali sozlamalari: (sarlavha, tugma, prefiks, maydonlar, tabrik).
_BOOKING: Dict[str, Tuple[str, str, str, List[Tuple[str, str]], str]] = {
    "booking_modal": ("Marshrutni bron qilish", "Bron qilish", "TR", ["sana", "mehmon"], "Marshrutingiz band qilindi."),
    "viewing_booking": ("Ko'rikka yozilish", "Ko'rikka yozilish", "AV", ["sana", "telefon"], "Ko'rik vaqti tasdiqlandi."),
    "test_drive_modal": ("Test-drivega yozilish", "Test-drive", "TD", ["sana", "telefon"], "Test-drive uchun mashina tayyorlanadi."),
    "table_reservation": ("Stol band qilish", "Stol band qilish", "RS", ["sana", "mehmon"], "Stolingiz band qilindi."),
    "appointment_scheduler": ("Qabulga yozilish", "Qabulga yozilish", "AP", ["sana", "telefon"], "Qabul tasdiqlandi."),
    "enrollment_modal": ("Kursga yozilish", "Kursga yozilish", "EN", ["sana", "telefon"], "O'rin sizga ajratildi."),
    "trial_booking": ("Sinov mashg'uloti", "Yozilish", "TR", ["sana", "telefon"], "Sinov mashg'uloti band qilindi."),
    "brief_intake_modal": ("Brif yuborish", "Brif yuborish", "BR", ["telefon", "byudjet"], "Brif qabul qilindi."),
}

_FIELD_LABELS = {
    "sana": ("Sana", "date"),
    "telefon": ("Telefon", "tel"),
    "mehmon": ("Mehmonlar soni", "number"),
    "byudjet": ("Byudjet", "text"),
}

_PRODUCTS: Dict[str, Tuple[str, List[Tuple[str, int]]]] = {
    "hardware_pc": ("Tanlangan komponentlar", [("RTX 4070 Super", 8300000), ("32 GB DDR5", 1450000), ("1 TB NVMe", 980000)]),
    "ecommerce_fashion": ("Savatdagi buyumlar", [("Ipak ko'ylak", 490000), ("Teri sumka", 890000), ("Kumush uzuk", 620000)]),
    "restaurant_cafe": ("Buyurtma", [("Tandir oshi", 45000), ("Qo'zi qovurma", 89000), ("Medovik", 32000)]),
}
_DEFAULT_PRODUCTS = _PRODUCTS["hardware_pc"]


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def _filter_module(name: str) -> str:
    heading, items = _FILTER_DATA[name]
    cats: List[str] = []
    for _title, cat, _meta in items:
        if cat not in cats:
            cats.append(cat)
    buttons = ['<button class="mod-chip is-active" type="button" data-filter="all" aria-pressed="true">Barchasi</button>']
    for cat in cats:
        buttons.append(
            f'<button class="mod-chip" type="button" data-filter="{_esc(cat)}" aria-pressed="false">{_esc(cat.title())}</button>'
        )
    cards = "".join(
        f'<article class="mod-item" data-filter-item="{_esc(cat)}">'
        f'<strong>{_esc(title)}</strong><span>{_esc(meta)}</span>'
        f'<button class="mod-mini" type="button" data-pick="{_esc(title)}">Tanlash</button></article>'
        for title, cat, meta in items
    )
    return (
        f'<h3 class="mod-title">{_esc(heading)}</h3>'
        f'<div class="mod-chips" role="group" aria-label="{_esc(heading)}">{"".join(buttons)}</div>'
        f'<div class="mod-items">{cards}</div>'
        f'<p class="mod-result" data-filter-result>{len(items)} ta natija</p>'
    )


def _booking_module(name: str) -> str:
    heading, button, prefix, fields, ok_text = _BOOKING[name]
    controls = []
    for field in fields:
        label, kind = _FIELD_LABELS.get(field, (field.title(), "text"))
        controls.append(
            f'<label class="mod-field"><span>{_esc(label)}</span>'
            f'<input type="{kind}" name="{_esc(field)}" required min="1"></label>'
        )
    controls.append('<label class="mod-field"><span>Ism</span><input type="text" name="ism" required maxlength="60"></label>')
    return (
        f'<h3 class="mod-title">{_esc(heading)}</h3>'
        f'<button class="btn btn-primary" type="button" data-open-modal="{_esc(name)}">{_esc(button)}</button>'
        f'<div class="mod-modal" role="dialog" aria-modal="true" aria-label="{_esc(heading)}" hidden data-modal="{_esc(name)}">'
        f'<div class="mod-modal-card"><h4>{_esc(heading)}</h4>'
        f'<form class="mod-form" data-modal-form data-prefix="{_esc(prefix)}" data-ok="{_esc(ok_text)}" novalidate>'
        + "".join(controls)
        + '<p class="mod-error" role="alert" hidden></p>'
        + f'<div class="mod-modal-actions"><button class="btn btn-primary" type="submit">{_esc(button)}</button>'
        + '<button class="btn btn-ghost" type="button" data-close-modal>Yopish</button></div></form>'
        + '<p class="mod-confirm" data-confirm hidden></p></div></div>'
    )


def _cart_module(brief: Dict[str, Any], with_wishlist: bool = False) -> str:
    archetype = str(brief.get("archetype") or "")
    heading, products = _PRODUCTS.get(archetype, _DEFAULT_PRODUCTS)
    rows = "".join(
        f'<article class="mod-item" data-product="{_esc(title)}" data-price="{price}">'
        f'<strong>{_esc(title)}</strong><span>{price:,} so\'m</span>'
        f'<button class="mod-mini" type="button" data-add-cart="{_esc(title)}">Savatga</button>'
        + (
            f'<button class="mod-mini mod-heart" type="button" data-wish="{_esc(title)}" aria-pressed="false" aria-label="Sevimlilarga">♡</button>'
            if with_wishlist else ""
        )
        + "</article>"
        for title, price in products
    ).replace(",", " ")
    return (
        f'<h3 class="mod-title">{_esc(heading)}</h3>'
        f'<div class="mod-items">{rows}</div>'
        '<button class="btn btn-primary" type="button" data-open-cart>Savatni ochish</button>'
        '<div class="mod-drawer" role="dialog" aria-modal="true" aria-label="Savat" hidden data-cart-drawer>'
        '<div class="mod-drawer-card"><h4>Savatingiz</h4><ul class="mod-cart-list" data-cart-list></ul>'
        '<p class="mod-result" data-cart-empty>Hozircha bo\'sh.</p>'
        '<form class="mod-promo" data-promo-form><label class="mod-field"><span>Promo kod</span>'
        '<input type="text" name="promo" maxlength="20" autocapitalize="characters"></label>'
        '<button class="btn btn-ghost" type="submit">Qo\'llash</button></form>'
        '<p class="mod-error" role="alert" data-promo-error hidden></p>'
        '<dl class="mod-totals"><dt>Jami</dt><dd data-cart-subtotal>0 so\'m</dd>'
        '<dt>Chegirma</dt><dd data-cart-discount>0 so\'m</dd>'
        '<dt><strong>To\'lov</strong></dt><dd><strong data-cart-total>0 so\'m</strong></dd></dl>'
        '<button class="btn btn-primary" type="button" data-checkout>Buyurtmani tasdiqlash</button>'
        '<button class="btn btn-ghost" type="button" data-close-cart>Yopish</button>'
        '<p class="mod-confirm" data-cart-confirm hidden></p></div></div>'
        + (
            '<p class="mod-result" data-wish-count>Sevimlilar: 0</p>' if with_wishlist else ""
        )
    )


def _configurator_module() -> str:
    return (
        '<h3 class="mod-title">Tizimni sozlash</h3>'
        '<div class="mod-config" data-configurator>'
        '<label class="mod-field"><span>Videokarta</span><select name="gpu">'
        '<option value="4060" data-tdp="115" data-price="9800000">RTX 4060 8GB</option>'
        '<option value="4070" data-tdp="220" data-price="16400000">RTX 4070 Super</option>'
        '<option value="4090" data-tdp="450" data-price="42000000">RTX 4090</option></select></label>'
        '<label class="mod-field"><span>Xotira</span><select name="ram">'
        '<option value="16" data-price="0">16 GB DDR5</option>'
        '<option value="32" data-price="1450000">32 GB DDR5</option>'
        '<option value="64" data-price="3800000">64 GB DDR5</option></select></label>'
        '<label class="mod-field"><span>RGB rejimi</span><select name="rgb">'
        '<option value="ice">Ice blue</option><option value="molten">Molten orange</option>'
        '<option value="emerald">Emerald</option></select></label>'
        '<div class="mod-specs"><span>Quvvat (TDP): <strong data-cfg-tdp>180 W</strong></span>'
        '<span>Tavsiya PSU: <strong data-cfg-psu>650 W</strong></span>'
        '<span>Narx: <strong data-cfg-price>9 800 000 so\'m</strong></span></div></div>'
    )


def _paint_module() -> str:
    colors = (("Obsidian", "#111318"), ("Satin Silver", "#C4CAD3"), ("Racing Red", "#E11D2E"), ("Glacier", "#EAF2FF"))
    buttons = "".join(
        f'<button class="mod-swatch" type="button" data-paint="{_esc(hexv)}" data-name="{_esc(name)}" '
        f'style="--swatch:{_esc(hexv)}" aria-label="{_esc(name)}"><span></span>{_esc(name)}</button>'
        for name, hexv in colors
    )
    return (
        '<h3 class="mod-title">Rang va disk</h3>'
        f'<div class="mod-chips">{buttons}</div>'
        '<label class="mod-field"><span>Disk o\'lchami</span><select name="wheel">'
        '<option value="18" data-price="0">18" aero</option>'
        '<option value="20" data-price="1800000">20" sport</option>'
        '<option value="21" data-price="3200000">21" forged</option></select></label>'
        '<p class="mod-result">Tanlangan: <strong data-paint-name>Obsidian</strong> · '
        '<strong data-paint-price>28 900 USD</strong></p>'
    )


def _variant_module() -> str:
    sizes = ("XS", "S", "M", "L", "XL")
    colors = (("Qora", "#111111"), ("Krem", "#EDE6DA"), ("Zaytun", "#5B6B3A"))
    size_btns = "".join(
        f'<button class="mod-chip{" is-active" if size == "M" else ""}" type="button" data-size="{size}" '
        f'aria-pressed="{"true" if size == "M" else "false"}">{size}</button>' for size in sizes
    )
    color_btns = "".join(
        f'<button class="mod-swatch" type="button" data-variant="{_esc(hexv)}" data-name="{_esc(name)}" '
        f'style="--swatch:{_esc(hexv)}"><span></span>{_esc(name)}</button>' for name, hexv in colors
    )
    return (
        '<h3 class="mod-title">O\'lcham va rang</h3>'
        f'<div class="mod-chips" role="group" aria-label="O\'lcham">{size_btns}</div>'
        f'<div class="mod-chips" role="group" aria-label="Rang">{color_btns}</div>'
        '<p class="mod-result">Tanlangan: <strong data-variant-size>M</strong> · '
        '<strong data-variant-color>Qora</strong> · <strong data-variant-price>490 000 so\'m</strong></p>'
    )


def _calc_module(name: str) -> str:
    if name == "mortgage_calc":
        fields = [("Narx (mln so'm)", "price", "number", "1200"), ("Avans (%)", "down", "number", "20"),
                  ("Muddat (yil)", "years", "number", "15"), ("Stavka (%)", "rate", "number", "18")]
        out = '<p class="mod-result">Oylik to\'lov: <strong data-calc-out>0 so\'m</strong></p>'
    elif name == "roi_fee_calc":
        fields = [("O'tkazma summasi", "amount", "number", "10000000"), ("Komissiya (%)", "fee", "number", "1.2"),
                  ("Muddat (oy)", "months", "number", "12")]
        out = '<p class="mod-result">Jami komissiya: <strong data-calc-out>0 so\'m</strong></p>'
    elif name == "bmi_goal_calc":
        fields = [("Bo'y (sm)", "height", "number", "175"), ("Vazn (kg)", "weight", "number", "78")]
        out = '<p class="mod-result">BMI: <strong data-calc-out>0</strong></p>'
    elif name == "range_calc":
        fields = [("Masofa (km)", "distance", "number", "600"), ("Tezlik (km/soat)", "speed", "number", "110")]
        out = '<p class="mod-result">Taxminiy vaqt: <strong data-calc-out>0 soat</strong></p>'
    else:  # quote_estimator
        fields = [("Masofa (km)", "distance", "number", "250"), ("Og'irlik (kg)", "weight", "number", "800"),
                  ("Yo'nalish", "zone", "select", "shahar")]
        out = '<p class="mod-result">Taxminiy narx: <strong data-calc-out>0 so\'m</strong></p>'
    controls = []
    for label, field, kind, default in fields:
        if kind == "select":
            controls.append(
                f'<label class="mod-field"><span>{_esc(label)}</span><select name="{field}">'
                '<option value="shahar">Shahar ichi</option><option value="viloyat">Viloyatlararo</option>'
                '<option value="xalqaro">Xalqaro</option></select></label>'
            )
        else:
            controls.append(
                f'<label class="mod-field"><span>{_esc(label)}</span>'
                f'<input type="number" name="{field}" value="{default}" min="0" step="any" inputmode="decimal"></label>'
            )
    return (
        '<h3 class="mod-title">Hisob-kitob</h3>'
        f'<div class="mod-calc" data-calc="{_esc(name)}">{"".join(controls)}</div>{out}'
    )


def _body(name: str, brief: Dict[str, Any]) -> str:
    if name in _FILTER_DATA:
        return _filter_module(name)
    if name in _BOOKING:
        return _booking_module(name)
    if name == "cart_drawer":
        return _cart_module(brief, with_wishlist=(brief.get("archetype") == "ecommerce_fashion"))
    if name == "wishlist":
        return _cart_module(brief, with_wishlist=True)
    if name == "configurator":
        return _configurator_module()
    if name == "paint_trim_configurator":
        return _paint_module()
    if name == "variant_picker":
        return _variant_module()
    if name in ("mortgage_calc", "roi_fee_calc", "bmi_goal_calc", "range_calc", "quote_estimator"):
        return _calc_module(name)
    if name == "benchmark_bars":
        return (
            '<h3 class="mod-title">1440p o\'yinlarda FPS</h3>'
            '<div class="mod-bars">'
            '<div class="mod-bar"><span>RTX 4060</span><i style="--val:78%"></i><b>78 FPS</b></div>'
            '<div class="mod-bar"><span>RTX 4070 Super</span><i style="--val:118%"></i><b>118 FPS</b></div>'
            '<div class="mod-bar"><span>RTX 4090</span><i style="--val:176%"></i><b>176 FPS</b></div>'
            '</div>'
        )
    if name == "fleet_counters":
        return (
            '<h3 class="mod-title">Raqamlarda</h3>'
            '<div class="mod-counters"><div><strong data-count="1400" data-suffix="+">0</strong><span>Mashina</span></div>'
            '<div><strong data-count="98.6" data-suffix="%" data-decimals="1">0</strong><span>Vaqtida</span></div>'
            '<div><strong data-count="18">0</strong><span>Ombor</span></div>'
            '<div><strong data-count="24" data-suffix="/7">0</strong><span>Dispetcher</span></div></div>'
        )
    if name == "membership_tiers":
        return (
            '<h3 class="mod-title">A\'zolik tariflari</h3>'
            '<div class="mod-tiers"><article><h4>Bir mashg\'ulot</h4><p>50 000 so\'m</p><button class="btn btn-ghost" type="button" data-tier="Bir mashg\'ulot">Tanlash</button></article>'
            '<article class="is-featured"><h4>Oylik</h4><p>450 000 so\'m / oy</p><button class="btn btn-primary" type="button" data-tier="Oylik">Tanlash</button></article>'
            '<article><h4>Yillik</h4><p>4 500 000 so\'m / yil</p><button class="btn btn-ghost" type="button" data-tier="Yillik">Tanlash</button></article></div>'
            '<p class="mod-result" data-tier-out></p>'
        )
    if name == "currency_switch":
        return (
            '<h3 class="mod-title">Valyuta</h3>'
            '<div class="mod-chips"><button class="mod-chip is-active" type="button" data-currency="USD">USD</button>'
            '<button class="mod-chip" type="button" data-currency="UZS">UZS</button></div>'
            '<p class="mod-result">Ko\'rsatilgan narx: <strong data-currency-note>USD</strong> · kurs 12 650 so\'m</p>'
        )
    if name == "pricing_toggle":
        return (
            '<h3 class="mod-title">To\'lov davri</h3>'
            '<div class="mod-chips"><button class="mod-chip is-active" type="button" data-billing="monthly" aria-pressed="true">Oylik</button>'
            '<button class="mod-chip" type="button" data-billing="annual" aria-pressed="false">Yillik (−17%)</button></div>'
            '<div class="mod-plans"><article><h4>Start</h4><p><strong data-monthly="$19" data-annual="$190">$19</strong> / oy</p></article>'
            '<article><h4>Pro</h4><p><strong data-monthly="$59" data-annual="$590">$59</strong> / oy</p></article>'
            '<article><h4>Enterprise</h4><p>Kelishiladi</p></article></div>'
        )
    if name == "countdown_timer":
        return (
            '<h3 class="mod-title">Boshlanishgacha</h3>'
            '<div class="mod-countdown" data-countdown="2027-04-18T09:00:00">'
            '<div><strong data-cd="d">0</strong><span>kun</span></div><div><strong data-cd="h">0</strong><span>soat</span></div>'
            '<div><strong data-cd="m">0</strong><span>daqiqa</span></div><div><strong data-cd="s">0</strong><span>soniya</span></div></div>'
        )
    if name == "day_night_toggle":
        return (
            '<h3 class="mod-title">Sahna yorug\'ligi</h3>'
            '<button class="btn btn-ghost" type="button" data-daynight aria-pressed="false">Tun rejimini yoqish</button>'
            '<p class="mod-result">Globus hozir: <strong data-daynight-note>kunduz</strong></p>'
        )
    if name == "route_telemetry_card":
        cities = ("Toshkent", "Samarqand", "Buxoro", "Xiva", "Almaty")
        options = "".join(f'<option value="{c}">{c}</option>' for c in cities)
        return (
            '<h3 class="mod-title">Masofa va narx</h3>'
            '<div class="mod-telemetry"><label class="mod-field"><span>Qayerdan</span>'
            f'<select data-route-from>{options}</select></label>'
            '<label class="mod-field"><span>Qayerga</span>'
            f'<select data-route-to>{options.replace("selected", "")}</select></label>'
            '<dl class="mod-totals"><dt>Masofa</dt><dd data-route-distance>—</dd>'
            '<dt>Taxminiy vaqt</dt><dd data-route-time>—</dd>'
            '<dt>Narx</dt><dd><strong data-route-price>—</strong></dd></dl></div>'
        )
    if name in ("lightbox", "dish_lightbox", "lookbook_parallax"):
        tiles = (
            (("Ipak yo'li", "Samarqand"), ("Tog' ko'li", "Chimyon"), ("Cho'l kechasi", "Qizilqum"))
            if brief.get("archetype") == "travel"
            else (("Tandir oshi", "An'anaviy usulda"), ("Qo'zi qovurma", "Ochiq o'tinda"), ("Medovik", "Uy shirinligi"))
            if brief.get("archetype") == "restaurant_cafe"
            else (("Look 01", "Yozgi kapsula"), ("Look 02", "Charm aksessuar"), ("Look 03", "Studio minimal"))
        )
        grid = "".join(
            f'<button class="mod-tile" type="button" data-lightbox-open="{_esc(title)}" data-caption="{_esc(caption)}">'
            f'<strong>{_esc(title)}</strong><span>{_esc(caption)}</span></button>'
            for title, caption in tiles
        )
        return (
            '<h3 class="mod-title">Galereya</h3>'
            f'<div class="mod-gallery{" is-parallax" if name == "lookbook_parallax" else ""}">{grid}</div>'
            '<div class="mod-lightbox" role="dialog" aria-modal="true" aria-label="Kattalashtirilgan rasm" hidden data-lightbox>'
            '<div class="mod-lightbox-card"><h4 data-lightbox-title></h4><p data-lightbox-caption></p>'
            '<button class="btn btn-ghost" type="button" data-lightbox-close>Yopish</button></div></div>'
        )
    if name in ("faq_accordion", "curriculum_accordion", "schedule_tabs"):
        rows = (
            ("Qabul qancha davom etadi?", "Birinchi maslahat 20 daqiqa, reja yozma beriladi."),
            ("To'lov qanday?", "Naqd, karta yoki bo'lib to'lash."),
            ("Bolalarni qabul qilasizmi?", "Ha, alohida bolalar qabuli bor."),
        ) if brief.get("archetype") == "medical_beauty" else (
            ("1-modul: Asoslar", "20 daqiqa amaliyot va uy topshirig'i."),
            ("2-modul: Loyiha", "Real mijoz uchun tugallangan ish."),
            ("3-modul: Himoya", "Portfolio va intervyuga tayyorgarlik."),
        ) if brief.get("archetype") == "edtech_course" else (
            ("1-kun: AI amaliyotda", "Real keyslar va seminar."),
            ("2-kun: Mahsulot dizayni", "Tadqiqotdan prototipgacha."),
            ("Kechki networking", "Startap va investorlar uchrashuvi."),
        )
        buttons = "".join(
            f'<button class="mod-acc-btn" type="button" data-acc-btn aria-expanded="false">{_esc(q)}</button>'
            f'<div class="mod-acc-panel" hidden>{_esc(a)}</div>' for q, a in rows
        )
        return f'<h3 class="mod-title">Savollar</h3><div class="mod-acc">{buttons}</div>'
    if name == "comparison_table":
        return (
            '<h3 class="mod-title">Taqqoslash</h3>'
            '<div class="mod-table-wrap"><table class="mod-table"><thead><tr><th>Xususiyat</th><th>Start</th><th>Pro</th></tr></thead>'
            '<tbody><tr><td>Oylik narx</td><td>$19</td><td>$59</td></tr><tr><td>API kirish</td><td>Cheklangan</td><td>To\'liq</td></tr>'
            '<tr><td>Yordam</td><td>Email</td><td>24/7</td></tr><tr><td>Jamoaviy ish</td><td>—</td><td>Bor</td></tr></tbody></table></div>'
        )
    if name == "interactive_terminal":
        return (
            '<h3 class="mod-title">AI terminal</h3>'
            '<div class="mod-terminal"><pre class="mod-term-out" data-term-out aria-live="polite">NeuralDesk demo. "help" deb yozing.</pre>'
            '<form class="mod-term-form" data-term-form><label class="mod-field"><span>Buyruq</span>'
            '<input type="text" name="cmd" maxlength="80" autocomplete="off"></label>'
            '<button class="btn btn-primary" type="submit">Yuborish</button></form></div>'
        )
    if name == "kinetic_marquee":
        words = ("Strategiya", "Brend", "Dizayn", "Veb", "Motion", "AI mahsulot")
        row = "".join(f'<span>{_esc(word)}</span><b>✦</b>' for word in words) * 2
        return f'<div class="mod-marquee" aria-hidden="true"><div class="mod-marquee-row">{row}</div></div>'
    if name == "parallax_banner":
        return (
            '<div class="mod-parallax" data-parallax><div><h3>G\'oya — shakl — natija</h3>'
            '<p>Har bir loyiha aniq biznes maqsaddan boshlanadi.</p></div></div>'
        )
    if name == "amenities_map":
        return (
            '<h3 class="mod-title">Infratuzilma</h3>'
            '<div class="mod-map"><ul><li data-map-item>Metro — 6 daqiqa</li><li data-map-item>Maktab — 4 daqiqa</li>'
            '<li data-map-item>Park — 8 daqiqa</li><li data-map-item>Supermarket — 3 daqiqa</li></ul>'
            '<svg viewBox="0 0 200 140" role="img" aria-label="Infratuzilma xaritasi">'
            '<rect x="4" y="4" width="192" height="132" rx="16" fill="none" stroke="currentColor" stroke-opacity="0.2"/>'
            '<path d="M20 110 C60 70 110 90 180 30" fill="none" stroke="currentColor" stroke-dasharray="4 5"/>'
            '<circle cx="48" cy="86" r="7" fill="currentColor"/><circle cx="100" cy="72" r="7" fill="currentColor"/>'
            '<circle cx="146" cy="48" r="7" fill="currentColor"/><circle cx="70" cy="40" r="7" fill="currentColor"/></svg></div>'
        )
    if name == "doctor_cards":
        cards = (("Dr. Malika Karimova", "Stomatolog", "12 yil tajriba"), ("Dr. Jasur Alimov", "Ortodont", "9 yil tajriba"),
                 ("Dr. Nilufar Yusupova", "Kosmetolog", "8 yil tajriba"))
        rows = "".join(f'<article class="mod-doctor"><h4>{_esc(n)}</h4><span>{_esc(r)}</span><p>{_esc(e)}</p></article>' for n, r, e in cards)
        return f'<h3 class="mod-title">Shifokorlar</h3><div class="mod-items">{rows}</div>'
    if name == "security_matrix":
        rows = (("3D Secure", "Bor"), ("Biometrik kirish", "Bor"), ("Amallar monitoringi", "24/7"), ("Shifrlash", "AES-256"))
        body = "".join(f"<tr><td>{_esc(k)}</td><td>{_esc(v)}</td></tr>" for k, v in rows)
        return (
            '<h3 class="mod-title">Xavfsizlik</h3><div class="mod-table-wrap"><table class="mod-table">'
            f'<thead><tr><th>Chora</th><th>Holat</th></tr></thead><tbody>{body}</tbody></table></div>'
        )
    if name == "hours_card":
        rows = (("Dushanba–Juma", "08:00–22:00"), ("Shanba", "09:00–23:00"), ("Yakshanba", "10:00–21:00"))
        body = "".join(f'<li><span>{_esc(d)}</span><strong>{_esc(h)}</strong></li>' for d, h in rows)
        return f'<h3 class="mod-title">Ish vaqti</h3><ul class="mod-hours" data-hours>{body}</ul>'
    if name == "spec_compare":
        rows = (("City EV", "420 km", "170 ot", "$28 900"), ("Grand SUV", "560 km", "310 ot", "$41 500"),
                ("Sport GT", "480 km", "530 ot", "$64 000"))
        body = "".join(f"<tr><td>{_esc(a)}</td><td>{_esc(b)}</td><td>{_esc(c)}</td><td>{_esc(d)}</td></tr>" for a, b, c, d in rows)
        return (
            '<h3 class="mod-title">Modellarni taqqoslash</h3><div class="mod-table-wrap"><table class="mod-table">'
            f'<thead><tr><th>Model</th><th>Zaxira</th><th>Quvvat</th><th>Narx</th></tr></thead><tbody>{body}</tbody></table></div>'
        )
    return ""  # noma'lum modul — jim stub emas, bo'sh chiqadi


def render_modules(brief: Dict[str, Any]) -> Dict[str, Any]:
    """Brifdagi `interactive_modules` ro'yxatidan HTML, CSS va JS yig'adi."""
    names: List[str] = []
    for raw in brief.get("interactive_modules") or []:
        name = str(raw)
        if name in names or name not in MODULE_TITLES:
            continue
        names.append(name)
    if not names:
        return {"html": "", "css": "", "js": "", "names": []}
    cards: List[str] = []
    for name in names:
        body = _body(name, brief)
        if not body:
            continue
        title = MODULE_TITLES.get(name, name)
        cards.append(
            f'<article class="mod-card reveal" data-mod-card="{_esc(name)}" data-reveal>'
            f'<p class="eyebrow"><span class="dot"></span>{_esc(title)}</p>{body}</article>'
        )
    if not cards:
        return {"html": "", "css": "", "js": "", "names": []}
    html_out = (
        '<section class="section modules-section" id="modullar" aria-label="Interaktiv modullar">'
        '<div class="container"><div class="section-head" data-reveal>'
        '<p class="eyebrow"><span class="dot"></span>Interaktiv</p>'
        '<h2>Sinab ko\'ring</h2>'
        '<p class="section-lede">Barcha modullar saytning o\'zida, tashqi kutubxonasiz ishlaydi.</p></div>'
        f'<div class="mod-grid">{"".join(cards)}</div></div></section>'
    )
    return {"html": html_out, "css": MODULES_CSS, "js": MODULES_JS, "names": names}


MODULES_CSS = r"""
/* Interaktiv modullar (flagship v2) */
.mod-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }
.mod-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 24px; color: var(--ink); }
.mod-card .eyebrow { margin-bottom: 10px; }
.mod-title { font-size: 1.18rem; margin: 0 0 16px; }
.mod-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
.mod-chip, .mod-swatch, .mod-mini, .mod-acc-btn {
  font: inherit; cursor: pointer; border-radius: 999px; border: 1px solid var(--line);
  background: transparent; color: var(--ink); padding: 8px 14px; transition: background 0.2s ease, border-color 0.2s ease;
}
.mod-chip.is-active, .mod-chip[aria-pressed="true"] { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
.mod-chip:hover, .mod-mini:hover, .mod-acc-btn:hover { border-color: var(--accent); }
.mod-items { display: grid; gap: 10px; margin-bottom: 14px; }
.mod-item { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; justify-content: space-between;
  padding: 12px 14px; border: 1px solid var(--line); border-radius: calc(var(--radius) - 4px); background: var(--bg); }
.mod-item strong { font-size: 0.98rem; }
.mod-item span { color: var(--muted); font-size: 0.86rem; flex: 1 1 120px; }
.mod-item[hidden] { display: none; }
.mod-mini { padding: 5px 11px; font-size: 0.82rem; }
.mod-result { color: var(--muted); font-size: 0.9rem; margin: 10px 0 0; }
.mod-result strong { color: var(--ink); }
.mod-field { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; font-size: 0.86rem; color: var(--muted); }
.mod-field input, .mod-field select {
  font: inherit; color: var(--ink); background: var(--bg); border: 1px solid var(--line);
  border-radius: 10px; padding: 10px 12px; width: 100%;
}
.mod-field input:focus-visible, .mod-field select:focus-visible, .mod-chip:focus-visible, .btn:focus-visible,
.mod-mini:focus-visible, .mod-acc-btn:focus-visible, .mod-tile:focus-visible, .mod-swatch:focus-visible {
  outline: 2px solid var(--accent); outline-offset: 2px;
}
.mod-error { color: #FF6B6B; font-size: 0.86rem; margin: 8px 0 0; }
.mod-confirm { color: var(--accent-2); font-weight: 600; margin: 12px 0 0; }
.mod-modal, .mod-drawer, .mod-lightbox {
  position: fixed; inset: 0; z-index: 120; display: grid; place-items: center; padding: 20px;
  background: rgba(4, 6, 10, 0.66); backdrop-filter: blur(6px);
}
.mod-modal[hidden], .mod-drawer[hidden], .mod-lightbox[hidden] { display: none; }
.mod-modal-card, .mod-drawer-card, .mod-lightbox-card {
  width: min(460px, 100%); max-height: 88vh; overflow: auto; background: var(--surface); color: var(--ink);
  border: 1px solid var(--line); border-radius: var(--radius); padding: 26px; box-shadow: 0 30px 80px -30px rgba(0,0,0,0.6);
}
.mod-modal-card h4, .mod-drawer-card h4, .mod-lightbox-card h4 { margin: 0 0 14px; font-size: 1.15rem; }
.mod-modal-actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 6px; }
.mod-cart-list { list-style: none; padding: 0; margin: 0 0 12px; display: grid; gap: 8px; }
.mod-cart-list li { display: flex; align-items: center; justify-content: space-between; gap: 8px;
  border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; font-size: 0.9rem; }
.mod-cart-list li span { color: var(--muted); }
.mod-promo { display: flex; align-items: flex-end; gap: 8px; margin: 10px 0; }
.mod-promo .mod-field { flex: 1; margin: 0; }
.mod-totals { display: grid; grid-template-columns: 1fr auto; gap: 6px 16px; margin: 12px 0 16px; font-size: 0.92rem; }
.mod-totals dt { color: var(--muted); } .mod-totals dd { margin: 0; text-align: right; }
.mod-specs { display: flex; flex-wrap: wrap; gap: 14px; color: var(--muted); font-size: 0.9rem; margin-top: 6px; }
.mod-specs strong { color: var(--ink); }
.mod-swatch { display: inline-flex; align-items: center; gap: 8px; }
.mod-swatch span { width: 14px; height: 14px; border-radius: 50%; background: var(--swatch); border: 1px solid var(--line); display: inline-block; }
.mod-swatch[aria-pressed="true"] { border-color: var(--accent); }
.mod-bars { display: grid; gap: 12px; }
.mod-bar { display: grid; grid-template-columns: 120px 1fr auto; align-items: center; gap: 10px; font-size: 0.88rem; }
.mod-bar i { display: block; height: 10px; border-radius: 999px; background: var(--line); overflow: hidden; position: relative; }
.mod-bar i::after { content: ""; position: absolute; inset: 0 auto 0 0; width: 0; border-radius: 999px;
  background: linear-gradient(90deg, var(--accent), var(--accent-2)); transition: width 1.1s ease; }
.mod-bar.is-animated i::after { width: var(--val, 60%); }
.mod-counters { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; text-align: center; }
.mod-counters strong { display: block; font-size: 1.6rem; } .mod-counters span { color: var(--muted); font-size: 0.8rem; }
.mod-tiers { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.mod-tiers article { border: 1px solid var(--line); border-radius: calc(var(--radius) - 4px); padding: 14px; background: var(--bg); }
.mod-tiers article.is-featured { border-color: var(--accent); }
.mod-tiers h4 { margin: 0 0 6px; } .mod-tiers p { color: var(--muted); font-size: 0.86rem; margin: 0 0 10px; }
.mod-plans { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.mod-plans article { border: 1px solid var(--line); border-radius: 12px; padding: 12px; background: var(--bg); }
.mod-plans h4 { margin: 0 0 4px; } .mod-plans p { margin: 0; color: var(--muted); }
.mod-countdown { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; text-align: center; }
.mod-countdown div { border: 1px solid var(--line); border-radius: 12px; padding: 12px 6px; background: var(--bg); }
.mod-countdown strong { display: block; font-size: 1.5rem; } .mod-countdown span { color: var(--muted); font-size: 0.78rem; }
.mod-telemetry { display: grid; gap: 2px; }
.mod-gallery { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.mod-tile { cursor: pointer; border: 1px solid var(--line); border-radius: calc(var(--radius) - 4px); min-height: 120px;
  padding: 14px; display: flex; flex-direction: column; justify-content: flex-end; text-align: left; font: inherit; color: var(--ink);
  background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 26%, var(--surface)), var(--bg)); }
.mod-tile span { color: var(--muted); font-size: 0.8rem; }
.mod-gallery.is-parallax .mod-tile:nth-child(2) { transform: translateY(14px); }
.mod-acc { display: grid; gap: 8px; }
.mod-acc-btn { border-radius: 10px; text-align: left; width: 100%; }
.mod-acc-panel { padding: 10px 14px; color: var(--muted); font-size: 0.9rem; border-left: 2px solid var(--accent); }
.mod-table-wrap { overflow-x: auto; }
.mod-table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
.mod-table th, .mod-table td { padding: 9px 10px; border-bottom: 1px solid var(--line); text-align: left; }
.mod-table th { color: var(--muted); font-weight: 600; }
.mod-terminal { background: #05070C; color: #D7E3F4; border-radius: 12px; padding: 14px; border: 1px solid var(--line); }
.mod-term-out { margin: 0 0 12px; max-height: 180px; overflow: auto; white-space: pre-wrap; font-size: 0.84rem; line-height: 1.55; }
.mod-term-form { display: flex; align-items: flex-end; gap: 8px; }
.mod-term-form .mod-field { flex: 1; margin: 0; color: #9AA8C2; }
.mod-term-form input { background: #0B1019; color: #EDF2FB; }
.mod-marquee { overflow: hidden; border-block: 1px solid var(--line); padding: 14px 0; }
.mod-marquee-row { display: inline-flex; gap: 22px; white-space: nowrap; animation: mod-marquee 22s linear infinite; }
.mod-marquee-row span { font-family: var(--font-display); font-size: 1.3rem; }
.mod-marquee-row b { color: var(--accent); }
.mod-marquee:hover .mod-marquee-row { animation-play-state: paused; }
.mod-parallax { min-height: 180px; display: grid; align-items: center; padding: 24px; border-radius: var(--radius);
  border: 1px solid var(--line); background: linear-gradient(120deg, color-mix(in srgb, var(--accent) 22%, var(--surface)), var(--bg)); }
.mod-map { display: grid; grid-template-columns: 1fr 1.1fr; gap: 16px; align-items: center; }
.mod-map ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.mod-map li { padding: 9px 12px; border: 1px solid var(--line); border-radius: 10px; background: var(--bg); font-size: 0.9rem; }
.mod-map svg { width: 100%; height: auto; color: var(--accent); }
.mod-doctor { border: 1px solid var(--line); border-radius: calc(var(--radius) - 4px); padding: 14px; background: var(--bg); }
.mod-doctor h4 { margin: 0 0 2px; } .mod-doctor span { color: var(--accent-2); font-size: 0.82rem; }
.mod-doctor p { color: var(--muted); font-size: 0.86rem; margin: 6px 0 0; }
.mod-hours { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.mod-hours li { display: flex; justify-content: space-between; padding: 9px 12px; border: 1px solid var(--line); border-radius: 10px; background: var(--bg); font-size: 0.9rem; }
.mod-hours li.is-today { border-color: var(--accent); }
@keyframes mod-marquee { from { transform: translateX(0); } to { transform: translateX(-50%); } }
@media (max-width: 860px) {
  .mod-grid { grid-template-columns: 1fr; }
  .mod-map { grid-template-columns: 1fr; }
}
@media (max-width: 560px) {
  .mod-counters, .mod-countdown { grid-template-columns: repeat(2, 1fr); }
  .mod-tiers, .mod-plans { grid-template-columns: 1fr; }
  .mod-gallery { grid-template-columns: 1fr 1fr; }
  .mod-bar { grid-template-columns: 1fr auto; }
  .mod-bar i { grid-column: 1 / -1; order: 3; }
}
"""


MODULES_JS = r"""
/* Conduit interaktiv modullar — vanilla JS, XSS-xavfsiz (textContent). */
(function () {
  "use strict";
  var doc = document;

  function el(tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }
  function money(value) {
    var num = Math.round(Number(value) || 0);
    return String(num).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " so'm";
  }
  function all(selector, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(selector)); }
  function find(selector, root) { return (root || doc).querySelector(selector); }
  function isOpen(node) { return node && !node.hasAttribute("hidden"); }
  function openDialog(node, trigger) {
    if (!node) return;
    node.hidden = false;
    node.setAttribute("data-return-focus", trigger ? trigger.id || "" : "");
    node._trigger = trigger || null;
    var focusable = node.querySelector("input, select, button, [tabindex]");
    if (focusable) focusable.focus();
  }
  function closeDialog(node) {
    if (!node) return;
    node.hidden = true;
    if (node._trigger && typeof node._trigger.focus === "function") node._trigger.focus();
  }
  var openLayer = null;
  doc.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    if (openLayer && isOpen(openLayer)) { closeDialog(openLayer); openLayer = null; return; }
    all(".mod-modal, .mod-drawer, .mod-lightbox").forEach(function (node) {
      if (isOpen(node)) closeDialog(node);
    });
  });

  /* 1) Filtrlar */
  all("[data-mod-card]").forEach(function (card) {
    var chips = all(".mod-chip[data-filter]", card);
    if (chips.length) {
      chips.forEach(function (chip) {
        chip.addEventListener("click", function () {
          var value = chip.getAttribute("data-filter");
          chips.forEach(function (other) {
            other.classList.toggle("is-active", other === chip);
            other.setAttribute("aria-pressed", other === chip ? "true" : "false");
          });
          var shown = 0;
          all("[data-filter-item]", card).forEach(function (item) {
            var show = value === "all" || item.getAttribute("data-filter-item") === value;
            item.hidden = !show;
            if (show) shown += 1;
          });
          var result = find("[data-filter-result]", card);
          if (result) result.textContent = shown + " ta natija";
        });
      });
    }
    /* 2) Bron modali */
    all("[data-open-modal]", card).forEach(function (trigger) {
      trigger.addEventListener("click", function () {
        var modal = find('.mod-modal[data-modal="' + trigger.getAttribute("data-open-modal") + '"]', doc);
        openDialog(modal, trigger);
        openLayer = modal;
      });
    });
    all("[data-modal]", card).forEach(function (modal) {
      all("[data-close-modal]", modal).forEach(function (btn) {
        btn.addEventListener("click", function () { closeDialog(modal); openLayer = null; });
      });
      var form = find("[data-modal-form]", modal);
      if (!form) return;
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var error = find(".mod-error", modal);
        var confirm = find("[data-confirm]", modal);
        var missing = all("input[required]", form).some(function (input) { return !String(input.value || "").trim(); });
        if (error) error.hidden = missing ? false : true;
        if (missing) {
          if (error) error.textContent = "Iltimos, majburiy maydonlarni to'ldiring.";
          if (confirm) confirm.hidden = true;
          return;
        }
        var code = form.getAttribute("data-prefix") + "-" + String(1000 + Math.floor(Math.random() * 9000));
        if (confirm) {
          confirm.textContent = (form.getAttribute("data-ok") || "Band qilindi.") + " Kod: #" + code;
          confirm.hidden = false;
        }
        form.reset();
      });
    });

    /* 3) Savat + promo + wishlist */
    var drawer = find("[data-cart-drawer]", card);
    if (drawer) {
      var cart = {};
      var promo = 0;
      var catalog = all("[data-add-cart]", card);
      var renderCart = function () {
        var list = find("[data-cart-list]", drawer);
        if (!list) return;
        while (list.firstChild) list.removeChild(list.firstChild);
        var subtotal = 0;
        var count = 0;
        Object.keys(cart).forEach(function (name) {
          var entry = cart[name];
          subtotal += entry.price * entry.qty;
          count += entry.qty;
          var li = el("li");
          li.appendChild(el("strong", "", name));
          li.appendChild(el("span", "", money(entry.price * entry.qty)));
          var minus = el("button", "mod-mini", "−");
          minus.type = "button";
          minus.setAttribute("aria-label", name + " kamaytirish");
          minus.addEventListener("click", function () {
            entry.qty -= 1;
            if (entry.qty <= 0) delete cart[name];
            renderCart();
          });
          var plus = el("button", "mod-mini", "+");
          plus.type = "button";
          plus.setAttribute("aria-label", name + " oshirish");
          plus.addEventListener("click", function () { entry.qty += 1; renderCart(); });
          var remove = el("button", "mod-mini", "O'chirish");
          remove.type = "button";
          remove.addEventListener("click", function () { delete cart[name]; renderCart(); });
          li.appendChild(minus); li.appendChild(plus); li.appendChild(remove);
          list.appendChild(li);
        });
        var empty = find("[data-cart-empty]", drawer);
        if (empty) empty.hidden = count > 0;
        var discount = Math.round(subtotal * promo);
        var sub = find("[data-cart-subtotal]", drawer);
        var dis = find("[data-cart-discount]", drawer);
        var tot = find("[data-cart-total]", drawer);
        if (sub) sub.textContent = money(subtotal);
        if (dis) dis.textContent = money(discount);
        if (tot) tot.textContent = money(subtotal - discount);
        var confirm = find("[data-cart-confirm]", drawer);
        if (confirm) confirm.hidden = true;
      };
      catalog.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var item = btn.closest("[data-product]");
          if (!item) return;
          var name = item.getAttribute("data-product");
          var price = Number(item.getAttribute("data-price")) || 0;
          if (!cart[name]) cart[name] = { price: price, qty: 0 };
          cart[name].qty += 1;
          renderCart();
          var trigger = find("[data-open-cart]", card);
          openDialog(drawer, trigger);
          openLayer = drawer;
        });
      });
      var openBtn = find("[data-open-cart]", card);
      if (openBtn) openBtn.addEventListener("click", function () { renderCart(); openDialog(drawer, openBtn); openLayer = drawer; });
      all("[data-close-cart]", drawer).forEach(function (btn) {
        btn.addEventListener("click", function () { closeDialog(drawer); openLayer = null; });
      });
      var promoForm = find("[data-promo-form]", drawer);
      if (promoForm) {
        promoForm.addEventListener("submit", function (event) {
          event.preventDefault();
          var input = find("input", promoForm);
          var error = find("[data-promo-error]", drawer);
          var code = String((input && input.value) || "").trim().toUpperCase();
          var table = { SAVE10: 0.10, CONDUIT15: 0.15, VIP20: 0.20 };
          if (table[code]) {
            promo = table[code];
            if (error) error.hidden = true;
          } else {
            promo = 0;
            if (error) { error.textContent = "Promo kod noto'g'ri. SAVE10 yoki CONDUIT15 ni sinang."; error.hidden = false; }
          }
          renderCart();
        });
      }
      var checkout = find("[data-checkout]", drawer);
      if (checkout) {
        checkout.addEventListener("click", function () {
          var total = find("[data-cart-total]", drawer);
          var confirm = find("[data-cart-confirm]", drawer);
          if (confirm) {
            confirm.textContent = "Buyurtma qabul qilindi. Kod: #" + String(1000 + Math.floor(Math.random() * 9000)) + " · " + (total ? total.textContent : "");
            confirm.hidden = false;
          }
        });
      }
    }
    /* Wishlist */
    var wishButtons = all("[data-wish]", card);
    if (wishButtons.length) {
      wishButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var on = btn.getAttribute("aria-pressed") !== "true";
          btn.setAttribute("aria-pressed", on ? "true" : "false");
          btn.textContent = on ? "♥" : "♡";
          var total = wishButtons.filter(function (b) { return b.getAttribute("aria-pressed") === "true"; }).length;
          var out = find("[data-wish-count]", card);
          if (out) out.textContent = "Sevimlilar: " + total;
        });
      });
    }

    /* 4) Konfigurator — narx, TDP, PSU va 3D sahnaga signal */
    var config = find("[data-configurator]", card);
    if (config) {
      var updateConfig = function () {
        var gpu = find('select[name="gpu"]', config);
        var ram = find('select[name="ram"]', config);
        var rgb = find('select[name="rgb"]', config);
        var gpuOpt = gpu && gpu.options[gpu.selectedIndex];
        var ramOpt = ram && ram.options[ram.selectedIndex];
        var base = Number(gpuOpt && gpuOpt.getAttribute("data-price")) || 0;
        var total = base + (Number(ramOpt && ramOpt.getAttribute("data-price")) || 0);
        var tdp = (Number(gpuOpt && gpuOpt.getAttribute("data-tdp")) || 115) + 65;
        var psu = Math.ceil((tdp * 1.6) / 50) * 50;
        var tdpOut = find("[data-cfg-tdp]", card);
        var psuOut = find("[data-cfg-psu]", card);
        var priceOut = find("[data-cfg-price]", card);
        if (tdpOut) tdpOut.textContent = tdp + " W";
        if (psuOut) psuOut.textContent = psu + " W";
        if (priceOut) priceOut.textContent = money(total);
        var payload = { gpu: gpu ? gpu.value : "", tdp: tdp, psu: psu, rgb: rgb ? rgb.value : "ice", price: total };
        window.__conduitConfig = payload;
        var evt;
        try { evt = new CustomEvent("conduit:config", { detail: payload }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:config", false, false, payload); }
        doc.dispatchEvent(evt);
      };
      all("select", config).forEach(function (select) { select.addEventListener("change", updateConfig); });
      updateConfig();
    }

    /* 5) Paint / trim konfiguratori */
    var paintButtons = all("[data-paint]", card);
    if (paintButtons.length) {
      var paintName = find("[data-paint-name]", card);
      var paintPrice = find("[data-paint-price]", card);
      var wheel = find('select[name="wheel"]', card);
      var paintBase = 28900;
      var updatePaint = function () {
        var extra = wheel ? Number(wheel.options[wheel.selectedIndex].getAttribute("data-price")) || 0 : 0;
        if (paintPrice) paintPrice.textContent = String(paintBase + Math.round(extra / 100)) + " USD";
        var colorHex = "111318";
        paintButtons.forEach(function (btn) {
          if (btn.getAttribute("aria-pressed") === "true") colorHex = btn.getAttribute("data-paint");
        });
        window.__conduitConfig = { paint: "#" + colorHex.replace("#", ""), wheel: wheel ? wheel.value : "18" };
        var evt;
        try { evt = new CustomEvent("conduit:config", { detail: window.__conduitConfig }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:config", false, false, window.__conduitConfig); }
        doc.dispatchEvent(evt);
      };
      paintButtons.forEach(function (btn) {
        btn.setAttribute("aria-pressed", btn.getAttribute("data-name") === "Obsidian" ? "true" : "false");
        btn.addEventListener("click", function () {
          paintButtons.forEach(function (other) { other.setAttribute("aria-pressed", other === btn ? "true" : "false"); });
          if (paintName) paintName.textContent = btn.getAttribute("data-name");
          updatePaint();
        });
      });
      if (wheel) wheel.addEventListener("change", updatePaint);
      updatePaint();
    }

    /* 6) Variant tanlagich */
    var sizeButtons = all("[data-size]", card);
    if (sizeButtons.length) {
      var sizes = ["XS", "S", "M", "L", "XL"];
      var prices = { XS: 470000, S: 480000, M: 490000, L: 500000, XL: 520000 };
      var colors = { "Qora": "111111", "Krem": "EDE6DA", "Zaytun": "5B6B3A" };
      var updateVariant = function () {
        var size = "M"; var color = "Qora";
        sizeButtons.forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") size = b.getAttribute("data-size"); });
        all("[data-variant]", card).forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") color = b.getAttribute("data-name"); });
        var s = find("[data-variant-size]", card); var c = find("[data-variant-color]", card); var p = find("[data-variant-price]", card);
        if (s) s.textContent = size; if (c) c.textContent = color; if (p) p.textContent = money(prices[size] || 490000);
        window.__conduitConfig = { size: size, color: "#" + (colors[color] || "111111") };
        var evt;
        try { evt = new CustomEvent("conduit:config", { detail: window.__conduitConfig }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:config", false, false, window.__conduitConfig); }
        doc.dispatchEvent(evt);
      };
      sizeButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          sizeButtons.forEach(function (other) {
            other.classList.toggle("is-active", other === btn);
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          updateVariant();
        });
      });
      all("[data-variant]", card).forEach(function (btn) {
        btn.setAttribute("aria-pressed", btn.getAttribute("data-name") === "Qora" ? "true" : "false");
        btn.addEventListener("click", function () {
          all("[data-variant]", card).forEach(function (other) { other.setAttribute("aria-pressed", other === btn ? "true" : "false"); });
          updateVariant();
        });
      });
      updateVariant();
    }

    /* 7) Kalkulyatorlar */
    var calc = find("[data-calc]", card);
    if (calc) {
      var kind = calc.getAttribute("data-calc");
      var out = find("[data-calc-out]", card);
      var value = function (name) { var input = find('[name="' + name + '"]', calc); return input ? Number(input.value) || 0 : 0; };
      var runCalc = function () {
        if (!out) return;
        if (kind === "mortgage_calc") {
          var price = value("price") * 1000000;
          var principal = price * (1 - value("down") / 100);
          var rate = value("rate") / 100 / 12;
          var months = Math.max(1, value("years") * 12);
          var monthly = rate > 0 ? principal * rate / (1 - Math.pow(1 + rate, -months)) : principal / months;
          out.textContent = money(monthly);
        } else if (kind === "roi_fee_calc") {
          var amount = value("amount");
          out.textContent = money(amount * value("fee") / 100 * Math.max(1, value("months")));
        } else if (kind === "bmi_goal_calc") {
          var h = value("height") / 100;
          var bmi = h > 0 ? value("weight") / (h * h) : 0;
          var label = bmi < 18.5 ? "kam vazn" : bmi < 25 ? "normal" : bmi < 30 ? "ortiqcha vazn" : "semizlik";
          out.textContent = bmi.toFixed(1) + " (" + label + ")";
        } else if (kind === "range_calc") {
          var hours = value("speed") > 0 ? value("distance") / value("speed") : 0;
          var stops = Math.max(0, Math.ceil((value("distance") - 380) / 300));
          out.textContent = hours.toFixed(1) + " soat · " + stops + " quvvatlash to'xtashi";
        } else if (kind === "quote_estimator") {
          var zone = find('[name="zone"]', calc);
          var z = zone ? zone.value : "shahar";
          var factor = z === "xalqaro" ? 1.9 : z === "viloyat" ? 1.35 : 1;
          var total = (120000 + value("distance") * 520 * factor + value("weight") * 95 * factor);
          out.textContent = money(total);
        }
      };
      all("input, select", calc).forEach(function (input) {
        input.addEventListener("input", runCalc);
        input.addEventListener("change", runCalc);
      });
      runCalc();
    }

    /* 8) Countdown */
    var cd = find("[data-countdown]", card);
    if (cd) {
      var target = new Date(cd.getAttribute("data-countdown")).getTime();
      var tick = function () {
        var diff = Math.max(0, target - Date.now());
        var d = Math.floor(diff / 86400000);
        var h = Math.floor(diff / 3600000) % 24;
        var m = Math.floor(diff / 60000) % 60;
        var s = Math.floor(diff / 1000) % 60;
        var set = function (key, val) { var node = find('[data-cd="' + key + '"]', cd); if (node) node.textContent = String(val).padStart(2, "0"); };
        set("d", d); set("h", h); set("m", m); set("s", s);
      };
      tick();
      setInterval(tick, 1000);
    }

    /* 9) Currency switch */
    var currencyButtons = all("[data-currency]", card);
    if (currencyButtons.length) {
      var note = find("[data-currency-note]", card);
      var applyCurrency = function (code) {
        all("[data-price-usd]").forEach(function (node) {
          var usd = Number(node.getAttribute("data-price-usd")) || 0;
          node.textContent = code === "UZS" ? money(usd * 12650) : "$" + String(usd);
        });
        if (note) note.textContent = code;
      };
      currencyButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          currencyButtons.forEach(function (other) {
            other.classList.toggle("is-active", other === btn);
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          applyCurrency(btn.getAttribute("data-currency"));
        });
      });
    }

    /* 10) Pricing toggle */
    var billingButtons = all("[data-billing]", card);
    if (billingButtons.length) {
      billingButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var mode = btn.getAttribute("data-billing");
          billingButtons.forEach(function (other) {
            other.classList.toggle("is-active", other === btn);
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          all("[data-monthly]", card).forEach(function (node) {
            node.textContent = mode === "annual" ? node.getAttribute("data-annual") : node.getAttribute("data-monthly");
          });
        });
      });
    }

    /* 11) Day / night */
    var dayNight = find("[data-daynight]", card);
    if (dayNight) {
      dayNight.addEventListener("click", function () {
        var night = dayNight.getAttribute("aria-pressed") !== "true";
        dayNight.setAttribute("aria-pressed", night ? "true" : "false");
        dayNight.textContent = night ? "Kunduz rejimini yoqish" : "Tun rejimini yoqish";
        var note = find("[data-daynight-note]", card);
        if (note) note.textContent = night ? "tun" : "kunduz";
        doc.body.classList.toggle("is-night", night);
        var evt;
        try { evt = new CustomEvent("conduit:scene-command", { detail: { command: "daynight", value: night ? "night" : "day" } }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:scene-command", false, false, { command: "daynight", value: night ? "night" : "day" }); }
        doc.dispatchEvent(evt);
      });
    }

    /* 12) Route telemetry (Haversine) */
    var fromSel = find("[data-route-from]", card);
    var toSel = find("[data-route-to]", card);
    if (fromSel && toSel) {
      var coords = { "Toshkent": [41.2995, 69.2401], "Samarqand": [39.6542, 66.9597], "Buxoro": [39.7747, 64.4286], "Xiva": [41.3783, 60.3639], "Almaty": [43.2389, 76.8897] };
      toSel.selectedIndex = Math.min(1, toSel.options.length - 1);
      var haversine = function (a, b) {
        var R = 6371; var toRad = Math.PI / 180;
        var dLat = (b[0] - a[0]) * toRad; var dLon = (b[1] - a[1]) * toRad;
        var s = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a[0] * toRad) * Math.cos(b[0] * toRad) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
        return 2 * R * Math.asin(Math.sqrt(s));
      };
      var updateRoute = function () {
        var a = coords[fromSel.value] || coords["Toshkent"];
        var b = coords[toSel.value] || coords["Samarqand"];
        var km = haversine(a, b) * 1.18;
        var hours = km / 80 + 0.4;
        var distance = find("[data-route-distance]", card); var time = find("[data-route-time]", card); var price = find("[data-route-price]", card);
        if (distance) distance.textContent = Math.round(km) + " km";
        if (time) time.textContent = Math.floor(hours) + " soat " + Math.round((hours % 1) * 60) + " daqiqa";
        if (price) price.textContent = money(km * 60 + 180000);
      };
      fromSel.addEventListener("change", updateRoute);
      toSel.addEventListener("change", updateRoute);
      updateRoute();
    }

    /* 13) Lightbox */
    var lightbox = find("[data-lightbox]", card);
    if (lightbox) {
      all("[data-lightbox-open]", card).forEach(function (tile) {
        tile.addEventListener("click", function () {
          var title = find("[data-lightbox-title]", lightbox);
          var caption = find("[data-lightbox-caption]", lightbox);
          if (title) title.textContent = tile.getAttribute("data-lightbox-open");
          if (caption) caption.textContent = tile.getAttribute("data-caption");
          openDialog(lightbox, tile); openLayer = lightbox;
        });
      });
      all("[data-lightbox-close]", lightbox).forEach(function (btn) {
        btn.addEventListener("click", function () { closeDialog(lightbox); openLayer = null; });
      });
    }

    /* 14) Accordion */
    all("[data-acc-btn]", card).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var panel = btn.nextElementSibling;
        var open = btn.getAttribute("aria-expanded") !== "true";
        btn.setAttribute("aria-expanded", open ? "true" : "false");
        if (panel) panel.hidden = !open;
      });
    });

    /* 15) Tiers */
    all("[data-tier]", card).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var out = find("[data-tier-out]", card);
        if (out) out.textContent = "Tanlangan tarif: " + btn.getAttribute("data-tier") + ". Ro'yxatdan o'tish uchun bog'laning.";
      });
    });

    /* 16) Terminal */
    var termForm = find("[data-term-form]", card);
    if (termForm) {
      var termOut = find("[data-term-out]", card);
      var history = [];
      var print = function (line) { history.push(line); if (history.length > 14) history.shift(); if (termOut) termOut.textContent = history.join("\n"); };
      termForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var input = find("input", termForm);
        var cmd = String((input && input.value) || "").trim();
        if (!cmd) return;
        print("> " + cmd);
        var low = cmd.toLowerCase();
        if (low === "help") print("help · status · ask <savol> · clear");
        else if (low === "status") print("NeuralDesk: 99.95% uptime · 180 ms o'rtacha javob");
        else if (low === "clear") { history = []; if (termOut) termOut.textContent = ""; }
        else if (low.indexOf("ask ") === 0) print("Agent: savolingiz qabul qilindi va navbatga qo'yildi — demo rejim.");
        else print("Noma'lum buyruq. 'help' deb yozing.");
        if (input) input.value = "";
      });
    }
  });

  /* 17) Scroll-triggered bars, counters, hours */
  var animateCounters = function (root) {
    all("[data-count]", root || doc).forEach(function (node) {
      if (node.getAttribute("data-animate-done") === "1") return;
      node.setAttribute("data-animate-done", "1");
      var target = Number(node.getAttribute("data-count")) || 0;
      var decimals = Number(node.getAttribute("data-decimals")) || 0;
      var suffix = node.getAttribute("data-suffix") || "";
      var start = null;
      var step = function (ts) {
        if (!start) start = ts;
        var p = Math.min(1, (ts - start) / 900);
        var val = target * (1 - Math.pow(1 - p, 3));
        node.textContent = (decimals ? val.toFixed(decimals) : String(Math.round(val))) + suffix;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  };
  var activate = function (node) {
    if (node.getAttribute("data-animated") === "1") return;
    node.setAttribute("data-animated", "1");
    all(".mod-bar", node).forEach(function (bar) { bar.classList.add("is-animated"); });
    animateCounters(node);
  };
  var cards = all("[data-mod-card]");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { if (entry.isIntersecting) { activate(entry.target); io.unobserve(entry.target); } });
    }, { threshold: 0.2 });
    cards.forEach(function (card) { io.observe(card); });
  } else {
    cards.forEach(activate);
  }
})();
"""
