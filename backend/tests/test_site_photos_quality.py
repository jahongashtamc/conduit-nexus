"""92.6: sayt fotolari — haqiqiy foto, takror SVG yo'q.

Tekshiriladi: har showcase elementiga o'z so'rovi (nom hash'idan), bir xil
foto fayli qayta ishlatilmaydi; foto indeks bo'yicha kartaga bog'lanadi;
tarmoqsiz rejimda 3 xil SVG art; web oqimida (soxta qidiruv/yuklash)
`CREDITS.json` + footer atributsiya; `CONDUIT_SITE_IMAGES` standarti "web".

Tarmoqqa chiqilmaydi: qidiruvchi/yuklovchi monkeypatch qilinadi.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys

import pytest
from PIL import Image

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import site_art  # noqa: E402
import site_builder  # noqa: E402
import site_images  # noqa: E402
import site_store  # noqa: E402

KAFE_GOAL = "menga kafe uchun sayt yarat, menyu bilan"


def _kafe_brief() -> dict:
    return site_builder.parse_site_brief(KAFE_GOAL)


def _jpg_for(url: str) -> bytes:
    """URL'ga qarab har xil (lekin deterministik) JPEG baytlar."""
    digest = hashlib.sha256(url.encode("utf-8")).digest()
    buf = io.BytesIO()
    Image.new("RGB", (900, 600), (digest[0], digest[1], digest[2])).save(buf, "JPEG")
    return buf.getvalue()


def _hit(url: str, title: str = "Kafe fotosi") -> dict:
    return {
        "title": title,
        "creator": "Test Author",
        "license": "by-sa",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source": "https://example.org/source",
        "image_url": url,
        "width": 1200,
        "height": 800,
    }


def test_queries_per_showcase_name_are_distinct():
    brief = _kafe_brief()
    pool = site_images.NICHE_PHOTOS["restaurant"]
    allowed = set(pool) | {query for _key, query in site_images.TITLE_HINTS}
    queries = site_images.build_queries(brief, brief["goal"])
    assert queries["cta"] in pool
    work_keys = [key for key in queries if key.startswith("work-")]
    assert len(work_keys) == len(brief["showcase"]) == 3
    for key in work_keys:
        assert queries[key] in allowed, key
    values = [queries[key] for key in work_keys] + [queries["cta"]]
    assert len(values) == len(set(values))
    # determinizm: bir brif -> bir xil so'rovlar
    assert site_images.build_queries(brief, brief["goal"]) == queries


def test_queries_use_title_hints_when_keyword_matches():
    brief = _kafe_brief()
    titles = [item[0] for item in brief["showcase"]]
    assert titles == ["Tandir oshi", "Qo'zi qovurma", "Uy shirinliklari"]
    queries = site_images.build_queries(brief, brief["goal"])
    # Har bir karta nomiga MOS so'rov: osh -> palov, qovurma -> go'sht, shirinlik -> desert.
    assert queries["work-1"] == "pilaf rice dish"
    assert queries["work-2"] == "grilled meat dish"
    assert queries["work-3"] == "dessert plate"
    # CTA — soha to'plamidan, kartalarnikidan boshqa.
    assert queries["cta"] in site_images.NICHE_PHOTOS["restaurant"]
    assert queries["cta"] not in {queries["work-1"], queries["work-2"], queries["work-3"]}


def test_queries_depend_on_item_name_not_position():
    brief = _kafe_brief()
    pool = site_images.NICHE_PHOTOS["restaurant"]
    base = site_images.build_queries(brief, brief["goal"])
    renamed_brief = dict(brief)
    showcase = list(brief["showcase"])
    showcase[0] = ("Boshqa taom", showcase[0][1])  # kalit so'zsiz nom
    renamed_brief["showcase"] = showcase
    renamed = site_images.build_queries(renamed_brief, brief["goal"])
    # 1-karta: endi kalit so'z yo'q -> soha to'plamidan, lekin boshqa so'rov.
    assert renamed["work-1"] in pool and renamed["work-1"] != base["work-1"]
    # 2- va 3-kartalar o'z nomlaridan — o'zgarmadi (to'plam ularnikini egallamadi).
    assert renamed["work-2"] == base["work-2"]
    assert renamed["work-3"] == base["work-3"]


