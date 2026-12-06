# Developer mode: Vite dev server on http://localhost:5173 with hot reload, proxying /api to the backend on port 8000.
# Start the backend in another window first:  .venv\Scripts\python.exe -m pkb serve
$ErrorActionPreference = "Stop"
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend")
if (-not (Test-Path "node_modules")) { npm install }
npm run dev
