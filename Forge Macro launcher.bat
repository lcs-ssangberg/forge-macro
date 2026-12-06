@echo off
rem Opens the launcher window (start, tools, logs, update, settings) without a console window.
cd /d "%~dp0"
start "" pythonw launcher.pyw
