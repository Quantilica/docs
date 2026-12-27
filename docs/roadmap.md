---
title: Roadmap do ecossistema Quantilica
description: Visão estratégica e roadmap da Quantilica — o que já foi entregue, o que está em andamento e o que segue como meta de cobertura e confiabilidade.
---

# Visão Estratégica e Roadmap

Visão estratégica do Ecossistema Quantilica para dados abertos brasileiros.

---

## Visão de Futuro

A Quantilica é um **ecossistema de dados aberto** — a camada de confiança entre o
analista e a instabilidade das fontes oficiais brasileiras. A direção de longo prazo se
apoia em três pilares:

- **Cobertura** — uma ferramenta resiliente por fonte pública relevante, todas sob os mesmos princípios.
- **Ativos analíticos prontos** — sair de "arquivos brutos" para Parquet tipado, com proveniência embarcada (o rodapé prova de qual versão do bruto veio cada arquivo).
- **Confiabilidade observável** — saúde das fontes monitorada e visível, para que quebras externas virem alertas, não surpresas.

---

## O que mudou em 2026

Resumo do que saiu do papel neste ano (o detalhe está no [changelog](changelog.md) e em cada repositório):

- **Cobertura:** o [registro público](https://index.quantilica.com/registry.json), do qual saem a navegação e as tabelas deste site, tem hoje **34 coletores**; os nove mais recentes são de dezembro (`aneel`, `camara`, `ibge-referencia`, `inpe`, `siconfi`, `anatel`, `ibge-microdados`, `pncp` e `ans`).
- **Lake Hive de Parquet:** 32 dos 34 coletores convertem o bruto em Parquet particionado, com proveniência no rodapé; `quantilica lake select|build|audit` monta e audita o lake ([norma](normas/lake.md)).
- **Páginas de dados por dataset:** cada coletor traz, no próprio repositório, uma página por dataset (ficha técnica, partições, dicionário de variáveis e esquema de referência), e o site as publica ao lado da página da fonte ([norma](normas/documentacao-dados.md)).
- **Convenção de identificadores:** o mesmo nome percorre catálogo, bruto, lake e página de dados, com protocolo de renomeação do bruto (`quantilica.renomeacoes`) ([norma](normas/identificadores.md)).
- **Motor SQL unificado:** `quantilica-sql` e `quantilica-pipelines` substituem `sidra-sql`, `bcb-sgs-sql` e os catálogos de pipelines, hoje arquivados.
- **CI em camadas:** Python 3.12, 3.13 e 3.14, piso das dependências, `pyright`, `zizmor` e atestação de build ([Publicação e Release](normas/publicacao.md)).

---

## Quick wins (DX)

Melhorias de baixo custo e alto impacto na experiência do desenvolvedor, fora da trilha das fases estratégicas:

- ✅ **Template de Projeto (Boilerplate)** — entregue: o [fetcher-template](https://github.com/Quantilica/fetcher-template) é um repositório público, usado com o `copier`, que gera um coletor com `hatchling`, `ruff`, `pytest`, `pyright` e `quantilica-core` pré-configurados, o `test.yml` que chama o workflow de testes compartilhado, o `publish.yml` com atestação de build e a estrutura `docs/datasets/` da documentação dos dados. O padrão de empacotamento e o processo de release estão em [Publicação e Release](normas/publicacao.md).

## Roadmap de Execução Detalhado

O desenvolvimento da Quantilica está estruturado em ciclos incrementais que definem a direção técnica e de produto do ecossistema. Legenda: ✅ entregue, ⏳ em andamento ou parcial, ⬜ ainda não iniciado.

### Fase 1: Confiança, Estabilidade e Qualidade
*Objetivo: Transformar a Quantilica na camada de confiança entre os usuários e a instabilidade das fontes oficiais.*

1.  **Sistema de Observabilidade Proativa (Health Checks)** *(parcial)*:
    *   ✅ `quantilica health`: sondas HTTP leves nas fontes que declaram um endereço de sonda no registro (tabela, JSON ou `--fail-fast`).
    *   ✅ Página pública de status em [quantilica.com/status](https://quantilica.com/status), com as execuções recentes e o frescor da coleta, e o [Status das fontes](status.md) deste site.
    *   ⬜ Verificações agendadas dos endpoints governamentais e alertas automáticos via GitHub Issues quando um fetcher falhar por mudança externa. Hoje só cinco fontes declaram a sonda do `quantilica health`.
2.  **Padronização Rigorosa de CI/CD** *(entregue para o padrão; a cobertura segue como meta)*:
    *   ✅ Matriz de testes em Python 3.12, 3.13 e 3.14 (workflow `test.yml` canônico, que chama o `python-tests.yml` compartilhado): a matriz completa roda na tag, no agendamento e no `workflow_dispatch`, e a reduzida (3.12 e 3.14) no push e no PR.
    *   ✅ Piso das dependências: o job `piso` roda a suíte com as dependências diretas nas menores versões que o `pyproject.toml` permite (`--resolution lowest-direct`), em cada versão do Python da matriz.
    *   ✅ Bloqueio de PRs que não atendam às regras do `ruff` (`ruff check` + `ruff format --check` no CI) e verificação de tipos com `pyright` (informativo ou bloqueante, por repositório).
    *   ✅ Auditoria dos workflows com `zizmor`.
    *   ✅ Publicação automatizada — Fluxo A via Trusted Publishing no PyPI (OIDC) e Fluxo B via GitHub Releases + índice próprio, com atestação de procedência (SLSA) do wheel e do sdist no Fluxo B — ver [Publicação e Release](normas/publicacao.md).
    *   ✅ Anti-deriva cross-repo: `integration.yml` em `quantilica-core` (agendado diariamente) monta um ambiente conjunto com todos os pacotes e roda o suite conjunto.
    *   ⏳ Cobertura de testes: o workflow compartilhado roda o `pytest` com `--cov` e reprova abaixo do `fail_under` de `[tool.coverage.report]` no `pyproject.toml` de cada repositório (80 na maioria dos coletores; `quantilica-core`, `quantilica-cli`, `quantilica-analytics` e `quantilica-catalog` não medem cobertura na CI). Ficam como meta os 80% em **código novo** por PR, que hoje é regra de revisão ([Contribuir](contribuir.md)) e não um bloqueio automático.
3.  **Distribuição via Container (Docker Oficiais)** *(não iniciado)*:
    *   ⬜ Publicar imagens Docker no GitHub Container Registry (GHCR) para cada fetcher.
    *   ⬜ Suporte a arquiteturas múltiplas (amd64, arm64).
    *   ⬜ Permitir execução via: `docker run quantilica/inmet-fetcher --year 2024`.

### Fase 2: Evolução Técnica (Data Access Layer)
*Objetivo: Mover o processamento de "arquivos brutos" para "ativos analíticos prontos".*

1.  **Analytical-Ready (Foco em Parquet)** *(entregue)*:
    *   ✅ Download convertido em Parquet tipado: 32 dos 34 coletores têm `convert` para o lake Hive (`ibge-sidra` e `bcb-sgs` só baixam).
    *   ✅ Proveniência (`sha256` de origem, URL e o produtor) injetada no rodapé dos arquivos Parquet.
2.  **Governança via Contratos de Dados (Data Contracts)** *(entregue)*:
    *   ✅ `DataContract` no `quantilica-analytics`: `cast()` trava os tipos e `validate()` falha cedo se a fonte oficial removeu colunas ou alterou tipos de dados silenciosamente.
    *   ✅ Esquema de referência por dataset (`<id>.schema.json`, gerado do lake por `quantilica docs schema`) e verificação da documentação dos dados na CI (`assert_fetcher_docs` nos testes de cada coletor, a mesma checagem do `quantilica docs check`).
    *   ✅ A identidade do contrato (`contract_id` e `contract_version`) fica no `_dataset.json` de cada dataset do lake.
3.  **Proveniência Avançada e Imutabilidade** *(parcial)*:
    *   ✅ "Time Travel": o bruto é *append-only* (`{base}@{timestamp}`), `select_current` elege a versão vigente de cada arquivo, e `ibge_sidra.dados_em(data)` no `quantilica-sql` devolve o que o IBGE tinha publicado numa data ([receita Time Travel](guias/receitas/time-travel.md)).
    *   ⬜ Integrar os hashes SHA256 dos manifestos em um sistema de armazenamento endereçável por conteúdo (CAS). <!-- hygiene-ok -->
4.  **Ingestão Inteligente (Smart Sync)** *(parcial)*:
    *   ✅ Sondas de frescor (`HEAD`, `ETag`, `Last-Modified`) e pulo pelo manifesto; `check` compara o remoto com o local e grava um plano que o `sync --from-plan` executa; `lake build` retoma uma execução interrompida.
    *   ⬜ Um `State Store` dedicado para rastrear fatias (partições) já baixadas, além do que o manifesto e o plano já registram.

### Fase 3: Produto e Ecossistema
*Objetivo: Oferecer conveniência máxima e dados pré-processados.*

1.  **Sustentabilidade** *(não iniciado)*:
    *   ⬜ Estabelecer modelos de apoio e governança comunitária para garantir a longevidade do projeto.

---

## Comunidade e Sustentabilidade

Transformar a Quantilica em referência para a comunidade analítica brasileira e garantir sua longevidade:

*   ✅ **Receitas:** a seção de [receitas](guias/receitas/index.md) existe, com cruzamentos de alto valor entre fontes (curva de Phillips, yield curve, taxa real, mortalidade e SUS, estiagem no Nordeste, balança comercial e Time Travel). Novas receitas entram por PR ([Contribuir](contribuir.md)).
*   ⬜ **Presença técnica (storytelling):** artigos sobre os desafios de minerar FTPs do DATASUS e APIs obsoletas.
*   ⬜ **GitHub Sponsors / Open Collective:** sustentabilidade e transparência financeira para os custos de infraestrutura.
