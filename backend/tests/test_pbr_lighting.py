"""pbr_materials va studio_lighting unit testlari (bpy'siz qismlar)."""
from __future__ import annotations

import sys
import os

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import pytest  # noqa: E402
import pbr_materials  # noqa: E402
import studio_lighting  # noqa: E402


# ------------------------------------------------------------ pbr_materials ---

def test_pbr_materials_list_nonempty():
    keys = pbr_materials.list_materials()
    assert len(keys) >= 12
    assert "matte_steel" in keys
    assert "clear_glass" in keys
    assert "emissive_amber" in keys


def test_get_material_spec_known():
    spec = pbr_materials.get_material_spec("clear_glass")
    assert spec["name"] == "Mat_Glass_Clear"
    assert spec["transmission"] == 0.95


def test_get_material_spec_unknown_returns_default():
    spec = pbr_materials.get_material_spec("nonexistent_key")
    default = pbr_materials.get_material_spec(pbr_materials.DEFAULT_MATERIAL_KEY)
    assert spec == default


def test_get_material_spec_has_required_fields():
    for key in pbr_materials.list_materials():
        spec = pbr_materials.get_material_spec(key)
        assert "name" in spec
        assert "base_color" in spec
        assert "roughness" in spec
        assert "metallic" in spec
        assert 0.0 <= spec["roughness"] <= 1.0
        assert 0.0 <= spec["metallic"] <= 1.0


def test_lighting_presets():
    assert "studio_clean" in studio_lighting.LIGHTING_PRESETS
    assert "editorial_warm" in studio_lighting.LIGHTING_PRESETS
    assert "dark_showcase" in studio_lighting.LIGHTING_PRESETS

    for key, preset in studio_lighting.LIGHTING_PRESETS.items():
        assert "name" in preset
        assert "key_light" in preset
        assert preset["key_light"]["type"] == "AREA"
        assert preset["key_light"]["energy"] > 0


def test_camera_views():
    assert "hero_3_4" in studio_lighting.CAMERA_VIEWS
    assert "front" in studio_lighting.CAMERA_VIEWS
    assert "side" in studio_lighting.CAMERA_VIEWS
    assert "closeup" in studio_lighting.CAMERA_VIEWS

    for key, cfg in studio_lighting.CAMERA_VIEWS.items():
        assert "location" in cfg
        assert "rotation" in cfg
        assert len(cfg["location"]) == 3
        assert len(cfg["rotation"]) == 3


def test_render_presets():
    assert "preview" in studio_lighting.RENDER_PRESETS
    assert "hero" in studio_lighting.RENDER_PRESETS
    assert studio_lighting.RENDER_PRESETS["hero"]["resolution_x"] == 1600
    assert studio_lighting.RENDER_PRESETS["hero"]["resolution_y"] == 1200


def test_hdri_path_exists():
    """HDRI fayl mavjudligini tekshiradi."""
    assert os.path.isfile(studio_lighting.HDRI_PATH), f"HDRI not found: {studio_lighting.HDRI_PATH}"


# ------------------------------------------------------------ Integration ---

def test_pbr_spec_count_matches_lighting_presets():
    """Har bir lighting preset uchun kamida 1 material bor."""
    assert len(pbr_materials.list_materials()) >= len(studio_lighting.LIGHTING_PRESETS)
