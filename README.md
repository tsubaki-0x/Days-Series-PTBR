<img width="4805" height="2480" alt="OVERFLOWDAYS" src="https://github.com/user-attachments/assets/b6c2e1b5-2dd3-4e3c-bc19-e6777402ed38" />
<p align="center">
  <sub>
    Arte comissionada da ilustradora <b>Chokito</b>.<br>
    Para contato e comissões: Discord <code>chokitokita</code>
  </sub>
</p>

# Days Series — Traduções PT-BR

Projeto independente de tradução para **português brasileiro** de títulos da série *Days* da 0verflow.

Este repositório funciona como um hub único para as traduções mantidas por **SUZU / tsubaki-0x**, reunindo informações, arquivos e referências de cada projeto em um só lugar.

## Projetos

| Jogo | Status | Base compatível |
|---|---|---|
| [School Days HQ](./SchoolDaysHQ/) | Tradução PT-BR concluída | JAST USA **v1.02** |
| [Shiny Days](./ShinyDays/) | Tradução PT-BR concluída | **1.01e ver2**, com patch oficial da JAST aplicado |
| [Cross Days](./CrossDays/) | Tradução PT-BR concluída | **v1.00b** |
| [Summer Days](./SummerDays/) | Tradução PT-BR concluída | Japonês / **rUGP 5.7** |
| [Island Days](./IslandDays/) | Tradução PT-BR concluída | **Nintendo 3DS** |

---

## School Days HQ

Tradução brasileira completa dos diálogos e escolhas de **School Days HQ**.

**Versão compatível:** JAST USA **v1.02**.

O jogo deve estar instalado e atualizado para a versão correta antes da aplicação do patch. Esta tradução não é compatível com outras edições sem confirmação específica.

Pacote recomendado:

```text
SchoolDaysHQ_PTBR_v1.0.zip
```

---

## Shiny Days

Tradução brasileira completa de **Shiny Days**.

**Versão compatível:** **1.01e ver2**, com o patch oficial da JAST aplicado.

A tradução está completa. Existem pequenos problemas visuais conhecidos em algumas telas da interface, como Save/Load e Opções, mas eles não impedem a jogatina.

Pacote recomendado:

```text
ShinyDays_PTBR_v1.0_1.01e-ver2.zip
```

---

## Cross Days

Tradução brasileira completa do **script e dos diálogos de Cross Days**.

**Versão compatível:** **Cross Days v1.00b**.

O patch PT-BR foi construído sobre a base de localização preparada originalmente por **JNC / Juan Ochoa**. O trabalho de **SUZU / tsubaki-0x** nesta versão foi a tradução integral do script e dos diálogos para português brasileiro.

A interface e os demais arquivos utilizados como base para tornar a localização possível pertencem ao trabalho original da **JNC**, que deve receber o devido crédito por essa estrutura.

Pacote:

```text
CrossDays_PTBR_v1.0.zip
```

---

## Summer Days

Tradução brasileira completa de **Summer Days** para a edição japonesa baseada em **rUGP 5.7**.

Pacote:

```text
SummerDays_PTBR_v1.0_rUGP5.7.zip
IslandDays_PTBR_v1.0_3DS.zip
```

A página do projeto explica:

- como instalar o patch dentro de `EXE\`;
- quais arquivos precisam de backup;
- hashes dos principais arquivos localizados;
- como usar a pipeline final de tradução;
- fluxo `rUGP.rio → JSON → 5 XMLs → JSON → Stage 8C → rUGP.rio`.

A documentação de engenharia reversa completa foi concentrada no **Days ModToolkit**.

---

## Island Days

Tradução brasileira completa de **Island Days** para **Nintendo 3DS**.

Pacote:

```text
IslandDays_PTBR_v1.0_3DS.zip
```

A página do projeto explica:

- instalação no Luma3DS e no Azahar;
- escopo do patch completo;
- Title ID validado `0004000000120800`;
- pipeline pública de **diálogos/script**;
- edição dos 281 XMLs;
- limites de largura, 3 linhas, 136 bytes e choices de 22 caracteres;
- round-trip validado de 281/281 scripts;
- geração de RomFS parcial e final.

A pipeline pública de Island Days é focada em **diálogos e choices estáticas do script**. Interface, batalha, tips, nameplates, choices dinâmicas do ExeFS e `code.ips` pertencem ao patch completo e não são gerados por essa ferramenta.


## Downloads

Os pacotes finais são destinados à seção **Releases** do repositório, evitando a distribuição de builds pelo histórico Git.

Padrão de nomes:

```text
SchoolDaysHQ_PTBR_v1.0.zip
ShinyDays_PTBR_v1.0_1.01e-ver2.zip
CrossDays_PTBR_v1.0.zip
SummerDays_PTBR_v1.0_rUGP5.7.zip
```

## Aviso

Este projeto **não distribui os jogos completos**. É necessário possuir uma cópia legal de cada título e utilizar a versão compatível indicada antes de aplicar a respectiva tradução.

Os patches são projetos independentes de fã e não possuem vínculo oficial com 0verflow, JAST USA ou outros detentores dos direitos.

## Origem das ferramentas

Para **School Days HQ** e **Shiny Days**, parte da base técnica deriva de:

**21-ko — School-Days-Translation-Tools**  
https://github.com/21-ko/School-Days-Translation-Tools

O projeto original é licenciado sob Apache License 2.0.

Para **Cross Days**, a base utilizada deriva do trabalho de:

**JNC / Juan Ochoa — Cross Days Script Tool**

Vídeo do projeto:  
https://www.youtube.com/watch?v=KFDCPHjTN7I

Pacote original:  
https://www.mediafire.com/file/s84yh4sqkns35ss/CrossDays+Script+Tool+Complete+Package.zip

Para **Summer Days**, a pipeline Stage 8/Stage 8C foi desenvolvida especificamente para a edição japonesa **rUGP 5.7**. Os arquivos públicos da pipeline ficam diretamente na própria página de projeto.

Para **Island Days**, a pipeline pública foi desenvolvida especificamente para o corpus `Script/script_j` da versão Nintendo 3DS validada neste projeto. Ela cobre extração para XML, validação, round-trip e reconstrução do RomFS de diálogos.

## Uso de IA

Ferramentas de IA foram utilizadas como apoio em tradução, revisão, análise, debugging, criação de scripts e documentação. As decisões finais e os testes no jogo foram realizados pelo responsável pelo projeto.

## Créditos

**SUZU / tsubaki-0x** — tradução PT-BR, organização dos projetos, testes e validação final.  
**JNC / Juan Ochoa** — base original de localização utilizada pelo projeto Cross Days.  
**21-ko** — ferramentas originais que serviram de base para parte dos projetos School Days HQ e Shiny Days.  
**Google Gemini / OpenAI** — apoio durante tradução, análise e desenvolvimento.  
**0verflow** — criadora dos jogos e detentora dos respectivos materiais originais.

## Direitos autorais

Projeto independente de fã, sem vínculo oficial com 0verflow, JAST USA ou outros detentores dos direitos.

A licença do repositório cobre apenas o código, documentação e materiais próprios ou derivados conforme indicado. Ela não concede direitos sobre os jogos, executáveis, assets ou demais conteúdos proprietários de terceiros.
