# Summer Days — Tradução PT-BR

Projeto brasileiro não oficial de localização de **Summer Days** para PC, desenvolvido por **SUZU / tsubaki-0x**.

Esta página descreve o fluxo técnico final do projeto. Summer Days usa uma arquitetura diferente de School Days HQ/Shiny Days: o alvo confirmado é a edição japonesa baseada em **rUGP 5.7**, com script em 'rUGP.rio' e assets em contêineres CRio sob 'rUGP.rio.Op'.

## Status

- Base confirmada: **Summer Days japonês / rUGP 5.7**
- Script: **16.078 / 16.078 unidades traduzidas**
- Cenas: **1.095**
- Ocorrências de texto: **21.614**
- Unidades compartilhadas: **1.546**
- Interface de tradução: **5 XMLs**
- Repack do script: **Stage 8C validada**
- Escolhas visíveis: **PNG / 'SEL'**
- Acentos PT-BR: **CP932 + EUDC**
- Pipeline de assets CRio: **validada em round-trip e em jogo**
- Estado do projeto: **pipeline final funcional; empacotamento/revisão final do patch em andamento**

## Compatibilidade e referência

A Stage 8C foi validada contra o seguinte 'rUGP.rio':

~~~text
Arquivo: EXE\rUGP.rio
Tamanho: 20.050.818 bytes
SHA-256:
91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51
~~~

Não misture builds diferentes. O fluxo de script valida a referência antes de reconstruir o arquivo.

## Arquitetura do jogo

A investigação separou dois alvos que precisam continuar independentes:

~~~text
EXE\rUGP.rio
└─ script/lógica compilada
   └─ main.rsx / CrUAVMScript
      └─ bytecode + string pool

EXE\rUGP.rio.Op\
└─ contêineres CRio de assets
   ├─ DATA.Op\SEL
   ├─ DATA.Op\TITLE
   ├─ COMMON
   ├─ áudio
   ├─ vídeo
   └─ demais recursos
~~~

O executável real da engine é 'rUGP.exe'. O launcher 'SummerDays.exe' pode alterar o modo de inicialização.

## Descoberta do script correto

No início foram examinados arquivos em 'DATA.Op' que pareciam conter texto. Alguns eram apenas logs/listas auxiliares e não o roteiro.

Dentro de 'rUGP.rio' foram encontrados milhares de objetos '.rsh', '.rsx' e '.rns'. Os stubs '.rsh' e 'main.rns' não continham o diálogo principal. O alvo real foi:

~~~text
main.rsx / CrUAVMScript
~~~

A regra usada foi selecionar o maior 'CrUAVMScript' estruturalmente válido.

Estrutura confirmada do 'rUGP.rio' usado na Stage 8C:

~~~text
Root class: CrelicUnitedGameProject
Schema: 4
Roots: 14
Objetos: 4.406
Fim da tabela de objetos: 113.385 (0x1BAE9)
Primeiro payload: 113.469 (0x1BB3D)
~~~

## String pool de 'main.rsx'

O 'main.rsx' possui:

~~~text
código VM
uint32 com tamanho do pool
string pool CP932 terminado em NUL
tabelas posteriores
~~~

Dados canônicos:

~~~text
Pool start: 0xD2EE13
Pool size: 2.611.414 bytes
Entradas: 87.688
Entradas contendo japonês: 17.420
Encoding: CP932 / Shift-JIS compatível
Terminador: 00
Quebra interna: 0A
~~~

Cada entrada extraída mantém índice, offsets, bytes originais, texto CP932, hash/ID estável e referências reconhecidas. A extração exige round-trip exato:

~~~text
raw → decode CP932 → encode CP932 → mesmos bytes
~~~

## Referências de string '0x14'

A VM usa um opcode '0x14' seguido de um offset compacto para apontar para strings do pool.

Regra confirmada:

~~~text
offset < 0x8000
    → uint16 LE
    → operando de 2 bytes

offset >= 0x8000
    → dois uint16
    → operando de 4 bytes
~~~

Essa fronteira é crítica: o texto pode crescer ou diminuir, mas o repack não pode deixar uma referência originalmente curta atravessar para a forma longa ou vice-versa, porque isso alteraria o tamanho do bytecode.

