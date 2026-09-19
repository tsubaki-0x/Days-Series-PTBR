<img width="1672" height="941" alt="suzu" src="https://github.com/user-attachments/assets/81a83a2f-29df-4a55-addd-7fb3a44ab4b5" />




# Days Series — Traduções PT-BR

Projeto independente de tradução para **português brasileiro** de títulos da série *Days* da 0verflow.

Este repositório funciona como um hub único para as traduções, ferramentas e documentação mantidas por **SUZU / tsubaki-0x**. Cada jogo possui seu próprio workspace para evitar mistura de arquivos, versões e requisitos.

## Projetos

| Jogo | Status | Base compatível |
|---|---|---|
| [School Days HQ](./SchoolDaysHQ/) | Tradução PT-BR concluída | JAST USA **v1.02** |
| [Shiny Days](./ShinyDays/) | Tradução PT-BR concluída | **1.01e ver2**, com patch oficial da JAST aplicado |

## Estrutura

```text
Days-Series-PTBR/
├── SchoolDaysHQ/
│   ├── ORIGINAL/
│   ├── XML/
│   ├── TOOLS/
│   ├── SYSTEM/
│   ├── BUILD/
│   ├── OUTPUT/
│   └── docs/
├── ShinyDays/
│   ├── ORIGINAL/
│   ├── XML/
│   ├── TOOLS/
│   ├── SYSTEM/
│   ├── BUILD/
│   └── OUTPUT/
├── LICENSE
├── NOTICE
└── README.md
```

Os workspaces são independentes. Os scripts de cada jogo trabalham somente dentro da própria pasta, preservando os caminhos relativos já usados pela pipeline.

## Downloads

Os pacotes finais devem ser publicados em **Releases**, não no histórico Git.

Padrão de nome recomendado:

```text
SchoolDaysHQ_PTBR_v1.0.zip
ShinyDays_PTBR_v1.0_1.01e-ver2.zip
```

## Aviso

Este projeto **não distribui os jogos completos nem arquivos originais proprietários**. É necessário possuir uma cópia legal e aplicar as atualizações oficiais exigidas por cada jogo antes da tradução.

A tradução de Shiny Days está completa. Existem pequenos problemas visuais conhecidos em algumas telas de interface, como Save/Load e Opções, mas eles não impedem a jogatina.

## Origem das ferramentas

Parte da base técnica deriva de:

**21-ko — School-Days-Translation-Tools**  
https://github.com/21-ko/School-Days-Translation-Tools

O projeto original é licenciado sob Apache License 2.0. As ferramentas deste repositório incluem adaptações e validações adicionais para PT-BR, reconstrução de ORS/GPK, detecção dinâmica de pastas e suporte às variantes usadas por School Days HQ e Shiny Days.

## Uso de IA

Ferramentas de IA foram utilizadas como apoio em tradução, revisão, análise técnica, debugging, criação de scripts e documentação. As decisões finais e testes no jogo foram realizados pelo responsável pelo projeto.

## Créditos

**SUZU / tsubaki-0x** — direção do projeto, tradução, organização, debugging, testes e validação final.  
**21-ko** — ferramentas originais que serviram de base para parte da pipeline.  
**Google Gemini / OpenAI** — apoio durante tradução, análise e desenvolvimento.

## Direitos autorais

Projeto independente de fã, sem vínculo oficial com 0verflow, JAST USA ou outros detentores dos direitos. A licença do repositório cobre apenas o código e a documentação próprios ou derivados conforme indicado; não concede direitos sobre os jogos ou seus assets.
