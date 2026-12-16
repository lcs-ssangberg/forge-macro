@echo off
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
  echo Python is not installed, or it is not on PATH.
  echo   1. Install Python 3.12 or 3.13 from https://www.python.org/downloads/windows/
  echo   2. On the installer's first screen tick "Add python.exe to PATH"
  echo   3. Close this window and double-click Setup.bat again.
  start "" "https://www.python.org/downloads/windows/"
  pause
  exit /b 1
)
python setup_macro.py %*
echo.
pause
