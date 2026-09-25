@echo off
setlocal
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_xml_final.py" validate ^
  --project "PROJETO_JSON" ^
  --xml-dir "XML_PARA_TRADUZIR" ^
  --report "SAIDA\VALIDACAO_XML_FINAL.json" ^
  --require-complete
if errorlevel 1 (
  echo.
  echo XML FINAL REPROVADO. Abra SAIDA\VALIDACAO_XML_FINAL.json
  pause
  exit /b 1
)
echo.
echo [PASS] Todos os 16.078 textos estao presentes e os XMLs sao validos.
pause
