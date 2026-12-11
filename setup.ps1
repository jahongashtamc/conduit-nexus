# Nexus Studio / Conduit — bir buyruq bilan o'rnatish (Windows, 69/B4).
#
#   powershell -ExecutionPolicy Bypass -File setup.ps1
#   $env:SKIP_FRONTEND=1; .\setup.ps1
#   $env:SKIP_BROWSER=1; .\setup.ps1
#
# Skript idempotent: mavjud .venv/node_modules qayta yaratilmaydi.
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$python = if ($env:PYTHON_BIN) { $env:PYTHON_BIN } else { "python" }
Write-Host "[setup] Python: $(& $python --version 2>&1)"

if (-not (Test-Path "$Root\.venv")) {
  Write-Host "[setup] venv yaratilmoqda..."
  & $python -m venv "$Root\.venv"
}
$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
  throw "XATO: venv Python topilmadi: $venvPy"
}

& $venvPy -m pip install --upgrade pip --quiet
& $venvPy -m pip install -r "$Root\backend\requirements.txt" --quiet
Write-Host "[setup] Python paketlari tayyor."

# API token: mavjud bo'lmasa yaratiladi.
& $venvPy -c "import sys; sys.path.insert(0, 'backend'); import security; security.load_token(); print('[setup] API token:', security.token_path())"

if ($env:SKIP_FRONTEND -ne "1") {
  if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "XATO: npm topilmadi. Node.js 20+ o'rnating."
  }
  Write-Host "[setup] frontend: npm ci..."
  Push-Location "$Root\frontend"
  try {
    npm ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw "npm ci muvaffaqiyatsiz (frontend)" }
  } finally { Pop-Location }
}

if ($env:SKIP_BROWSER -ne "1") {
  Write-Host "[setup] Playwright (backend/node_modules)..."
  Push-Location "$Root\backend"
  try {
    npm ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw "npm ci muvaffaqiyatsiz (backend)" }
    npx playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw "playwright install muvaffaqiyatsiz" }
  } finally { Pop-Location }
}

if ($env:CONDUIT_SETUP_SKIP_DOCTOR -ne "1") {
  Write-Host "[setup] doctor tekshiruvi:"
  Push-Location "$Root\backend"
  try {
    & $venvPy doctor.py
    if ($LASTEXITCODE -ne 0) {
      Write-Warning "doctor ba'zi tekshiruvlarda xato berdi (yuqoriga qarang)."
      exit 1
    }
  } finally { Pop-Location }
}

Write-Host "[setup] Tayyor. Backend: backend\serve.py (:8000), frontend: npm start (:3000)."
