@echo off
rem Starts the app (API and web interface) and opens it in the default browser. Close this window to stop it.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment missing. Run scripts\setup_windows.ps1 first.
  pause
  exit /b 1
)
if not exist "frontend\dist\index.html" (
  echo The web interface has not been built yet. Run scripts\build_frontend.ps1 first.
  pause
  exit /b 1
)
rem open the browser a few seconds after the server starts (port 8000; edit here if you change PKB_PORT)
start "" /min cmd /c "timeout /t 5 /nobreak >nul & start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m pkb serve
pause
