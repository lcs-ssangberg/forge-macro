@echo off
cd /d "%~dp0"
set "AHK=%ProgramFiles%\AutoHotkey\v2\AutoHotkey64.exe"
if not exist "%AHK%" (
  echo AutoHotkey v2 is not installed. The raids macro needs it:
  echo   1. Go to https://www.autohotkey.com and download AutoHotkey v2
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
