@echo off
setlocal
cd /d "%~dp0"
python TOOLS\verify_roundtrip.py
set ERR=%ERRORLEVEL%
if not "%ERR%"=="0" pause
exit /b %ERR%
