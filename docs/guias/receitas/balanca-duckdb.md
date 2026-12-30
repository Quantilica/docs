---
title: Balança comercial em uma query DuckDB
description: comex-fetcher baixa os CSVs do Comex Stat, converte para Parquet particionado por ano, e o DuckDB consulta direto do disco sem carregar tudo na memória.
---

# Balança comercial em uma query DuckDB

> **Tempo estimado:** 10 minutos de trabalho, mais o primeiro download. **Pacotes:** `comex-fetcher`, `duckdb`.

O Brasil exportou mais do que importou este mês? A resposta está enterrada em dezenas de milhões de linhas do Comex Stat — um CSV por ano e por direção, grandes demais para abrir à mão e lentos demais para o servidor do governo servir duas vezes. A saída é combinar dois ingredientes: o coletor que baixa uma vez só e converte para Parquet, e o DuckDB que consulta o Parquet direto do disco, sem carregar nada em memória.

## O que você vai ver

A balança comercial mensal do Brasil — exportações menos importações — calculada sobre o conjunto completo de transações, sem carregar nada em memória.

## Setup

```bash
# como biblioteca, no seu projeto (o extra analysis traz o DuckDB, o Polars e o conversor do lake)
uv add "comex-fetcher[analysis]" --index https://index.quantilica.com/simple/

# ou apenas a CLI, para o download e a conversão
quantilica install comex --extra analysis
```

## A receita

### 1. Baixar e converter para Parquet

```bash
# Exportações e importações de todos os anos (1997 em diante) e as tabelas de códigos
quantilica comex sync trade-exp trade-imp auxiliary -o ./dados

# CSV bruto -> lake em Parquet
quantilica comex convert -i ./dados --lake ./lake
```

O `sync` baixa um CSV por ano e direção, de 1997 até o ano corrente: sem filtro por período, são todos os anos. O `convert` grava o lake em layout Hive, com o ano como partição:

```text
lake/comex/
├── exp/
│   ├── ano=1997/exp_1997.parquet
│   ├── ...
│   └── ano=2026/exp_2026.parquet
├── imp/
│   ├── ano=1997/imp_1997.parquet
│   └── ...
└── auxiliary-tables/
    ├── pais.parquet
    ├── ncm.parquet
    ├── uf.parquet
    └── ...
```

Entre 1997 e 2026 são cerca de 32 milhões de linhas de exportação e 47 milhões de importação, que ocupam em torno de 1 GB em Parquet.

### 2. Consultar com DuckDB

O lake traz as colunas tipadas e com nomes conformados: `mes` (inteiro), `valor_fob_usd` (inteiro, em USD), `codigo_ncm`, `codigo_pais` e `sigla_uf` (texto, com os zeros à esquerda dos códigos). O ano vem do nome do diretório (`ano=1997`) e o DuckDB o expõe como a coluna `ano`.

```python
import duckdb

con = duckdb.connect()

balanca = con.sql("""
    WITH exportacoes AS (
        SELECT
            make_date(CAST(ano AS INTEGER), mes, 1) AS mes,
            SUM(valor_fob_usd) AS exportacao
        FROM read_parquet('lake/comex/exp/**/*.parquet')
        GROUP BY ALL
    ),
    importacoes AS (
        SELECT
            make_date(CAST(ano AS INTEGER), mes, 1) AS mes,
            SUM(valor_fob_usd) AS importacao
        FROM read_parquet('lake/comex/imp/**/*.parquet')
        GROUP BY ALL
    )
    SELECT
        e.mes,
        e.exportacao,
        i.importacao,
        e.exportacao - i.importacao AS saldo
    FROM exportacoes e
    JOIN importacoes i USING (mes)
    ORDER BY e.mes
""").pl()

print(balanca.tail(12))
```

## O que está acontecendo

- **Sem carregar tudo em memória.** O DuckDB lê do Parquet só as colunas que a query usa (`ano`, `mes` e `valor_fob_usd`) e agrega por arquivo, de modo que o resultado cabe numa tabela de poucas centenas de linhas, uma por mês.
- **Glob no `read_parquet`.** `'lake/comex/exp/**/*.parquet'` agrega todos os anos de uma vez e reconhece as partições Hive (`ano=...`) sozinho.
- **`.pl()` no fim.** Materializa o resultado final em Polars (requer `polars` e `pyarrow`, que o extra `analysis` instala) para uso posterior; só o que coube no `SELECT` final fica em memória.

## Pegadinhas

- **`ano` e `mes` são colunas separadas.** O lake guarda o ano na partição e o mês como inteiro; o `make_date` reconstrói a data do mês. Os códigos (`codigo_ncm`, `codigo_pais`) são texto, com os zeros à esquerda.
- **`valor_fob_usd` está em USD.** A fonte informa dólar FOB nominal, sem deflator nem câmbio. Para a balança em reais, junte com a cotação cambial (SGS 1 do BCB, pelo `bcb-sgs-fetcher`) — mas para a evolução, o dólar é o padrão.
- **O ano corrente é parcial.** O arquivo do ano em curso cresce a cada mês; confira até que mês ele vai antes de ler o último ponto da série como queda.
- **NCM começa em 1997.** De 1989 a 1996 a fonte usa a NBM, outra classificação, em datasets separados (`exp-nbm` e `imp-nbm`). Não una os dois.

## Variações

- **Top 10 produtos exportados** — `GROUP BY codigo_ncm`, com join na tabela `lake/comex/auxiliary-tables/ncm.parquet`.
- **Concentração geográfica** — `GROUP BY codigo_pais`, com join em `lake/comex/auxiliary-tables/pais.parquet` (colunas `codigo_pais` e `nome_pais`); por exemplo, os maiores destinos de 2024 com `WHERE ano = 2024`.
- **Análise por estado** — `GROUP BY sigla_uf` em vez de mês.
- **Saldo bilateral com a China** — filtre `codigo_pais = '160'` (China) nas duas pontas e plote.

## Veja também

- [comex-fetcher](../../fontes/comex/comex-fetcher.md)
- [Parquet + Polars](../../conceitos/parquet-polars.md)
- [Princípios — Performance](../../conceitos/principios.md#performance)
