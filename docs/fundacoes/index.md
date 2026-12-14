---
title: Fundações da Quantilica
description: A base técnica compartilhada por todo o ecossistema — I/O resiliente, camada analítica, CLI unificada e catálogo canônico.
---

# Fundações

Cada coletor da Quantilica é especializado para a sua fonte. Mas **todos compartilham a mesma base técnica**, que entrega o comportamento comum: rede resiliente, armazenamento atômico, proveniência criptográfica, conversão Parquet tipada, CLI unificada e modelo canônico de observações.

Essa separação não é cosmética. Ela é a razão pela qual o ecossistema escala sem virar monolito.

## `quantilica-core` — infraestrutura de I/O

Base estável e leve: depende só de `httpx2` e `tqdm`, sem binários pesados.

- `http`, `ftp`, `ckan`, `odata`: clientes resilientes, com retry, retomada de download, política por host (`ratelimit`) e paginação por chave.
- `storage` e `files`: escrita atômica e repositórios do bruto com nomes carimbados.
- `manifests` e `sync`: rastreabilidade SHA-256 (`DownloadManifest`, `DatasetManifest`, `RunManifest`) e decisão de pular o que já está em dia.
- `lake`, `identifiers`, `registry`, `renames`, `docs`: os contratos que o ecossistema compartilha (layout do lake Hive, gramática do identificador, registro de fetchers, renomeação do bruto, documentação dos dados).
- `logging` + `exceptions`: padrões consistentes em toda a stack.

→ [Documentação completa](quantilica-core.md)

## `quantilica-analytics` — camada analítica

A ponte entre arquivos brutos e ativos analíticos prontos.

- Reader multi-formato: CSV (com os encodings do Brasil), Excel, DBF/DBC, largura fixa e JSON.
- Writer Parquet com Polars + PyArrow, compressão `zstd`.
- Data Contracts: validação de schema na ingestão.
- Proveniência injetada no rodapé do Parquet: prova de qual versão do bruto gerou o arquivo ([ler o lake](../guias/consumir-o-lake.md#versao-vigente)).
- Motor do lake Hive: `LakeWriter`, conversão por especificação (`DatasetSpec`), `lake_build` e `lake_audit`.

→ [Documentação completa](quantilica-analytics.md)

---

## Por que dois pacotes, não um?

Um cientista de dados que só quer baixar séries do SIDRA não deveria precisar instalar 50 MB de binários do Polars, do Arrow e do DuckDB para isso. E uma equipe de engenharia construindo um data lake não deveria ter que reimplementar `to_parquet()` em cada fetcher.

Por isso a base é dividida em camadas — `core` (I/O leve) e `analytics` (processamento pesado com Polars, PyArrow e DuckDB) — cada uma com responsabilidade única, sem desperdício de dependências. O host de CLI e o catálogo canônico completam a base sem acoplamento.

Veja o desenho completo na [Arquitetura do Ecossistema](../conceitos/arquitetura.md).

## E o host de CLI?

[`quantilica-cli`](quantilica-cli.md) é o ponto de entrada unificado do ecossistema: descobre fetchers instalados via entry points e os monta como subcomandos. Não é uma fundação no sentido de "todo coletor depende dela" — é um **host** que consome os fetchers. Foi incluído na seção Fundações por afinidade arquitetural (compartilha o mesmo padrão de design domain-neutral).

## `quantilica-catalog` — modelo canônico de observações

Resolve o cruzamento multi-fonte: define um star schema comum (`fact_observation` + dimensões de indicador e geográfica), os modelos genéricos de catálogo de metadados (fonte, dataset, recurso, série, execução) e adaptadores que convertem DataFrames do SIDRA, do BCB SGS, do INMET, do RTN e do Tesouro Direto para esse formato. Torna o `JOIN` entre essas fontes trivial.

→ [Documentação completa](quantilica-catalog.md)

## `quantilica-sql` e `quantilica-pipelines` — do arquivo à tabela analítica

Quando a análise pede um banco, o `quantilica-sql` carrega os arquivos baixados pelos coletores em PostgreSQL, sem repetir cargas já feitas, e executa pipelines SQL declarativos. O `quantilica-pipelines` é o catálogo oficial desses pipelines, organizado por domínio. Juntos substituem os motores e catálogos específicos de SIDRA e BCB.

→ [quantilica-sql](quantilica-sql.md) · [quantilica-pipelines](quantilica-pipelines.md)

---

## Visão geral das camadas de infraestrutura

| Camada | Pacote | Versão | Depende de | Tamanho | Para quem |
|---|---|---|---|---|---|
| I/O resiliente | `quantilica-core` | 0.34.1 | `httpx2` e `tqdm` | Leve | Todo coletor, todo usuário |
| Analítica | `quantilica-analytics` | 0.20.0 | core, Polars, PyArrow e DuckDB | Pesado | Quem processa dados para análise |
| CLI unificada | `quantilica-cli` | 0.35.0 | core, Typer e Rich (extra `lake`: analytics; extra `docs`) | Leve | Quem interage via linha de comando |
| Catálogo unificado | `quantilica-catalog` | 0.2.1 | analytics (e, por ele, core e Polars) | Pesado | Quem cruza dados de múltiplas fontes |
| Carga em banco | `quantilica-sql` | 0.4.1 | core, psycopg e SQLAlchemy | Médio | Quem precisa dos dados em PostgreSQL |
| Pipelines SQL | `quantilica-pipelines` | catálogo (sem pacote) | `quantilica-sql` | Só texto | Quem quer tabelas analíticas prontas |

Versões de 2026-12-14. A fonte de verdade de cada pacote é o `pyproject.toml` e o `CHANGELOG.md` do repositório.