def test_queries_handle_more_items_than_pool():
    brief = _kafe_brief()
    brief = dict(brief, showcase=[(f"Karta {i}", "tavsif") for i in range(6)])
    queries = site_images.build_queries(brief, brief["goal"])
    values = [queries[f"work-{i}"] for i in range(1, 7)]
    assert len(set(values)) == 6
    assert queries["cta"]


def test_fetch_never_reuses_same_url(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)
    brief = _kafe_brief()
    calls = {"n": 0}

    def searcher(query, count=3):
        calls["n"] += 1
        url = "https://img.example/same.jpg" if calls["n"] > 1 else "https://img.example/cta.jpg"
        return [_hit(url)]

    result = site_images.fetch_for_brief(
        brief, brief["goal"], str(tmp_path),
        searcher=searcher, downloader=lambda url: _jpg_for(url),
    )
    assert result["ok"] is True
    # 2-so'rovdan keyin hamma so'rov bir xil URL qaytardi: u faqat bir marta
    # (work-1 ga) qo'yildi, 2 va 3-kartalar fotosiz qoldi.
    assert result["cta"] == "assets/photos/cta.jpg"
    assert result["works"] == ["assets/photos/work-1.jpg"]
    files = [item["file"] for item in result["credits"]]
    assert files == ["assets/photos/cta.jpg", "assets/photos/work-1.jpg"]
    assert len(files) == len(set(files))


def test_fetch_skips_duplicate_bytes(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)
    brief = _kafe_brief()
    calls = {"n": 0}

    def searcher(query, count=3):
        calls["n"] += 1
        return [_hit(f"https://img.example/{calls['n']}.jpg")]

    same = _jpg_for("bir xil baytlar")
    result = site_images.fetch_for_brief(
        brief, brief["goal"], str(tmp_path),
        searcher=searcher, downloader=lambda url: same,
    )
    # Turli URL, lekin bir xil baytlar: faqat bittasi saqlanadi.
    assert result["cta"] == "assets/photos/cta.jpg"
    assert result["works"] == []
    photos_dir = os.path.join(str(tmp_path), "assets", "photos")
    saved = [name for name in os.listdir(photos_dir) if name.endswith(".jpg")]
    assert saved == ["cta.jpg"]


def test_showcase_photos_map_by_index_not_position():
    brief = _kafe_brief()
    photos = {
        "ok": True,
        "cta": "assets/photos/cta.jpg",
        "works": ["assets/photos/work-1.jpg", "assets/photos/work-3.jpg"],
        "credits": [],
    }
    files = site_builder.build_site_files(brief, photos=photos)
    cards = re.findall(r'<article class="work"[^>]*>(.*?)</article>', files["index.html"], re.S)
    assert len(cards) == 3
    assert 'src="assets/photos/work-1.jpg"' in cards[0]
    # work-2 yo'q — 2-karta o'z SVG artini oladi, work-3 fotosi 3-kartada qoladi.
    assert 'src="assets/art/work-2.svg"' in cards[1]
    assert 'src="assets/photos/work-3.jpg"' in cards[2]


def test_code_mode_gives_three_distinct_svg_files():
    brief = _kafe_brief()
    files = site_builder.build_site_files(brief)
    arts = [files[f"assets/art/work-{i}.svg"] for i in (1, 2, 3)]
    assert len(set(arts)) == 3
    srcs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', files["index.html"])
    assert len(srcs) == len(set(srcs))
    assert 'src="assets/art/work-1.svg"' in files["index.html"]
    quality = site_builder.site_quality(brief, files)
    assert quality["images"]["duplicates"] == []
    assert quality["images"]["unique"] is True
    assert quality["images"]["generated_by"] == "code"


