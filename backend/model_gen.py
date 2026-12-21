"""Parametrik 3D model generatori: GLB ni kod bilan yig'adi (78-bo'lim).

Blender'siz, tashqi kutubxonasiz: oddiy geometriya (quti, lathe) -> binary
glTF (.glb). Har model deterministik: bir xil parametr -> bir xil fayl.
"""
from __future__ import annotations

import json
import math
import re
import struct
from typing import Dict, List, Tuple

Vertex = Tuple[float, float, float]


def _box(center: Vertex, size: Vertex) -> Tuple[List[Vertex], List[Vertex], List[int]]:
    """24 vertexli quti (har yuz o'z normaliga ega) + 36 indeks."""
    cx, cy, cz = center
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    faces = [
        ((1, 0, 0), [(hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)]),
        ((-1, 0, 0), [(-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz), (-hx, -hy, -hz)]),
        ((0, 1, 0), [(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)]),
        ((0, -1, 0), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)]),
        ((0, 0, 1), [(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]),
        ((0, 0, -1), [(-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz), (-hx, -hy, -hz)]),
    ]
    positions: List[Vertex] = []
    normals: List[Vertex] = []
    indices: List[int] = []
    for normal, corners in faces:
        base = len(positions)
        for corner in corners:
            positions.append((corner[0] + cx, corner[1] + cy, corner[2] + cz))
            normals.append(normal)
        indices += [base, base + 1, base + 2, base, base + 2, base + 3]
    return positions, normals, indices


def _lathe(profile: List[Tuple[float, float]], segments: int = 28) -> Tuple[List[Vertex], List[Vertex], List[int]]:
    """Profilni aylantirib silliq jism (vaza) yasaydi."""
    positions: List[Vertex] = []
    normals: List[Vertex] = []
    indices: List[int] = []
    for index, (radius, height) in enumerate(profile):
        for seg in range(segments):
            angle = 2 * math.pi * seg / segments
            positions.append((math.cos(angle) * radius, height, math.sin(angle) * radius))
            normals.append((math.cos(angle), 0.0, math.sin(angle)))
        if index:
            prev = (index - 1) * segments
            row = index * segments
            for seg in range(segments):
                nxt = (seg + 1) % segments
                indices += [prev + seg, row + seg, row + nxt, prev + seg, row + nxt, prev + nxt]
    return positions, normals, indices


def _merge(parts: List[Tuple[List[Vertex], List[Vertex], List[int]]]) -> Tuple[List[Vertex], List[Vertex], List[int]]:
    positions: List[Vertex] = []
    normals: List[Vertex] = []
    indices: List[int] = []
    for pos, nor, idx in parts:
        base = len(positions)
        positions += pos
        normals += nor
        indices += [base + value for value in idx]
    return positions, normals, indices


def _cube() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    return _box((0, 0.5, 0), (1, 1, 1))


def _chair() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    parts = [_box((0, 0.5, 0), (0.6, 0.06, 0.6))]
    parts.append(_box((0, 0.9, -0.27), (0.6, 0.7, 0.06)))
    for x in (-0.25, 0.25):
        for z in (-0.25, 0.25):
            parts.append(_box((x, 0.235, z), (0.06, 0.47, 0.06)))
    return _merge(parts)


def _vase() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    profile = [(0.05, 0.0), (0.22, 0.08), (0.30, 0.30), (0.26, 0.55),
               (0.16, 0.72), (0.12, 0.80), (0.14, 0.86)]
    return _lathe(profile, segments=32)


def _robot() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    parts = [
        _box((0, 0.85, 0), (0.5, 0.55, 0.3)),      # tana
        _box((0, 1.30, 0), (0.32, 0.30, 0.32)),    # bosh
        _box((-0.34, 0.95, 0), (0.12, 0.45, 0.12)),  # chap qo'l
        _box((0.34, 0.95, 0), (0.12, 0.45, 0.12)),   # o'ng qo'l
        _box((-0.14, 0.28, 0), (0.14, 0.55, 0.14)),  # chap oyoq
        _box((0.14, 0.28, 0), (0.14, 0.55, 0.14)),   # o'ng oyoq
    ]
    return _merge(parts)


def _table() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    parts = [_box((0, 0.74, 0), (1.6, 0.08, 0.9))]
    for x in (-0.7, 0.7):
        for z in (-0.36, 0.36):
            parts.append(_box((x, 0.35, z), (0.08, 0.70, 0.08)))
    return _merge(parts)


def _lamp() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    parts = [
        _lathe([(0.02, 0.0), (0.26, 0.02), (0.30, 0.06), (0.10, 0.09)], segments=28),
        _box((0, 0.62, 0), (0.06, 1.06, 0.06)),
        _lathe([(0.10, 1.10), (0.34, 1.16), (0.42, 1.34), (0.40, 1.36)], segments=28),
    ]
    return _merge(parts)


def _cup() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    parts = [_lathe([(0.06, 0.0), (0.20, 0.02), (0.22, 0.16), (0.21, 0.30), (0.19, 0.31)], segments=24)]
    parts.append(_box((0.30, 0.18, 0), (0.14, 0.04, 0.04)))
    parts.append(_box((0.30, 0.26, 0), (0.14, 0.04, 0.04)))
    parts.append(_box((0.36, 0.22, 0), (0.04, 0.10, 0.04)))
    return _merge(parts)


