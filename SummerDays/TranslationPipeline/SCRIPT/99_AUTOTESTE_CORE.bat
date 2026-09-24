@echo off
setlocal
cd /d "%~dp0"
if not exist "ENTRADA\rUGP.rio" (
  echo ERRO: copie o rUGP.rio ORIGINAL para ENTRADA antes do autoteste.
  pause
  exit /b 1
)
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_stage8_selftest.py" "ENTRADA\rUGP.rio" --project "PROJETO_JSON"
if errorlevel 1 (
  echo AUTOTESTE REPROVADO.
  pause
  exit /b 1
)
echo AUTOTESTE APROVADO.
pause
