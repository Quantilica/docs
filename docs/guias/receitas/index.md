---
title: Receitas analíticas com dados públicos brasileiros
description: Receitas prontas em Python combinando IBGE, Tesouro, BCB, DATASUS, INMET, CAGED e Comex em pipelines analíticos coerentes.
---

# Receitas analíticas

Receitas que combinam múltiplos domínios do ecossistema para resolver problemas analíticos reais. Cada receita é auto-contida, com código executável e referências cruzadas aos pacotes e conceitos relevantes.

As receitas são o lugar onde **Modularidade** sai do princípio abstrato para a prática: ferramentas independentes, sem acoplamento, compostas em pipelines analíticos coerentes.

## Por tema

### Macroeconomia

- **[A Curva de Phillips brasileira em 30 linhas](curva-phillips.md)** — IPCA × desemprego mensal em gráfico de dispersão. Só `ibge-sidra-fetcher`.
- **[Análise Econômica Multi-Fonte](analise-economica-multi-fonte.md)** — IPCA + yields do Tesouro + salários de admissão do Novo CAGED: o painel macro mensal. Combina três `-fetcher`.

### Finanças

- **[Yield Curve em 10 linhas](yield-curve.md)** — DI, Selic, IPCA+ — a curva inteira com Altair. Só `tesouro-direto-fetcher`.
- **[Taxa real ex-post — Selic × IPCA](taxa-real-ipca-selic.md)** — juros reais mensais e em 12 meses com `bcb-sgs-fetcher` + Polars. Só SGS/BCB.

### Saúde pública

- **[Mortalidade infantil × cobertura SUS por município](mortalidade-sus.md)** — SIM, SINASC, CNES e população do Censo 2022 (SIDRA) em uma única tabela municipal. `datasus-fetcher` + `ibge-sidra-fetcher`.

### Clima

- **[Estiagem no Nordeste — mais de 25 anos de INMET](estiagem-nordeste.md)** — série climática horária desde 2000, tendência de chuva por UF. Só `inmet-fetcher`.

### Engenharia de dados

- **[Balança comercial em uma query DuckDB](balanca-duckdb.md)** — `comex-fetcher` baixa e converte, DuckDB consulta direto o Parquet sem carregar em memória.

### Reprodutibilidade

- **[Reproduzir um paper de 2019 — Time Travel](time-travel.md)** — usar manifesto SHA-256 + versões preservadas no `quantilica-sql` (`dados_em`) para defender um número exato anos depois.

### Combinações sugeridas (propostas)

Ideias de receitas ainda não escritas, priorizando os domínios novos. Quer escrever uma? Siga o padrão das receitas acima e abra PR — ou abra issue no repositório de docs para reservar o tema:

- **Balança comercial (Comex) × câmbio (BCB)** — elasticidade preço-volume das exportações com `comex-fetcher` + série 1 do SGS.
- **Preço de combustíveis (ANP) × IPCA transportes (SIDRA)** — repasse na bomba com `anp-fetcher` + pipeline `snipc`.

---

Quer ver uma receita específica? Abra issue no repositório de docs.
