@echo off
cd /d "%~dp0"
python TOOLS\validate_translation.py --require-complete
pause
