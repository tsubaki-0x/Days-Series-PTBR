# Validação do Summer Days PT-BR Final Toolkit v1.0

O kit foi testado end-to-end usando a referência original confirmada do Summer Days / rUGP 5.7.

## Referência usada nos testes

```text
rUGP.rio
Tamanho: 20.050.818 bytes
SHA-256:
91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51
```

## Teste 1 — round-trip sem tradução

Fluxo executado:

```text
extract JSON
→ export 5 XMLs
→ validate XML
→ import XML
→ validate Stage 8C
→ repack
```

Resultado:

```text
16.078 unidades exportadas
5 XMLs gerados
validação XML: PASS
import XML -> JSON: PASS
validação Stage 8C: PASS
repack: PASS
```

Hash da saída no-op:

```text
91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51
```

A saída ficou **byte-idêntica** ao `rUGP.rio` original.

## Teste 2 — projeto PT-BR completo

Foi usado o projeto final já traduzido para testar a nova interface de cinco XMLs.

Fluxo:

```text
projeto JSON traduzido
→ export 5 XMLs
→ validate --require-complete
→ import XML -> JSON
→ validate Stage 8C
→ repack
```

Resultado:

```text
16.078 / 16.078 traduções presentes
validação XML completa: PASS
import XML -> JSON: PASS
validação Stage 8C: PASS
repack: PASS
```

Saída:

```text
Tamanho: 20.247.390 bytes
SHA-256:
5c304cc8bbf01583c1dfcffd80a0b7e6871839f88804710e3cdfbb610d3d4175
```

Esse hash é exatamente o mesmo do `rUGP.rio` PT-BR funcional já conhecido.

## Conclusão

A nova etapa `JSON -> 5 XMLs -> JSON` não altera metadados nem muda o resultado conhecido da Stage 8C. O fluxo final é reproduzível tanto em no-op quanto com as 16.078 traduções preenchidas.
