@echo off
cd /d "%~dp0"
echo Sends the raids macro's logs and screenshots to the macro maker's Discord.
set /p NOTE=Your name (Discord) and what went wrong: 
rem (a " in the note would split it in two)
if defined NOTE set NOTE=%NOTE:"=%
python collect_logs.py --kind raids --send "%NOTE%"
pause
