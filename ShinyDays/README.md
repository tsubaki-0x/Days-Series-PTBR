<img width="960" height="540" alt="104937" src="https://github.com/user-attachments/assets/072bbb42-1c77-4c46-b96a-02b6dcbac4bf" />




# Shiny Days — Tradução PT-BR

Tradução brasileira não oficial de **Shiny Days** para PC.

## Status

- Tradução: **concluída**
- Release da tradução: **v1.0**
- Base usada no desenvolvimento: **Shiny Days 1.01e ver2**
- Edição/base: **UNCENSORED — English Subtitles only**
- Restoration Patch: incluído na base usada
- Correção relacionada à rota/final da Minami: incluída na base usada

### Problemas visuais conhecidos

Ainda existem pequenos defeitos visuais em algumas telas de interface, principalmente **Save/Load** e **Opções**. Eles são cosméticos e não impedem a progressão ou a jogatina.

## Requisito: patch oficial 1.01e da JAST

Aplique o patch oficial **antes** da tradução PT-BR.

Página oficial:
https://help.jastusa.com/en/knowledgebase/article/shiny-days-patch-1-01e-and-bugfixes

Download oficial:
https://s3-us-west-2.amazonaws.com/jastpatches/jast/patch/shiny-days-1.0.1-patch.zip

Ordem recomendada:

```text
Shiny Days
   ↓
Patch oficial JAST 1.01e
   ↓
Patch PT-BR
```

O pacote da tradução deve usar o nome:

```text
ShinyDays_PTBR_v1.0_1.01e-ver2.zip
```

## O que o patch oficial 1.01e corrige

Segundo as notas publicadas pela JAST, a atualização inclui correções para o final da Minami, Route Map, splash screens ausentes, Story Route/Kokoro Bad End, uniforme na rota da Inori e pequenos erros de texto.

A própria JAST também informa que o patch 1.01e não corrige sozinho determinados problemas de gravação; nesses casos, recomenda executar o jogo com permissões adequadas à pasta de instalação.

## Workspace técnico

```text
ShinyDays/
├── ORIGINAL/
├── XML/
│   ├── ORIGINAL_EN/
│   └── PT_BR/
├── TOOLS/
├── SYSTEM/
├── BUILD/
└── OUTPUT/
```

A estrutura é independente da pasta de School Days HQ. Isso permite usar os mesmos scripts compatíveis com ambos os jogos sem misturar `ORIGINAL`, `XML`, `BUILD` ou `OUTPUT`.

### Pipeline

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

Para `System.GPK`, use `system_font_patch_v4_school_shiny.py`.

A ferramenta `find_shiny_xor_key.py` permanece disponível no workspace do Shiny Days para diagnóstico da chave PIDX/XOR.

## Aviso

Este projeto não fornece o jogo, não redistribui os GPKs originais e não concede direitos sobre assets proprietários. Use somente com uma cópia legal de Shiny Days.
