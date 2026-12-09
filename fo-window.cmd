@echo off
chcp 65001 >nul
"%~dp0.venv\Scripts\python.exe" -u "%~dp0fo_daemon.py"
rem close the console when the copilot exits normally; keep it open only if it crashed (to read the error)
if errorlevel 1 pause
exit
