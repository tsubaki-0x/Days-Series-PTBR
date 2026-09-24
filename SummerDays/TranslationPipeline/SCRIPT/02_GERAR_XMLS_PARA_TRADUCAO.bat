@echo off
setlocal
cd /d "%~dp0"
if not exist "PROJETO_JSON\TEXTOS_COMPARTILHADOS.json" (
  echo ERRO: execute 01_EXTRAIR_JSONS.bat primeiro.
  pause
  exit /b 1
)
if exist "XML_PARA_TRADUZIR\CENAS_01.xml" (
  echo ERRO: os XMLs ja existem e NAO serao sobrescritos automaticamente.
  echo Use 91_REGERAR_XMLS_DO_ZERO.bat somente se quiser descartar os XMLs atuais.
  pause
  exit /b 1
)
if exist "XML_PARA_TRADUZIR\README.txt" del /q "XML_PARA_TRADUZIR\README.txt" >nul 2>&1
py -3 --version >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% "ferramentas\summer_days_xml_final.py" export ^
  --project "PROJETO_JSON" ^
  --xml-dir "XML_PARA_TRADUZIR" ^
  --report "SAIDA\RELATORIO_EXPORTACAO_XML.json"
if errorlevel 1 (
  echo.
  echo EXPORTACAO XML REPROVADA.
  pause
  exit /b 1
)
echo.
echo [PASS] Cinco XMLs gerados em XML_PARA_TRADUZIR:
echo   CENAS_01.xml
echo   CENAS_02.xml
echo   CENAS_03.xml
echo   CENAS_04.xml
echo   TEXTOS_COMPARTILHADOS.xml
echo.
echo Traduza SOMENTE o conteudo de ^<translation^>.
pause
