@echo off
setlocal
cd /d "%~dp0"
echo ATENCAO: isto SOBRESCREVERA os 5 XMLs atuais e pode apagar traducoes ainda nao importadas.
choice /C SN /N /M "Continuar? [S/N] "
if errorlevel 2 exit /b 0
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_xml_final.py" export ^
  --project "PROJETO_JSON" ^
  --xml-dir "XML_PARA_TRADUZIR" ^
  --report "SAIDA\RELATORIO_EXPORTACAO_XML.json" ^
  --force
pause
