
<img width="1280" height="1170" alt="Screenshot_3" src="https://github.com/user-attachments/assets/1316f8ad-2737-4a08-82ce-5d96965023e2" />

# Island Days — Tradução PT-BR

Tradução brasileira não oficial de **Island Days** para **Nintendo 3DS**, desenvolvida por **SUZU / tsubaki-0x**.

## Status

- Tradução do script e diálogos: **concluída**
- Choices estáticas e dinâmicas: **concluídas no patch PT-BR**
- Interface, batalha, tips, menus e mensagens de sistema: **concluídas no patch PT-BR**
- Versão pública recomendada do patch: **v1.0**
- Plataforma: **Nintendo 3DS**
- Title ID validado: `0004000000120800`
- Pipeline pública de diálogos: **v1.0**

## Download do patch

Abra a seção **Releases** do repositório:

https://github.com/tsubaki-0x/Days-Series-PTBR/releases

O pacote público segue o padrão:

```text
IslandDays_PTBR_v1.0_3DS.zip
```

O patch não contém o jogo completo. É necessário possuir uma cópia legal e compatível de **Island Days**.

## O que o patch completo traduz

O patch PT-BR completo inclui, além dos diálogos:

- script principal;
- escolhas estáticas;
- 60 escolhas dinâmicas do ExeFS;
- nomes dos personagens;
- Title / Options / Save / Load / Extras;
- HUD e sistema de batalha;
- INFORMATION, power-up e BATTLE RESULT;
- pause;
- tips/tutorials;
- Galeria, finais e Batalha Livre;
- mensagens e descrições residuais do runtime.

