@echo off
setlocal
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_xml_final.py" validate ^
  --project "PROJETO_JSON" ^
  --xml-dir "XML_PARA_TRADUZIR" ^
  --report "SAIDA\VALIDACAO_XML_PARCIAL.json"
echo.
echo Este modo permite translation vazia e serve somente para acompanhar o progresso.
pause
