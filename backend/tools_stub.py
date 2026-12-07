"""Conduit workspace tools.py — YAGONA MASTER'ga yo'naltiruvchi stub.

Master nusxa: <repo>/backend/tools.py. Bu stub uni faqat __main__ sifatida
ishga tushiradi. Kod takrorlanmasligi uchun (ilgari 19 nusxa duplikat bo'lgan)
barcha workspace'lar shu stubdan foydalanadi — tahrirlash faqat master'da.

Stub uch xil chuqurlikda yotishi mumkin:
  workspaces/<agent>/tools.py
  workspaces/<agent>/tasks/<task_id>/tools.py
Shuning uchun ildiz qat'iy `..\\..` bilan emas, yuqoriga qarab qidiriladi.
"""
import os
import runpy

_STUB_DIR = os.path.dirname(os.path.abspath(__file__))


def _find_master():
    """Master tools.py yo'lini topadi: env -> yuqoriga qidirish -> None."""
    candidates = []
    project_root = (os.environ.get("CONDUIT_PROJECT_ROOT") or "").strip()
    if project_root:
        candidates.append(os.path.join(project_root, "backend", "tools.py"))

    cursor = _STUB_DIR
    for _ in range(8):
        candidates.append(os.path.join(cursor, "backend", "tools.py"))
        parent = os.path.dirname(cursor)
        if parent == cursor:
            break
        cursor = parent

    for candidate in candidates:
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)
    return None


_master = _find_master()
if not _master:
    raise SystemExit(
        "Conduit master tools.py topilmadi "
        f"(stub: {_STUB_DIR}, CONDUIT_PROJECT_ROOT={os.environ.get('CONDUIT_PROJECT_ROOT', '')!r})"
    )

runpy.run_path(_master, run_name="__main__")
