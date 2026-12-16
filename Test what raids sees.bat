@echo off
cd /d "%~dp0"
set "AHK=%ProgramFiles%\AutoHotkey\v2\AutoHotkey64.exe"
rem Installed without admin rights it is in AppData; a folder you chose yourself is in the registry.
if not exist "%AHK%" set "AHK=%LOCALAPPDATA%\Programs\AutoHotkey\v2\AutoHotkey64.exe"
if not exist "%AHK%" for /f "tokens=2*" %%a in ('reg query HKCU\SOFTWARE\AutoHotkey /v InstallDir 2^>nul') do set "AHK=%%b\v2\AutoHotkey64.exe"
if not exist "%AHK%" for /f "tokens=2*" %%a in ('reg query HKLM\SOFTWARE\AutoHotkey /v InstallDir 2^>nul') do set "AHK=%%b\v2\AutoHotkey64.exe"
if not exist "%AHK%" (
  echo AutoHotkey v2 is not installed: see "Start raids.bat".
  pause
  exit /b 1
)
echo Put Roblox in FULLSCREEN (F11) on the screen you want to test: the game's menu (F3), the map (M),
echo or anywhere. In 5 seconds this brings Roblox forward and reports what it can read. It presses nothing.
"%AHK%" ahk\raids.ahk --check
echo.
echo What it saw (the last lines of the log):
powershell -NoProfile -Command "Get-Content '%LOCALAPPDATA%\ForgeMacro\raids.log' -Tail 45"
echo.
echo If something that was on screen shows "no", double-click "Collect logs.bat" and send the zip.
pause
