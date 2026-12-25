"""100.1: gen_image kompozitsiyasi — bir nechta shakl ichma-ich chiziladi.

Ildiz sabab (o'lchangan, 2026-12-25): `tool_gen_image` da `count == 1` bo'lganda
`for index in range(count)` faqat `shapes[0]` ni chizardi. "ko'k kvadrat ichida
oq doira, 512x512" so'rovida `shapes == ["rect", "circle"]`, `count == 1` edi ->
faqat ko'k to'rtburchak chiqdi (oq doira yo'q), `rect` esa 4:3 to'rtburchak
(kvadrat emas). Agent baribir PASS oldi — cheker faqat "fayl bor, 512x512" ni
tekshiradi.
"""
from __future__ import annotations

import os
import sys
from collections import deque

import pytest
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app_adapter  # noqa: E402
import tools  # noqa: E402

ACCEPT = "qabul sinovi: ko'k kvadrat ichida oq doira, 512x512"


def _is_blue(px: tuple[int, int, int]) -> bool:
    r, g, b = px
    return b > 150 and b - r > 60


def _blue_bbox(img: Image.Image) -> tuple[int, int, int, int]:
    """Ko'k shaklning bbox'i (label zonasi — pastki 15% — tekshirilmaydi)."""
    px = img.load()
    w, h = img.size
    xs: list[int] = []
    ys: list[int] = []
    for y in range(int(h * 0.85)):
        for x in range(w):
            if _is_blue(px[x, y]):
                xs.append(x)
                ys.append(y)
    assert xs, "rasmda ko'k piksellar yo'q"
    return min(xs), min(ys), max(xs), max(ys)


def test_acceptance_prompt_draws_white_circle_inside_blue_square(tmp_path):
    out = tmp_path / "accept.png"
    res = tools.tool_gen_image(ACCEPT, 512, 512, output_path=str(out))
    assert res["success"] is True
    assert res["spec"]["shapes"] == ["rect", "circle"]
    assert res["spec"]["count"] == 1
    assert res["spec"]["square"] is True

    img = Image.open(out).convert("RGB")
    assert img.size == (512, 512)
    x0, y0, x1, y1 = _blue_bbox(img)
    width, height = x1 - x0 + 1, y1 - y0 + 1

    # Kvadrat 1:1 — ilgari rect 4:3 to'rtburchak edi (h ≈ 0.75 * w).
    ratio = width / height
    assert 0.95 <= ratio <= 1.05, f"tashqi shakl kvadrat emas: {width}x{height} (ratio {ratio:.2f})"


def test_acceptance_center_is_white_and_edge_is_blue(tmp_path):
    out = tmp_path / "accept2.png"
    tools.tool_gen_image(ACCEPT, 512, 512, output_path=str(out))
    img = Image.open(out).convert("RGB")
    px = img.load()
    x0, y0, x1, y1 = _blue_bbox(img)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

    # Markazda oq doira (#F8FAFC) — ilgari bu yer ko'k edi.
    center = px[cx, cy]
    assert all(channel >= 235 for channel in center), f"markaz oq emas: {center}"

    # Tashqi chegara yonida ko'k (#2563EB).
    edge = px[x0 + 8, cy]
    assert _is_blue(edge), f"tashqi shakl ko'k emas: {edge}"


@pytest.mark.parametrize(
    "goal,expected",
    [
        ("ko'k kvadrat", True),
        ("512x512 square icon", True),
        ("sariq to'rtburchak", False),
        ("ko'k kub", False),
    ],
)
def test_square_flag_parsed(goal, expected):
    assert app_adapter.parse_visual_spec(goal)["square"] is expected


def _count_blobs(img: Image.Image, bg: tuple[int, int, int]) -> int:
    """Fon bo'lmagan piksellarning bog'langan sohalari soni (kichik rasmda)."""
    small = img.resize((160, 160))
    px = small.load()
    w, h = small.size
    limit = int(h * 0.82)  # label zonasi pastda
    seen: set[tuple[int, int]] = set()
    count = 0
    for y in range(limit):
        for x in range(w):
            if (x, y) in seen:
                continue
            if sum(abs(a - b) for a, b in zip(px[x, y], bg)) < 40:
                continue
            count += 1
            queue = deque([(x, y)])
            seen.add((x, y))
            while queue:
                qx, qy = queue.popleft()
                for nx, ny in ((qx + 1, qy), (qx - 1, qy), (qx, qy + 1), (qx, qy - 1)):
                    if 0 <= nx < w and 0 <= ny < limit and (nx, ny) not in seen:
                        if sum(abs(a - b) for a, b in zip(px[nx, ny], bg)) >= 40:
                            seen.add((nx, ny))
                            queue.append((nx, ny))
    return count


def test_multi_count_still_draws_separate_shapes(tmp_path):
    """`count > 1` yo'li o'zgarmadi: 3 ta doira — 3 ta alohida shakl."""
    out = tmp_path / "three.png"
    res = tools.tool_gen_image("3 ta ko'k doira", 320, 320, output_path=str(out))
    assert res["success"] is True
    assert res["spec"]["count"] == 3
    img = Image.open(out).convert("RGB")
    bg = img.getpixel((2, 2))
    assert _count_blobs(img, bg) == 3
