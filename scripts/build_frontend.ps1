# Builds the web interface into frontend\dist (served by the app). Needs Node.js 20 or newer. Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend")

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "Node.js was not found. Install the LTS version from https://nodejs.org/ and re-run this script." -ForegroundColor Red
    exit 1
}
if (Test-Path "package-lock.json") { npm ci } else { npm install }
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: npm install (see docs\troubleshooting.md)" -ForegroundColor Red; exit 1 }
npm run build
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: npm run build" -ForegroundColor Red; exit 1 }
Write-Host "Built frontend\dist. Start the app with scripts\run_app.bat" -ForegroundColor Green
