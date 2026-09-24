@echo off
setlocal
cd /d "%~dp0"
if not exist "ENTRADA\rUGP.rio" (
  echo ERRO: copie o rUGP.rio ORIGINAL para ENTRADA\rUGP.rio
  pause
  exit /b 1
)
for /f "tokens=*" %%H in ('powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA256 -LiteralPath 'ENTRADA\rUGP.rio').Hash.ToLowerInvariant()"') do set "HASH=%%H"
set "EXPECTED=91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51"
echo SHA-256 encontrado: %HASH%
echo SHA-256 esperado:  %EXPECTED%
if /I not "%HASH%"=="%EXPECTED%" (
  echo.
  echo REPROVADO: esta nao e a referencia confirmada do Summer Days rUGP 5.7.
  pause
  exit /b 1
)
echo.
echo [ORIGINAL CONFIRMADO]
pause
