@echo off
cd /d "%~dp0"
set "AHK=%ProgramFiles%\AutoHotkey\v2\AutoHotkey64.exe"
rem Installed without admin rights it is in AppData; a folder you chose yourself is in the registry.
if not exist "%AHK%" set "AHK=%LOCALAPPDATA%\Programs\AutoHotkey\v2\AutoHotkey64.exe"
if not exist "%AHK%" for /f "tokens=2*" %%a in ('reg query HKCU\SOFTWARE\AutoHotkey /v InstallDir 2^>nul') do set "AHK=%%b\v2\AutoHotkey64.exe"
if not exist "%AHK%" for /f "tokens=2*" %%a in ('reg query HKLM\SOFTWARE\AutoHotkey /v InstallDir 2^>nul') do set "AHK=%%b\v2\AutoHotkey64.exe"
if not exist "%AHK%" (
  echo AutoHotkey v2 is not installed. The raids macro needs it:
  echo   1. Go to https://www.autohotkey.com and download AutoHotkey v2 - version 1 does not work
  echo   2. Install it with the default settings, then double-click this file again.
  pause
  exit /b 1
)
echo Starting the raids macro. Before it starts clicking:
echo   - Roblox must be open in FULLSCREEN (press F11 in the game), in the game on the island
echo   - Leave the mouse and keyboard alone. Press F8 to stop it at any time.
echo.
"%AHK%" ahk\watchdog.ahk --live --cycles 0 --max-hours 8
pause