def _pc_case() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    """Gaming PC tower (x — kenglik, y — balandlik, z — chuqurlik)."""
    parts = [
        _box((0.0, 0.015, 0.0), (0.46, 0.03, 0.88)),          # baza
        _box((0.0, 0.36, 0.0), (0.42, 0.66, 0.84)),           # korpus
        _box((0.0, 0.70, 0.0), (0.38, 0.02, 0.76)),           # tepa ventilyatsiya
        _box((0.0, 0.36, 0.425), (0.38, 0.60, 0.01)),         # old shisha
        _box((-0.213, 0.36, 0.0), (0.006, 0.52, 0.72)),       # yon shisha
        _box((-0.218, 0.56, 0.0), (0.006, 0.06, 0.66)),       # RGB chiziq
        _box((0.0, 0.52, 0.431), (0.11, 0.11, 0.008)),        # fan 1
        _box((0.0, 0.36, 0.431), (0.11, 0.11, 0.008)),        # fan 2
        _box((0.0, 0.20, 0.431), (0.11, 0.11, 0.008)),        # fan 3
        _box((0.0, 0.10, 0.0), (0.32, 0.12, 0.60)),           # PSU shroud
        _box((0.14, 0.64, 0.431), (0.03, 0.03, 0.01)),        # tugma
    ]
    return _merge(parts)


def _pedestal() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    """Uch pog'onali ko'rgazma podiumi."""
    parts = [
        _box((0.0, 0.015, 0.0), (0.86, 0.03, 0.86)),
        _box((0.0, 0.165, 0.0), (0.80, 0.27, 0.80)),
        _box((0.0, 0.035, 0.0), (0.90, 0.04, 0.90)),
        _box((0.0, 0.43, 0.0), (0.62, 0.26, 0.62)),
        _box((0.0, 0.60, 0.0), (0.48, 0.08, 0.48)),
        _box((0.0, 0.655, 0.0), (0.42, 0.03, 0.42)),
        _box((0.0, 0.20, 0.405), (0.20, 0.08, 0.01)),
        _box((0.14, 0.67, 0.14), (0.05, 0.02, 0.05)),
        _box((-0.14, 0.67, 0.14), (0.05, 0.02, 0.05)),
        _box((0.14, 0.67, -0.14), (0.05, 0.02, 0.05)),
        _box((-0.14, 0.67, -0.14), (0.05, 0.02, 0.05)),
    ]
    return _merge(parts)


def _speaker() -> Tuple[List[Vertex], List[Vertex], List[int]]:
    """Minimal tower audio speaker."""
    parts = [
        _box((0.0, 0.05, 0.0), (0.34, 0.10, 0.34)),
        _box((0.0, 0.40, 0.0), (0.30, 0.62, 0.30)),
        _box((0.0, 0.72, 0.0), (0.28, 0.02, 0.28)),
        _box((0.0, 0.40, 0.155), (0.24, 0.52, 0.012)),
        _box((0.0, 0.52, 0.163), (0.14, 0.14, 0.012)),
        _box((0.0, 0.26, 0.163), (0.14, 0.14, 0.012)),
        _box((0.0, 0.70, 0.155), (0.18, 0.02, 0.012)),
        _box((0.10, 0.735, 0.0), (0.05, 0.03, 0.05)),
        _box((-0.155, 0.22, 0.0), (0.012, 0.10, 0.14)),
        _box((0.155, 0.40, 0.0), (0.012, 0.40, 0.22)),
    ]
    return _merge(parts)


BUILDERS = {"cube": _cube, "chair": _chair, "vase": _vase, "robot": _robot,
            "table": _table, "lamp": _lamp, "cup": _cup,
            "pc_case": _pc_case, "pedestal": _pedestal, "speaker": _speaker}


