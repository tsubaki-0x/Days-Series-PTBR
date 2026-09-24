@echo off
setlocal
cd /d "%~dp0"
if not exist "ENTRADA\rUGP.rio" (
  echo ERRO: ENTRADA\rUGP.rio ausente.
  pause
  exit /b 1
)
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_stage8.py" repack "ENTRADA\rUGP.rio" ^
  --project "PROJETO_JSON" ^
  --output "SAIDA\rUGP.rio" ^
  --report "SAIDA\RELATORIO_REPACK.json" ^
  --canonical "SAIDA\TRADUCOES_IMPORTADAS.json"
if errorlevel 1 (
  echo.
  echo REPACK NAO GERADO. Consulte os JSONs em SAIDA.
  pause
  exit /b 1
)
echo.
echo [PASS] rUGP.rio reconstruido: SAIDA\rUGP.rio
pause
