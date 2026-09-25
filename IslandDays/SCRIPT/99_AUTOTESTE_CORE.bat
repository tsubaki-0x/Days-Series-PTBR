@echo off
cd /d "%~dp0"
python TOOLS\selftest.py
if errorlevel 1 pause & exit /b 1
python -m compileall -q TOOLS
if errorlevel 1 pause & exit /b 1
echo [PASS] Python compileall
pause
