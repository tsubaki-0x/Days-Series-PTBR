1) Coloque seu RomFS em INPUT\romfs\
2) Execute 00_VERIFICAR_INPUT.bat
3) Execute 01_EXTRAIR_XMLS.bat
4) Traduza SOMENTE <translation> nos XMLs
5) Use 02 para validar durante o trabalho
6) Use 03 para o gate final
7) Use 04 para gerar OUTPUT\romfs\

90_GERAR_ROMFS_PARCIAL.bat permite testar tradução incompleta.
99_AUTOTESTE_CORE.bat testa apenas os módulos públicos da pipeline.

IMPORTANTE:
- Rode os .bat pelo CMD aberto nesta pasta para conseguir ler toda a saída.
- <translation /> significa campo vazio.
- Para traduzir, substitua a linha inteira por: <translation>Seu texto</translation>
- Não coloque o texto depois de <translation />; o validador continuará contando como vazio.
