# Runs the unit and regression tests. They use fakes: no Ollama, models, documents or network are needed.
#   powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1            (Python tests + lint)
#   powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1 -Frontend  (also type-check and test the frontend)
param([switch]$Frontend)
Set-Location (Split-Path -Parent $PSScriptRoot)
& .venv\Scripts\python.exe -m pip install -q -r requirements-dev.txt
& .venv\Scripts\python.exe -m pytest
$code = $LASTEXITCODE
& .venv\Scripts\python.exe -m ruff check src tests
if ($LASTEXITCODE -ne 0) { $code = $LASTEXITCODE }
if ($Frontend) {
    Push-Location frontend
    if (-not (Test-Path "node_modules")) { npm install }
    npm run typecheck; if ($LASTEXITCODE -ne 0) { $code = $LASTEXITCODE }
    npm test; if ($LASTEXITCODE -ne 0) { $code = $LASTEXITCODE }
    Pop-Location
}
exit $code
