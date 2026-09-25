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
%PY% "ferramentas\summer_days_stage8.py" validate "ENTRADA\rUGP.rio" ^
  --project "PROJETO_JSON" ^
  --report "SAIDA\VALIDACAO_TRADUCAO_STAGE8C.json" ^
  --canonical "SAIDA\TRADUCOES_IMPORTADAS.json"
if errorlevel 1 (
  echo.
  echo STAGE 8C REPROVADA. Abra SAIDA\VALIDACAO_TRADUCAO_STAGE8C.json
  pause
  exit /b 1
)
echo.
echo [PASS] Projeto aprovado para o repack variavel.
pause
