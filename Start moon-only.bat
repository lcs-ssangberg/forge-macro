@echo off
cd /d "%~dp0"
python forge_topdown.py --moon-only %*
pause
