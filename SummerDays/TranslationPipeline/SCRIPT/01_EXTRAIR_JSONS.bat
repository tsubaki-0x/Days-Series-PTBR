@echo off
setlocal
cd /d "%~dp0"
if not exist "ENTRADA\rUGP.rio" (
  echo ERRO: copie o rUGP.rio ORIGINAL para ENTRADA\rUGP.rio
  pause
  exit /b 1
)
if exist "PROJETO_JSON\CENAS" (
  echo ERRO: PROJETO_JSON ja contem uma extracao.
  echo Renomeie ou mova PROJETO_JSON antes de extrair novamente.
  pause
  exit /b 1
)
if exist "PROJETO_JSON\README.txt" del /q "PROJETO_JSON\README.txt" >nul 2>&1
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_stage8.py" extract "ENTRADA\rUGP.rio" --output "PROJETO_JSON"
if errorlevel 1 (
  echo.
  echo EXTRACAO REPROVADA. Leia a mensagem acima.
  pause
  exit /b 1
)
echo.
echo [PASS] JSONs extraidos em PROJETO_JSON.
echo Proximo passo: 02_GERAR_XMLS_PARA_TRADUCAO.bat
pause
