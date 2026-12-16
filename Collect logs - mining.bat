@echo off
cd /d "%~dp0"
python collect_logs.py --kind mining
pause