A pipeline pública desta pasta possui escopo menor e cobre **somente diálogo/script**. Veja a seção [Pipeline de tradução de diálogos](#pipeline-de-tradução-de-diálogos).

## Instalação — Luma3DS

O Title ID validado é:

```text
0004000000120800
```

1. Confirme que o jogo funciona normalmente no seu Nintendo 3DS.
2. Faça backup dos seus arquivos e saves importantes.
3. Habilite **Game Patching** no Luma3DS.
4. Extraia o ZIP do patch PT-BR.
5. Copie o conteúdo destinado ao Luma3DS para:

```text
SD:/luma/titles/0004000000120800/
```

O ZIP da tradução contém duas pastas principais:

```text
romfs/
exefs/
```

Copie **as duas pastas** para o diretório do Title ID, preservando exatamente essa estrutura.

Exemplo:

```text
SD:/luma/titles/0004000000120800/
├── romfs/
└── exefs/
```

A pasta `romfs/` contém os arquivos modificados do jogo, enquanto `exefs/` contém o patch de código necessário para partes da tradução que ficam no executável.

Não instale apenas `romfs/`: para a tradução completa, mantenha também `exefs/`.

6. Inicie Island Days normalmente.

## Instalação — Azahar

No Azahar, utilize a pasta de mods/LayeredFS do próprio jogo.

1. Extraia o ZIP do patch PT-BR.
2. No Azahar, abra a localização de mods de **Island Days**.
3. Copie para essa pasta as duas pastas fornecidas no patch:

```text
romfs/
exefs/
```

A estrutura final deve preservar as duas pastas:

```text
Island Days - Mod/
├── romfs/
└── exefs/
```

As duas são necessárias para o patch completo. Não copie apenas `romfs/`.

Não misture os arquivos do patch PT-BR com um RomFS completo extraído do jogo sem necessidade.

---

# Pipeline de tradução de diálogos

Os arquivos públicos da pipeline ficam **diretamente nesta página do projeto**, dentro da pasta:

**[SCRIPT/](./SCRIPT/)**

Não existe uma pasta intermediária `TranslationPipeline/`.

A pipeline permite que outra pessoa forneça seu próprio RomFS de Island Days, extraia os scripts para XML, traduza e gere um novo overlay `romfs` local.

## Escopo da pipeline

Incluído:

- `Script/script_j`;
- 281 scripts convertidos para XML;
- 19.401 linhas preservadas;
- 15.783 campos traduzíveis;
- choices estáticas presentes nos scripts;
- validação de largura real do texto;
- validação de até 3 linhas visuais;
- limite conservador de 136 bytes;
- limite de 22 caracteres para choices estáticas;
- reconstrução para `OUTPUT/romfs/`;
- remapeamento local da fonte dentro de `common.arc`.

Não incluído:

- interface gráfica (`BCLIM/BCLYT/BCLAN`);
- Title, Options, Save/Load, Extras;
- HUD, batalha, tips e pause;
- nameplates;
- `namelist.txt` traduzido;
- 60 choices dinâmicas do ExeFS;
- strings runtime;
- `code.ips`;
- arquivos originais do jogo.

Portanto, quem utilizar apenas esta pipeline verá os **diálogos traduzidos**, mas a interface continuará no idioma original.

## Requisitos

- Windows;
- Python 3;
- RomFS extraído de uma cópia legal de Island Days;
- revisão compatível com o Title ID `0004000000120800`.

## Como executar os `.bat`

Execute os `.bat` pelo **Prompt de Comando (CMD)** aberto dentro de `IslandDays\SCRIPT`.

Evite executá-los apenas por duplo clique: em alguns casos a janela pode fechar antes que você consiga ler os avisos, resultados ou erros.

Exemplo:

```bat
cd C:\caminho\para\Days-Series-PTBR\IslandDays\SCRIPT
00_VERIFICAR_INPUT.bat
```

## Preparar o RomFS

Coloque o RomFS extraído em:

```text
IslandDays\SCRIPT\INPUT\romfs\
```

Estrutura mínima:

```text
INPUT\romfs\
├── Layout\
│   └── common.arc
└── Script\
    └── script_j\
        ├── ev_pr000.txt
        ├── namelist.txt
        ├── 00Common\
        ├── 01SK\
        ├── 02KT\
        └── ...
```

## Fluxo rápido

```text
00_VERIFICAR_INPUT.bat
        ↓
01_EXTRAIR_XMLS.bat
        ↓
XML_PARA_TRADUZIR\
        ↓
editar somente <translation>
        ↓
02_CONFERIR_TRADUCAO_PARCIAL.bat
        ↓
03_VALIDAR_TRADUCAO_FINAL.bat
        ↓
04_GERAR_ROMFS_FINAL.bat
        ↓
OUTPUT\romfs\
```

Durante uma tradução incompleta, utilize:

```text
90_GERAR_ROMFS_PARCIAL.bat
```

Linhas sem tradução permanecem em japonês.

## Editar os XMLs

Depois de executar:

```bat
01_EXTRAIR_XMLS.bat
```

os XMLs são criados em:

```text
SCRIPT\XML_PARA_TRADUZIR\
```

Uma linha ainda vazia aparece assim:

```xml
<line n="4" kind="text" locked="false">
  <source_jp>あれ？</source_jp>
  <translation />
</line>
```

`<translation />` significa **tradução vazia**.

Para traduzir, substitua a tag inteira:

```xml
<line n="4" kind="text" locked="false">
  <source_jp>あれ？</source_jp>
  <translation>Hã?</translation>
</line>
```

Não faça isto:

```xml
<translation />Hã?
```

Nesse caso a tag continua vazia e o texto fica fora do campo que a pipeline lê.

Edite somente `<translation>`. Não altere:

- `<source_jp>`;
- os atributos `n`, `kind` e `locked`;
- a ordem das linhas;
- caminhos e nomes dos XMLs;
- linhas técnicas/comentários.

Para uma quebra editorial, use:

```text
{br}
```

Não insira CR/LF manual dentro da tag `<translation>`.

## Limites de texto

Island Days **não possui um único limite simples de caracteres para todos os textos**.

### Diálogos normais

Para falas comuns, a quantidade que cabe depende da **largura real dos glifos da fonte**, e não apenas do número de letras.

A pipeline valida automaticamente:

- máximo de **3 linhas visuais**;
- largura real usando as métricas BCFNT/BCLYT;
- payload conservador de até **136 bytes**;
- caracteres suportados pelo codec;
- quebras com `{br}`.

Por isso, uma frase com muitos caracteres estreitos pode caber enquanto outra, com menos caracteres largos, pode precisar ser reduzida.

Traduza de forma natural primeiro e deixe o validador indicar apenas as linhas que realmente precisam ser encurtadas.

### Choices estáticas

As escolhas presentes nos scripts têm uma restrição mais rígida:

```text
máximo de 22 caracteres por opção
```

Exemplos:

```text
OK: Ir com a Setsuna
OK: Ficar aqui
OK: Voltar para casa

LONGO DEMAIS: Vou voltar para casa com a Setsuna agora
```

Se uma escolha ultrapassar o limite, reescreva de forma curta mantendo o sentido.

### Caracteres não são bytes

Comprimento visual, quantidade de caracteres e tamanho armazenado são medidas diferentes.

Uma frase pode:

- ter poucos caracteres e ainda ser larga demais;
- caber visualmente e exceder o payload;
- caber em bytes e ainda precisar de quebra visual.

Não tente calcular isso manualmente. Durante a tradução execute:

```bat
02_CONFERIR_TRADUCAO_PARCIAL.bat
```

Antes da build final execute:

```bat
03_VALIDAR_TRADUCAO_FINAL.bat
```

## Validação durante o trabalho

```bat
02_CONFERIR_TRADUCAO_PARCIAL.bat
```

Aceita traduções ainda incompletas e informa:

- quantidade traduzida e pendente;
- XMLs desalinhados;
- caracteres inválidos;
- textos largos demais;
- mais de 3 linhas;
- payload acima de 136 bytes;
- choices acima de 22 caracteres.

## Round-trip validado

Com todos os campos `<translation>` vazios:

```bat
90_GERAR_ROMFS_PARCIAL.bat
91_VALIDAR_ROUNDTRIP.bat
```

Resultado validado durante o desenvolvimento:

```text
281/281 scripts byte-idênticos ao original
```

O `common.arc` fica fora dessa comparação porque a build aplica deliberadamente o remapeamento local da fonte.

## Build parcial

```bat
90_GERAR_ROMFS_PARCIAL.bat
```

Gera um RomFS de teste mesmo com a tradução incompleta. Linhas vazias usam o japonês original como fallback.

Esse fluxo foi testado in-game no Azahar com uma tradução real inserida no XML e exibida corretamente dentro de Island Days.

## Build final

Quando todos os 15.783 campos estiverem preenchidos:

```bat
03_VALIDAR_TRADUCAO_FINAL.bat
04_GERAR_ROMFS_FINAL.bat
```

Saída:

```text
SCRIPT\OUTPUT\
├── BUILD_REPORT.json
└── romfs\
    ├── Layout\
    │   └── common.arc
    └── Script\
        └── script_j\
            └── ... 281 scripts reconstruídos ...
```

A pipeline nunca modifica o RomFS colocado em `INPUT`.

## Fonte e codec

O renderer de Island Days não exibe o texto latino simplesmente gravando ASCII cru no script.

A pipeline utiliza o método validado no projeto PT-BR:

```text
texto latino visível
        ↓
codepoints Shift_JIS doadores
        ↓
CMAP da BCFNT remapeado localmente
        ↓
glifo latino correto no jogo
```

São utilizados **141 remaps**. A fonte original não é distribuída: `common.arc` é reconstruído localmente a partir do arquivo fornecido pelo próprio usuário.

## Choices dinâmicas

A pipeline traduz apenas choices armazenadas em `Script/script_j`.

Existem também **60 choices dinâmicas no ExeFS** do jogo. Elas fazem parte do patch PT-BR completo, mas **não** desta ferramenta de diálogos.

## Autoteste

```bat
99_AUTOTESTE_CORE.bat
```

Valida o plano de codec e os módulos Python da pipeline.

## Créditos

**SUZU / tsubaki-0x** — tradução PT-BR, pesquisa, pipeline, testes e validação final.  
**OpenAI / Google Gemini** — apoio durante tradução, análise, debugging, scripts e documentação.  
**0verflow** — desenvolvimento de Island Days e propriedade intelectual original.

## Aviso legal

Projeto independente de fã, sem vínculo oficial com **0verflow**, Nintendo ou outros detentores dos direitos.

O repositório não fornece o jogo, RomFS, executável, fonte ou assets originais. A pipeline exige que o usuário forneça sua própria cópia legal e extraída de Island Days.
