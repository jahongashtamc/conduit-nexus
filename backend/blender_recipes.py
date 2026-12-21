"""Deterministik 3D retseptlar (92.11b).

Nega: sculptor yo'li har safar LLM (big-pickle) ga ishonadi — 2 urinish x ~300s,
natija baribir "exploded" chiqdi (E2E-1 task_35ea2fc4, vizual 5.0/7, sabab:
agent `primitive_cube_add(size=1)` dan keyin `obj.scale = size/2` yozgan).
Eng ko'p so'raladigan subyektlar uchun tayyor, yig'ilgan bpy retsepti bor:
LLM'siz, tez, deterministik (bir xil matn -> bir xil geometriya).

Ishlatish (sculptor/CLI):
    python tools.py blender_headless_exec "recipe:stul" stul final
    python tools.py blender_headless_exec "recipe:stol" stol final

Har retsept `RECIPES` da sof ma'lumot sifatida yozilgan; bpy skript shu
ma'lumotdan generatsiya qilinadi (qo'lda yozilgan ikki nusxa yo'q). Yig'ilganlik
`blender_standards.parts_boxes_from_recipe` + `assembly_report` bilan testda
tekshiriladi — barcha qismlar AABB bo'yicha bitta bo'lak bo'lishi shart.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

#: Retseptlar. `parts`: (nom, (w, d, h) TO'LIQ o'lcham m, (cx, cy, cz) markaz m, material kaliti).
RECIPES: Dict[str, Dict[str, Any]] = {
    "chair": {
        "aliases": ("stul", "stulcha", "chair", "kreslo"),
        "materials": {
            "wood": {"name": "Stul_Yogoch", "color": (0.42, 0.27, 0.14), "rough": 0.45,
                     "metallic": 0.0, "noise": 7.0, "bump": 0.18},
            "fabric": {"name": "Stul_Mato", "color": (0.16, 0.22, 0.30), "rough": 0.88,
                       "metallic": 0.0, "noise": 20.0, "bump": 0.35},
            "metal": {"name": "Stul_Metal", "color": (0.35, 0.36, 0.38), "rough": 0.28,
                      "metallic": 1.0, "noise": 0.0, "bump": 0.0},
        },
        # Stul ~0.46 x 0.52 x 0.90 m. O'rindiq usti 0.465, yostiq usti 0.50.
        "parts": [
            ("OldOyoq_L", (0.04, 0.04, 0.42), (-0.19, -0.21, 0.21), "wood"),
            ("OldOyoq_R", (0.04, 0.04, 0.42), (0.19, -0.21, 0.21), "wood"),
            ("OrqaUstun_L", (0.04, 0.04, 0.90), (-0.19, 0.21, 0.45), "wood"),
            ("OrqaUstun_R", (0.04, 0.04, 0.90), (0.19, 0.21, 0.45), "wood"),
            ("Orindiq", (0.46, 0.46, 0.045), (0.0, 0.0, 0.4425), "wood"),
            ("OrindiqYostiq", (0.42, 0.42, 0.035), (0.0, 0.0, 0.4825), "fabric"),
            ("Progon_Old", (0.34, 0.03, 0.055), (0.0, -0.21, 0.3925), "wood"),
            ("Progon_Orqa", (0.34, 0.03, 0.055), (0.0, 0.21, 0.3925), "wood"),
            ("Progon_Yon_L", (0.03, 0.38, 0.055), (-0.19, 0.0, 0.3925), "wood"),
            ("Progon_Yon_R", (0.03, 0.38, 0.055), (0.19, 0.0, 0.3925), "wood"),
            ("SuyanchiqTaxta_1", (0.34, 0.025, 0.07), (0.0, 0.21, 0.62), "wood"),
            ("SuyanchiqTaxta_2", (0.34, 0.025, 0.07), (0.0, 0.21, 0.72), "wood"),
            ("SuyanchiqTaxta_3", (0.34, 0.025, 0.07), (0.0, 0.21, 0.82), "wood"),
            ("SuyanchiqTepa", (0.42, 0.045, 0.035), (0.0, 0.21, 0.8825), "wood"),
            ("Bogich_Yon_L", (0.02, 0.38, 0.02), (-0.19, 0.0, 0.12), "metal"),
            ("Bogich_Yon_R", (0.02, 0.38, 0.02), (0.19, 0.0, 0.12), "metal"),
            ("Bogich_Orqa", (0.34, 0.02, 0.02), (0.0, 0.21, 0.16), "metal"),
        ],
    },
    "table": {
        "aliases": ("stol", "stolcha", "table", "yozuv stoli", "ovqat stoli"),
        "materials": {
            "oak": {"name": "Stol_Yogoch", "color": (0.36, 0.23, 0.13), "rough": 0.4,
                    "metallic": 0.0, "noise": 6.0, "bump": 0.16},
            "metal": {"name": "Stol_Metal", "color": (0.12, 0.12, 0.13), "rough": 0.32,
                      "metallic": 1.0, "noise": 0.0, "bump": 0.0},
            "fabric": {"name": "Stol_Yozuvchi", "color": (0.55, 0.50, 0.42), "rough": 0.9,
                       "metallic": 0.0, "noise": 16.0, "bump": 0.25},
        },
        # Stol 1.60 x 0.80 x 0.75 m + yozuvchi (runner) usti 0.757.
        "parts": [
            ("StolUsti", (1.60, 0.80, 0.05), (0.0, 0.0, 0.725), "oak"),
            ("Oyoq_OldL", (0.07, 0.07, 0.72), (-0.70, -0.32, 0.36), "metal"),
            ("Oyoq_OldR", (0.07, 0.07, 0.72), (0.70, -0.32, 0.36), "metal"),
            ("Oyoq_OrqaL", (0.07, 0.07, 0.72), (-0.70, 0.32, 0.36), "metal"),
            ("Oyoq_OrqaR", (0.07, 0.07, 0.72), (0.70, 0.32, 0.36), "metal"),
            ("Progon_Old", (1.33, 0.03, 0.08), (0.0, -0.32, 0.66), "metal"),
            ("Progon_Orqa", (1.33, 0.03, 0.08), (0.0, 0.32, 0.66), "metal"),
            ("Progon_Yon_L", (0.03, 0.57, 0.08), (-0.70, 0.0, 0.66), "metal"),
            ("Progon_Yon_R", (0.03, 0.57, 0.08), (0.70, 0.0, 0.66), "metal"),
            ("Tokcha", (1.33, 0.57, 0.025), (0.0, 0.0, 0.28), "oak"),
            ("Yozuvchi", (0.42, 0.82, 0.007), (0.0, 0.0, 0.7535), "fabric"),
        ],
    },
    "pc_case": {
        "aliases": ("kompyuter korpusi", "pc case", "tower", "korpus", "gaming pc"),
        "materials": {
            "steel": {"name": "Korpus_Po'lat", "color": (0.10, 0.11, 0.13), "rough": 0.32,
                      "metallic": 0.9, "noise": 3.0, "bump": 0.06},
            "glass": {"name": "Korpus_Shisha", "color": (0.35, 0.55, 0.62), "rough": 0.06,
                      "metallic": 0.1, "noise": 0.0, "bump": 0.0},
            "rgb": {"name": "Korpus_RGB", "color": (0.00, 0.45, 0.85), "rough": 0.35,
                    "metallic": 0.0, "noise": 0.0, "bump": 0.0},
            "rubber": {"name": "Korpus_Rezina", "color": (0.04, 0.04, 0.04), "rough": 0.92,
                       "metallic": 0.0, "noise": 12.0, "bump": 0.2},
        },
        # Tower 0.24 x 0.48 x 0.44 m. Barcha qismlar korpusga tegib turadi.
        "parts": [
            ("Baza", (0.24, 0.48, 0.03), (0.0, 0.0, 0.015), "rubber"),
            ("Korpus", (0.21, 0.45, 0.40), (0.0, 0.0, 0.23), "steel"),
            ("OldPanel", (0.215, 0.012, 0.40), (0.0, -0.228, 0.23), "glass"),
            ("TepaVent", (0.19, 0.38, 0.01), (0.0, 0.0, 0.435), "steel"),
            ("YonShisha", (0.008, 0.36, 0.30), (-0.109, 0.0, 0.24), "glass"),
            ("RGBChiziq", (0.006, 0.34, 0.03), (-0.114, 0.0, 0.33), "rgb"),
            ("PSUQopqoq", (0.19, 0.10, 0.07), (0.0, 0.06, 0.08), "steel"),
            ("FanYuqori_1", (0.07, 0.006, 0.07), (-0.045, -0.235, 0.36), "rgb"),
            ("FanYuqori_2", (0.07, 0.006, 0.07), (0.045, -0.235, 0.36), "rgb"),
            ("FanPastki", (0.07, 0.006, 0.07), (0.0, -0.235, 0.28), "rgb"),
            ("Tugma", (0.025, 0.01, 0.025), (0.0, -0.24, 0.40), "rgb"),
        ],
    },
    "desk_lamp": {
        "aliases": ("stol chiroq", "desk lamp", "chiroq", "lamp"),
        "materials": {
            "metal": {"name": "Chiroq_Metal", "color": (0.16, 0.17, 0.19), "rough": 0.30,
                      "metallic": 1.0, "noise": 0.0, "bump": 0.0},
            "brass": {"name": "Chiroq_Jez", "color": (0.72, 0.55, 0.24), "rough": 0.25,
                      "metallic": 1.0, "noise": 2.0, "bump": 0.02},
            "shade": {"name": "Chiroq_Abajur", "color": (0.10, 0.22, 0.20), "rough": 0.78,
                      "metallic": 0.0, "noise": 10.0, "bump": 0.14},
            "bulb": {"name": "Chiroq_Lampa", "color": (1.0, 0.88, 0.62), "rough": 0.2,
                     "metallic": 0.0, "noise": 0.0, "bump": 0.0},
        },
        # Stol chirog'i ~0.34 x 0.36 x 0.52 m.
        "parts": [
            ("Asos", (0.24, 0.24, 0.03), (0.0, 0.0, 0.015), "metal"),
            ("AsosHalqa", (0.26, 0.26, 0.02), (0.0, 0.0, 0.01), "brass"),
            ("Ustun", (0.03, 0.03, 0.34), (0.0, 0.0, 0.20), "metal"),
            ("Qo'l", (0.03, 0.20, 0.03), (0.0, 0.085, 0.37), "brass"),
            ("Bo'g'in", (0.045, 0.045, 0.045), (0.0, 0.185, 0.385), "brass"),
            ("Tutqich", (0.03, 0.03, 0.10), (0.0, 0.185, 0.33), "metal"),
            ("Abajur", (0.34, 0.34, 0.16), (0.0, 0.185, 0.20), "shade"),
            ("Lampa", (0.09, 0.09, 0.07), (0.0, 0.185, 0.19), "bulb"),
            ("Dimerr", (0.03, 0.03, 0.02), (0.07, 0.0, 0.04), "brass"),
        ],
    },
    "product_pedestal": {
        "aliases": ("podium", "pedestal", "vitrina", "peshtaxta"),
        "materials": {
            "plaster": {"name": "Podium_Gips", "color": (0.86, 0.84, 0.80), "rough": 0.75,
                        "metallic": 0.0, "noise": 8.0, "bump": 0.1},
            "concrete": {"name": "Podium_Beton", "color": (0.42, 0.41, 0.39), "rough": 0.85,
                         "metallic": 0.0, "noise": 14.0, "bump": 0.22},
            "gold": {"name": "Podium_Oltin", "color": (0.78, 0.60, 0.26), "rough": 0.22,
                     "metallic": 1.0, "noise": 1.0, "bump": 0.0},
            "led": {"name": "Podium_LED", "color": (0.10, 0.62, 0.72), "rough": 0.3,
                    "metallic": 0.0, "noise": 0.0, "bump": 0.0},
        },
        # Uch pog'onali vitrina 0.64 x 0.64 x 0.48 m.
        "parts": [
            ("PastkiPogona", (0.60, 0.60, 0.22), (0.0, 0.0, 0.11), "plaster"),
            ("O'rtaPogona", (0.46, 0.46, 0.16), (0.0, 0.0, 0.30), "concrete"),
            ("YuqoriPogona", (0.36, 0.36, 0.06), (0.0, 0.0, 0.41), "plaster"),
            ("UstkiPlita", (0.32, 0.32, 0.02), (0.0, 0.0, 0.45), "gold"),
            ("LEDHalqa", (0.56, 0.56, 0.012), (0.0, 0.0, 0.226), "led"),
            ("Planshet", (0.12, 0.01, 0.06), (0.0, -0.305, 0.12), "gold"),
            ("Inley_1", (0.03, 0.03, 0.012), (0.13, 0.13, 0.462), "gold"),
            ("Inley_2", (0.03, 0.03, 0.012), (-0.13, 0.13, 0.462), "gold"),
            ("Inley_3", (0.03, 0.03, 0.012), (0.13, -0.13, 0.462), "gold"),
            ("Inley_4", (0.03, 0.03, 0.012), (-0.13, -0.13, 0.462), "gold"),
        ],
    },
    "coffee_cup_plate": {
        "aliases": ("kofe piyola", "cappuccino", "cup and saucer", "chashka", "fincan"),
        "materials": {
            "ceramic": {"name": "Chashka_Sopol", "color": (0.92, 0.90, 0.86), "rough": 0.18,
                        "metallic": 0.0, "noise": 0.0, "bump": 0.0},
            "coffee": {"name": "Chashka_Kofe", "color": (0.24, 0.12, 0.05), "rough": 0.12,
                       "metallic": 0.0, "noise": 0.0, "bump": 0.0},
            "steel": {"name": "Chashka_Qoshiq", "color": (0.68, 0.70, 0.72), "rough": 0.22,
                      "metallic": 1.0, "noise": 0.0, "bump": 0.0},
            "napkin": {"name": "Chashka_Salfetka", "color": (0.80, 0.72, 0.62), "rough": 0.95,
                       "metallic": 0.0, "noise": 24.0, "bump": 0.3},
        },
        # Piyola + likopcha + qoshiq + salfetka (~0.36 x 0.34 x 0.11 m).
        "parts": [
            ("Likopcha", (0.16, 0.16, 0.012), (0.0, 0.0, 0.006), "ceramic"),
            ("Piyola", (0.085, 0.085, 0.09), (0.0, 0.0, 0.057), "ceramic"),
            ("Kofe", (0.072, 0.072, 0.006), (0.0, 0.0, 0.101), "coffee"),
            ("DastaTepa", (0.035, 0.014, 0.012), (0.055, 0.0, 0.085), "ceramic"),
            ("DastaPast", (0.035, 0.014, 0.012), (0.055, 0.0, 0.045), "ceramic"),
            ("DastaTashqi", (0.012, 0.014, 0.052), (0.070, 0.0, 0.065), "ceramic"),
            ("QoshiqDastasi", (0.012, 0.11, 0.006), (0.085, 0.035, 0.018), "steel"),
            ("QoshiqBoshi", (0.032, 0.045, 0.008), (0.085, 0.10, 0.016), "steel"),
            ("Salfetka", (0.16, 0.10, 0.006), (-0.09, 0.01, 0.003), "napkin"),
            ("Shakar_1", (0.022, 0.022, 0.022), (-0.10, -0.02, 0.017), "ceramic"),
            ("Shakar_2", (0.022, 0.022, 0.022), (-0.13, 0.01, 0.017), "ceramic"),
        ],
    },
    "sleek_speaker": {
        "aliases": ("speaker", "kolonka", "dinamik", "audio speaker"),
        "materials": {
            "aluminum": {"name": "Kolonka_Alyuminiy", "color": (0.52, 0.54, 0.57), "rough": 0.28,
                         "metallic": 0.95, "noise": 2.0, "bump": 0.03},
            "fabric": {"name": "Kolonka_Mato", "color": (0.12, 0.13, 0.15), "rough": 0.92,
                       "metallic": 0.0, "noise": 28.0, "bump": 0.35},
            "led": {"name": "Kolonka_LED", "color": (0.95, 0.42, 0.12), "rough": 0.3,
                    "metallic": 0.0, "noise": 0.0, "bump": 0.0},
            "rubber": {"name": "Kolonka_Rezina", "color": (0.04, 0.04, 0.04), "rough": 0.9,
                       "metallic": 0.0, "noise": 10.0, "bump": 0.2},
        },
        # Tower speaker 0.22 x 0.22 x 0.40 m.
        "parts": [
            ("Asos", (0.20, 0.20, 0.02), (0.0, 0.0, 0.01), "rubber"),
            ("Korpus", (0.18, 0.18, 0.36), (0.0, 0.0, 0.20), "aluminum"),
            ("OldMato", (0.16, 0.012, 0.30), (0.0, -0.09, 0.20), "fabric"),
            ("TepaPlita", (0.16, 0.16, 0.015), (0.0, 0.0, 0.3875), "aluminum"),
            ("LEDChiziq", (0.10, 0.008, 0.008), (0.0, -0.086, 0.3875), "led"),
            ("Drayver_1", (0.07, 0.014, 0.07), (0.0, -0.091, 0.30), "led"),
            ("Drayver_2", (0.07, 0.014, 0.07), (0.0, -0.091, 0.12), "led"),
            ("YonQanot", (0.012, 0.12, 0.30), (0.091, 0.0, 0.20), "aluminum"),
            ("Boshqaruv", (0.04, 0.02, 0.04), (0.091, 0.05, 0.36), "aluminum"),
            ("PortPanel", (0.012, 0.08, 0.05), (-0.091, 0.0, 0.12), "rubber"),
        ],
    },
    "minimal_villa_mass": {
        "aliases": ("villa", "uy massasi", "minimal house", "architectural massing"),
        "materials": {
            "concrete": {"name": "Villa_Beton", "color": (0.78, 0.75, 0.70), "rough": 0.82,
                         "metallic": 0.0, "noise": 9.0, "bump": 0.12},
            "roof": {"name": "Villa_Tom", "color": (0.16, 0.17, 0.19), "rough": 0.6,
                     "metallic": 0.2, "noise": 5.0, "bump": 0.08},
            "glass": {"name": "Villa_Shisha", "color": (0.22, 0.38, 0.46), "rough": 0.05,
                      "metallic": 0.1, "noise": 0.0, "bump": 0.0},
            "wood": {"name": "Villa_Yog'och", "color": (0.42, 0.27, 0.14), "rough": 0.55,
                     "metallic": 0.0, "noise": 12.0, "bump": 0.2},
        },
        # Minimal villa massing 1.90 x 1.30 x 1.15 m (qismlar <= 2 m).
        "parts": [
            ("Fundament", (1.90, 1.20, 0.08), (0.0, 0.0, 0.04), "concrete"),
            ("BirinchiQavat", (1.60, 1.00, 0.55), (0.0, 0.0, 0.355), "concrete"),
            ("TomPlita", (1.80, 1.10, 0.06), (0.0, 0.0, 0.66), "roof"),
            ("ShishaDevor", (0.90, 0.02, 0.42), (-0.20, -0.505, 0.36), "glass"),
            ("Yog'ochEshik", (0.26, 0.03, 0.48), (0.48, -0.51, 0.33), "wood"),
            ("Terrasa", (0.80, 0.50, 0.06), (0.50, -0.75, 0.05), "wood"),
            ("Ustun_1", (0.08, 0.08, 0.40), (0.15, -0.95, 0.28), "concrete"),
            ("Ustun_2", (0.08, 0.08, 0.40), (0.85, -0.95, 0.28), "concrete"),
            ("PergolaBalka", (0.86, 0.10, 0.06), (0.50, -0.95, 0.51), "roof"),
            ("UstkiHajm", (0.55, 0.55, 0.42), (0.45, 0.15, 0.90), "concrete"),
            ("UstkiDeraza", (0.36, 0.02, 0.26), (0.45, -0.13, 0.92), "glass"),
            ("KaminKorpus", (0.10, 0.10, 0.60), (-0.60, 0.25, 0.98), "concrete"),
        ],
    },
    "arch_archway": {
        "aliases": ("arch", "peshtoq", "darvoza", "archway"),
        "materials": {
            "stone": {"name": "Peshtoq_Tosh", "color": (0.74, 0.70, 0.63), "rough": 0.82,
                      "metallic": 0.0, "noise": 15.0, "bump": 0.28},
            "gold": {"name": "Peshtoq_Oltin", "color": (0.78, 0.60, 0.26), "rough": 0.24,
                     "metallic": 1.0, "noise": 1.0, "bump": 0.0},
            "light": {"name": "Peshtoq_Chiroq", "color": (1.0, 0.86, 0.55), "rough": 0.25,
                      "metallic": 0.0, "noise": 0.0, "bump": 0.0},
            "plant": {"name": "Peshtoq_Barg", "color": (0.16, 0.34, 0.16), "rough": 0.9,
                      "metallic": 0.0, "noise": 22.0, "bump": 0.3},
        },
        # Klassik peshtoq ~0.90 x 0.32 x 0.92 m.
        "parts": [
            ("UstunL", (0.22, 0.24, 0.70), (-0.34, 0.0, 0.35), "stone"),
            ("UstunR", (0.22, 0.24, 0.70), (0.34, 0.0, 0.35), "stone"),
            ("BazaL", (0.30, 0.32, 0.06), (-0.34, 0.0, 0.03), "stone"),
            ("BazaR", (0.30, 0.32, 0.06), (0.34, 0.0, 0.03), "stone"),
            ("KapitelL", (0.28, 0.30, 0.06), (-0.34, 0.0, 0.73), "stone"),
            ("KapitelR", (0.28, 0.30, 0.06), (0.34, 0.0, 0.73), "stone"),
            ("Balka", (0.90, 0.28, 0.10), (0.0, 0.0, 0.81), "stone"),
            ("Toj", (0.96, 0.32, 0.04), (0.0, 0.0, 0.88), "stone"),
            ("Yozuv", (0.40, 0.012, 0.05), (0.0, -0.145, 0.845), "gold"),
            ("ChiroqL", (0.08, 0.08, 0.10), (-0.26, 0.0, 0.70), "light"),
            ("ChiroqR", (0.08, 0.08, 0.10), (0.26, 0.0, 0.70), "light"),
            ("Gultuvak", (0.18, 0.18, 0.14), (0.52, 0.0, 0.10), "plant"),
        ],
    },
}

_HELPERS = '''# Nexus retsepti — deterministik, yig'ilgan geometriya (bpy)
import bpy


def _mat(name, color, rough=0.5, metallic=0.0, noise=0.0, bump=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if noise > 0:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 4.0
        nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (color[0] * 0.72, color[1] * 0.72, color[2] * 0.72, 1.0)
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = (
            min(1.0, color[0] * 1.18), min(1.0, color[1] * 1.18), min(1.0, color[2] * 1.18), 1.0,
        )
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        if bump > 0:
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump
            bmp.inputs["Distance"].default_value = 0.002
            nt.links.new(tex.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _box(name, size, center, mat):
    """size = TO'LIQ o'lcham (w, d, h) metrda.

    `primitive_cube_add(size=1)` kubining qirrasi 1 m -> `obj.scale = size`
    (size/2 EMAS! size/2 qilsa qism yarim bo'lib, hamma narsa ajralib qoladi).
    """
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def build():
'''


def build_source(key: str) -> str:
    """Retsept kalitidan to'liq bpy skriptini yasaydi."""
    recipe = RECIPES[key]
    lines: List[str] = [_HELPERS.rstrip("\n")]
    for var, spec in recipe["materials"].items():
        lines.append(
            '    %s = _mat("%s", %r, rough=%r, metallic=%r, noise=%r, bump=%r)'
            % (var, spec["name"], tuple(spec["color"]), spec["rough"], spec["metallic"],
               spec["noise"], spec["bump"])
        )
    lines.append("")
    for name, size, center, mat_key in recipe["parts"]:
        lines.append("    _box(%r, %r, %r, %s)" % (name, tuple(size), tuple(center), mat_key))
    lines.append("")
    lines.append("")
    lines.append("build()")
    return "\n".join(lines) + "\n"


def find_recipe(text: str) -> Optional[str]:
    """Matndan retsept kalitini topadi (masalan '3D stul yarat' -> 'chair')."""
    low = (text or "").lower()
    for key, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if alias in low:
                return key
    return None


def is_recipe_code(code: str) -> Optional[str]:
    """`recipe:stul` ko'rinishidagi kodni retsept kalitiga aylantiradi."""
    text = (code or "").strip().lower()
    if not text.startswith("recipe:"):
        return None
    name = text.split(":", 1)[1].strip()
    if name in RECIPES:
        return name
    return find_recipe(name)


def recipe_summary() -> Dict[str, Dict[str, Any]]:
    """Retseptlar ro'yxati (sculptor prompti va UI uchun qisqa ma'lumot)."""
    return {
        key: {
            "parts": len(recipe["parts"]),
            "materials": len(recipe["materials"]),
            "aliases": list(recipe["aliases"]),
        }
        for key, recipe in RECIPES.items()
    }
