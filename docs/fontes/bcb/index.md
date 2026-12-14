---
title: Banco Central (BCB) — séries do SGS
description: Extração e warehousing das séries macroeconômicas do SGS/BCB — bcb-sgs-fetcher, bcb-sgs-sql e catálogo de pipelines.
---

# Banco Central (BCB)

Você quer 30 anos de Selic para um modelo — e descobre que o Banco Central guarda **19.607 séries** no catálogo do SGS (6.841 desativadas), que os valores vêm numa API JSON limpa, mas que o nome, a unidade e a frequência de cada série só existem numa página HTML que exige login de sessão. O **SGS** (Sistema Gerenciador de Séries Temporais) é o cofre da macroeconomia brasileira — câmbio, juros, inflação, crédito, atividade — e a fechadura dele é um scraping com cookies.

O ecossistema cobre o SGS com dois pacotes complementares: um para extração, outro para
persistência analítica em PostgreSQL.

## O desafio

Trabalhar com o SGS encontra barreiras específicas:

- **Sem API de metadados** — os valores vêm de uma API JSON limpa, mas os metadados (nome,
  unidade, frequência, tema, fonte) só existem em HTML, exigindo scraping com sessão
  stateful.
- **Séries diárias truncadas** — a API `/dados` não devolve o histórico completo de alta
  frequência; é preciso uma varredura retroativa ano a ano.
- **Revisões silenciosas** — o BCB revisa valores sem aviso; sobrescrever destrói a
  reprodutibilidade de pesquisa e modelos.

## Dois stacks: Exploração vs. Produção

!!! note "Motor SQL unificado"

    O stack de produção (`bcb-sgs-sql` e `bcb-sgs-pipelines`) tem substituto: o [quantilica-sql](../../fundacoes/quantilica-sql.md) e o [quantilica-pipelines](../../fundacoes/quantilica-pipelines.md). Os dois pacotes legados estão **arquivados**; as páginas deles ficam no grupo **Arquivo** da navegação, como referência histórica.

### Stack 1 — Exploração (`bcb-sgs-fetcher` + Polars)

Para análise ad-hoc, notebooks, modelagem one-off. Use os clientes (`SgsDataClient` para
valores, `ScraperClient` para metadados); a saída é JSON/dataclasses, que você carrega em
Polars/pandas para análise.

```mermaid
graph LR
    A[API JSON + HTML do SGS] --> B[bcb-sgs-fetcher<br/>SgsDataClient / ScraperClient]
    B --> C[JSON locais]
    C --> D[Polars / análise]
```

### Stack 2 — Produção (`quantilica-sql` + PostgreSQL; legado: `bcb-sgs-sql`)

Para carga recorrente e consumo BI: o [quantilica-sql](../../fundacoes/quantilica-sql.md#bcb-sgs-bcb_sgs) carrega observações e metadados
(`series_data` e `series_metadata`) das séries no PostgreSQL a partir dos JSONs que o fetcher
grava em disco, com histórico de revisões (só a linha cujo valor mudou é desativada). O
`quantilica-sql` não baixa nada: a coleta é do `bcb-sgs-fetcher`. O legado `bcb-sgs-sql` também
buscava direto do SGS (Via A).

```mermaid
graph LR
    A[SGS] --> B[bcb-sgs-fetcher]
    B --> C[JSON locais]
    C --> D[quantilica sql load bcb-sgs]
    D --> F[(PostgreSQL)]
    F --> G[Power BI / Metabase]
```

| Dimensão | Stack 1 (fetcher) | Stack 2 (sql) |
|---|---|---|
| Saída | JSON/dataclasses, DataFrames Polars | Tabelas PostgreSQL |
| Caso de uso | Exploração, notebooks | Carga recorrente, BI, histórico |
| Revisões | Cada arquivo é um snapshot | Soft-versioning (`ativo`/`loaded_at`) |
| Setup | Mínimo | PostgreSQL ≥ 15 |

## Pacotes

- **[bcb-sgs-fetcher](bcb-sgs-fetcher.md)** — extração do SGS: `SgsDataClient` (API JSON,
  com estratégia retroativa para séries diárias) e `ScraperClient` (metadados via HTML,
  sessão stateful). Saída em JSON/dataclasses (adaptador de fonte; sem Parquet).
- **[bcb-sgs-sql](bcb-sgs-sql.md)** (pacote arquivado, substituído pelo [quantilica-sql](../../fundacoes/quantilica-sql.md)) — camada SQL/ETL: carrega catálogo (`series_metadata`),
  observações (`series_data`, soft-versioned) e hierarquia de temas (`theme`) em
  PostgreSQL. Pipelines TOML declarativos, ingestão via `COPY`, comando `load` para
  artefatos em disco.
- **[bcb-sgs-pipelines](bcb-sgs-pipelines.md)** (pacote arquivado, substituído pelo [quantilica-pipelines](../../fundacoes/quantilica-pipelines.md)) — catálogo pré-construído de 13 pipelines
  production-ready (preços, juros, câmbio, atividade, crédito, monetário e setoriais).
  Hoje: `quantilica sql run macro/<pipeline>`.
- **[bcb-microdados-fetcher](bcb-microdados-fetcher.md)** — microdados do BCB: crédito SCR.data (um ZIP por ano), estatística bancária ESTBAN e balancetes COSIF em 8 segmentos, convertidos para Parquet.

Os [Princípios de Design](../../conceitos/principios.md) aparecem aqui de forma clara:
idempotência (recarga com zero churn), reprodutibilidade (histórico de revisões na própria
tabela-fato) e a separação de camadas fetcher/sql — o mesmo padrão de
[ibge-sidra-fetcher](../ibge/ibge-sidra-fetcher.md) / [quantilica-sql](../../fundacoes/quantilica-sql.md).

## Temas do SGS

| Tema | Exemplos |
|---|---|
| Câmbio | USD/BRL, EUR/BRL, GBP/BRL |
| Juros | SELIC, CDI, TR, TBF |
| Inflação | IPCA, IPCA-15, IGP-M |
| Crédito | Estoque de crédito, inadimplência, spreads |
| Balanço de pagamentos | Conta corrente, investimento direto |
| Meios de pagamento | M1, M2, M3, M4 |
| Atividade econômica | IBC-Br, resultado primário |

## Próximos passos

- Para extrair séries: vá para **[bcb-sgs-fetcher](bcb-sgs-fetcher.md)**.
- Para carregar em PostgreSQL com histórico: vá para **[quantilica-sql](../../fundacoes/quantilica-sql.md)** + **[quantilica-pipelines](../../fundacoes/quantilica-pipelines.md)**. A documentação dos pacotes arquivados está em [bcb-sgs-sql](bcb-sgs-sql.md) e [bcb-sgs-pipelines](bcb-sgs-pipelines.md) (grupo Arquivo).
- Para combinar SGS com IPCA/PIB do IBGE e Tesouro: veja **[Análise Econômica
  Multi-Fonte](../../guias/receitas/analise-economica-multi-fonte.md)**.

## Recursos externos

- [SGS — Sistema Gerenciador de Séries Temporais](https://www3.bcb.gov.br/sgspub/)
- [API de dados abertos do BCB](https://dadosabertos.bcb.gov.br/)
