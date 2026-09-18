# Notas técnicas sobre o formato GPK

Estas notas registram o que foi confirmado durante o desenvolvimento da pipeline para **School Days HQ** e **Shiny Days**.

## Footer / PIDX

Os arquivos analisados terminam com:

```text
STKFile0PIDX
<uint32 tamanho do PIDX protegido>
STKFile0PACKFILE
```

Após remover a transformação XOR apropriada, o layout observado é:

```text
uint32 tamanho do índice descompactado
stream comprimida do índice
```

## Chaves XOR confirmadas

### School Days HQ

```text
82 EE 1D B3 57 E9 2C C2 2F 54 7B 10 4C 9A 75 49
```

### Shiny Days

Chave encontrada e validada contra o PIDX do `Script.GPK` usado no projeto:

```text
F0 D0 BC 05 54 AC 68 A9 F1 7C 8E 3D 64 0B F3 AA
```

No executável analisado ela foi encontrada literalmente em `SHINYDAYS.exe`; depois do XOR o PIDX apresentou cabeçalho zlib válido `78 DA`.

### Variante adicional observada

```text
56 7C 1B 90 B6 FE 3F DB B6 06 79 EA CC 11 A0 4F
```

O toolchain trata as variantes por autodetecção, não pela escolha manual de jogo.

## Entrada PIDX

Estrutura observada:

```text
uint16  name_len
UTF-16LE name
6 bytes unknown
uint32  offset
uint32  size
4 bytes flags
uint32  uncompressed_size
uint8   header_len
header_len bytes header
```

O stream armazenado logicamente é:

```text
header do PIDX + payload físico do GPK
```

Quando `flags == DFLT`, o toolchain tenta os codecs suportados e valida o tamanho descompactado.

## Repack

`gpk_repack_v7_school_shiny.py`:

- preserva prefixo/stub;
- preserva nomes, ordem e campos desconhecidos;
- reutiliza streams originais quando o conteúdo lógico não mudou;
- recomprime apenas entradas alteradas;
- preserva o codec detectado por entrada;
- reconstrói o PIDX usando a mesma proteção/codec detectados no original;
- executa pós-validação antes de substituir a saída anterior.

## System.GPK / FONTDATA

`system_font_patch_v4_school_shiny.py` pode substituir `FONTDATA_ENG.DAT` mesmo quando o tamanho muda.

Nesse caso:

1. o payload do FONTDATA é substituído;
2. offsets posteriores são deslocados;
3. o PIDX é reconstruído;
4. a proteção XOR e o codec do PIDX original são preservados;
5. todos os outros recursos são comparados byte a byte;
6. o FONTDATA é extraído logicamente do GPK gerado e comparado com a entrada usada.

## Escopo

Estas notas são empíricas e cobrem apenas as variantes efetivamente necessárias ao projeto. Não pretendem constituir uma especificação universal do formato STK/GPK.