## Macro de mensagem

A atribuição de mensagem reconhecida na VM segue:

~~~text
50 45 B5 54
14 <string>
34 10 <slot ULEB128>
B0
~~~

Na fase exploratória foram reconhecidas **22.310 macros de mensagem**, que depois foram consolidadas em ocorrências e unidades únicas.

## Organização em cenas

Os próprios caminhos XML existentes no pool foram usados como marcadores de cena. O processo final:

1. localizar strings de caminho XML;
2. localizar as referências '0x14' para esses marcadores no bytecode;
3. ordenar âncoras por offset de código;
4. associar cada ocorrência de texto à cena apropriada;
5. consolidar ocorrências que apontam para o mesmo 'pool_index'.

Resultado final:

~~~text
1.095 arquivos de cena
21.614 ocorrências de texto
16.078 unidades únicas
1.546 unidades compartilhadas
~~~

Uma mesma entrada do pool pode aparecer em várias cenas; ela é traduzida apenas uma vez por 'pool_index'.

## Vozes e contexto

O projeto também reconstruiu os vínculos entre eventos de voz e mensagens. O conjunto final contém:

~~~text
23.969 eventos de voz
20.474 eventos vinculados a texto
0 ambiguidades
3.490 eventos de voz sem texto associado
5 nomes de voz não numéricos
~~~

Para nomes de voz numéricos, a relação confirmada foi:

~~~text
voice stem = N
assignment slot esperado = 2*N + 4
~~~

Quando havia mais de uma atribuição válida no mesmo slot, era escolhida a atribuição anterior mais próxima do evento de voz.

Importante: 'chrN' é principalmente um **canal de render/lip-sync**, não um ID universal de personagem. O contexto de voz serve como ajuda à tradução, não como campo a ser editado.

## Stage 8 — projeto de tradução

A Stage 8 gera:

~~~text
CENAS/
├─ 01/
├─ 02/
├─ 03/
└─ 04/

TEXTOS_COMPARTILHADOS.json
ESCOLHAS_E_ROTAS.json
PERSONAGENS_E_CANAIS.json
INDICE_CENAS.json
TODOS_TEXTOS.tsv
RELATORIO_EXTRACAO.json
LEIA-ME_PROJETO.txt
~~~

Cada unidade traduzível preserva, entre outros:

~~~text
id
pool_index
original
translation
original_byte_length
global_occurrence_count
occurrences
~~~

A regra é simples: **somente 'translation' pode ser alterado**.

## Interface final em XML

Para tornar o projeto traduzível sem editar 1.095 JSONs manualmente, a Stage 8 exporta cinco XMLs:

~~~text
CENAS_01.xml
CENAS_02.xml
CENAS_03.xml
CENAS_04.xml
TEXTOS_COMPARTILHADOS.xml
~~~

Distribuição:

~~~text
14.532 unidades locais nos quatro CENAS_XX.xml
1.546 unidades compartilhadas
16.078 total
~~~

O XML mantém contexto de ocorrências, vozes, speaker/contexto e slots, mas o único campo editável é:

~~~xml
<translation>...</translation>
~~~

Exemplo:

~~~xml
<entry id="POOL_00538" pool_index="538" max_bytes="12">
  <original>うぅ～ん……</original>
  <translation>Uuuh...</translation>
  <occurrences>...</occurrences>
</entry>
~~~

## Fluxo final de tradução

~~~text
rUGP.rio ORIGINAL
        │
        ▼
00_VERIFICAR_ORIGINAL.bat
        │
        ▼
01_EXTRAIR_JSONS.bat
        │
        ├─ 1.095 JSONs de cenas
        ├─ TEXTOS_COMPARTILHADOS.json
        ├─ ESCOLHAS_E_ROTAS.json
        └─ PERSONAGENS_E_CANAIS.json
        │
        ▼
02_GERAR_XMLS_PARA_TRADUCAO.bat
        │
        ├─ CENAS_01.xml
        ├─ CENAS_02.xml
        ├─ CENAS_03.xml
        ├─ CENAS_04.xml
        └─ TEXTOS_COMPARTILHADOS.xml
        │
        ▼
