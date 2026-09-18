<img width="1672" height="941" alt="School Days HQ PT-BR" src="https://github.com/user-attachments/assets/ae443712-0b3d-4735-9954-50c8bdd6d4d9" />

# School Days HQ — Tradução PT-BR

Tradução brasileira não oficial de **School Days HQ** para PC.

> **School Days HQ:** tradução concluída e validada para **v1.02**.
>
> **Shiny Days:** a mesma pipeline técnica agora é compatível com a versão **1.01e** (após o patch oficial de correção da JAST). A tradução PT-BR de Shiny Days ainda não é uma release concluída.

Este projeto não distribui o jogo completo, GPKs originais ou outros assets proprietários. Os arquivos necessários para extração/reconstrução devem vir da instalação do próprio usuário.

## O que mudou

A pipeline deixou de assumir exclusivamente a estrutura fixa de School Days HQ e agora suporta também Shiny Days:

- pastas ORS numeradas são descobertas dinamicamente; não é mais obrigatório existir `00..05`;
- XMLs PT-BR numerados também são descobertos dinamicamente;
- quebras de linha reais dentro de `PrintText` são convertidas novamente para a sequência literal `\n` do ORS;
- o repacker detecta automaticamente variantes conhecidas de PIDX/XOR e compressão;
- suporte confirmado à chave de PIDX de Shiny Days:
  `F0 D0 BC 05 54 AC 68 A9 F1 7C 8E 3D 64 0B F3 AA`;
- o patcher de `System.GPK` aceita `FONTDATA_ENG.DAT` de tamanho diferente e reconstrói offsets/PIDX;
- o mesmo fluxo de ORS → XML → ORS → GPK pode ser usado nos dois jogos.

## Compatibilidade

### School Days HQ

- alvo do patch PT-BR publicado: **School Days HQ v1.02 (JAST USA)**;
- o patch final de usuário usa `Script.GPK` + `System.GPK`;
- a versão Remastered não é alvo deste repositório.

Atualização oficial:
https://schooldays.us/support

### Shiny Days

O fluxo foi validado usando **Shiny Days com o patch oficial JAST 1.01e aplicado antes da extração**.

Segundo as notas do patch 1.01e, ele corrige:

- ending de Minami, incluindo novos créditos e crash;
- nós do Route Map e recálculo da porcentagem;
- splash screens ausentes;
- bug de Story Route ligado ao Kokoro Bad End;
- uniforme incorreto na rota da Inori;
- pequenos erros de texto.

A JAST também observa que esse patch **não corrige o problema de save**. As orientações fornecidas são executar o jogo como Administrador ou ajustar as permissões da pasta de instalação para permitir gravação. Problemas de estabilidade ligados a driver, GPU, codecs ou engine ainda podem existir; as sugestões incluem ajustar a GPU, instalar codecs de terceiros e testar modo de compatibilidade com Windows 7.

> Para manter o baseline consistente, extraia `Script.GPK` e `System.GPK` **depois** de aplicar a 1.01e.

## Pipeline recomendada

```text
ORIGINAL\Script\ENGLISH\<pastas numeradas existentes>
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

Não existe mais uma faixa obrigatória como `00..05`. A pipeline descobre as pastas/XMLs cujo nome é numérico e exige correspondência entre os pares existentes.

### Execução básica

```bat
cd TOOLS
python ors2xml_fixed_v6_dynamic_folders.py
python xml2ors_fixed_v6_dynamic_multiline.py
python gpk_repack_v7_school_shiny.py
```

Coloque o GPK original correspondente à instalação usada como base em:

```text
ORIGINAL\Script_original.GPK
```

A saída será:

```text
OUTPUT\Script.GPK
```

## Fonte / System.GPK

O fluxo auxiliar de fonte agora usa:

```text
ORIGINAL\System_original.GPK
SYSTEM\FONTDATA_ENG.DAT
        ↓
TOOLS\system_font_patch_v4_school_shiny.py
        ↓
OUTPUT\System.GPK
```

O patcher novo:

- detecta automaticamente o formato de School Days HQ ou Shiny Days;
- aceita `FONTDATA_ENG.DAT` maior ou menor;
- recalcula offsets posteriores;
- reconstrói o PIDX preservando a proteção/codec detectados;
- preserva byte a byte os demais recursos;
- valida estruturalmente a tabela Unicode e os glifos 48×48;
- só substitui a saída após pós-validação completa.

## Descoberta da chave XOR do Shiny Days

A ferramenta:

```bat
python find_shiny_xor_key.py "<PASTA_DO_JOGO>" "<Script_original.GPK>"
```

varre EXEs/DLLs e testa sequências de 16 bytes como possíveis chaves do PIDX. No executável analisado de Shiny Days, a chave validada foi:

```text
F0 D0 BC 05 54 AC 68 A9 F1 7C 8E 3D 64 0B F3 AA
```

Ela produz um PIDX zlib válido e foi incorporada ao repacker e ao patcher de System.

## Validações principais

A pipeline foi feita para falhar antes de substituir uma BUILD/saída válida. Entre as verificações:

- XML malformado;
- `<File>` ausente, duplicado ou inesperado;
- `PrintText`/`SetSELECT` ausentes ou adicionais;
- IDs `PTxxxx`/`SELxxxx` inválidos;
- TABs perigosos;
- pares XML/pasta numerada inconsistentes;
- conversão multiline segura para `\n`;
- nomes e ordem do PIDX;
- conteúdo lógico de entradas DFLT;
- preservação de entradas raw;
- preservação dos streams não modificados;
- codec/proteção do PIDX;
- validação pós-repack antes de substituir a saída anterior.

## Estrutura do repositório

```text
SchoolDaysHQ-PTBR\
├── ORIGINAL\
│   ├── Script_original.GPK       # local; não versionado
│   ├── System_original.GPK       # local; não versionado
│   └── Script\ENGLISH\...      # extração local
├── XML\
│   ├── ORIGINAL_EN\
│   └── PT_BR\
├── TOOLS\
├── SYSTEM\
│   └── FONTDATA_ENG.DAT          # local; não versionado
├── BUILD\
├── OUTPUT\
├── docs\
├── .gitignore
├── LICENSE
└── README.md
```

## Documentação técnica

- [Pipeline completa](docs/PIPELINE.md)
- [Debugging](docs/DEBUGGING.md)
- [Notas sobre o formato GPK](docs/GPK_FORMAT.md)

## Origem das ferramentas

A base inicial de parte das ferramentas foi:

**21-ko — School-Days-Translation-Tools**  
https://github.com/21-ko/School-Days-Translation-Tools

O projeto original é licenciado sob Apache License 2.0. Esta versão contém adaptações para PT-BR, validação estrutural, BUILD transacional, repack robusto, descoberta dinâmica de pastas e suporte técnico a mais de uma variante GPK.

## Uso de IA

Ferramentas de IA foram utilizadas como apoio na análise técnica, debugging, criação/revisão de scripts e documentação. A tradução dos diálogos também contou com auxílio do Google Gemini. As decisões finais e testes no jogo foram realizados pelo responsável pelo projeto.

## Créditos

**Suzu / tsubaki-0x** — direção do projeto, tradução, organização, debugging, testes e validação final.  
**21-ko** — ferramentas originais que serviram de base para parte da pipeline.  
**Google Gemini / OpenAI** — apoio durante tradução, análise e desenvolvimento.

## Direitos autorais

Projeto independente de fã, sem vínculo oficial com os desenvolvedores ou publicadores. A licença do repositório cobre o código/documentação próprios ou derivados conforme indicado; não concede direitos sobre School Days HQ, Shiny Days ou seus assets proprietários.
