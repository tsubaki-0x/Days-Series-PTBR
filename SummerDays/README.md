<img width="500" height="711" alt="Scd_renupack" src="https://github.com/user-attachments/assets/f111d0c0-e5dd-4290-b7c9-e6432844843b" />


# Summer Days — Tradução PT-BR

Tradução brasileira não oficial de **Summer Days** para PC, desenvolvida por **SUZU / tsubaki-0x**.

## Status

- Tradução do script e diálogos: **concluída**
- Interface/assets usados pelo patch: **concluídos**
- Versão do patch PT-BR: **v1.0**
- Base compatível: **Summer Days japonês / rUGP 5.7**
- Pipeline de tradução: **Stage 8C / 5 XMLs / 16.078 unidades**

## Compatibilidade

Esta tradução foi criada e validada sobre a edição japonesa de **Summer Days baseada em rUGP 5.7**.

A referência de script esperada pela pipeline é:

```text
EXE\rUGP.rio
Tamanho: 20.050.818 bytes
SHA-256:
91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51
```

Não use o patch ou a pipeline sobre outra revisão sem validação específica.

## Download do patch

Abra a seção **Releases** do repositório:

https://github.com/tsubaki-0x/Days-Series-PTBR/releases

Na release de **Summer Days — Tradução PT-BR v1.0**, baixe o arquivo:

```text
SummerDays_PTBR_v1.0_rUGP5.7.zip
```

Não é necessário baixar o código-fonte do repositório para instalar a tradução; para jogar, use o ZIP do patch publicado em Releases. A pasta `SCRIPT/` e os arquivos auxiliares desta página são destinados a quem deseja reproduzir ou modificar a tradução.

## Nome do patch

O pacote PT-BR segue o padrão:

```text
SummerDays_PTBR_v1.0_rUGP5.7.zip
```

## O que o patch substitui

A estrutura final do patch é equivalente a:

```text
SummerDays_PTBR_v1.0_rUGP5.7/
├── rUGP.rio
└── rUGP.rio.Op/
    ├── DATA.Op/
    │   ├── COMMON
    │   ├── SEL
    │   └── TITLE
    └── _rUGPInstallFont.Op/
        └── arquivos de fonte PT-BR
```

Esses arquivos correspondem ao conteúdo localizado que deve ser aplicado dentro da pasta `EXE\` do jogo.

Função principal:

```text
rUGP.rio                         → script e diálogos PT-BR
rUGP.rio.Op\DATA.Op\COMMON      → assets/interface localizados
rUGP.rio.Op\DATA.Op\SEL         → escolhas visíveis PT-BR
rUGP.rio.Op\DATA.Op\TITLE       → tela/título localizados
rUGP.rio.Op\_rUGPInstallFont.Op → fonte/glifos PT-BR
```

## Instalação do patch PT-BR

1. Instale **Summer Days** e confirme que o jogo funciona.
2. Abra a pasta do jogo e localize:
   ```text
   EXE\
   ```
3. Faça backup de pelo menos:
   ```text
   EXE\rUGP.rio
   EXE\rUGP.rio.Op\DATA.Op\COMMON
   EXE\rUGP.rio.Op\DATA.Op\SEL
   EXE\rUGP.rio.Op\DATA.Op\TITLE
   EXE\rUGP.rio.Op\_rUGPInstallFont.Op\
   ```
4. Extraia:
   ```text
   SummerDays_PTBR_v1.0_rUGP5.7.zip
   ```
5. Abra a pasta extraída do patch.
6. Copie **`rUGP.rio` e a pasta `rUGP.rio.Op` diretamente para a pasta `EXE\` do jogo**.
7. Preserve a estrutura de diretórios e confirme a substituição dos arquivos quando o Windows solicitar.
8. Inicie preferencialmente por:
   ```text
   EXE\rUGP.exe
   ```

A estrutura correta depois da instalação deve ficar assim:

```text
Summer Days/
└── EXE/
    ├── rUGP.exe
    ├── rUGP.rio
    └── rUGP.rio.Op/
        ├── DATA.Op/
        │   ├── COMMON
        │   ├── SEL
        │   └── TITLE
        └── _rUGPInstallFont.Op/
```

> Se utilizar o launcher `SummerDays.exe`, mantenha **Safe Mode desativado**. Durante os testes do projeto, o Safe Mode desativou música, vozes e efeitos.

Dependendo da configuração do Windows, **Locale Emulator** ou locale japonês pode ser necessário por causa do uso de CP932/Shift-JIS pela engine.

## Verificação dos principais arquivos do patch

Build funcional usado neste projeto:

```text
rUGP.rio
5c304cc8bbf01583c1dfcffd80a0b7e6871839f88804710e3cdfbb610d3d4175

COMMON
f6a69e9a03de21b7df2554b692c9da91f560f94c9033c4c74d8f642881724e63

SEL
eca072c1e9273dfa112892ad53f8deba976ee47679a9de7ac3914ae85b396b7e

TITLE
1352a469101258211e2ca7fbc139c94eeedc9ae053e670f1c9ff3c0aab734149
```

## Pipeline final de tradução

Os arquivos públicos da pipeline ficam diretamente nesta página do projeto. O fluxo principal está em:

**[SCRIPT/](./SCRIPT/)**

A documentação específica da pipeline também pode ser consultada em **[PIPELINE.md](./PIPELINE.md)**. Não existe mais uma pasta intermediária `TranslationPipeline/`.

O fluxo foi feito para que a pessoa forneça o próprio `rUGP.rio` original e gere localmente todo o projeto de tradução.

### Requisitos

- Windows;
- Python 3;
- cópia legal e compatível de Summer Days;
- `rUGP.rio` original da revisão confirmada.

### Fluxo rápido

Coloque o original em:

```text
SCRIPT\ENTRADA\rUGP.rio
```

Depois execute na ordem:

```text
00_VERIFICAR_ORIGINAL.bat
        ↓