TRADUZIR SOMENTE <translation>
        │
        ▼
03_VALIDAR_XMLS_FINAL.bat
        │
        ▼
04_IMPORTAR_XMLS_PARA_JSONS.bat
        │
        ▼
05_VALIDAR_PROJETO_STAGE8C.bat
        │
        ▼
06_REPACK_RUGP_RIO.bat
        │
        ▼
SAIDA\rUGP.rio
        │
        ▼
07_INSTALAR_NO_JOGO.bat
~~~

Scripts auxiliares:

- '90_CONFERIR_XMLS_PARCIAL.bat' — valida durante a tradução sem exigir 100% preenchido;
- '91_REGERAR_XMLS_DO_ZERO.bat' — recria os XMLs a partir dos JSONs;
- '99_AUTOTESTE_CORE.bat' — executa autotestes end-to-end do núcleo Stage 8C;
- '08_RESTAURAR_BACKUP.bat' — restaura o backup instalado.

## Regras de tradução

- editar somente '<translation>';
- preservar '<original>', IDs, 'pool_index', atributos, cenas, slots, vozes e metadados;
- XML em UTF-8;
- não inserir NUL;
- preservar nomes próprios;
- usar o contexto de speaker/voz apenas como auxílio;
- 'max_bytes' é informativo na Stage 8C;
- traduções maiores que a string original são permitidas;
- o validador avisa sobre mais de duas linhas, mas isso é warning, não erro;
- a saída final ainda precisa ser representável em CP932 ou no perfil EUDC PT-BR.

O projeto final possui:

~~~text
16.078 / 16.078 traduzidas
8.489 traduções maiores que o original
0 erros
~~~

## Encoding PT-BR: CP932 + EUDC

A engine continua usando strings CP932. Para os caracteres portugueses ausentes no CP932 comum foi criado o perfil:

~~~text
cp932_ptbr_pua_v1
~~~

Caracteres extras:

~~~text
á à â ã é ê í ó ô õ ú ü ç
Á À Â Ã É Ê Í Ó Ô Õ Ú Ü Ç
ª º
~~~

Total: **28 glifos**.

Mapeamento:

~~~text
bytes privados CP932: F040 .. F05B
PUA Unicode:          E000 .. E01B
~~~

Fluxo:

~~~text
texto PT-BR
→ encoder troca caractere extra pelo par F0xx
→ CP932 do Windows decodifica para PUA Exxx
→ fonte EUDC fornece o glifo português
~~~

Qualquer caractere fora do CP932 normal ou do perfil suportado é rejeitado antes do repack.

## Fonte PT-BR

Fonte final validada:

~~~text
dialog_ptbr_solid.rfr
Tamanho: 1.580.597 bytes
SHA-256:
cccc0bb4177c3b7c44f7cf622cb34e5327afd990e1cda30b99ff1f1423fb59a3
~~~

Para distribuição prática, a pasta de fonte da instalação deve ser preservada/copiada de forma compatível:

~~~text
EXE\rUGP.rio.Op\_rUGPInstallFont.Op\
~~~

## Stage 8C — repack de tamanho variável

O problema central do repack era que mudar o tamanho de uma string desloca todas as strings posteriores. Isso invalida as referências '0x14' antigas.

A Stage 8C resolve isso reconstruindo o pool inteiro:

1. constrói um novo string pool;
2. cria o mapa 'old_offset → new_offset';
3. realoca todas as referências '0x14' reconhecidas;
4. preserva a largura de cada operando;
5. atualiza o tamanho do pool;
6. desloca tabelas posteriores;
7. atualiza o tamanho serializado de 'main.rsx';
8. reconstrói a região duplicada no fim do arquivo;
9. reabre e valida o resultado;
10. confere hash em disco.

### Fronteira '0x8000'

A Stage 8C preserva a geometria da região curta/longa.

Quando necessário, adiciona um **filler invisível e não referenciado** antes da região longa para manter a primeira referência longa acima da fronteira.

No repack final:

