"""Universal ko'p-sohali arxetip registri (flagship studio v2).

Har bir arxetip — alohida sanoat yo'nalishi: palitra, shrift jufti, band
ritmi (yorug'/to'q almashinuv), Three.js sahna, interaktiv modullar,
foto qidiruv so'roflari va real kontent. `site_builder`, `site_spec`,
`site_images`, `design_studio` shu yagona registrdan oziqlanadi.

Tokenlar formati `design_studio` bilan bir xil (rang, tipografiya, radius,
masofa, band ritmi) — sayt va UI mockup bir tizimda qoladi.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

# Har bir tema uchun to'q/yorug' kontrast talabi (WCAG AA).
AA_TEXT = 4.5

ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "travel": {
        "label": "Sayohat",
        "niche": "default",
        "mood": "Sunlit editorial luxury",
        "keywords": (
            "sayohat", "tur", "turlar", "travel", "tour", "voyage", "safari", "sayohat agentligi",
            "marshrut", "itinerary", "dengiz bo'yi", "kurort", "resort", "ekskursiya", "aviachipta",
            "mehmonxona", "hotel", "hostel", "dam olish",
        ),
        "own_copy": True,
        "scene3d": "globe_routes",
        "modules": ["trip_finder", "booking_modal", "route_telemetry_card", "currency_switch", "day_night_toggle"],
        "photos": ["samarkand registan architecture", "desert dunes sunset", "mountain lake travel", "old city street silk road"],
        "theme": {
            "fonts": ("Playfair Display", "Outfit"),
            "radius": "22px",
            "colors": {
                "bg": "#FAF7F2", "surface": "#FFFFFF", "ink": "#14213D", "muted": "#4E5A72",
                "line": "rgba(20,33,61,0.12)", "accent": "#D95D39", "accent_ink": "#1B0D08",
                "accent2": "#0E7C7B", "glow1": "rgba(217,93,57,0.22)", "glow2": "rgba(14,124,123,0.16)",
            },
            "bands": {
                "bg": "#14213D", "surface": "#1D2F55", "ink": "#FAF7F2", "muted": "#C3CEE0",
                "line": "rgba(250,247,242,0.16)",
            },
        },
        "pricing": (
            "Marshrut paketlari",
            "Narx ikki kishilik guruh uchun. Aviachipta va mehmonxona kiritilgan.",
            [
                ("Shahar atrofi — 3 kun", "$420", "/ kishi", ["2 kecha mehmonxona", "Ekskursiya guruhi", "Aeroport transferi"], False),
                ("Ipak yo'li — 7 kun", "$980", "/ kishi", ["6 kecha 4* mehmonxona", "Shaxsiy gid", "Temir yo'l chiptasi", "Nonushta"], True),
                ("Maxsus safar", "Kelishiladi", "", ["Individual marshrut", "Shaxsiy haydovchi", "VIP mehmonxonalar"], False),
            ],
        ),
        "copy": {
            "label": "Sayohat studiyasi",
            "brand": "Silk Road Voyages",
            "hero_badge": "Yozgi marshrutlar — erta bron 10% chegirma",
            "note": "Bepul maslahat — 20 daqiqada individual marshrut tuzib beramiz.",
            "features_title": "Har safar — yangi hikoya",
            "features_lede": "Kichik guruhlar, tekshirilgan mehmonxonalar va mahalliy gidlar.",
            "cta_title": "Marshrutingizni tanlang",
            "cta_text": "Sanalar va yo'nalishni ayting — 1 ish kunida to'liq reja va narxni yuboramiz.",
            "contact_hint": "Dushanba–shanba 9:00–19:00",
            "headline": "Dunyoni <span class=\"grad\">esda qoladigan</span> marshrutlar bilan kashf eting",
            "subhead": "Ipak yo'li shaharlari, tog' ko'llari va cho'l kechalari. Kichik guruhlar, mahalliy gidlar va tashvishsiz logistika.",
            "primary": "Marshrut tanlash",
            "secondary": "Yo'nalishlar",
            "stats": [("120+", "Marshrut"), ("18", "Mamlakat"), ("4.9", "Sayohatchi bahosi"), ("24/7", "Qo'llab-quvvatlash")],
            "features": [
                ("pin", "Mahalliy gidlar", "Har shaharda o'sha yerda yashaydigan, tarixni biladigan gidlar."),
                ("shield-check", "Tekshirilgan mehmonxona", "Faqat o'zimiz ko'rgan mehmonxona va transferlar."),
                ("users", "Kichik guruh", "12 kishigacha — shoshilmasdan, hamma savolga javob bor."),
            ],
            "showcase": [
                ("Ipak yo'li shaharlari", "Samarqand, Buxoro va Xiva — 7 kunlik madaniy yo'l."),
                ("Tog' va ko'llar", "Chimyon va Issiqko'l bo'ylab 4 kunlik yurish."),
                ("Cho'l kechalari", "Qizilqumda yulduzlar ostida chodir va karvon tajribasi."),
            ],
            "quote": ("Sayyohlik guruhi kichik edi, gid esa har toshning tarixini bilardi. Reja bir daqiqa ham buzilmadi.", "Malika R.", "Sayohatchi, Toshkent"),
            "faq": [
                ("Marshrutni o'zgartira olamanmi?", "Ha, bron qilishdan oldin istalgan tafsilotni almashtiramiz."),
                ("Viza yordam boryapti?", "Ha, kerakli hujjatlar ro'yxati va elchixona uchun tayyorlovni beramiz."),
                ("To'lov qanday?", "30% avans, qolgani safardan 14 kun oldin."),
            ],
        },
    },
    "hardware_pc": {
        "label": "Kompyuter texnikasi",
        "niche": "shop",
        "mood": "Industrial dark graphite ↔ brushed titanium",
        "keywords": (
            "kompyuter", "pc", "computer", "noutbuk", "laptop", "gaming", "gamer", "gpu", "videokarta",
            "protsessor", "hardware", "texnika do'koni", "sistem blok", "monitor", "komplektuyushchiy",
        ),
        "own_copy": True,
        "scene3d": "product_rig_rgb",
        "modules": ["configurator", "benchmark_bars", "cart_drawer", "currency_switch"],
        "photos": ["gaming pc rgb setup", "graphics card hardware", "mechanical keyboard desk", "computer components closeup"],
        "theme": {
            "fonts": ("Space Grotesk", "Inter"),
            "radius": "16px",
            "colors": {
                "bg": "#0A0B0E", "surface": "#13151A", "ink": "#F4F5F7", "muted": "#A7AEBB",
                "line": "rgba(244,245,247,0.12)", "accent": "#FF5500", "accent_ink": "#0A0B0E",
                "accent2": "#9FB4CC", "glow1": "rgba(255,85,0,0.28)", "glow2": "rgba(159,180,204,0.18)",
            },
            "bands": {
                "bg": "#EEF0F3", "surface": "#FFFFFF", "ink": "#0C0E12", "muted": "#4A5260",
                "line": "rgba(12,14,18,0.12)",
            },
        },
        "pricing": (
            "Tayyor konfiguratsiyalar",
            "Har bir tizim yig'ilgan, sinovdan o'tgan va 24 oy kafolat bilan.",
            [
                ("Start — RTX 4060", "9 800 000", "so'm", ["Ryzen 5 7500F", "16 GB DDR5", "512 GB NVMe", "RTX 4060 8GB"], False),
                ("Pro — RTX 4070 Super", "16 400 000", "so'm", ["Ryzen 7 7800X3D", "32 GB DDR5", "1 TB NVMe", "RGB sovutish"], True),
                ("Titan — RTX 4090", "42 000 000", "so'm", ["i9-14900K", "64 GB DDR5", "2 TB NVMe", "360mm suyuq sovutish"], False),
            ],
        ),
        "copy": {
            "label": "PC va gaming texnika",
            "brand": "Nexus Hardware",
            "hero_badge": "Yig'ilgan tizimlar — ertaga yetkazib berish",
            "note": "Har bir tizim 3 soatlik stress-testdan o'tadi.",
            "features_title": "Yig'ilgan, sinovdan o'tgan, kafolatlangan",
            "features_lede": "Komponentlar, sovutish va kabel boshqaruvi — hammasi bir standard bo'yicha.",
            "cta_title": "Konfiguratorni oching",
            "cta_text": "Byudjet va vazifani tanlang — tizimni yig'ib, FPS natijalarini ko'rsatamiz.",
            "contact_hint": "Dushanba–shanba 10:00–20:00",
            "headline": "O'yin va ish uchun <span class=\"grad\">kuchli tizimlar</span>",
            "subhead": "RTX videokartalar, DDR5 xotira va jim sovutish. Har bir sistem blok yig'ilgandan keyin stress-testdan o'tadi.",
            "primary": "Konfigurator",
            "secondary": "Tayyor tizimlar",
            "stats": [("3 200+", "Yig'ilgan tizim"), ("24 oy", "Kafolat"), ("4.9", "Xaridor bahosi"), ("48 soat", "Yetkazib berish")],
            "features": [
                ("zap", "Stress-test", "Har bir tizim 3 soat yuklama ostida GPU, CPU va harorat bo'yicha tekshiriladi."),
                ("shield-check", "24 oy kafolat", "Komponentlar rasmiy kafolat bilan, servis shu yerda."),
                ("chart", "Haqiqiy FPS", "Sotib olishdan oldin o'yinlarda o'lchangan FPS jadvali."),
            ],
            "showcase": [
                ("Gaming rig", "RTX 4070 Super va Ryzen 7 — 1440p da 144 FPS."),
                ("Ish stansiyasi", "Render va montaj uchun 64 GB xotira va tez NVMe."),
                ("Noutbuklar", "Oflayn ish uchun yengil, batareyasi uzoq modellar."),
            ],
            "quote": ("Konfigurator narxni darhol ko'rsatdi, tizim esa va'da qilingan kuni keldi. Harorat 62 darajadan oshmadi.", "Aziz K.", "Xaridor"),
            "faq": [
                ("Kafolat qanday ishlaydi?", "Har bir komponentga 24 oy, servis shu yerning o'zida."),
                ("Mastobr (upgrade) qilasizmi?", "Ha, eski qismlarni hisobga olib yangilaymiz."),
                ("To'lov bo'lib bo'ladimi?", "Ha, 6 oygacha foizsiz bo'lib to'lash."),
            ],
        },
    },
    "real_estate": {
        "label": "Ko'chmas mulk",
        "niche": "default",
        "mood": "Architectural warm limestone & bronze",
        "keywords": (
            "ko'chmas mulk", "uy-joy", "kvartira", "uy sotib", "villa", "real estate", "qurilish",
            "arxitektura", "architecture", "uy loyihasi", "townhouse", "penthouse", "ijara",
        ),
        "own_copy": True,
        "scene3d": "arch_massing",
        "modules": ["floorplan_filter", "mortgage_calc", "amenities_map", "viewing_booking", "lightbox"],
        "photos": ["modern villa architecture", "bright living room interior", "apartment building facade", "courtyard landscape design"],
        "theme": {
            "fonts": ("Playfair Display", "Plus Jakarta Sans"),
            "radius": "14px",
            "colors": {
                "bg": "#F5F1EB", "surface": "#FFFFFF", "ink": "#1D2428", "muted": "#5C6468",
                "line": "rgba(29,36,40,0.12)", "accent": "#A47E52", "accent_ink": "#1B1208",
                "accent2": "#1F6F78", "glow1": "rgba(164,126,82,0.24)", "glow2": "rgba(31,111,120,0.14)",
            },
            "bands": {
                "bg": "#1D2428", "surface": "#2A3338", "ink": "#F5F1EB", "muted": "#C5C0B6",
                "line": "rgba(245,241,235,0.16)",
            },
        },
        "pricing": (
            "Loyihalar narxi",
            "Narx xonadon maydoni va qavatga qarab. Foizsiz bo'lib to'lash mavjud.",
            [
                ("2 xonali", "58 m²", "dan", ["Janubiy tomon", "Balkon", "Yer osti parking"], False),
                ("3 xonali", "84 m²", "dan", ["Keng oshxona", "2 hammom", "Hovli manzarasi"], True),
                ("Villa", "220 m²", "dan", ["Alohida hovli", "2 mashina joyi", "Aqlli uy tizimi"], False),
            ],
        ),
        "copy": {
            "label": "Ko'chmas mulk studiyasi",
            "brand": "Limestone Estates",
            "hero_badge": "Yangi loyiha — 2027-yil bahorida topshiriladi",
            "note": "Ipoteka kalkulyatori bilan oylik to'lovni darhol hisoblang.",
            "features_title": "Arxitektura, joylashuv va ishonch",
            "features_lede": "Har bir loyiha quyosh yo'li, shamol va hayot ssenariysi bo'yicha loyihalanadi.",
            "cta_title": "Ko'rikka yoziling",
            "cta_text": "Qulay kunni tanlang — namunalar xonadonini ko'rsatamiz va hujjatlarni tushuntiramiz.",
            "contact_hint": "Dushanba–shanba 9:00–18:00",
            "headline": "Yorug' va <span class=\"grad\">shinam makonlar</span> — uzoq yillar uchun",
            "subhead": "Toshkent markazida tabiiy tosh va bronza detallar bilan qurilgan turar-joy majmuasi. Keng xonalar, hovli va yer osti parking.",
            "primary": "Loyihalarni ko'rish",
            "secondary": "Ko'rikka yozilish",
            "stats": [("4", "Loyiha"), ("420", "Xonadon"), ("38%", "Yashil hudud"), ("2027", "Topshirish")],
            "features": [
                ("layers", "O'ylangan reja", "Har bir xonadon quyosh tomoni va mebel joylashuvi bilan loyihalangan."),
                ("pin", "Qulay joylashuv", "Metro, maktab va park 10 daqiqalik piyoda yo'lda."),
                ("shield-check", "Shaffof hujjat", "Kadastr, ruxsatnoma va shartnoma onlayn ko'rinadi."),
            ],
            "showcase": [
                ("Olmazor yashil hovli", "2–3 xonali xonadonlar, hovlida bolalar maydoni."),
                ("Bronza villa", "220 m² alohida uy, ikki mashina joyi va terrasa."),
                ("Shahar uylari", "Markazda 6 qavatli, liftli va konserj xizmatli uy."),
            ],
            "quote": ("Hujjatlar ochiq edi, ipoteka kalkulyatori oylik to'lovni darhol ko'rsatdi. Ko'rikdan keyin qaror qildik.", "Shahzod va Nilufar", "Xaridorlar"),
            "faq": [
                ("Ipoteka bormi?", "Ha, hamkor banklar bilan 20% avans va 15 yilgacha muddat."),
                ("Qachon topshiriladi?", "Birinchi navbat 2027-yil bahorida, ikkinchisi kuzda."),
                ("Xonadonni o'zgartira olamanmi?", "Ha, topshirishdan oldin ichki rejani kelishamiz."),
            ],
        },
    },
    "automotive": {
        "label": "Avtosalon",
        "niche": "default",
        "mood": "Showroom obsidian & satin silver / racing red",
        "keywords": (
            "avtomobil", "avtosalon", "car", "avto", "mashina sot", "elektromobil", "ev", "sedan",
            "suv", "test drive", "avtokredit", "moto",
        ),
        "own_copy": True,
        "scene3d": "turntable_studio",
        "modules": ["paint_trim_configurator", "spec_compare", "test_drive_modal", "range_calc"],
        "photos": ["luxury car showroom", "electric car charging", "sports car detail wheel", "car interior dashboard"],
        "theme": {
            "fonts": ("Sora", "Inter"),
            "radius": "12px",
            "colors": {
                "bg": "#0B0C0F", "surface": "#14161B", "ink": "#F2F3F5", "muted": "#A6ADB8",
                "line": "rgba(242,243,245,0.12)", "accent": "#E11D2E", "accent_ink": "#FFFFFF",
                "accent2": "#C4CAD3", "glow1": "rgba(225,29,46,0.26)", "glow2": "rgba(196,202,211,0.16)",
            },
            "bands": {
                "bg": "#E9EBEF", "surface": "#FFFFFF", "ink": "#0B0C0F", "muted": "#4C5460",
                "line": "rgba(11,12,15,0.12)",
            },
        },
        "pricing": (
            "Modellar",
            "Narx standart komplektatsiya uchun. Test-drive bepul.",
            [
                ("City EV", "$28 900", "", ["420 km zaxira", "170 ot kuchi", "Tez quvvatlash"], False),
                ("Grand SUV", "$41 500", "", ["7 o'rin", "AWD", "Panoramik tom"], True),
                ("Sport GT", "$64 000", "", ["0–100: 3.9 s", "Karbon paket", "Adaptiv osma"], False),
            ],
        ),
        "copy": {
            "label": "Avtosalon",
            "brand": "Obsidian Motors",
            "hero_badge": "Yangi elektromobil — test-drive ochiq",
            "note": "Test-drive 30 daqiqa, haydovchilik guvohnomasi bilan.",
            "features_title": "Har bir detal — haydashga xizmat qiladi",
            "features_lede": "Quvvat, xavfsizlik va kundalik qulaylik muvozanati.",
            "cta_title": "Test-drivega yoziling",
            "cta_text": "Modelni tanlang — qulay vaqtda salon yoki uyingizga mashina olib kelamiz.",
            "contact_hint": "Har kuni 9:00–20:00",
            "headline": "Yo'l uchun <span class=\"grad\">aniq his-tuyg'u</span>",
            "subhead": "Elektr va gibrid modellar, 420 km gacha zaxira va 8 yillik batareya kafolati. Test-drive 30 daqiqa ichida.",
            "primary": "Test-drive",
            "secondary": "Modellar",
            "stats": [("420 km", "Zaxira"), ("3.9 s", "0–100 km/soat"), ("8 yil", "Batareya kafolati"), ("4.9", "Ega bahosi")],
            "features": [
                ("zap", "Tez quvvatlash", "10–80% zaryad 28 daqiqada, uy stansiyasi bilan bir kechada."),
                ("shield-check", "Xavfsizlik", "8 ta podushka, avtomatik tormoz va adaptiv kruiz nazorati."),
                ("chart", "Aniq zaxira", "Srcar va harorat bo'yicha real zaxira kalkulyatori."),
            ],
            "showcase": [
                ("City EV", "Shahar uchun ixcham, 420 km zaxira bilan."),
                ("Grand SUV", "Oilaviy sayohatlar uchun 7 o'rinli gibrid."),
                ("Sport GT", "Karbon paket va adaptiv osma bilan."),
            ],
            "quote": ("Test-drivedan keyin ikkinchi modelni ham ko'rdik. Konfigurator rang va diskni darhol ko'rsatdi.", "Dilshod A.", "Ega, City EV"),
            "faq": [
                ("Batareya kafolati bormi?", "Ha, 8 yil yoki 160 000 km."),
                ("Avtokredit bormi?", "Ha, hamkor banklar orqali 20% avans bilan."),
                ("Servis qancha turadi?", "Yillik texnik xizmat paketi birinchi 3 yil kiritilgan."),
            ],
        },
    },
    "restaurant_cafe": {
        "label": "Kafe",
        "niche": "restaurant",
        "mood": "Warm culinary editorial (cream/espresso/olive/saffron)",
        "keywords": ("kafe", "cafe", "restoran", "restaurant", "oshxona", "menyu", "kofe", "coffee", "nonushta", "taom", "bakery", "qahva"),
        "own_copy": False,
        "scene3d": "ambient_steam_particles",
        "modules": ["menu_category_filter", "dish_lightbox", "cart_drawer", "table_reservation", "hours_card"],
        "photos": ["restaurant interior", "grilled meat dish", "dessert plate", "fresh coffee cup"],
        "theme": {
            "fonts": ("Playfair Display", "Outfit"),
            "radius": "22px",
            "colors": {
                "bg": "#FBF5EA", "surface": "#FFFDF8", "ink": "#2A1F17", "muted": "#65584A",
                "line": "rgba(42,31,23,0.12)", "accent": "#8C3B1E", "accent_ink": "#FFF8F0",
                "accent2": "#6B7A3A", "glow1": "rgba(140,59,30,0.20)", "glow2": "rgba(107,122,58,0.16)",
            },
            "bands": {
                "bg": "#2A1B12", "surface": "#3A281C", "ink": "#FBF5EA", "muted": "#D3C3AE",
                "line": "rgba(251,245,234,0.16)",
            },
        },
    },
    "ecommerce_fashion": {
        "label": "Moda va e-commerce",
        "niche": "shop",
        "mood": "High-fashion monochrome editorial + subtle warm accent",
        "keywords": (
            "moda", "fashion", "kiyim", "kiyim-kechak", "libos", "butik", "boutique", "zargarlik",
            "jewelry", "aksessuar", "couture", "streetwear", "pojda", "poyabzal",
            "do'kon", "dokon", "magazin", "onlayn do'kon",
        ),
        "own_copy": True,
        "scene3d": "turntable_material_swap",
        "modules": ["filter_grid", "variant_picker", "lookbook_parallax", "cart_drawer", "wishlist"],
        "photos": ["fashion editorial model", "minimal clothing rack", "leather handbag product", "jewelry closeup studio"],
        "theme": {
            "fonts": ("Playfair Display", "Inter"),
            "radius": "4px",
            "colors": {
                "bg": "#F7F6F4", "surface": "#FFFFFF", "ink": "#111111", "muted": "#595959",
                "line": "rgba(17,17,17,0.12)", "accent": "#111111", "accent_ink": "#FFFFFF",
                "accent2": "#B45309", "glow1": "rgba(17,17,17,0.12)", "glow2": "rgba(180,83,9,0.14)",
            },
            "bands": {
                "bg": "#111111", "surface": "#1C1C1C", "ink": "#FAFAFA", "muted": "#BDBDBD",
                "line": "rgba(250,250,250,0.16)",
            },
        },
        "pricing": (
            "Kolleksiya narxlari",
            "Cheklangan seriya. 14 kun ichida bepul qaytarish.",
            [
                ("Asosiy qator", "490 000", "so'm", ["Paxta va ipak aralashmasi", "Barcha o'lchamlar", "14 kun qaytarish"], False),
                ("Studio qator", "1 250 000", "so'm", ["Cheklangan 200 dona", "Shaxsiy qadoq", "Bepul yetkazish"], True),
                ("Atelier", "Kelishiladi", "", ["Individual o'lchov", "Qo'lda tikish", "Shaxsiy dizayner"], False),
            ],
        ),
        "copy": {
            "label": "Moda uyi",
            "brand": "Maison Linen",
            "hero_badge": "Yangi mavsum — cheklangan seriya",
            "note": "14 kun ichida bepul qaytarish va almashtirish.",
            "features_title": "Material, kesim, detal",
            "features_lede": "Har bir buyum kichik partiya bilan chiqadi — o'lcham va mato aniq ko'rsatilgan.",
            "cta_title": "Yangi kolleksiyani ko'ring",
            "cta_text": "O'lcham va rangingizni tanlang — tez va xavfsiz yetkazamiz.",
            "contact_hint": "Dushanba–shanba 10:00–20:00",
            "headline": "Sokin hashamat, <span class=\"grad\">aniq kesim</span>",
            "subhead": "Tabiiy matolar, cheklangan partiyalar va qo'lda yakunlangan detallar. Har bir o'lcham aniq o'lchov jadvali bilan.",
            "primary": "Kolleksiya",
            "secondary": "Lookbook",
            "stats": [("200", "Cheklangan dona"), ("14 kun", "Qaytarish"), ("100%", "Tabiiy mato"), ("4.9", "Mijoz bahosi")],
            "features": [
                ("sparkles", "Tabiiy mato", "Ipak, zig'ir va paxta — har partiyada sifat nazorati."),
                ("layers", "Aniq o'lcham", "Har bir buyumda o'lchov jadvali va model balandligi."),
                ("truck", "Tez yetkazish", "Toshkent bo'ylab 24 soat, viloyatlarga 2 kun."),
            ],
            "showcase": [
                ("Yozgi ploraly", "Yengil ipak ko'ylaklar va keng shimlar."),
                ("Charm aksessuarlar", "Qo'lda ishlangan sumka va kamarlar."),
                ("Studio minimal", "Monoxrom kapsula — 12 buyum."),
            ],
            "quote": ("Mato sifati kutilganidan yuqori chiqdi, o'lcham esa jadvalga to'liq mos keldi.", "Kamola S.", "Mijoz"),
            "faq": [
                ("O'lcham mos kelmasa?", "14 kun ichida bepul almashtiramiz yoki qaytaramiz."),
                ("Yetkazib berish qancha?", "Toshkentda 24 soat, viloyatlarga 2 ish kuni."),
                ("Kolleksiya qachon yangilanadi?", "Har mavsum boshida, obunachilarga avval xabar beramiz."),
            ],
        },
    },
    "saas_ai": {
        "label": "AI SaaS",
        "niche": "saas",
        "mood": "Crisp precision contrast (deep slate + cobalt/emerald)",
        "keywords": (
            "ai", "sun'iy intellekt", "llm", "neyro", "neural", "copilot", "gpt", "chatbot",
            "machine learning", "ml", "ai agent", "intellekt platforma",
        ),
        "own_copy": True,
        "scene3d": "shader_aurora",
        "modules": ["interactive_terminal", "pricing_toggle", "comparison_table", "currency_switch"],
        "photos": ["ai neural network visualization", "developer workspace dark screen", "data center servers", "team working analytics laptop"],
        "theme": {
            "fonts": ("Sora", "Inter"),
            "radius": "16px",
            "colors": {
                "bg": "#070B14", "surface": "#0E1524", "ink": "#EDF2FB", "muted": "#9AA8C2",
                "line": "rgba(237,242,251,0.12)", "accent": "#2F5BE0", "accent_ink": "#FFFFFF",
                "accent2": "#10B981", "glow1": "rgba(47,91,224,0.32)", "glow2": "rgba(16,185,129,0.20)",
            },
            "bands": {
                "bg": "#EEF2F8", "surface": "#FFFFFF", "ink": "#0A1020", "muted": "#47546B",
                "line": "rgba(10,16,32,0.12)",
            },
        },
        "pricing": (
            "Oddiy tariflar",
            "Yillik to'lovda 2 oy bepul. Karta talab qilinmaydi.",
            [
                ("Start", "$19", "/ oy", ["5 000 AI so'rov", "2 loyiha", "Email yordam"], False),
                ("Pro", "$59", "/ oy", ["50 000 AI so'rov", "Cheksiz loyiha", "API kirish", "Ustuvor yordam"], True),
                ("Enterprise", "Kelishiladi", "", ["Cheksiz so'rov", "SSO va audit", "Shaxsiy menejer"], False),
            ],
        ),
        "copy": {
            "label": "AI platforma",
            "brand": "NeuralDesk",
            "hero_badge": "Pro tarif — 14 kun bepul",
            "note": "Karta talab qilinmaydi — 2 daqiqada boshlaysiz.",
            "features_title": "AI ish oqimini bir joyga yig'ing",
            "features_lede": "Hujjat, kod va tahlil — bitta API va bitta panelda.",
            "cta_title": "Bepul sinab ko'ring",
            "cta_text": "Ro'yxatdan o'ting va birinchi agentingizni 2 daqiqada ishga tushiring.",
            "contact_hint": "Yordam: ish kunlari 9:00–19:00",
            "headline": "Jamoangiz uchun <span class=\"grad\">AI agentlar</span> platformasi",
            "subhead": "Hujjat tahlili, kod tekshiruvi va mijoz javoblari — bitta API orqali. O'z modelingizni ulang yoki tayyor agentlardan foydalaning.",
            "primary": "Bepul boshlash",
            "secondary": "Demoni ko'rish",
            "stats": [("40k+", "Faol so'rov/kun"), ("99.95%", "Ishlash vaqti"), ("180 ms", "O'rtacha javob"), ("4.8/5", "Foydalanuvchi bahosi")],
            "features": [
                ("zap", "Tez integratsiya", "REST va WebSocket API, 5 qatorda birinchi so'rov."),
                ("shield-check", "Ma'lumot xavfsizligi", "Shifrlash, audit jurnali va mintaqaviy saqlash."),
                ("chart", "Kuzatuv", "Har bir so'rov, xarajat va sifat bahosi bitta panelda."),
            ],
            "showcase": [
                ("Hujjat agenti", "Shartnoma va hisobotlarni tahlil qilib xulosa beradi."),
                ("Kod tekshiruvchi", "Pull request uchun xavfsizlik va mantiq tekshiruvi."),
                ("Mijoz yordamchisi", "Bilim bazasiga tayangan javoblar, odamga uzatish bilan."),
            ],
            "quote": ("Birinchi agentni 20 daqiqada ishga tushirdik. Qo'lda bajarilgan ishning 60 foizi avtomatlashdi.", "Timur H.", "CTO, Finly"),
            "faq": [
                ("API ochiqmi?", "Ha, barcha tariflarda REST va WebSocket hujjatlangan."),
                ("Ma'lumot qayerda saqlanadi?", "Siz tanlagan mintaqada, shifrlangan holda."),
                ("Bekor qilsam bo'ladimi?", "Ha, istalgan vaqtda — qolgan kunlar uchun pul qaytariladi."),
            ],
        },
    },
    "agency_portfolio": {
        "label": "Portfolio / agentlik",
        "niche": "portfolio",
        "mood": "Brutalist asymmetric editorial, bold display scale",
        "keywords": ("portfolio", "portfel", "agentlik", "agency", "creative studio", "dizayner", "rezyume", "freelancer", "case study", "keyslar"),
        "own_copy": False,
        "scene3d": "liquid_blob",
        "modules": ["case_study_filter", "lightbox", "kinetic_marquee", "brief_intake_modal"],
        "photos": ["design workspace desk", "creative studio", "laptop design work", "art prints wall"],
        "theme": {
            "fonts": ("Bricolage Grotesque", "Inter"),
            "radius": "6px",
            "colors": {
                "bg": "#F2EFE9", "surface": "#FFFFFF", "ink": "#12110E", "muted": "#5A574F",
                "line": "rgba(18,17,14,0.14)", "accent": "#FF5B2E", "accent_ink": "#1A0A04",
                "accent2": "#12110E", "glow1": "rgba(255,91,46,0.22)", "glow2": "rgba(18,17,14,0.08)",
            },
            "bands": {
                "bg": "#12110E", "surface": "#1E1C18", "ink": "#F5F2EC", "muted": "#B9B4AA",
                "line": "rgba(245,242,236,0.16)",
            },
        },
    },
    "medical_beauty": {
        "label": "Klinika / go'zallik",
        "niche": "default",
        "mood": "Calm clinical high-trust (porcelain white, sage/teal, deep navy)",
        "keywords": (
            "klinika", "shifokor", "stomatolog", "clinic", "medical", "tibbiyot", "salomatlik",
            "kosmetolog", "beauty", "spa", "massaj", "estetika", "bemor", "tish",
        ),
        "own_copy": True,
        "scene3d": "organic_wave_soft",
        "modules": ["service_selector", "doctor_cards", "appointment_scheduler", "faq_accordion"],
        "photos": ["modern dental clinic interior", "doctor consultation patient", "clean medical equipment", "wellness spa treatment"],
        "theme": {
            "fonts": ("Plus Jakarta Sans", "Inter"),
            "radius": "20px",
            "colors": {
                "bg": "#F7FAF9", "surface": "#FFFFFF", "ink": "#102A33", "muted": "#4C6470",
                "line": "rgba(16,42,51,0.12)", "accent": "#0F766E", "accent_ink": "#FFFFFF",
                "accent2": "#7C9A8F", "glow1": "rgba(15,118,110,0.18)", "glow2": "rgba(124,154,143,0.16)",
            },
            "bands": {
                "bg": "#10343E", "surface": "#174654", "ink": "#F2F8F7", "muted": "#BCD3D1",
                "line": "rgba(242,248,247,0.16)",
            },
        },
        "pricing": (
            "Xizmatlar narxi",
            "Barcha narxlar ko'rik va maslahatni o'z ichiga oladi.",
            [
                ("Maslahat va reja", "120 000", "so'm", ["Shifokor ko'rigi", "Tashxis rejasi", "Narx hisob-kitobi"], False),
                ("Kompleks davolash", "Kelishiladi", "", ["Bosqichma-bosqich reja", "Anesteziya", "Nazorat ko'riklari"], True),
                ("Profilaktika", "240 000", "so'm", ["Tozalash", "Floridlash", "Uy parvarishi maslahati"], False),
            ],
        ),
        "copy": {
            "label": "Klinika",
            "brand": "ClearCare Clinic",
            "hero_badge": "Yangi bemorlar uchun ertalabki vaqtlar bor",
            "note": "Birinchi maslahat 20 daqiqa — davolash rejasi yozma beriladi.",
            "features_title": "Tinch, aniq va ishonchli yondashuv",
            "features_lede": "Zamonaviy uskunalar, steril protokol va tushunarli narx.",
            "cta_title": "Qabulga yoziling",
            "cta_text": "Xizmat va qulay vaqtni tanlang — administrator 15 daqiqada tasdiqlaydi.",
            "contact_hint": "Dushanba–shanba 8:00–20:00",
            "headline": "Sog'lig'ingiz uchun <span class=\"grad\">xotirjam</span> g'amxo'rlik",
            "subhead": "Tajribali shifokorlar, steril asboblar va zamonaviy diagnostika. Har bir davolash rejasi yozma va tushunarli.",
            "primary": "Qabulga yozilish",
            "secondary": "Xizmatlar",
            "stats": [("18", "Yil tajriba"), ("12", "Shifokor"), ("26 000+", "Bemor"), ("4.9", "Bemor bahosi")],
            "features": [
                ("shield-check", "Steril protokol", "Har bir asbob alohida qadoqlanadi va nazoratdan o'tadi."),
                ("users", "Tajribali jamoa", "Shifokorlar har yili xalqaro malaka oshirishdan o'tadi."),
                ("clock", "Aniq vaqt", "Qabul oldindan rejalashtiriladi — kutish 10 daqiqadan oshmaydi."),
            ],
            "showcase": [
                ("Tish klinikasi", "Diagnostika, estetik plombalar va implantatsiya."),
                ("Kosmetologiya", "Teri parvarishi va apparatli muolajalar."),
                ("Profilaktika", "Yillik tekshiruv va individual parvarish rejasi."),
            ],
            "quote": ("Shifokor hamma narsani tushuntirib, yozma reja berdi. Davolash paytida og'riq deyarli sezilmadi.", "Gulnora M.", "Bemor"),
            "faq": [
                ("Qabul qancha davom etadi?", "Birinchi maslahat 20 daqiqa, davolash rejasi yozma beriladi."),
                ("To'lov qanday?", "Naqd, karta yoki bo'lib to'lash. Sug'urta bilan ishlaymiz."),
                ("Bolalarni qabul qilasizmi?", "Ha, bolalar stomatologi alohida qabul qiladi."),
            ],
        },
    },
    "edtech_course": {
        "label": "Ta'lim kursi",
        "niche": "education",
        "mood": "Bright energetic academic contrast (paper + indigo/amber)",
        "keywords": ("kurs", "o'quv", "ta'lim", "dars", "course", "academy", "bootcamp", "mentor", "repetitor", "maktab"),
        "own_copy": False,
        "scene3d": "constellation_nodes",
        "modules": ["track_filter", "curriculum_accordion", "quiz_preview", "enrollment_modal"],
        "photos": ["classroom study", "books desk", "student learning", "library shelves"],
        "theme": {
            "fonts": ("Outfit", "Inter"),
            "radius": "18px",
            "colors": {
                "bg": "#FFFDF7", "surface": "#FFFFFF", "ink": "#1B1B3A", "muted": "#55557A",
                "line": "rgba(27,27,58,0.12)", "accent": "#4338CA", "accent_ink": "#FFFFFF",
                "accent2": "#F59E0B", "glow1": "rgba(67,56,202,0.18)", "glow2": "rgba(245,158,11,0.16)",
            },
            "bands": {
                "bg": "#1B1B3A", "surface": "#29295A", "ink": "#FFFDF7", "muted": "#C7C7E3",
                "line": "rgba(255,253,247,0.16)",
            },
        },
    },
    "fitness_sports": {
        "label": "Fitnes",
        "niche": "fitness",
        "mood": "Bold high-energy dark charcoal + electric lime/crimson",
        "keywords": ("fitnes", "fitness", "sport", "trener", "gym", "yoga", "mashq", "crossfit", "klub"),
        "own_copy": False,
        "scene3d": "kinetic_grid_pulse",
        "modules": ["class_schedule_filter", "bmi_goal_calc", "membership_tiers", "trial_booking"],
        "photos": ["gym training", "personal trainer", "fitness equipment", "stretching exercise"],
        "theme": {
            "fonts": ("Space Grotesk", "Inter"),
            "radius": "12px",
            "colors": {
                "bg": "#0B0C0C", "surface": "#151717", "ink": "#F5F7F5", "muted": "#A3ABA6",
                "line": "rgba(245,247,245,0.12)", "accent": "#D4FF3F", "accent_ink": "#0B0C0C",
                "accent2": "#FF3B30", "glow1": "rgba(212,255,63,0.22)", "glow2": "rgba(255,59,48,0.16)",
            },
            "bands": {
                "bg": "#F1F3EC", "surface": "#FFFFFF", "ink": "#0B0C0C", "muted": "#4A524B",
                "line": "rgba(11,12,12,0.12)",
            },
        },
    },
    "event_conference": {
        "label": "Konferensiya",
        "niche": "event",
        "mood": "Stage-lit dramatic dark + spotlight gradients",
        "keywords": ("event", "tadbir", "konferens", "conference", "summit", "festival", "konsert", "forum", "lineup", "chiefs", "banket", "to'y"),
        "own_copy": False,
        "scene3d": "stage_spotlights_particles",
        "modules": ["countdown_timer", "lineup_filter", "schedule_tabs", "ticket_tier_checkout"],
        "photos": ["concert stage lights", "conference audience", "event celebration", "speaker on stage"],
        "theme": {
            "fonts": ("Bricolage Grotesque", "Space Grotesk"),
            "radius": "18px",
            "colors": {
                "bg": "#0A0714", "surface": "#140E24", "ink": "#F3EEFF", "muted": "#B0A5C9",
                "line": "rgba(243,238,255,0.12)", "accent": "#F0ABFC", "accent_ink": "#1A0B22",
                "accent2": "#FBBF24", "glow1": "rgba(240,171,252,0.26)", "glow2": "rgba(251,191,36,0.18)",
            },
            "bands": {
                "bg": "#F5EFFF", "surface": "#FFFFFF", "ink": "#150B24", "muted": "#56486B",
                "line": "rgba(21,11,36,0.12)",
            },
        },
    },
    "fintech_banking": {
        "label": "Fintech / bank",
        "niche": "saas",
        "mood": "Trust-first crisp navy/white/emerald precision",
        "keywords": (
            "fintech", "bank", "moliyaviy", "tolov", "to'lov", "karta", "kredit", "investitsiya",
            "invest", "valyuta", "hisob raqam", "sug'urta", "akselerator",
        ),
        "own_copy": True,
        "scene3d": "globe_corridors",
        "modules": ["roi_fee_calc", "security_matrix", "currency_switch", "pricing_toggle"],
        "photos": ["modern bank office glass", "mobile payment card", "financial charts screen", "business meeting finance"],
        "theme": {
            "fonts": ("Plus Jakarta Sans", "Inter"),
            "radius": "14px",
            "colors": {
                "bg": "#F7F9FC", "surface": "#FFFFFF", "ink": "#0B1B33", "muted": "#4A5A72",
                "line": "rgba(11,27,51,0.12)", "accent": "#0F7B5F", "accent_ink": "#FFFFFF",
                "accent2": "#1D4ED8", "glow1": "rgba(15,123,95,0.18)", "glow2": "rgba(29,78,216,0.14)",
            },
            "bands": {
                "bg": "#0B1B33", "surface": "#132848", "ink": "#F5F8FC", "muted": "#B9C6DA",
                "line": "rgba(245,248,252,0.16)",
            },
        },
        "pricing": (
            "Tariflar",
            "Hisob ochish bepul. Yashirin komissiyalar yo'q.",
            [
                ("Shaxsiy", "0", "so'm / oy", ["Bepul hisob", "5 ta bepul o'tkazma", "Virtual karta"], False),
                ("Biznes", "149 000", "so'm / oy", ["Cheksiz o'tkazma", "2 karta", "Buxgalteriya eksporti", "Ustuvor yordam"], True),
                ("Korporativ", "Kelishiladi", "", ["Ko'p foydalanuvchi", "API va webhook", "Shaxsiy menejer"], False),
            ],
        ),
        "copy": {
            "label": "Fintech",
            "brand": "NorthLedger",
            "hero_badge": "Yangi hisob — 0 so'm, 5 daqiqada",
            "note": "O'tkazmalar 24/7, komissiya oldindan ko'rinadi.",
            "features_title": "Pul harakati — aniq va shaffof",
            "features_lede": "Hisob, karta va hisobotlar bitta ilovada.",
            "cta_title": "Hisobni 5 daqiqada oching",
            "cta_text": "Pasport va telefon raqami kifoya — karta darhol faollashadi.",
            "contact_hint": "Qo'llab-quvvatlash 24/7",
            "headline": "Biznes moliyasi <span class=\"grad\">nazoratda</span>",
            "subhead": "Ko'p valyutali hisob, korporativ kartalar va real vaqtda hisobot. Har bir komissiya oldindan ko'rinadi.",
            "primary": "Hisob ochish",
            "secondary": "Tariflar",
            "stats": [("12 000+", "Biznes mijoz"), ("24/7", "O'tkazmalar"), ("0 so'm", "Hisob ochish"), ("4.9", "Mijoz bahosi")],
            "features": [
                ("shield-check", "Xavfsizlik", "3D Secure, biometrik kirish va amallar monitoringi."),
                ("zap", "Tez o'tkazma", "Ichki o'tkazmalar bir necha soniyada, chet elga bir kunda."),
                ("chart", "Aniq hisobot", "Har bir xarajat kategoriyasi va soliq hisob-kitobi."),
            ],
            "showcase": [
                ("Ko'p valyutali hisob", "So'm, dollar va yevro — bitta hisobda."),
                ("Korporativ karta", "Xodimlar limiti va avtomatik hisobot."),
                ("Onlayn ekvayring", "To'lov sahifasi va API integratsiyasi."),
            ],
            "quote": ("O'tkazmalar bir necha soniyada o'tadi, komissiya esa oldindan ko'rinadi. Buxgalteriya eksporti vaqtni tejadi.", "Nodira T.", "Moliya direktori"),
            "faq": [
                ("Hisob ochish qancha turadi?", "0 so'm. Pla barcha tariflarda bepul."),
                ("Karta qachon keladi?", "Virtual karta darhol, plastik karta 2 ish kunida."),
                ("API bormi?", "Ha, biznes tariflarda to'lov va hisobot API ochiq."),
            ],
        },
    },
    "logistics_industrial": {
        "label": "Logistika",
        "niche": "default",
        "mood": "Technical steel/slate + safety amber/cyan",
        "keywords": (
            "logistika", "logistics", "yuk", "kargo", "cargo", "yetkazib berish", "delivery",
            "ombor", "transport", "fraxt", "freight", "import", "eksport",
        ),
        "own_copy": True,
        "scene3d": "globe_routes",
        "modules": ["quote_estimator", "fleet_counters", "route_telemetry_card", "comparison_table"],
        "photos": ["cargo truck highway", "shipping containers port", "warehouse logistics", "freight train cargo"],
        "theme": {
            "fonts": ("Space Grotesk", "Inter"),
            "radius": "10px",
            "colors": {
                "bg": "#F2F4F6", "surface": "#FFFFFF", "ink": "#101820", "muted": "#4B5866",
                "line": "rgba(16,24,32,0.12)", "accent": "#F59E0B", "accent_ink": "#1A1103",
                "accent2": "#0E7490", "glow1": "rgba(245,158,11,0.22)", "glow2": "rgba(14,116,144,0.14)",
            },
            "bands": {
                "bg": "#101820", "surface": "#1C2833", "ink": "#F2F4F6", "muted": "#B7C2CC",
                "line": "rgba(242,244,246,0.16)",
            },
        },
        "pricing": (
            "Tariflar",
            "Narx yuk hajmi va marshrutga qarab. Aniq hisob-kitob onlayn.",
            [
                ("Shahar ichi", "120 000", "so'mdan", ["1 soatda olib ketish", "Kuzatuv", "SMS xabar"], False),
                ("Viloyatlararo", "480 000", "so'mdan", ["24–48 soat", "Sug'urta", "Onlayn kuzatuv"], True),
                ("Xalqaro", "Kelishiladi", "", ["Bojxona rasmiylashtirish", "Temir yo'l yoki avto", "Ombor xizmati"], False),
            ],
        ),
        "copy": {
            "label": "Logistika operatori",
            "brand": "SteelRoute Logistics",
            "hero_badge": "Yuklarni kuniga 24 soat olib ketamiz",
            "note": "Har bir yuk GPS va onlayn hisobot bilan kuzatiladi.",
            "features_title": "Marshrut, vaqt, xavfsizlik",
            "features_lede": "O'z avtoparkimiz, omborimiz va bojxona jamoasi.",
            "cta_title": "Yuk narxini hisoblang",
            "cta_text": "Yo'nalish va og'irlikni kiriting — aniq narx va muddatni darhol ko'rsatamiz.",
            "contact_hint": "Dispetcher 24/7",
            "headline": "Yukingiz <span class=\"grad\">vaqtida va butun</span> yetib boradi",
            "subhead": "O'z avtoparkimiz, Toshkentdagi ombor va chegarada ishonchli hamkorlar. Har bir yuk real vaqtda kuzatiladi.",
            "primary": "Narx hisoblash",
            "secondary": "Xizmatlar",
            "stats": [("1 400+", "Yuk mashinasi"), ("98.6%", "Vaqtida yetkazish"), ("18", "Ombor"), ("24/7", "Dispetcher")],
            "features": [
                ("truck", "O'z avtoparkimiz", "Yuk bo'sh ketmaydi — yo'nalishlar bo'yicha rejalashtirilgan reyslar."),
                ("pin", "Onlayn kuzatuv", "Yuk joylashuvi, harorat va yetkazish vaqti real vaqtda."),
                ("shield-check", "Sug'urta", "Har bir yuk to'liq qiymatiga sug'urta qilinadi."),
            ],
            "showcase": [
                ("Avto yetkazish", "Shahar va viloyatlar bo'ylab to'liq yuk va yig'ma yuk."),
                ("Temir yo'l", "Xalqaro yo'nalishlarda tejamkor va barqaror muddat."),
                ("Ombor xizmati", "Saqlash, qadoqlash va yorliqlash."),
            ],
            "quote": ("Yukni kechqurun olib ketishdi, ertasi kuni tushdan oldin yetib keldi. Kuzatuv havolasi butun yo'lni ko'rsatdi.", "Bektemir S.", "Operatsion direktor"),
            "faq": [
                ("Narx qanday shakllanadi?", "Og'irlik, hajm va masofa bo'yicha — aniq summa onlayn ko'rinadi."),
                ("Yuk yo'lda yo'qolsa?", "Har bir yuk sug'urtalangan, qoplanmagan holatda to'liq qoplanadi."),
                ("Bojxona bilan yordam?", "Ha, xalqaro yo'nalishlarda hujjatlarni o'z jamoamiz tayyorlaydi."),
            ],
        },
    },
}

#: 14 ta sanoat registri (tartib barqaror).
ARCHETYPE_NAMES: Tuple[str, ...] = tuple(ARCHETYPES.keys())

#: Yangi arxetiplar uchun foto qidiruv lug'ati (legacy nishalardan alohida).
ARCHETYPE_PHOTOS: Dict[str, List[str]] = {
    name: list(spec.get("photos") or []) for name, spec in ARCHETYPES.items()
}
# Kafe legacy testlari bilan bir xil to'plam (test_site_images shartnomasi).
ARCHETYPE_PHOTOS["restaurant_cafe"] = [
    "restaurant interior", "grilled meat dish", "dessert plate", "fresh coffee cup",
]
ARCHETYPE_PHOTOS["agency_portfolio"] = [
    "design workspace desk", "creative studio", "laptop design work", "art prints wall",
]
ARCHETYPE_PHOTOS["edtech_course"] = ["classroom study", "books desk", "student learning", "library shelves"]
ARCHETYPE_PHOTOS["fitness_sports"] = ["gym training", "personal trainer", "fitness equipment", "stretching exercise"]
ARCHETYPE_PHOTOS["event_conference"] = ["event celebration", "wedding decoration", "party table", "concert stage lights"]


_EXACT_ONLY = frozenset({
    # 100.2: "kurs" + qo'shimcha boshqa so'zga aylanadi — "kursi" (stul kursi,
    # valyuta kursi). Shu kalit uchun faqat aniq so'z mosligi ishlatiladi.
    "kurs",
})


def _keyword_hit(keyword: str, low: str) -> bool:
    key = keyword.lower()
    if re.fullmatch(r"[a-z0-9]+", key):
        if len(key) >= 4 and key not in _EXACT_ONLY:
            # 100.2: o'zbekcha qo'shimchalar so'z chegarasini buzadi
            # ("klinika" -> "klinikasi", "stomatolog" -> "stomatologiya",
            # "kafe" -> "kafesi", "avtosalon" -> "avtosalonim"). Uzun kalitlarga
            # 1..6 harfli qo'shimchaga yo'l qo'yamiz; qisqalari ("ai", "pc",
            # "spa", "gym") va `_EXACT_ONLY` avvalgidek aniq so'z bo'yicha.
            return re.search(
                r"(?<![a-z0-9])" + re.escape(key) + r"[a-z]{0,6}(?![a-z0-9])", low
            ) is not None
        return re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", low) is not None
    return key in low


def detect_archetype(goal: str, niche: str = "") -> str:
    """Talabdan sanoat arxetipini aniqlaydi (topilmasa "" — legacy oqim)."""
    low = (goal or "").lower()
    if not low.strip():
        return ""
    for name, spec in ARCHETYPES.items():
        for keyword in spec["keywords"]:
            if _keyword_hit(keyword, low):
                # `saas_ai` faqat AI belgisi bo'lsa; oddiy SaaS legacy qoladi.
                return name
    return ""


def get(archetype: str) -> Dict[str, Any]:
    return ARCHETYPES.get(archetype or "") or {}


def token_schema(archetype: str) -> Dict[str, Any]:
    """Dizayn tokenlari — sayt va `design_studio` uchun yagona sxema."""
    spec = get(archetype)
    if not spec:
        return {}
    theme = spec["theme"]
    colors = theme["colors"]
    bands = theme["bands"]
    display, body = theme["fonts"]
    radius = int(re.sub(r"[^0-9]", "", theme.get("radius", "14px")) or 14)
    return {
        "archetype": archetype,
        "label": spec["label"],
        "mood": spec["mood"],
        "colors": dict(colors),
        "bands": dict(bands),
        "typography": {
            "display": {"family": display, "weight": 700, "line_height": 1.05},
            "body": {"family": body, "weight": 400, "line_height": 1.6},
        },
        "radius": {"sm": max(2, radius // 3), "md": max(4, radius // 2), "lg": radius, "pill": 999},
        "spacing": {"xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32, "2xl": 56},
        "elevation": {
            "card": "0 18px 40px -24px rgba(0,0,0,0.45)",
            "float": "0 24px 60px -28px rgba(0,0,0,0.55)",
        },
        "grid": {"columns": 12, "gutter": 24, "margin": 32},
        "band_rhythm": "alternate",
        "scene3d": spec.get("scene3d", ""),
        "interactive_modules": list(spec.get("modules") or []),
    }


def _rel_luminance(hex_color: str) -> float:
    value = (hex_color or "").lstrip("#")
    if len(value) != 6:
        return 0.0
    parts = []
    for index in (0, 2, 4):
        part = int(value[index:index + 2], 16) / 255.0
        parts.append(part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4)
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast_ratio(first: str, second: str) -> float:
    a, b = _rel_luminance(first), _rel_luminance(second)
    high, low = max(a, b), min(a, b)
    return round((high + 0.05) / (low + 0.05), 2)


def contrast_issues(archetype: str) -> List[str]:
    """Arxetip palitrasi WCAG AA talabini buzsa — muammolar ro'yxati."""
    spec = get(archetype)
    if not spec:
        return ["noma'lum arxetip"]
    issues: List[str] = []
    colors = spec["theme"]["colors"]
    bands = spec["theme"]["bands"]
    checks = (
        ("ink/bg", colors["ink"], colors["bg"]),
        ("muted/bg", colors["muted"], colors["bg"]),
        ("ink/surface", colors["ink"], colors["surface"]),
        ("accent_ink/accent", colors["accent_ink"], colors["accent"]),
        ("band ink/bg", bands["ink"], bands["bg"]),
        ("band muted/bg", bands["muted"], bands["bg"]),
        ("band ink/surface", bands["ink"], bands["surface"]),
    )
    for name, fg, bg in checks:
        ratio = contrast_ratio(fg, bg)
        if ratio < AA_TEXT:
            issues.append(f"{archetype}: {name} {ratio}:1 < {AA_TEXT}:1")
    return issues
