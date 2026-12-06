# Creates the virtual environment and installs the Python dependencies. Run from the project folder in PowerShell:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1          (default PyTorch build)
#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu     (smaller CPU-only PyTorch; use without an NVIDIA GPU)
# It does NOT install Python, Node, Ollama or any model, and it downloads no documents (see docs\windows setup.md).
param([switch]$Cpu)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

function Find-Python {
    foreach ($v in @("3.12", "3.11")) {
        try { & py "-$v" --version *> $null; if ($LASTEXITCODE -eq 0) { return ,@("py", "-$v") } } catch {}
    }
    try { $out = & python --version 2>&1; if ($out -match "Python 3\.(11|12)\.") { return ,@("python") } } catch {}
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host "Python 3.11 or 3.12 was not found. Install it from https://www.python.org/downloads/windows/ (tick 'Add python.exe to PATH'), then re-run this script." -ForegroundColor Red
    exit 1
}

function Invoke-Checked {
    param([string]$What)
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: $What (exit code $LASTEXITCODE). See the messages above and docs\troubleshooting.md." -ForegroundColor Red
        exit 1
    }
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating virtual environment .venv ..."
    $pyArgs = @()
    if ($py.Count -gt 1) { $pyArgs = $py[1..($py.Count - 1)] }
    & $py[0] @pyArgs -m venv .venv
    Invoke-Checked "creating the virtual environment"
}
$venvPy = ".venv\Scripts\python.exe"
& $venvPy -m pip install --upgrade pip
Invoke-Checked "upgrading pip"
if ($Cpu) {
    Write-Host "Installing the CPU-only PyTorch build first ..."
    & $venvPy -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    Invoke-Checked "installing CPU-only PyTorch"
}
& $venvPy -m pip install -r requirements.txt
Invoke-Checked "installing requirements.txt (needs a network connection; PyTorch is large)"
& $venvPy -m pip install -e .
Invoke-Checked "installing the project"

if (-not (Test-Path ".env")) {
    if (Test-Path "env.example") { Copy-Item "env.example" ".env"; Write-Host "Created .env from env.example (edit it if needed)." }
}
Write-Host ""
Write-Host "Python environment ready." -ForegroundColor Green
Write-Host "Next: 1) install Ollama and run 'ollama pull qwen3:8b'   2) scripts\build_frontend.ps1   3) scripts\run_app.bat"
Write-Host "Check everything with: .venv\Scripts\python.exe -m pkb doctor     Details: docs\windows setup.md"
