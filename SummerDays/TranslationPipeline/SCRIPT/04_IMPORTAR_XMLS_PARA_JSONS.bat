@echo off
setlocal
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_xml_final.py" import ^
  --project "PROJETO_JSON" ^
  --xml-dir "XML_PARA_TRADUZIR" ^
  --report "SAIDA\RELATORIO_IMPORTACAO_XML.json" ^
  --require-complete
if errorlevel 1 (
  echo.
  echo IMPORTACAO REPROVADA. Nenhum fluxo final deve continuar.
  pause
  exit /b 1
)
echo.
echo [PASS] Traducoes dos 5 XMLs importadas de volta para os JSONs.
echo Backups dos JSONs anteriores foram preservados.
pause