~~~text
first long pool_index: 1397
first long old offset: 32814
short region before filler: 31892
filler: 922 bytes
first long new offset: 32814
~~~

Há também suporte a **suffix pooling** quando necessário: uma string pode compartilhar o sufixo exato de outra string maior, reaproveitando o mesmo NUL final. No repack final completo isso não foi necessário.

### Falsos '0x14'

O scanner final é não sobreposto: ao reconhecer um opcode '0x14' válido, consome o opcode e o operando completo antes de continuar. Isso evita interpretar o byte '0x14' dentro de um operando como um novo opcode.

### Região final duplicada

Depois do payload principal existe uma grande região que replica uma região anterior, com **38 diferenças intencionais**.

A Stage 8C deriva um blueprint da cópia existente, reconstrói a região primária com o novo pool, recria a cópia no novo tamanho e reaplica as 38 diferenças.

Por isso:

~~~text
file_delta = 2 * pool_delta
~~~

## Resultado final do repack do script

~~~text
Original:
20.050.818 bytes
SHA-256 91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51

PT-BR:
20.247.390 bytes
SHA-256 5c304cc8bbf01583c1dfcffd80a0b7e6871839f88804710e3cdfbb610d3d4175
~~~

Pool:

~~~text
old_pool_size: 2.611.414
new_pool_size: 2.709.700
pool_delta: +98.286
~~~

Referências:

~~~text
refs 0x14 reconhecidas: 499.476
refs realocadas: 156.675
entrada conhecida sem referência: pool_index 1692
~~~

O código VM permaneceu com o mesmo tamanho e início. O relatório final registra:

~~~text
all_checks_pass = true
~~~

## Validações Stage 8C

O repack verifica, entre outros:

- fonte original não alterada;
- tamanho final coerente com '2 * pool_delta';
- code size e code start inalterados;
- pool start inalterado;
- pool size atualizado;
- todas as traduções decodificáveis;
- round-trip CP932/EUDC;
- todas as referências reconhecidas realocadas;
- largura dos operandos compactos preservada;
- imports/exports/labels preservados;
- pool principal e duplicado idênticos;
- 38 diferenças intencionais preservadas;
- tamanho serializado de 'main.rsx' atualizado;
- no-op byte-idêntico;
- hash em disco igual ao calculado em memória.

Autotestes explícitos:

~~~text
1. projeto vazio → round-trip byte-idêntico
2. encurtamento cedo → filler antes de 0x8000
3. tradução maior → repack válido com pool maior
~~~

## Escolhas e rotas

A análise do script separou duas coisas:

~~~text
AddSelecter        → rótulos internos de rota
AddSelecterPicture → escolhas/UI visíveis por imagem
~~~

Resultados:

~~~text
AddSelecter:
1.532 calls
60 grupos

AddSelecterPicture:
166 calls
25 grupos
~~~

Conclusão: **as opções visíveis ao jogador são PNGs**.

Os rótulos internos como 'r01a00', 'r01a01' e similares não devem ser traduzidos como diálogo.

## 'SEL'

As escolhas visíveis ficam em:

~~~text
EXE\rUGP.rio.Op\DATA.Op\SEL
~~~

Estrutura conhecida:

~~~text
2.801 objetos
35 objetos-pasta
2.766 PNGs
~~~

Hash original:

~~~text
8ecbcb009b9a9ed8420d1acba83fcd7e2844d3586fc2d2cee8bbf57ca2bb0643
~~~

Hash do 'SEL' PT-BR funcional:

~~~text
eca072c1e9273dfa112892ad53f8deba976ee47679a9de7ac3914ae85b396b7e
~~~

O desenvolvimento do 'SEL' mostrou que não basta trocar payloads: offsets e tamanhos serializados precisam ser recalculados. Essa descoberta foi a base prática para o repacker CRio universal.

## Assets / CRio

A pipeline de assets é separada do script:

~~~text
CRio ORIGINAL
→ extract
→ editar TREE/workspace
→ validate contra o MESMO ORIGINAL
→ repack
→ testar no jogo
~~~

A referência usada em 'validate'/'repack' deve ser o mesmo arquivo original usado na extração. Um CRio já modificado como referência gera 'reference hash mismatch' por design.