def test_art_seed_follows_item_name():
    brief = _kafe_brief()
    first = site_art.build_art_files(brief)
    renamed = dict(brief)
    showcase = list(brief["showcase"])
    showcase[0] = ("Boshqa taom", showcase[0][1])
    renamed["showcase"] = showcase
    second = site_art.build_art_files(renamed)
    # 1-karta nomi o'zgardi -> o'sha kartaning SVG'si o'zgardi.
    assert first["assets/art/work-1.svg"] != second["assets/art/work-1.svg"]
    # Qolgan kartalar tegilmaydi (seed nom + indeksga bog'liq).
    for index in (2, 3):
        name = f"assets/art/work-{index}.svg"
        assert first[name] == second[name]


def test_duplicate_image_src_is_reported_by_quality():
    brief = _kafe_brief()
    files = dict(site_builder.build_site_files(brief))
    files["index.html"] = files["index.html"].replace(
        'src="assets/art/work-2.svg"', 'src="assets/art/work-1.svg"'
    )
    quality = site_builder.site_quality(brief, files)
    assert quality["images"]["duplicates"] == ["assets/art/work-1.svg"]
    assert quality["images"]["unique"] is False
    assert any("Takroriy rasm" in warning for warning in quality["warnings"])


def test_write_site_web_photos_end_to_end(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)
    calls = {"n": 0}
    seen_queries = []

    def fake_search(query, count=4, timeout=15):
        calls["n"] += 1
        seen_queries.append(query)
        return [_hit(f"https://img.example/{calls['n']}.jpg", title=f"{query} #{calls['n']}")]

    def fake_download(url, timeout=15):
        return _jpg_for(url)

    monkeypatch.setattr(site_images, "search_openverse", fake_search)
    monkeypatch.setattr(site_images, "_download", fake_download)

    site_dir = tmp_path / "site"
    result = site_builder.write_site(KAFE_GOAL, str(site_dir), llm_copy=False, fetch_images=True)
    html_text = (site_dir / "index.html").read_text(encoding="utf-8")

    assert result["images_source"] == "web"
    assert len(seen_queries) == len(set(seen_queries)) == 4
    srcs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', html_text)
    assert len(srcs) >= 4 and len(srcs) == len(set(srcs)), srcs
    assert sum(1 for src in srcs if src.startswith("assets/photos/")) >= 4

    credits_path = site_dir / "assets" / "photos" / "CREDITS.json"
    credits = json.loads(credits_path.read_text(encoding="utf-8"))
    assert len(credits) == 4
    assert {item["file"] for item in credits} == {
        "assets/photos/cta.jpg", "assets/photos/work-1.jpg",
        "assets/photos/work-2.jpg", "assets/photos/work-3.jpg",
    }
    assert all(item["creator"] == "Test Author" and item["license"] == "by-sa" for item in credits)
    assert 'class="photo-credits' in html_text and "Rasmlar:" in html_text
    assert "Test Author" in html_text

    quality = result["quality"]
    assert quality["images"]["provider"] == "web"
    assert quality["images"]["photos"] == 4
    assert quality["images"]["duplicates"] == []
    assert not [w for w in quality["warnings"] if "Rasm" in w], quality["warnings"]


def test_site_images_env_default_is_web(tmp_path, monkeypatch):
    """`CONDUIT_SITE_IMAGES` berilmasa internetdan foto standart yoqilgan."""
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)

    class _Stop(Exception):
        pass

    seen = {}

    def fake_write_site(goal, target, agent="designer", **kwargs):
        seen.update(kwargs)
        raise _Stop()

    monkeypatch.setattr(site_builder, "write_site", fake_write_site)
    with pytest.raises(_Stop):
        site_store.generate_site(KAFE_GOAL, root=str(tmp_path))
    assert seen.get("fetch_images") is True

def test_auth_headers_use_optional_openverse_token(monkeypatch):
    monkeypatch.delenv("OPENVERSE_API_TOKEN", raising=False)
    monkeypatch.delenv("CONDUIT_OPENVERSE_TOKEN", raising=False)
    headers = site_images._auth_headers()
    assert "User-Agent" in headers and "Authorization" not in headers
    monkeypatch.setenv("OPENVERSE_API_TOKEN", "tok-123")
    headers = site_images._auth_headers()
    assert headers["Authorization"] == "Bearer tok-123"
