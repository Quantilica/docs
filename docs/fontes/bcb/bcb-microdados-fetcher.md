---
title: bcb-microdados-fetcher — SCR, ESTBAN, COSIF e Pix do BCB
description: Baixa microdados de crédito (SCR.data e sub-região), ESTBAN, balancetes COSIF e Pix do Banco Central e converte para o lake Hive em Parquet.
---

# `bcb-microdados-fetcher`

O `bcb-microdados-fetcher` baixa os microdados publicados pelo Banco Central (crédito SCR.data e SCR por sub-região, estatística bancária ESTBAN, balancetes COSIF e transações Pix) e os converte para o lake Hive em Parquet.

| | |
|---|---|
| **Fonte** | Banco Central do Brasil (`www.bcb.gov.br` e `olinda.bcb.gov.br`): ZIPs do SCR.data, listagem JSON interna para ESTBAN/COSIF e API Olinda para Pix e SCR por sub-região |
| **Formato** | ZIP com CSVs (SCR em UTF-8, ESTBAN em latin-1, COSIF em cp1252) e JSON (Pix e SCR por sub-região) |
| **Organização** | grupos `scr`, `estban-agencia`, `estban-municipio`, `cosif` (8 segmentos), `pix-municipio-transacoes` e `scr-sub-regiao`; todo id de dataset é kebab, igual ao nome da pasta do acervo bruto |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install bcb-microdados --extra analysis

# Ou como biblioteca no seu projeto
uv add 'bcb-microdados-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica bcb-microdados sync scr -o ./data/bcb-microdados
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica bcb-microdados list` | Lista os arquivos dos grupos |
| `quantilica bcb-microdados check` | Compara o disco com o remoto, sem baixar |
| `quantilica bcb-microdados sync` | Baixa os grupos pedidos. Padrão de saída: `/data/bcb-microdados` |
| `quantilica bcb-microdados convert [-i <entrada>] [--lake <lake>]` | Converte o acervo bruto para o lake Hive |

## Conjuntos

| Grupo | Conteúdo | Descoberta |
|---|---|---|
| `scr` | SCR.data, um ZIP por ano desde 2012 (`scrdata_AAAA.zip` na origem, `scr_AAAA@carimbo.zip` no acervo) | HEAD por ano: só entram os anos cujo ZIP existe (inclui o ano seguinte, quando o BCB o publica) |
| `estban-agencia` | ESTBAN por agência (`estban-agencia_AAAA-MM@carimbo.zip`) | listagem JSON interna do BCB |
| `estban-municipio` | ESTBAN por município (`estban-municipio_AAAA-MM@carimbo.zip`) | listagem JSON interna do BCB |
| `cosif` | COSIF em 8 segmentos (`bancos`, `cooperativas`, `consorcios`, `sociedades`, `conglomerados`, `prudencial`, `combinados`, `liquidacao`) | listagem JSON interna do BCB |
| `pix-municipio-transacoes` | Transações Pix por município, um JSON por mês desde 2020-11 | funções OData da API Olinda (poda meses recentes ainda vazios) |
| `scr-sub-regiao` | SCR por sub-região (CEP) e classe de risco, um JSON por mês desde 2006-01 | funções OData da API Olinda (poda meses recentes ainda vazios) |

Apelidos: `padrao`, `credito` e `scr-data` apontam para `scr`; `estban` e `estatistica-bancaria` reúnem `estban-agencia` e `estban-municipio` (o ESTBAN é uma coleção de dois datasets, cada um com pasta própria); `bancos`, `balancetes` e `balancos`, para `cosif`; `pix` e `pix-municipio`, para `pix-municipio-transacoes`; `scr-risco`, para `scr-sub-regiao`. Os ids antigos com sublinhado (`estban_agencia`, `estban_municipio`, `pix_municipio_transacoes`, `scr_sub_regiao`) e os apelidos com sublinhado (`scr_data`, `estatistica_bancaria`, `pix_municipio`, `scr_risco`) deixaram de valer.

Para ESTBAN e COSIF o catálogo usa sempre a `Url` da listagem do BCB (nunca monta o nome do arquivo), deduplica por período (2025-12 tem `X.csv.zip` e `X.zip.csv.zip`) e guarda tamanho, data de publicação e duplicatas em `extra`. Os caminhos antigos `/estban/...` e `/cosif/...` passaram a devolver a SPA do site (HTML); a listagem JSON segue respondendo. Listagem que falha é erro contado (`DiscoveryReport.listing_errors`), sem derrubar as demais pastas. `BCB_DISCOVER=0` desliga a descoberta (testes offline).

## Particionamento no lake

| Dataset | Partição |
|---|---|
| `scr` | `ano`, `mes` |
| `estban-municipio`, `estban-agencia` | `ano`, `mes` |
| `cosif` | `segmento`, `ano`, `mes` |
| `pix-municipio-transacoes`, `scr-sub-regiao` | `ano`, `mes` |

No SQL, a view de cada dataset leva o id com `-` trocado por `_` (`estban_municipio`, `pix_municipio_transacoes`).

Cada membro de ZIP é uma origem própria (`composite_file_key`, zip mais membro). A leitura dos CSVs é em streaming, sem substituição por `U+FFFD`: decodificação estrita (`strict`) em UTF-8 no SCR e `latin-1` no ESTBAN; no COSIF (`cp1252`), os 5 bytes indefinidos (`0x81`, `0x8D`, `0x8F`, `0x90`, `0x9D`) são mapeados ao caractere C1 correspondente em vez de gerar erro.

## Política de frescor

**F2 (`HEAD_FALLBACK_GET`)**: HEAD com `ETag`/`Last-Modified`/`Content-Length`, com fallback para `GET` com `Range: bytes=0-0` quando o servidor devolve 403/405 ou não envia cabeçalhos.

## Limitações conhecidas

- O BCB não expõe listagem JSON dos ZIPs do SCR.data (a pasta `scr` traz só PDFs e a inadimplência por coorte); por isso os anos são descobertos por HEAD, e um HEAD inconclusivo mantém o ano e é contado.
- ESTBAN e COSIF dependem de uma listagem interna do site, não de uma API pública documentada.

## Reconversão necessária

Reconverta com `--force` os parquets de `scr`, `estban-*` e `cosif` gerados por versão anterior a partir de ZIPs com vários membros: só o primeiro membro chegava ao lake.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/bcb-microdados-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/bcb-microdados-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