A ferramenta validada reconhece PNG, OGG, RIFF/WAV, WMV/ASF, BMP, DDS, JPEG, ZIP, CRio aninhado, folders/classes e arquivos externos 'LOOSE'.

Estado final da alpha2 sobre toda a árvore 'EXE\rUGP.rio.Op':

~~~text
73 contêineres CRio
137.741 objetos
27 arquivos externos não-CRio
0 erros de scan
0 contêineres sem suporte de repack
73/73 round-trips aprovados
0 falhas
~~~

Distribuição:

| Tipo | Quantidade |
|---|---:|
| PNG | 85.192 |
| OGG | 29.784 |
| FOLDER | 20.698 |
| WMV/ASF | 2.055 |
| RIFF/WAV | 8 |
| CSinpleText | 1 |
| CCursor | 1 |
| CIcon | 1 |
| UNKNOWN | 1 |
| **Total** | **137.741** |

O 'UNKNOWN' conhecido é um cursor cuja classe é reutilizada; não representa falha de parse.

O round-trip integral foi instalado em uma cópia do jogo e passou no teste real da engine. Depois, 'TITLE' foi modificado, repackado isoladamente e também funcionou em jogo.

## Regras atuais do CRio

Permitido:

- substituir payload mantendo tipo;
- alterar tamanho em bytes;
- recalcular offsets/tamanhos;
- preservar a árvore e metadados da referência.

Não suportado atualmente:

- adicionar objeto;
- remover objeto;
- renomear objeto;
- reordenar objeto;
- trocar a árvore;
- trocar tipo por padrão;
- mudar resolução de PNG por padrão.

Compatibilidade estrutural do contêiner não significa que a engine aceitará qualquer codec ou encode de áudio/vídeo. Mídia modificada continua exigindo teste em jogo.

## Instalação e teste

O instalador Stage 8C cria backup do script antes da primeira instalação.

Backup esperado:

~~~text
EXE\rUGP.pre_stage8c.rio
~~~

Em testes, o launcher foi visto iniciando a engine em **Safe Mode**, desativando música, vozes e efeitos. Abrir diretamente:

~~~text
EXE\rUGP.exe
~~~

ou desativar Safe Mode restaurou o áudio.

Por causa do CP932/Shift-JIS, Locale Emulator ou locale japonês pode ser necessário em algumas instalações.

## Arquivos funcionais do patch

O estado funcional conhecido depende de três áreas:

~~~text
EXE\rUGP.rio
EXE\rUGP.rio.Op\DATA.Op\SEL
EXE\rUGP.rio.Op\_rUGPInstallFont.Op\
~~~

Função:

~~~text
rUGP.rio                  → diálogos/script PT-BR
SEL                       → escolhas visíveis PT-BR
_rUGPInstallFont.Op       → acentos/glifos PT-BR
~~~

## Integração com o Days ModToolkit

A engenharia reversa CRio foi incorporada ao **Days ModToolkit** como backend separado do GPK.

Arquitetura:

~~~text
School Days HQ / Shiny Days → GPK/STACK
Summer Days                 → CRio
~~~

O fluxo Summer Days possui workspace visível e metadados técnicos separados em '.crio'. A referência original continua sendo a autoridade.

A integração do **script Stage 8C** é outra camada e não deve ser confundida com o backend CRio genérico; o repacker CRio não substitui a Stage 8C para editar 'rUGP.rio'.

Repositório do toolkit:

https://github.com/tsubaki-0x/Days-Modding-Toolkit

## Aviso legal

Este projeto não distribui o jogo completo, executáveis originais ou assets proprietários. É necessário possuir uma cópia legal e compatível de Summer Days.

Projeto independente de fã, sem vínculo oficial com 0verflow ou outros detentores dos direitos.

## Créditos

**SUZU / tsubaki-0x** — direção, tradução PT-BR, organização, testes e validação final.  
**Google Gemini / OpenAI** — apoio durante tradução, engenharia reversa, debugging, scripts e documentação.  
**0verflow** — desenvolvimento de Summer Days e propriedade intelectual original.
