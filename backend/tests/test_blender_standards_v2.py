"""blender_standards v2 — qat'iy geometriya nazorati unit testlari.

Bu testlar faqat Python (bpy'siz) — CI va lokal muhitda har doim yuradi.
Ildiz sabab protokoli: hamma yangilanish uchun "o'tishi kerak" emas,
haqiqiy assert bilan tekshiriladi.
"""
from __future__ import annotations

import sys
import os

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import pytest  # noqa: E402
import blender_standards  # noqa: E402


# ---------------------------------------------------------------- grounding ---

def test_grounding_all_grounded():
    boxes = [
        ("A", (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
        ("B", (0.2, 0.2, 0.0), (0.4, 0.4, 0.6)),
    ]
    report = blender_standards.grounding_report(boxes)
    assert report["is_grounded"] is True
    assert report["grounded_count"] == 2
    assert report["floating"] == []


def test_grounding_floating_detected():
    boxes = [
        ("A", (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
        ("Havoda", (0.0, 0.0, 0.10), (0.5, 0.5, 0.15)),  # min_z=0.10 — qila
    ]
    report = blender_standards.grounding_report(boxes)
    # Kamida bitta qism (A) yerda — model yerdan qilmagan
    assert report["is_grounded"] is True
    assert report["grounded_count"] == 1
    # Lekin Havoda qila — floating ro'yxatda bor
    assert len(report["floating"]) == 1
    assert report["floating"][0]["name"] == "Havoda"


def test_grounding_all_floating():
    """Barcha qismlar yerdan qilsa — model is_grounded False."""
    boxes = [
        ("A", (0.0, 0.0, 0.10), (0.5, 0.5, 0.15)),
        ("B", (0.0, 0.0, 0.20), (0.5, 0.5, 0.25)),
    ]
    report = blender_standards.grounding_report(boxes)
    assert report["is_grounded"] is False
    assert report["grounded_count"] == 0


def test_grounding_tolerance_boundary():
    # 0.005 m = GROUNDING_TOLERANCE_M — yana grounded
    boxes = [("A", (0.0, 0.0, 0.005), (0.5, 0.5, 0.505))]
    assert blender_standards.grounding_report(boxes)["is_grounded"] is True
    # 0.006 m — allaqachon qila
    boxes = [("A", (0.0, 0.0, 0.006), (0.5, 0.5, 0.506))]
    assert blender_standards.grounding_report(boxes)["is_grounded"] is False


# ------------------------------------------------------------ dimension -----

def test_dimension_budget_ok():
    boxes = [
        ("StolUsti", (0.0, 0.0, 0.725), (1.60, 0.80, 0.775)),
        ("Oyoq", (0.0, 0.0, 0.0), (0.07, 0.07, 0.72)),
    ]
    report = blender_standards.dimension_budget_report(
        boxes, triangle_count=1500, vertex_count=800)
    assert report["within_budget"] is True
    assert report["all_dims_ok"] is True
    assert report["oversized"] == []
    assert report["undersized"] == []


def test_dimension_budget_oversized():
    boxes = [("Kattakorpus", (0.0, 0.0, 0.0), (3.0, 3.0, 3.0))]  # > 2.0 m
    report = blender_standards.dimension_budget_report(boxes)
    assert report["all_dims_ok"] is False
    assert len(report["oversized"]) >= 1


def test_dimension_budget_undersized():
    boxes = [("Pissecha", (0.0, 0.0, 0.0), (0.002, 0.002, 0.002))]  # < 0.005 m
    report = blender_standards.dimension_budget_report(boxes)
    assert report["all_dims_ok"] is False
    assert len(report["undersized"]) >= 1


def test_dimension_budget_tris_exceeded():
    boxes = [("A", (0.0, 0.0, 0.0), (0.5, 0.5, 0.5))]
    report = blender_standards.dimension_budget_report(
        boxes, triangle_count=300000, vertex_count=150000)
    assert report["within_budget"] is False


# ------------------------------------------------------------ normal/UV -----

def test_normal_uv_report_has_uv():
    # mesh obyektini sozlab chiqamiz (bpy'siz mock)
    class FakeUV:
        def __init__(self, name):
            self.name = name
    class FakePoly:
        def __init__(self, smooth):
            self.use_smooth = smooth
    class FakeMesh:
        def __init__(self):
            self.uv_layers = [FakeUV("UVMap")]
            self.polygons = [FakePoly(True), FakePoly(True)]
    mesh = FakeMesh()
    report = blender_standards.normal_uv_report(mesh)
    assert report["has_uv"] is True
    assert "UVMap" in report["uv_layers"]
    assert report["smooth_consistent"] is True


def test_normal_uv_report_no_uv():
    class FakePoly:
        def __init__(self, smooth):
            self.use_smooth = smooth
    class FakeMesh:
        def __init__(self):
            self.uv_layers = []
            self.polygons = [FakePoly(True)]
    mesh = FakeMesh()
    report = blender_standards.normal_uv_report(mesh)
    assert report["has_uv"] is False
    assert report["uv_layers"] == []


# ---------------------------------------------------------------- PBR -------

def test_pbr_material_report_ok():
    class FakeInput:
        def __init__(self, value):
            self.default_value = value
    class FakeBSDF:
        def __init__(self):
            self.inputs = {
                "Base Color": FakeInput((0.36, 0.62, 0.48, 1.0)),
                "Roughness": FakeInput(0.45),
                "Metallic": FakeInput(0.15),
            }
    class FakeNodeTree:
        def __init__(self):
            self.nodes = {"Principled BSDF": FakeBSDF()}
    class FakeMaterial:
        def __init__(self):
            self.use_nodes = True
            self.node_tree = FakeNodeTree()
    mat = FakeMaterial()
    report = blender_standards.pbr_material_report(mat)
    assert report["has_principled_bsdf"] is True
    assert report["is_default_grey"] is False
    assert report["pbr_ok"] is True


def test_pbr_material_report_default_grey():
    class FakeInput:
        def __init__(self, value):
            self.default_value = value
    class FakeBSDF:
        def __init__(self):
            self.inputs = {
                "Base Color": FakeInput((0.5, 0.5, 0.5, 1.0)),
                "Roughness": FakeInput(0.8),
                "Metallic": FakeInput(0.0),
            }
    class FakeNodeTree:
        def __init__(self):
            self.nodes = {"Principled BSDF": FakeBSDF()}
    class FakeMaterial:
        def __init__(self):
            self.use_nodes = True
            self.node_tree = FakeNodeTree()
    mat = FakeMaterial()
    report = blender_standards.pbr_material_report(mat)
    assert report["is_default_grey"] is True
    assert report["pbr_ok"] is False


def test_pbr_material_report_no_material():
    report = blender_standards.pbr_material_report(None)
    assert report["has_principled_bsdf"] is False
    assert report["pbr_ok"] is False


# ------------------------------------------------------------- full report --

def test_full_quality_report_all_pass():
    boxes = [
        ("A", (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
    ]
    assembly = {"connected": True, "components": 1, "floating": []}
    parts_data = {
        "boxes": boxes,
        "assembly": assembly,
        "triangles": 1500,
        "vertices": 800,
        "materials": {},
        "meshes": {},
    }
    report = blender_standards.full_quality_report(parts_data)
    assert report["overall_ok"] is True
    assert report["checks_passed"] == report["checks_total"] == 6


def test_full_quality_report_fail_floating():
    boxes = [
        ("A", (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
        ("Havoda", (0.0, 0.0, 0.50), (0.5, 0.5, 0.55)),
    ]
    assembly = {"connected": False, "components": 2, "floating": ["Havoda"]}
    parts_data = {
        "boxes": boxes,
        "assembly": assembly,
        "triangles": 1500,
        "vertices": 800,
        "materials": {},
        "meshes": {},
    }
    report = blender_standards.full_quality_report(parts_data)
    assert report["overall_ok"] is False
    assert report["checks_passed"] < report["checks_total"]
