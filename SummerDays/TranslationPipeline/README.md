# Summer Days — pipeline final de tradução

Esta pasta contém a **pipeline reproduzível de script** usada no projeto Summer Days PT-BR.

Ela foi organizada a partir do kit final enviado para o projeto e foi publicada aqui em formato de código-fonte para que outras pessoas possam extrair, traduzir, validar e reconstruir o próprio `rUGP.rio`.

## O que não acompanha o repositório

Esta pasta **não inclui**:

- `rUGP.rio` original;
- executáveis ou assets proprietários do jogo;
- saídas geradas;
- `__pycache__`;
- os XMLs PT-BR prontos do patch final.

O usuário fornece sua própria cópia legal do jogo. Os XMLs são gerados localmente a partir do `rUGP.rio` original.

## Referência compatível

```text
Summer Days japonês / rUGP 5.7

EXE\rUGP.rio
Tamanho: 20.050.818 bytes
SHA-256:
91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51
```

## Estrutura

```text
TranslationPipeline/
├── FLUXO_RAPIDO.txt
├── VERSION.txt
├── DOCS/
│   └── VALIDACAO_DO_KIT.md
└── SCRIPT/
    ├── 00_VERIFICAR_ORIGINAL.bat
    ├── 01_EXTRAIR_JSONS.bat
    ├── 02_GERAR_XMLS_PARA_TRADUCAO.bat
    ├── 03_VALIDAR_XMLS_FINAL.bat
    ├── 04_IMPORTAR_XMLS_PARA_JSONS.bat
    ├── 05_VALIDAR_PROJETO_STAGE8C.bat
    ├── 06_REPACK_RUGP_RIO.bat
    ├── 07_INSTALAR_NO_JOGO.bat
    ├── 07_INSTALAR_NO_JOGO.ps1
    ├── 08_RESTAURAR_BACKUP.bat
    ├── 08_RESTAURAR_BACKUP.ps1
    ├── 90_CONFERIR_XMLS_PARCIAL.bat
    ├── 91_REGERAR_XMLS_DO_ZERO.bat
    ├── 99_AUTOTESTE_CORE.bat
    ├── ENTRADA/
    │   └── COLOQUE_rUGP.rio_ORIGINAL_AQUI.txt
    ├── ferramentas/
    │   ├── summer_days_cenas_xml.py
    │   ├── summer_days_message_records.py
    │   ├── summer_days_ptbr_codec.py
    │   ├── summer_days_rsx_tool.py
    │   ├── summer_days_stage8.py
    │   ├── summer_days_stage8_selftest.py
    │   ├── summer_days_variable_repack.py
    │   ├── summer_days_vm_disasm.py
    │   └── summer_days_xml_final.py
    └── fonte/
        ├── README.md
        └── DEJAVU_FONT_LICENSE.txt
```

As pastas `PROJETO_JSON`, `XML_PARA_TRADUZIR` e `SAIDA` são criadas/preenchidas pelo próprio fluxo e não precisam ficar versionadas.

## Fluxo

```text
rUGP.rio original
        ↓
00_VERIFICAR_ORIGINAL
        ↓
01_EXTRAIR_JSONS
        ↓
02_GERAR_XMLS_PARA_TRADUCAO
        ↓
5 XMLs
        ↓
editar somente <translation>
        ↓
03_VALIDAR_XMLS_FINAL
        ↓
04_IMPORTAR_XMLS_PARA_JSONS
        ↓
05_VALIDAR_PROJETO_STAGE8C
        ↓
06_REPACK_RUGP_RIO
        ↓
SAIDA\rUGP.rio
```

Consulte o [README do projeto Summer Days](../README.md) para o passo a passo completo.

## XMLs

A etapa 02 gera:

```text
CENAS_01.xml
CENAS_02.xml
CENAS_03.xml
CENAS_04.xml
TEXTOS_COMPARTILHADOS.xml
```

São **16.078 unidades de tradução** no total.

Edite somente o conteúdo de `<translation>`.

## Fonte PT-BR

O codec Stage 8C suporta o perfil `cp932_ptbr_pua_v1`. O instalador auxiliar 07 também espera a fonte PT-BR validada.

O binário da fonte não é versionado nesta pasta de código. Consulte `SCRIPT/fonte/README.md` e use a fonte fornecida junto ao patch/kit final correspondente.

## Documentação de engenharia reversa

Esta pasta é propositalmente operacional. A documentação completa da engenharia reversa de VM, string pool, `0x14`, Stage 8C, `SEL` e CRio fica no Days ModToolkit:

https://github.com/tsubaki-0x/Days-Modding-Toolkit/tree/days-modtoolkit-v0.13-dev1/projects/SummerDays
