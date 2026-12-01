@echo off
setlocal
set "HERE=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%HERE%.venv\Scripts\pythonw.exe' -ArgumentList 'helper.py' -WorkingDirectory '%HERE%' -Verb RunAs -WindowStyle Hidden"
echo.
echo Helper launch requested. Approve the UAC (Administrator) prompt.
echo Log file: %HERE%helper.log
echo Keep this file for next boot, or set up a scheduled task to auto-start it.
timeout /t 3 >nul
