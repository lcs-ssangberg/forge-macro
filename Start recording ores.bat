@echo off
cd /d "%~dp0"
python forge_topdown.py --record-ores %*
pause
