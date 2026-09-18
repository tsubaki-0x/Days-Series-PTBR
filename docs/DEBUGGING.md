# Debugging da pipeline

Regra principal:

```text
não remover uma validação apenas para fazer a BUILD passar
```

Isole sempre a camada:

```text
XML → ORS → BUILD → GPK → arquivo instalado → jogo
```

## Pastas/XMLs numerados

Os scripts atuais não exigem mais `00..05`.

Erros do tipo:

```text
XML PT-BR correspondente ausente
Pasta original correspondente ausente
```

significam que existe um XML numerado sem pasta numerada equivalente ou o contrário.

## Multiline em PrintText

Uma quebra de linha real dentro de `PrintText` é convertida para `\n` literal pelo `xml2ors_fixed_v6_dynamic_multiline.py`.

TAB ainda é erro porque é separador estrutural do ORS.

## PIDX / XOR

Se aparecer:

```text
Não foi possível decodificar o PIDX
```

use:

```bat
python find_shiny_xor_key.py "<PASTA_JOGO>" "<GPK>"
```

O scanner é somente leitura e procura chaves XOR repetitivas de 16 bytes em módulos do jogo.

Para o Shiny Days usado no projeto, foi validada:

```text
F0 D0 BC 05 54 AC 68 A9 F1 7C 8E 3D 64 0B F3 AA
```

## Repack

`gpk_repack_v7_school_shiny.py` cria arquivo temporário, valida o GPK gerado e só então substitui a saída.

Verifique:

- contagem e ordem das entradas;
- nomes internos;
- codec/proteção do PIDX;
- conteúdo lógico DFLT;
- preservação raw;
- prefixo/stub.

## System / FONTDATA

O patcher novo não exige tamanho fixo. Se o FONTDATA crescer, offsets posteriores e PIDX são reconstruídos.

A pós-validação exige:

- FONTDATA extraído == arquivo usado;
- proteção/codec do PIDX preservados;
- todos os demais recursos byte a byte idênticos.

## Versões do jogo

### School Days HQ

Use a base v1.02.

### Shiny Days

Use a base após aplicar o patch oficial JAST 1.01e. Misturar GPKs de antes/depois do patch invalida o baseline.

O patch 1.01e não corrige o problema de save segundo as notas fornecidas pela JAST; use permissões adequadas na pasta ou execute como Administrador quando necessário.

## Hash

```bat
certutil -hashfile "C:\CAMINHO\Script.GPK" SHA256
certutil -hashfile "D:\JOGO\Packs\Script.GPK" SHA256
```

## Método recomendado

```text
1 alteração
1 BUILD
1 repack
1 teste
```
