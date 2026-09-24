<img width="1672" height="941" alt="suzu" src="https://github.com/user-attachments/assets/81a83a2f-29df-4a55-addd-7fb3a44ab4b5" />

# Days Series — Traduções PT-BR

Projeto independente de tradução para **português brasileiro** de títulos da série *Days* da 0verflow.

Este repositório funciona como um hub único para as traduções mantidas por **SUZU / tsubaki-0x**, reunindo o estado, a compatibilidade, a instalação e a documentação técnica de cada projeto.

## Projetos

| Jogo | Status | Base compatível | Página |
|---|---|---|---|
| School Days HQ | Tradução PT-BR concluída | JAST USA **v1.02** | [Projeto](./SchoolDaysHQ/) |
| Shiny Days | Tradução PT-BR concluída | **1.01e ver2**, com patch oficial da JAST | [Projeto](./ShinyDays/) |
| Cross Days | Tradução PT-BR concluída | **v1.00b** | [Projeto](./CrossDays/) |
| Summer Days | Script PT-BR concluído e pipeline técnica validada; projeto em finalização | Japonês / **rUGP 5.7** | [Projeto](./SummerDays/) |

---

## School Days HQ

Tradução brasileira completa dos diálogos e escolhas de **School Days HQ**.

**Versão compatível:** JAST USA **v1.02**.

A pipeline trabalha com ORS/XML, repack de 'Script.GPK' e patch de fonte em 'System.GPK'.

Documentação completa: [SchoolDaysHQ/README.md](./SchoolDaysHQ/README.md).

---

## Shiny Days

Tradução brasileira completa de **Shiny Days**.

**Versão compatível:** **1.01e ver2**, com o patch oficial da JAST aplicado.

A tradução está completa. Existem pequenos problemas visuais conhecidos em algumas telas da interface, como Save/Load e Opções, mas eles não impedem a jogatina.

Documentação completa: [ShinyDays/README.md](./ShinyDays/README.md).

---

## Cross Days

Tradução brasileira completa do **script e dos diálogos de Cross Days**.

**Versão compatível:** **Cross Days v1.00b**.

O patch PT-BR foi construído sobre a base de localização preparada originalmente por **JNC / Juan Ochoa**. O trabalho de **SUZU / tsubaki-0x** nesta versão foi a tradução integral do script e dos diálogos para português brasileiro.

Documentação completa: [CrossDays/README.md](./CrossDays/README.md).

---

## Summer Days

O projeto de **Summer Days** exigiu uma pipeline própria porque a edição japonesa confirmada usa **rUGP 5.7 / CRio**, e não o mesmo formato GPK dos projetos School Days HQ e Shiny Days.

Estado consolidado:

- 'rUGP.rio' identificado como o contêiner do script principal;
- 'main.rsx / CrUAVMScript' identificado como o script efetivo;
- **16.078 unidades únicas de tradução** extraídas;
- **21.614 ocorrências de texto** organizadas em **1.095 cenas**;
- **1.546 unidades compartilhadas** entre cenas;
- interface de tradução final em **5 XMLs**;
- repack **Stage 8C** com strings de tamanho variável validado;
- **16.078 / 16.078** traduções presentes no projeto completo;
- escolhas visíveis tratadas como PNGs no contêiner 'SEL';
- suporte PT-BR por **CP932 + EUDC** para 28 glifos extras;
- pipeline CRio de assets validada com round-trip integral e repack real em jogo.

Fluxo final do script:

~~~text
rUGP.rio original
    ↓
extrair Stage 8 → JSONs de cenas
    ↓
gerar 5 XMLs de tradução
    ↓
traduzir somente <translation>
    ↓
validar XMLs
    ↓
importar XML → JSON
    ↓
validar Stage 8C
    ↓
reconstruir string pool + realocar refs 0x14
    ↓
rUGP.rio PT-BR
~~~

A tradução de assets usa um fluxo independente:

~~~text
CRio original em EXE\rUGP.rio.Op
    ↓
extract
    ↓
editar workspace
    ↓
validate contra o MESMO original
    ↓
repack
    ↓
teste no jogo
~~~

Toda a pipeline, as regras de encoding, a arquitetura Stage 8C, os hashes de referência, o fluxo 'SEL', as validações e os números canônicos estão documentados em:

**[SummerDays/README.md](./SummerDays/README.md)**

---

## Downloads

Os pacotes finais publicados são destinados à seção **Releases** do repositório, evitando a distribuição de builds grandes pelo histórico Git.

Padrão atual:

~~~text
SchoolDaysHQ_PTBR_v1.0.zip
ShinyDays_PTBR_v1.0_1.01e-ver2.zip
CrossDays_PTBR_v1.0.zip
~~~

O projeto Summer Days está documentado neste repositório enquanto o empacotamento/revisão final é concluído; este README não inventa um nome de release antes de ele existir.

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

Para **Summer Days**, a pipeline Stage 8/Stage 8C e a engenharia reversa CRio foram desenvolvidas especificamente para a edição japonesa **rUGP 5.7** e documentadas separadamente no projeto.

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
