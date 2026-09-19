<img width="950" height="600" alt="homebg" src="https://github.com/user-attachments/assets/dc59c0e7-a837-4999-b3fc-0c89e71dfb1e" />



# School Days HQ — Tradução PT-BR

Tradução brasileira não oficial de **School Days HQ** para PC.

## Status

- Tradução: **concluída**
- Release da tradução: **v1.0**
- Base compatível: **School Days HQ v1.02 (JAST USA)**
- Não compatível com a versão Remastered

Atualização oficial:
https://schooldays.us/support

O patch final do usuário utiliza `Script.GPK` e `System.GPK`.

## Instalação

1. Instale School Days HQ.
2. Aplique a atualização oficial **1.02**.
3. Faça backup de `Script.GPK` e `System.GPK`.
4. Extraia o patch PT-BR.
5. Copie os arquivos fornecidos para a pasta `Packs\` do jogo, substituindo quando solicitado.
6. Inicie o jogo normalmente.

## Pipeline

```text
ORIGINAL\Script\ENGLISH\<pastas numeradas>
        │
        ▼
TOOLS\ors2xml_fixed_v6_dynamic_folders.py
        │
        ▼
XML\ORIGINAL_EN\<n>.xml
        │
        ▼
XML\PT_BR\<n>.xml
        │
        ▼
TOOLS\xml2ors_fixed_v6_dynamic_multiline.py
        │
        ▼
BUILD\Script
        │
        ▼
TOOLS\gpk_repack_v7_school_shiny.py
        │
        ▼
OUTPUT\Script.GPK
```

A pipeline descobre dinamicamente as pastas/XMLs numerados e não depende de uma faixa fixa.

### Execução básica

```bat
cd SchoolDaysHQ\TOOLS
python ors2xml_fixed_v6_dynamic_folders.py
python xml2ors_fixed_v6_dynamic_multiline.py
python gpk_repack_v7_school_shiny.py
```

Para o patch de fonte:

```text
ORIGINAL\System_original.GPK
SYSTEM\FONTDATA_ENG.DAT
        ↓
TOOLS\system_font_patch_v4_school_shiny.py
        ↓
OUTPUT\System.GPK
```

## Estrutura local

```text
SchoolDaysHQ/
├── ORIGINAL/
├── XML/
├── TOOLS/
├── SYSTEM/
├── BUILD/
├── OUTPUT/
└── docs/
```

Arquivos originais do jogo e saídas grandes são mantidos fora do Git por padrão.

## Documentação técnica

- [Pipeline completa](./docs/PIPELINE.md)
- [Debugging](./docs/DEBUGGING.md)
- [Formato GPK](./docs/GPK_FORMAT.md)

## Aviso

Este projeto não fornece o jogo nem redistribui assets originais proprietários. Use somente com uma cópia legal de School Days HQ.
