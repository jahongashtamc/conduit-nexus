#!/usr/bin/env bash
# Nexus Studio / Conduit — bir buyruq bilan o'rnatish (69/B4).
#
#   bash setup.sh                     # to'liq o'rnatish
#   SKIP_FRONTEND=1 bash setup.sh     # faqat backend (CI tez yo'li)
#   SKIP_BROWSER=1 bash setup.sh      # Playwright brauzerisiz
#
# Skript idempotent: qayta ishga tushirilsa mavjud venv/node_modules qayta
# yaratilmaydi, faqat yetishmayotgani qo'shiladi.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

PYTHON_BIN="${PYTHON_BIN:-}"
if [ -z "$PYTHON_BIN" ]; then
  if command -v python3 >/dev/null 2>&1; then PYTHON_BIN=python3
  elif command -v python >/dev/null 2>&1; then PYTHON_BIN=python
  else
    echo "XATO: python topilmadi. Python 3.10+ o'rnating." >&2
    exit 1
  fi
fi

echo "[setup] Python: $($PYTHON_BIN --version 2>&1)"

if [ ! -d "$ROOT/.venv" ]; then
  echo "[setup] venv yaratilmoqda..."
  "$PYTHON_BIN" -m venv "$ROOT/.venv"
fi
if [ -x "$ROOT/.venv/bin/python" ]; then
  VENV_PY="$ROOT/.venv/bin/python"
else
  VENV_PY="$ROOT/.venv/Scripts/python.exe"
fi
"$VENV_PY" -m pip install --upgrade pip --quiet
"$VENV_PY" -m pip install -r "$ROOT/backend/requirements.txt" --quiet
echo "[setup] Python paketlari tayyor."

# API token: mavjud bo'lmasa yaratiladi (CLI va frontend proksisi shunga tayanadi).
"$VENV_PY" - <<'PY'
import sys
sys.path.insert(0, "backend")
import security
security.load_token()
print("[setup] API token:", security.token_path())
PY

if [ "${SKIP_FRONTEND:-0}" != "1" ]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "XATO: npm topilmadi. Node.js 20+ o'rnating." >&2
    exit 1
  fi
  echo "[setup] frontend: npm ci..."
  (cd "$ROOT/frontend" && npm ci --no-audit --no-fund)
  echo "[setup] frontend tayyor."
fi

if [ "${SKIP_BROWSER:-0}" != "1" ]; then
  echo "[setup] Playwright (backend/node_modules)..."
  (cd "$ROOT/backend" && npm ci --no-audit --no-fund && npx playwright install chromium)
  echo "[setup] Playwright tayyor."
fi

if [ "${CONDUIT_SETUP_SKIP_DOCTOR:-0}" != "1" ]; then
  echo "[setup] doctor tekshiruvi:"
  (cd "$ROOT/backend" && "$VENV_PY" doctor.py) || {
    echo "[setup] OGOHLANTIRISH: doctor ba'zi tekshiruvlarda xato berdi (yuqoriga qarang)." >&2
    exit 1
  }
fi

echo "[setup] Tayyor. Ishga tushirish: backend/serve.py (:8000) va frontend/npm start (:3000)."
