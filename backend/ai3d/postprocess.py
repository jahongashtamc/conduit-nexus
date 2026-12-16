"""AI 3D chiqishini tozalash: validatsiya, LOD, material (89.3).

Bu skript **AI venv**da ishlaydi (trimesh/numpy bor), Conduit muhitida emas:

    ~/ai3d-venv/bin/python backend/ai3d/postprocess.py --in model.glb --out clean.glb
    ... --lod 0.5 --lod-out model.half.glb
    ... --lod 0.2 --lod-out model.low.glb

stdout: bitta JSON. Xato bo'lsa `{"success": false, "error": ...}`.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Any, Dict, List


def _json(payload: Dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def _fail(message: str) -> int:
    _json({"success": False, "error": message})
    return 1


def _load(path: str):
    import trimesh  # noqa: PLC0415 - faqat AI venvda

    loaded = trimesh.load(path, force="mesh")
    if isinstance(loaded, trimesh.Scene):
        meshes = [item for item in loaded.dump() if getattr(item, "faces", None) is not None]
        if not meshes:
            raise ValueError("sahnada mesh yo'q")
        loaded = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0]
    return loaded


def _check(mesh) -> List[str]:
    reasons: List[str] = []
    if mesh.vertices is None or len(mesh.vertices) == 0:
        reasons.append("vertex yo'q")
    if mesh.faces is None or len(mesh.faces) == 0:
        reasons.append("face yo'q")
    if len(reasons) == 0:
        bounds = mesh.bounds
        if bounds is None:
            reasons.append("chegara (bounds) yo'q")
        else:
            values = [float(v) for v in bounds.reshape(-1)]
            if any(math.isnan(v) or math.isinf(v) for v in values):
                reasons.append("chegarada NaN/Inf")
            elif max(abs(v) for v in values) <= 1e-9:
                reasons.append("model o'lchami 0")
    return reasons


def _material(mesh) -> str:
    """Vertex-color bo'lsa saqlanadi, bo'lmasa neytral PBR material qo'yiladi."""
    import trimesh  # noqa: PLC0415

    visual = getattr(mesh, "visual", None)
    kind = getattr(visual, "kind", None)
    if kind in ("vertex", "texture"):
        return kind
    mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh)
    return "vertex_fallback"


def _transfer_colors(source, target) -> bool:
    """Vertex ranglarni eng yaqin nuqta bo'yicha ko'chiradi (scipy bo'lsa).

    LOD uchun muhim: saytda yengil model ham rangli ko'rinishi kerak.
    """
    try:
        import numpy as np  # noqa: PLC0415
        import trimesh  # noqa: PLC0415
        from scipy.spatial import cKDTree  # noqa: PLC0415

        colors = getattr(getattr(source, "visual", None), "vertex_colors", None)
        if colors is None or len(colors) == 0:
            return False
        tree = cKDTree(np.asarray(source.vertices, dtype=np.float64))
        _dist, index = tree.query(np.asarray(target.vertices, dtype=np.float64), k=1)
        target.visual = trimesh.visual.ColorVisuals(
            mesh=target, vertex_colors=np.asarray(colors)[index]
        )
        return True
    except Exception as exc:  # noqa: BLE001 - scipy/visual ixtiyoriy
        print(f"[postprocess] rang ko'chirilmadi: {type(exc).__name__}: {exc}", file=sys.stderr)
        return False


def _decimate_fast(mesh, keep: int, problems: List[str]):
    """`fast_simplification.simplify` bilan qisqartirish; ishlamasa `None`."""
    try:
        import fast_simplification  # noqa: PLC0415 - ixtiyoriy
        import numpy as np  # noqa: PLC0415
        import trimesh  # noqa: PLC0415

        reduction = 1.0 - (keep / max(1, len(mesh.faces)))
        points, triangles = fast_simplification.simplify(
            np.asarray(mesh.vertices, dtype=np.float32),
            np.asarray(mesh.faces, dtype=np.int64),
            target_reduction=max(0.01, min(0.99, reduction)),
        )
        if len(triangles) == 0:
            problems.append("fast_simplification: bo'sh mesh")
            return None
        reduced = trimesh.Trimesh(vertices=points, faces=triangles, process=False)
        _transfer_colors(mesh, reduced)
        return reduced
    except Exception as exc:  # noqa: BLE001 - kutubxona yo'q
        problems.append(f"fast_simplification: {type(exc).__name__}: {exc}")
        return None


def _decimate(mesh, ratio: float):
    """Uchburchaklar sonini `ratio` ulushigacha kamaytiradi (0.5 -> yarmi qoladi).

    Ikki yo'l: `fast_simplification` (venvda bor, yengil) yoki trimesh -> open3d.
    Ikkalasi ham bo'lmasa — aniq xato (jim o'tkazilmaydi).
    """
    keep = max(64, int(len(mesh.faces) * max(0.01, min(0.95, ratio))))
    problems: List[str] = []
    reduced = _decimate_fast(mesh, keep, problems)
    if reduced is not None:
        return reduced, keep
    try:
        return mesh.simplify_quadric_decimation(face_count=keep), keep
    except Exception as exc:  # noqa: BLE001 - open3d ixtiyoriy
        problems.append(f"open3d: {type(exc).__name__}: {exc}")
    raise RuntimeError("decimation ishlamadi — " + "; ".join(problems))


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError) as exc:  # eski/yo'naltirilgan stdout
        print(f"[postprocess] stdout UTF-8 ga o'tkazilmadi: {exc}", file=sys.stderr)
    parser = argparse.ArgumentParser(description="AI 3D mesh postprocessing")
    parser.add_argument("--in", dest="source", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--lod", action="append", type=float, default=[])
    parser.add_argument("--lod-out", action="append", default=[])
    args = parser.parse_args()

    if not os.path.isfile(args.source):
        return _fail(f"kirish fayli yo'q: {args.source}")
    try:
        mesh = _load(args.source)
    except Exception as exc:  # noqa: BLE001 - buzuq GLB
        return _fail(f"GLB o'qilmadi: {type(exc).__name__}: {exc}")
    reasons = _check(mesh)
    if reasons:
        return _fail("mesh yaroqsiz: " + "; ".join(reasons))

    material = _material(mesh)
    mesh.fix_normals()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    mesh.export(args.out)
    result: Dict[str, Any] = {
        "success": True,
        "path": args.out,
        "bytes": os.path.getsize(args.out),
        "triangles": int(len(mesh.faces)),
        "vertices": int(len(mesh.vertices)),
        "material": material,
        "watertight": bool(mesh.is_watertight),
        "lods": [],
    }
    if len(args.lod) != len(args.lod_out):
        return _fail("--lod va --lod-out juft bo'lishi kerak")
    for ratio, out_path in zip(args.lod, args.lod_out):
        try:
            lod_mesh, target = _decimate(mesh, ratio)
        except RuntimeError as exc:
            result["lods"].append({"ratio": ratio, "error": str(exc)})
            continue
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        lod_mesh.export(out_path)
        result["lods"].append({
            "ratio": ratio,
            "path": out_path,
            "target_faces": target,
            "triangles": int(len(lod_mesh.faces)),
            "bytes": os.path.getsize(out_path),
        })
    _json(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
