<p align="center">
  <img src="https://github.com/user-attachments/assets/b6c2e1b5-2dd3-4e3c-bc19-e6777402ed38" alt="Days Series — Traduções PT-BR" width="100%" />
  <br>
  <sub>Arte comissionada da ilustradora <b>Chokito</b>.</sub>
</p>

# Days Series — Traduções PT-BR

Traduções independentes para **português brasileiro** dos títulos da série *Days* da 0verflow, mantidas por **SUZU / tsubaki-0x**.

Este repositório reúne em um só lugar a documentação, os arquivos e as referências técnicas de cada projeto.

## Projetos

| Jogo | Status | Base compatível |
|---|---|---|
| [School Days HQ](./SchoolDaysHQ/) | Tradução PT-BR concluída | JAST USA **v1.02** |
| [Shiny Days](./ShinyDays/) | Tradução PT-BR concluída | **1.01e ver2**, com patch oficial da JAST aplicado |
| [Cross Days](./CrossDays/) | Tradução PT-BR concluída | **v1.00b** |
| [Summer Days](./SummerDays/) | Tradução PT-BR concluída | Japonês / **rUGP 5.7** |
| [Island Days](./IslandDays/) | Tradução PT-BR concluída | **Nintendo 3DS** |

## Como usar

1. Tenha uma cópia legal do jogo na **versão exata** indicada na tabela acima.
2. Baixe o pacote correspondente na aba [**Releases**](../../releases).
3. Siga as instruções de instalação na página do projeto.

> [!IMPORTANT]
> Cada tradução é compatível apenas com a versão indicada. Edições diferentes não são suportadas sem confirmação específica.

## Downloads

Os pacotes finais são publicados na seção **Releases**, e não no histórico do Git.

| Jogo | Pacote |
|---|---|
| School Days HQ | `SchoolDaysHQ_PTBR_v1.0.zip` |
| Shiny Days | `ShinyDays_PTBR_v1.0_1.01e-ver2.zip` |
| Cross Days | `CrossDays_PTBR_v1.0.zip` |
| Summer Days | `SummerDays_PTBR_v1.0_rUGP5.7.zip` |
| Island Days | `IslandDays_PTBR_v1.0_3DS.zip` |

## Detalhes por projeto

<details>
<summary><b>School Days HQ</b></summary>

<br>

Tradução completa dos diálogos e escolhas.

- **Versão compatível:** JAST USA v1.02
- O jogo deve estar instalado e atualizado para essa versão antes da aplicação do patch.

</details>

<details>
<summary><b>Shiny Days</b></summary>

<br>

Tradução completa do jogo.

- **Versão compatível:** 1.01e ver2, com o patch oficial da JAST aplicado.
- **Problema conhecido:** pequenos defeitos visuais em algumas telas da interface (Save/Load e Opções). Não afetam a jogabilidade.

</details>

<details>
<summary><b>Cross Days</b></summary>

<br>

Tradução completa do script e dos diálogos.

- **Versão compatível:** v1.00b
- O patch foi construído sobre a base de localização preparada originalmente por **JNC / Juan Ochoa**. O trabalho de SUZU / tsubaki-0x nesta versão foi a tradução integral do script e dos diálogos para PT-BR.
- A interface e os demais arquivos que viabilizam a localização pertencem ao trabalho original da JNC, que recebe o devido crédito por essa estrutura.

</details>

<details>
<summary><b>Summer Days</b></summary>

<br>

Tradução completa para a edição japonesa baseada em **rUGP 5.7**.

A página do projeto documenta:

- instalação do patch dentro de `EXE\`;
- arquivos que exigem backup;
- hashes dos principais arquivos localizados;
- uso da pipeline final de tradução: `rUGP.rio → JSON → 5 XMLs → JSON → Stage 8C → rUGP.rio`.

A documentação completa de engenharia reversa está concentrada no **Days ModToolkit**.

</details>

<details>
<summary><b>Island Days</b></summary>

<br>

Tradução completa para **Nintendo 3DS**.

- **Title ID validado:** `0004000000120800`
- **Instalação:** Luma3DS e Azahar.
- **Pipeline pública:** extração, edição, validação e reconstrução de **diálogos e choices estáticas** do script.
  - 281 arquivos XML editáveis, com round-trip validado de 281/281 scripts;
  - limites de largura, 3 linhas, 136 bytes e choices de 22 caracteres;
  - geração de RomFS parcial e final.

Interface, batalha, tips, nameplates, choices dinâmicas do ExeFS e `code.ips` fazem parte do patch completo e **não** são gerados pela ferramenta pública.

</details>

## Origem das ferramentas

| Projeto | Base técnica |
|---|---|
| School Days HQ, Shiny Days | [21-ko / School-Days-Translation-Tools](https://github.com/21-ko/School-Days-Translation-Tools) (Apache License 2.0) |
| Cross Days | JNC / Juan Ochoa — Cross Days Script Tool ([vídeo](https://www.youtube.com/watch?v=KFDCPHjTN7I) · [pacote original](https://www.mediafire.com/file/s84yh4sqkns35ss/CrossDays+Script+Tool+Complete+Package.zip)) |
| Summer Days | Pipeline Stage 8/8C desenvolvida para a edição japonesa rUGP 5.7; arquivos públicos na página do projeto |
| Island Days | Pipeline desenvolvida para o corpus `Script/script_j` da versão 3DS validada; cobre extração para XML, validação, round-trip e reconstrução do RomFS de diálogos |

## Uso de IA

Ferramentas de IA foram utilizadas como apoio em tradução, revisão, análise, debugging, criação de scripts e documentação. As decisões finais e os testes no jogo foram realizados pelo responsável pelo projeto.

## Créditos

| Nome | Contribuição |
|---|---|
| **SUZU / tsubaki-0x** | Tradução PT-BR, organização dos projetos, testes e validação final |
| **JNC / Juan Ochoa** | Base original de localização do projeto Cross Days |
| **21-ko** | Ferramentas originais que serviram de base para School Days HQ e Shiny Days |
| **Chokito** | Arte comissionada do banner |
| **Google Gemini / OpenAI** | Apoio durante tradução, análise e desenvolvimento |
| **0verflow** | Criadora dos jogos e detentora dos materiais originais |

## Aviso legal

Este repositório **não distribui os jogos**. É necessário possuir uma cópia legal de cada título.

Os patches são projetos independentes de fã, sem vínculo oficial com a 0verflow, a JAST USA ou outros detentores de direitos.

A licença do repositório cobre apenas o código, a documentação e os materiais próprios ou derivados, conforme indicado. Ela não concede direitos sobre jogos, executáveis, assets ou outros conteúdos proprietários de terceiros.
