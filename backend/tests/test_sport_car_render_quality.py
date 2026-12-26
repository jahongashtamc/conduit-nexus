"""102: sport mashina retsepti — render sifati (bpyisiz statik tekshiruv).

Manba: 98.5 E2E vizual baho 5.0/10, qabul mezon 7.0/10 (DEBUG 108, 2289).
Dokumentlangan nuqsonlar: plastik lak (MAT_PAINT metallic 0.55), shisha
shaffof emas (Transmission 0.70), faralar clipping (arch cutter radius kichik,
wheels y baland), louvers Z-fighting (Engine_Louver ↔ Engine_Vent_Panel),
grille kichik, kamera juda baland (z=1.05) + bo'sh fon (world (0.05,0.05,0.05)).

Bu testlar `sport_car.py` manbasini konstantlar bo'yicha qulflaydi.
Haqiqiy render E2E Blender-hostda (102.5) — BU HOSTDA BLENDER YO'Q, shuning
uchunda shu testlar "vizual 7.0/10" kafolatlamaydi, faqat kod darajasidagi
tuzatishni qayd etadi.
"""
from __future__ import annotations

import ast
import os
import re

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in __import__("sys").path:
    __import__("sys").path.insert(0, BACKEND)

SCRIPT = os.path.join(BACKEND, "recipe_scripts", "sport_car.py")


def _src() -> str:
    with open(SCRIPT, encoding="utf-8") as fh:
        return fh.read()


def test_sport_car_script_compiles():
    src = _src()
    compile(src, "sport_car.py", "exec")
    assert "nexus_finish()" in src, "wrapper finishing chaqirilishi yo'q"
    assert "# Sports car (mid-engine supercar)" in src


def test_paint_is_candy_metalflake_not_plastic():
    src = _src()
    assert 'new_mat("CarPaint_CandyRed", (0.42, 0.009, 0.013), 0.88, 0.11)' in src
    assert '_set(_b, "Coat Weight", 0.28)' in src
    assert '_set(_b, "Coat Roughness", 0.04)' in src


def test_glass_is_transmissive():
    src = _src()
    assert '_set(_b, "Transmission Weight", 0.92)' in src
    assert '_set(_b, "Transmission Roughness", 0.0)' in src


def test_canopy_roof_zone_widened():
    src = _src()
    assert 'if -1.00 < _c.x < 0.45 and abs(_c.y) < 0.55 and _c.z > 0.90:' in src


def test_arch_cutter_radius_no_fender_clipping():
    src = _src()
    assert '("FL", 1.38, 0.820, 0.335, 0.405, 1.0)' in src
    assert '("FR", 1.38, -0.820, 0.335, 0.405, -1.0)' in src


def test_wheels_tucked_in_arches():
    src = _src()
    assert '("FL", 1.38, 0.820, 0.335, 0.250, 0.248, 1.0)' in src
    assert '("RL", -1.34, 0.822, 0.350, 0.315, 0.256, 1.0)' in src


def test_louvers_offset_against_z_fighting():
    src = _src()
    assert "_lz = 0.768 + (_lx + 1.70) * 0.040 + 0.025" in src


def test_grille_enlarged():
    src = _src()
    assert '("Grille_Panel", (2.31, 0.0, 0.435), (0.095, 0.78, 0.175), MAT_PLASTIC)' in src
    assert '("Grille_Slat_%d" % (_i + 1), (2.340, 0.0, _z), (0.030, 0.70, 0.020),' in src


def test_camera_low_wide_and_world_background():
    src = _src()
    assert "co.location = (3.10, -3.90, 0.80)" in src
    assert "cd.lens = 50.0" in src
    assert "tgt = Vector((0.0, 0.0, 0.70))" in src
    assert "_bg.inputs[0].default_value = (0.06, 0.07, 0.09, 1.0)" in src
    assert "_bg.inputs[1].default_value = 1.2" in src
