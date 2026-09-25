@echo off
cd /d "%~dp0"
python TOOLS\build_dialogue_romfs.py --require-complete
pause
