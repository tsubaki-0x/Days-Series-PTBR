<img width="960" height="540" alt="Shiny Days PT-BR" src="https://github.com/user-attachments/assets/072bbb42-1c77-4c46-b96a-02b6dcbac4bf" />

# Shiny Days — Tradução PT-BR

Tradução brasileira não oficial e completa de **Shiny Days** para PC, desenvolvida por **SUZU**.

## Status

- Tradução: **concluída**
- Versão do patch PT-BR: **v1.0**
- Base usada no desenvolvimento: **Shiny Days 1.01e ver2**
- Edição/base: **UNCENSORED — English Subtitles only**
- **Restoration Patch** incluído na base utilizada
- Correção específica relacionada à Minami incluída na base utilizada
- Pequenos problemas visuais conhecidos permanecem em algumas telas, sem impedir a jogatina

## Compatibilidade

Esta tradução foi criada e testada sobre **Shiny Days 1.01e ver2**, com o patch oficial da JAST aplicado antes da tradução.

> **Importante:** aplique primeiro o patch oficial da JAST e somente depois instale o patch PT-BR.

Página oficial da atualização:

https://help.jastusa.com/en/knowledgebase/article/shiny-days-patch-1-01e-and-bugfixes

Download oficial do patch 1.01e:

https://s3-us-west-2.amazonaws.com/jastpatches/jast/patch/shiny-days-1.0.1-patch.zip

## Ordem de instalação

```text
Shiny Days
   ↓
Patch oficial JAST 1.01e
   ↓
Patch PT-BR v1.0
```

### Passo a passo

1. Instale **Shiny Days** normalmente.
2. Baixe o patch oficial **1.01e** da JAST.
3. Extraia o conteúdo do patch oficial dentro da pasta onde Shiny Days está instalado, substituindo os arquivos quando solicitado.
4. Confirme que o jogo inicia normalmente após a atualização.
5. Faça backup dos arquivos originais que serão substituídos pelo patch PT-BR.
6. Extraia o pacote da tradução:
   ```text
   ShinyDays_PTBR_v1.0_1.01e-ver2.zip
   ```
7. Copie os arquivos do patch PT-BR para a instalação do jogo, preservando a estrutura de pastas e substituindo os arquivos quando solicitado.
8. Inicie o jogo normalmente.

## Patch oficial JAST 1.01e

Segundo as notas oficiais da JAST, a atualização 1.01e corrige:

- final da Minami, incluindo novos créditos e correção de crash;
- nós do **Route Map** e recálculo da porcentagem de progresso;
- splash screens ausentes;
- bug de **Story Route** relacionado ao **Kokoro Bad End**;
- uniforme incorreto na rota da Inori;
- pequenos erros de texto.

### Observação sobre saves

A JAST informa que o patch 1.01e não corrige sozinho o problema geral de gravação de save em determinados sistemas.

Se o jogo não conseguir salvar, tente:

- executar Shiny Days como **Administrador**; ou
- ajustar as permissões da pasta de instalação para permitir gravação de dados.

A correção específica de Minami presente na base usada neste projeto não deve ser confundida com esse problema geral de permissões de save mencionado pela JAST.

## Estabilidade geral

Dependendo do sistema, ainda podem existir problemas relacionados a drivers, placa de vídeo, codecs ou particularidades da engine.

As recomendações publicadas pela JAST incluem:

- revisar as configurações da placa de vídeo;
- instalar codecs de vídeo compatíveis, se necessário;
- testar o jogo em modo de compatibilidade com **Windows 7**.

## Problemas visuais conhecidos

A tradução dos diálogos e escolhas está concluída, mas ainda existem pequenos defeitos cosméticos em algumas telas da interface, principalmente:

- **Save/Load**;
- **Opções**;
- alguns elementos gráficos localizados.

Esses problemas são apenas visuais e **não impedem a progressão, os saves, as rotas ou a jogatina normal**.

O objetivo da v1.0 é disponibilizar uma tradução completa e funcional. Correções puramente visuais podem ser publicadas futuramente como atualizações menores.

## Estrutura dos XMLs da tradução

O conjunto atual de Shiny Days usa quatro XMLs traduzidos:

```text
01.xml
02.xml
03.xml
04.xml
```

Validação estrutural registrada no projeto:

| XML | Files | PrintText | SetSELECT |
|---|---:|---:|---:|
| 01.xml | 55 | 1.600 | 5 |
| 02.xml | 776 | 12.609 | 140 |
| 03.xml | 915 | 16.268 | 142 |
| 04.xml | 841 | 14.539 | 101 |
| **Total** | **2.587** | **45.016** | **388** |

Os XMLs PT-BR preservam a mesma estrutura, ordem e IDs dos arquivos originais utilizados como baseline.

## Pipeline técnica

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

Para `System.GPK`, o workspace utiliza:

```text
TOOLS\system_font_patch_v4_school_shiny.py
```

A ferramenta:

```text
TOOLS\find_shiny_xor_key.py
```

é mantida para diagnóstico da chave PIDX/XOR específica de Shiny Days.

## Nome do pacote

O arquivo da release v1.0 deve seguir o padrão:

```text
ShinyDays_PTBR_v1.0_1.01e-ver2.zip
```

Como este repositório reúne mais de um jogo da série Days, o tag recomendado para esta release é:

```text
shiny-days-v1.0
```

Título recomendado da release:

```text
Shiny Days — Tradução PT-BR v1.0
```

## Créditos

**SUZU / tsubaki-0x** — direção do projeto, tradução, organização, debugging, testes e validação final.  
**21-ko** — ferramentas originais que serviram de base para parte da pipeline.  
**Google Gemini / OpenAI** — apoio durante tradução, análise técnica, debugging e desenvolvimento.

## Aviso legal

Este é um projeto independente de fã, sem vínculo oficial com **0verflow**, **JAST USA** ou outros detentores dos direitos.

O repositório e a release **não fornecem o jogo completo nem redistribuem arquivos originais proprietários**. É necessário possuir uma cópia legal de Shiny Days.

Os direitos sobre Shiny Days, personagens, artes, músicas e demais assets pertencem aos seus respectivos proprietários.
