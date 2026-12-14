---
title: Tesouro — renda fixa e resultado fiscal
description: Tesouro Direto (taxas, preços, yield curve) e RTN (resultado fiscal mensal) — tesouro-direto-fetcher e rtn-fetcher.
---

# Tesouro — Finanças

Duas perguntas movem quem acompanha o Tesouro Nacional — "quanto está rendendo meu título?" e "como estão as contas do governo?" — e cada uma mora num sistema diferente, num formato diferente, com uma pegadinha diferente. O ecossistema cobre ambos com pacotes dedicados:

- **Microdados de renda fixa** via Tesouro Direto — preços, yields, operações de compra/venda, estoques, investidores.
- **Agregados fiscais** via *Resultado do Tesouro Nacional* (RTN) — receitas, despesas e resultado primário do Governo Federal.

## O desafio

Análise de Tesouro Direto encontra três barreiras críticas:

- **Volume e velocidade** — arquivos diários com milhões de registros; Pandas estoura memória rapidamente.
- **Complexidade FIFO** — calcular retornos para investidores com múltiplas compras e vendas parciais exige controle contábil estrito (matching FIFO de lotes com injeção de cupons).
- **Performance de portfólio** — calcular retornos mensais com depósitos, saques e renda de cupom exige metodologia GIPS-compliant (Modified Dietz).

A planilha RTN apresenta outro desafio: 24 abas mensais/trimestrais/anuais em formato wide, com hierarquia de contas que precisa ser normalizada para análise.

## Dois stacks: Exploração vs. Produção

### Stack 1 — Exploração (`tesouro-direto-fetcher` SDK + Polars)

Para análise ad-hoc, notebooks Jupyter, modelagem de yield curve, análise de portfólio one-off. Use a CLI (`quantilica td sync`) para baixar e os readers Polars + analytics direto.

```mermaid
graph LR
    A[CKAN Tesouro Nacional] --> B[quantilica td sync<br/>idempotente via Last-Modified]
    B --> C[CSVs locais]
    C --> D[tesouro_direto_fetcher.reader / analytics<br/>Polars]
```

### Stack 2 — Produção (Pipeline `tesouro-direto-fetcher` + Parquet/PostgreSQL)

Para análise diária recorrente: scheduler chama `quantilica td sync` (idempotente via `Last-Modified`), converte CSVs para Parquet, persiste em PostgreSQL para consumo BI.

```mermaid
graph LR
    A[CKAN Tesouro] --> B[quantilica td sync<br/>scheduled]
    B --> C[CSVs Parquet]
    C --> D[(PostgreSQL)]
    D --> E[Power BI / Metabase]
```

Para dados fiscais (RTN), o fluxo é mais simples: `rtn-fetcher` baixa a planilha mais recente e, pela API Python, normaliza para formato longo e grava em CSV ou Parquet.

## Pacotes

- **[tesouro-direto-fetcher](tesouro-direto-fetcher.md)** — suíte de engenharia financeira: download paralelo em threads com idempotência, leitura de CSV com Polars 14× a 22× mais rápida que a do pandas nos arquivos medidos, matching FIFO de lotes com injeção de cupom, retornos Modified Dietz GIPS-compliant. Suporta LTN, NTN-B/F/C, LFT.
- **[rtn-fetcher](rtn-fetcher.md)** — downloader e normalizador da planilha RTN: 24 abas mensais/trimestrais/anuais (corrente / constante / % do PIB), normalização em formato longo com expansão de hierarquia de contas, CLI com `check`, `list` e `sync`, e gravação em CSV ou Parquet pela API Python.
- **[pgfn-fetcher](pgfn-fetcher.md)** — arquivos trimestrais de dívida ativa da União (SIDA, previdenciária e FGTS) da PGFN, convertidos para Parquet por `ano` e `trimestre`.
- **[siconfi-fetcher](siconfi-fetcher.md)** — finanças de estados, Distrito Federal e municípios pela API do SICONFI: entes, extrato de entregas, DCA, RREO, RGF e a Matriz de Saldos Contábeis, convertidos para Parquet.

Para a teoria por trás dos números — YTM, duration, Modified Dietz, retornos reais para títulos indexados à inflação — consulte **[Cálculo de Retornos de Renda Fixa](../../conceitos/calculo-retornos-renda-fixa.md)** na seção Conceitos.

Os [Princípios de Design](../../conceitos/principios.md) do ecossistema se manifestam aqui de forma especialmente visível: idempotência via `last_modified`, FIFO determinístico e Modified Dietz auditável. Receitas táticas em [Padrões Práticos](../../conceitos/padroes.md): [Idempotência](../../conceitos/padroes.md#processamento-idempotente), [Concorrência para I/O](../../conceitos/padroes.md#concorrencia-io), [Lazy evaluation](../../conceitos/padroes-dados.md#lazy-evaluation).

## Tipos de títulos do Tesouro Direto

| Código | Nome | Características |
|---|---|---|
| **LTN** | Letras do Tesouro Nacional | Prefixados (cupom zero), curto prazo |
| **NTN-B** | Notas do Tesouro Série B | Indexados ao IPCA, cupons semestrais |
| **NTN-F** | Notas do Tesouro Série F | Prefixados com cupons, longo prazo |
| **NTN-C** | Notas do Tesouro Série C | Indexados ao IGP-M (legado) |
| **LFT** | Letras Financeiras do Tesouro | Atrelados à Selic, pós-fixados |

Métricas disponíveis por título e data: yield (YTM), preço (% do par), duration modificada, vencimento, juros acumulados, volume em circulação.

## Próximos passos

- Para análise de portfólio: vá para **[tesouro-direto-fetcher](tesouro-direto-fetcher.md)** e use `calculate_portfolio_monthly_returns`.
- Para a matemática por trás dos cálculos: leia **[Cálculo de Retornos de Renda Fixa](../../conceitos/calculo-retornos-renda-fixa.md)**.
- Para dados fiscais (RTN): vá para **[rtn-fetcher](rtn-fetcher.md)**.
- Para combinar Tesouro com IPCA/PIB: veja **[Análise Econômica Multi-Fonte](../../guias/receitas/analise-economica-multi-fonte.md)**.

## Recursos externos

- [Tesouro Direto (oficial)](https://www.tesouro.gov.br/tesouro-direto)
- [Resultado do Tesouro Nacional (RTN)](https://www.gov.br/tesouronacional/pt-br/estatisticas-fiscais-e-planejamento/resultado-do-tesouro-nacional-rtn)
