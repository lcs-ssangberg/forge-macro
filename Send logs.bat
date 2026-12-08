@echo off
cd /d "%~dp0"
echo Sends the newest logs and problem screenshots to the macro maker's Discord.
set /p NOTE=Your name (Discord) and what went wrong: 
python collect_logs.py --send "%NOTE%"
pause
