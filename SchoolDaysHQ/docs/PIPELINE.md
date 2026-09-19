# Pipeline de tradução — School Days HQ / Shiny Days

Esta documentação cobre a pipeline de **diálogos e escolhas** usada no projeto.

- **School Days HQ:** baseline validado em v1.02.
- **Shiny Days:** baseline técnico usado no desenvolvimento: versão com o patch oficial JAST **1.01e** aplicado.

## Visão geral

```text
ORIGINAL\Script\ENGLISH\<pastas numeradas>
        ↓
TOOLS\ors2xml_fixed_v6_dynamic_folders.py
        ↓
XML\ORIGINAL_EN\<n>.xml
        ↓
XML\PT_BR\<n>.xml
        ↓
TOOLS\xml2ors_fixed_v6_dynamic_multiline.py
        ↓
BUILD\Script
        ↓
TOOLS\gpk_repack_v7_school_shiny.py
        ↓
OUTPUT\Script.GPK
```

## 1. Preparar os originais

Extraia o `Script.GPK` da sua própria instalação e preserve a estrutura interna sob:

```text
ORIGINAL\Script\ENGLISH\
```

As subpastas precisam apenas ter nomes numéricos, por exemplo:

```text
01
02
03
04
```

ou:

```text
00
01
02
03
04
05
```

Não há mais uma quantidade/faixa fixa.

Para Shiny Days, aplique primeiro a correção oficial JAST 1.01e e só então use os GPKs resultantes como baseline.

## 2. ORS → XML

```bat
python ors2xml_fixed_v6_dynamic_folders.py
```

O script descobre automaticamente as pastas numéricas existentes e gera XMLs correspondentes em:

```text
XML\ORIGINAL_EN\
```

Cada `PrintText` recebe `PTxxxx`; cada `SetSELECT`, `SELxxxx`.

## 3. Tradução

Copie os XMLs para:

```text
XML\PT_BR\
```

Traduza somente:

- texto interno de `PrintText`;
- `sel1` e `sel2`;
- opcionalmente `name` em nomes genéricos, se deliberado.

Não altere IDs, nomes de `File`, contagem ou ordem.

## 4. XML → ORS

```bat
python xml2ors_fixed_v6_dynamic_multiline.py
```

O script pareia dinamicamente XMLs numerados com pastas numeradas. Uma quebra de linha real encontrada dentro de `PrintText` é normalizada para `\n` literal no ORS. TAB continua proibido porque separa campos.

A BUILD só substitui a anterior após pré-validação completa.

## 5. Repack de Script.GPK

Coloque o original em:

```text
ORIGINAL\Script_original.GPK
```

Execute:

```bat
python gpk_repack_v7_school_shiny.py
```

O repacker detecta automaticamente o PIDX. Variantes conhecidas incluem:

```text
School Days / ORIGINAL_82
82 EE 1D B3 57 E9 2C C2 2F 54 7B 10 4C 9A 75 49

Shiny Days / SHINY_F0
F0 D0 BC 05 54 AC 68 A9 F1 7C 8E 3D 64 0B F3 AA
```

Também há suporte à variante `ALT_56`, ausência de XOR e codecs zlib/raw-deflate/gzip quando detectáveis.

## 6. System.GPK / FONTDATA

Fluxo:

```text
ORIGINAL\System_original.GPK
SYSTEM\FONTDATA_ENG.DAT
        ↓
TOOLS\system_font_patch_v4_school_shiny.py
        ↓
OUTPUT\System.GPK
```

Esse patcher aceita alteração de tamanho do FONTDATA, reconstrói PIDX/offsets e valida que todos os demais recursos foram preservados byte a byte.

## 7. Teste

Instale somente GPKs derivados da mesma versão/base usada para extração.

Para comparar o arquivo produzido com o instalado:

```bat
certutil -hashfile "C:\CAMINHO\OUTPUT\Script.GPK" SHA256
certutil -hashfile "D:\JOGO\Packs\Script.GPK" SHA256
```

Faça o mesmo com `System.GPK` quando aplicável.