def _glb(positions: List[Vertex], normals: List[Vertex], indices: List[int], name: str) -> bytes:
    pos_bytes = b"".join(struct.pack("<3f", *value) for value in positions)
    nor_bytes = b"".join(struct.pack("<3f", *value) for value in normals)
    idx_bytes = b"".join(struct.pack("<H", value) for value in indices)
    while len(pos_bytes) % 4:
        pos_bytes += b"\x00"
    while len(nor_bytes) % 4:
        nor_bytes += b"\x00"
    while len(idx_bytes) % 4:
        idx_bytes += b"\x00"
    binary = pos_bytes + nor_bytes + idx_bytes
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    zs = [p[2] for p in positions]
    doc: Dict = {
        "asset": {"version": "2.0", "generator": "Conduit model_gen (78)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2, "material": 0}]}],
        "materials": [{"name": "surface", "pbrMetallicRoughness": {"baseColorFactor": [0.36, 0.62, 0.48, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.65}}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(pos_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos_bytes), "byteLength": len(nor_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos_bytes) + len(nor_bytes), "byteLength": len(idx_bytes), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3",
             "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]},
            {"bufferView": 1, "componentType": 5126, "count": len(normals), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5123, "count": len(indices), "type": "SCALAR"},
        ],
    }
    json_bytes = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4:
        json_bytes += b" "
    total = 12 + 8 + len(json_bytes) + 8 + len(binary)
    out = struct.pack("<III", 0x46546C67, 2, total)
    out += struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    out += struct.pack("<II", len(binary), 0x004E4942) + binary
    return out


def build_model(kind: str, out_path: str) -> Dict[str, object]:
    """Modelni yozadi va qisqa hisobot qaytaradi."""
    key = (kind or "").strip().lower()
    if key not in BUILDERS:
        raise ValueError(f"Noma'lum model turi: {kind!r}. Mavjud: {', '.join(BUILDERS)}")
    positions, normals, indices = BUILDERS[key]()
    data = _glb(positions, normals, indices, key)
    with open(out_path, "wb") as handle:
        handle.write(data)
    return {
        "success": True,
        "kind": key,
        "path": out_path,
        "bytes": len(data),
        "vertices": len(positions),
        "triangles": len(indices) // 3,
    }


# ---------------------------------------------------------------------------
# Flagship v2: bir buyruqli export (.glb + izometrik thumbnail PNG)
# ---------------------------------------------------------------------------

def geometry_for(kind: str) -> Tuple[List[Vertex], List[Vertex], List[int]]:
    key = (kind or "").strip().lower()
    if key not in BUILDERS:
        raise ValueError(f"Noma'lum model turi: {kind!r}. Mavjud: {', '.join(sorted(BUILDERS))}")
    return BUILDERS[key]()


def render_preview_png(positions: List[Vertex], normals: List[Vertex], indices: List[int],
                       png_path: str, size: int = 512, accent: Tuple[int, int, int] = (46, 122, 158)) -> bool:
    """Izometrik flat-shaded thumbnail (PIL, offline)."""
    try:
        from PIL import Image, ImageDraw  # noqa: PLC0415
    except ImportError:
        return False
    if not indices:
        return False
    points = []
    for x, y, z in positions:
        points.append(((x - z) * 0.866, (x + z) * 0.5 - y))
    min_x = min(p[0] for p in points)
    max_x = max(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_y = max(p[1] for p in points)
    span = max(max_x - min_x, max_y - min_y, 1e-6)
    scale = (size * 0.80) / span
    off_x = (size - (max_x + min_x) * scale) / 2.0
    off_y = (size - (max_y + min_y) * scale) / 2.0
    projected = [(p[0] * scale + off_x, p[1] * scale + off_y) for p in points]
    image = Image.new("RGB", (size, size), (12, 17, 28))
    draw = ImageDraw.Draw(image)
    # Fon gradienti
    for row in range(size):
        t = row / float(size - 1)
        draw.line([(0, row), (size, row)], fill=(int(12 + 14 * t), int(17 + 18 * t), int(28 + 26 * t)))
    light = (0.35, 0.84, 0.42)
    light_len = math.sqrt(sum(value * value for value in light)) or 1.0
    light = tuple(value / light_len for value in light)
    triangles = []
    for index in range(0, len(indices) - 2, 3):
        a, b, c = indices[index], indices[index + 1], indices[index + 2]
        normal = normals[a]
        depth = (positions[a][0] + positions[a][2]) * 0.5 + positions[a][1] * 0.9
        triangles.append((depth, a, b, c, normal))
    triangles.sort(key=lambda item: item[0])
    for _depth, a, b, c, normal in triangles:
        shade = sum(normal[i] * light[i] for i in range(3))
        brightness = 0.32 + 0.68 * max(0.0, min(1.0, shade * 0.5 + 0.5))
        fill = tuple(max(0, min(255, int(channel * brightness + 14))) for channel in accent)
        draw.polygon([projected[a], projected[b], projected[c]], fill=fill)
    try:
        image.save(png_path, "PNG", optimize=True)
    except OSError:
        return False
    return True


def export_model(kind: str, out_dir: str, name: str | None = None) -> Dict[str, object]:
    """Bitta chaqiruvda .glb + thumbnail PNG yasaydi va o'lchamlarni qaytaradi."""
    import os  # noqa: PLC0415

    key = (kind or "").strip().lower()
    positions, normals, indices = geometry_for(key)
    os.makedirs(out_dir, exist_ok=True)
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or key)).strip("._") or key
    glb_path = os.path.join(out_dir, base + ".glb")
    with open(glb_path, "wb") as handle:
        handle.write(_glb(positions, normals, indices, key))
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    zs = [p[2] for p in positions]
    bounds = {
        "min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        "max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
    }
    png_path = os.path.join(out_dir, base + "_thumb.png")
    preview_ok = render_preview_png(positions, normals, indices, png_path)
    return {
        "ok": True,
        "success": True,
        "kind": key,
        "glb": glb_path,
        "png": png_path if preview_ok else "",
        "preview_ok": preview_ok,
        "bytes": os.path.getsize(glb_path),
        "vertices": len(positions),
        "triangles": len(indices) // 3,
        "bounds": bounds,
        "pivot": "origin-base",
        "engine": "model_gen",
    }