01_EXTRAIR_JSONS.bat
        ↓
02_GERAR_XMLS_PARA_TRADUCAO.bat
        ↓
traduzir somente <translation>
        ↓
03_VALIDAR_XMLS_FINAL.bat
        ↓
04_IMPORTAR_XMLS_PARA_JSONS.bat
        ↓
05_VALIDAR_PROJETO_STAGE8C.bat
        ↓
06_REPACK_RUGP_RIO.bat
        ↓
SAIDA\rUGP.rio
```

### 1. Verificar a referência

```text
SCRIPT\00_VERIFICAR_ORIGINAL.bat
```

Confere se `ENTRADA\rUGP.rio` possui o SHA-256 esperado da revisão rUGP 5.7.

### 2. Extrair os JSONs

```text
SCRIPT\01_EXTRAIR_JSONS.bat
```

Gera o projeto Stage 8 em:

```text
SCRIPT\PROJETO_JSON\
```

A extração contém **1.095 cenas** e organiza **16.078 unidades únicas de tradução**.

### 3. Gerar os XMLs

```text
SCRIPT\02_GERAR_XMLS_PARA_TRADUCAO.bat
```

Gera:

```text
SCRIPT\XML_PARA_TRADUZIR\CENAS_01.xml
SCRIPT\XML_PARA_TRADUZIR\CENAS_02.xml
SCRIPT\XML_PARA_TRADUZIR\CENAS_03.xml
SCRIPT\XML_PARA_TRADUZIR\CENAS_04.xml
SCRIPT\XML_PARA_TRADUZIR\TEXTOS_COMPARTILHADOS.xml
```

Distribuição:

```text
14.532 unidades locais
1.546 unidades compartilhadas
16.078 total
```

### 4. Traduzir

Edite **somente**:

```xml
<translation>...</translation>
```

Não altere:

- `<original>`;
- IDs;
- `pool_index`;
- atributos;
- cenas;
- slots;
- vozes;
- metadados.

Os XMLs usam UTF-8.

Na Stage 8C, `max_bytes` é informativo: uma tradução pode ser maior ou menor que o texto original.

### 5. Validar os XMLs

```text
SCRIPT\03_VALIDAR_XMLS_FINAL.bat
```

O fluxo final exige que todas as **16.078 unidades** estejam preenchidas e estruturalmente válidas.

Durante uma tradução ainda incompleta, use:

```text
SCRIPT\90_CONFERIR_XMLS_PARCIAL.bat
```

### 6. Importar XML → JSON

```text
SCRIPT\04_IMPORTAR_XMLS_PARA_JSONS.bat
```

Somente o campo `translation` volta para os JSONs. Os metadados técnicos continuam vindo do projeto original extraído.

### 7. Validar a Stage 8C

```text
SCRIPT\05_VALIDAR_PROJETO_STAGE8C.bat
```

Confere encoding, estrutura e condições necessárias para o repack variável.

### 8. Gerar o novo rUGP.rio

```text
SCRIPT\06_REPACK_RUGP_RIO.bat
```

Saída:

```text
SCRIPT\SAIDA\rUGP.rio
```

O arquivo só é publicado quando a validação final é aprovada.

### Scripts auxiliares

```text
90_CONFERIR_XMLS_PARCIAL.bat
91_REGERAR_XMLS_DO_ZERO.bat
99_AUTOTESTE_CORE.bat
```

- `90` valida uma tradução ainda em andamento;
- `91` recria os XMLs a partir dos JSONs e deve ser usado com cuidado porque substitui a interface XML atual;
- `99` executa os autotestes do núcleo.

## Validação registrada

A pipeline final foi testada em dois cenários:

```text
original → JSON → 5 XMLs → JSON → Stage 8C → repack
```

No teste sem alterações, o resultado ficou **byte-idêntico** ao original.

Com o projeto PT-BR completo:

```text
16.078 / 16.078 traduções
validação XML: PASS
importação XML → JSON: PASS
validação Stage 8C: PASS
repack: PASS
```

Saída conhecida:

```text
Tamanho: 20.247.390 bytes
SHA-256:
5c304cc8bbf01583c1dfcffd80a0b7e6871839f88804710e3cdfbb610d3d4175
```

## Documentação técnica completa

Este repositório mantém a página de Summer Days focada em **instalar o patch e reproduzir a pipeline de tradução**.

A engenharia reversa completa — VM, string pool, opcode `0x14`, Stage 8C, fronteira `0x8000`, SEL, CRio, fórmulas de offset/tamanho, alpha1/alpha2, round-trip integral e integração no toolkit — fica no:

**[Days ModToolkit — Summer Days](https://github.com/tsubaki-0x/Days-Modding-Toolkit/tree/days-modtoolkit-v0.13-dev1/projects/SummerDays)**

## Créditos

**SUZU / tsubaki-0x** — tradução PT-BR, pipeline, organização, testes e validação final.  
**Google Gemini / OpenAI** — apoio durante tradução, análise, debugging, desenvolvimento e documentação.  
**0verflow** — desenvolvimento de Summer Days e propriedade intelectual original.

## Aviso legal

Este é um projeto independente de fã e não possui vínculo oficial com **0verflow** ou outros detentores dos direitos.

O repositório não fornece o jogo completo. A pipeline exige que o usuário forneça sua própria cópia legal do `rUGP.rio` compatível.
