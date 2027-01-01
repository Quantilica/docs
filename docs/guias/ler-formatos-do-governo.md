---
title: Ler formatos do governo
description: Como ler CSV brasileiro resiliente, DBF e DBC do DATASUS e arquivos de largura fixa com as funções do quantilica-analytics.
---

# Ler formatos do governo

O `quantilica-analytics` concentra os leitores que todo coletor brasileiro acaba precisando: CSV com encoding incerto, DBF/DBC do ecossistema DATASUS/TabWin e layout de largura fixa. Todos devolvem **texto** (ou o frame do motor escolhido) — a tipagem é do [contrato de colunas](../conceitos/contratos-de-dados.md), não do leitor. Resumo de API em [`quantilica-analytics`](../fundacoes/quantilica-analytics.md#leitura-de-formatos-do-governo).

## CSV brasileiro: `read_brazilian_csv` e `read_csv_resilient`

```python
from quantilica.analytics.reader import read_brazilian_csv, read_csv_resilient

df = read_brazilian_csv("dados/vendas_2024.csv")        # ; , latin-1, NAs brasileiros
df = read_csv_resilient("dados/arquivo.zip")            # encoding/linhas quebradas, com diagnóstico
```

- `read_brazilian_csv(source, engine="polars", separator=";", decimal=",", encoding="latin-1", na_values=None)`: os defaults do CSV governamental brasileiro. O encoding pedido é tentado primeiro; em `UnicodeDecodeError`, cai para Latin-1 (que decodifica qualquer byte). `na_values` omisso usa a lista padrão de ausências (`DEFAULT_BR_NA`); kwargs extras vão para o motor escolhido (`skip_rows` no Polars, `skiprows` no pandas).
- `read_csv_resilient`: para o arquivo que chega sem saber encoding, com linhas quebradas e/ou membro de ZIP — detecta o candidato, lê, e devolve junto o diagnóstico do que foi assumido. Prefira-o quando a fonte é nova ou instável; use `read_brazilian_csv` quando o layout já é conhecido e estável.
- Números em texto brasileiro (`1.234,56`, `R$ 1.234,56`) são normalizados por `normalize_brazilian_numbers` quando o destino é numérico — mas no caminho do lake quem parseia é o contrato tipado, não o leitor.

> Para **gravar** no lake, os leitores avulsos são só a primeira metade: o `LakeWriter.write_duckdb` já lê o CSV como texto com encoding/separador declarados e aplica o contrato. Use os leitores diretos para explorar, prototipar o conversor e depurar arquivo problemático.

## DBF e DBC: `read_dbf` / `read_dbc`

```python
from quantilica.analytics.dbf import read_dbf, read_dbc

df = read_dbf("dados/tabela.dbf")     # codec do cabeçalho (latin-1 se omisso)
df = read_dbc("dados/SIM.dbf")        # .dbc = DBF compactado (PKWare blast)
```

- Saem **colunas de texto** (`pl.String`) com nomes em minúsculas; registros marcados como deletados no DBF são descartados; campo vazio vira `None`.
- O codec vem do byte de linguagem do cabeçalho DBF (mapa de codepages no módulo), com Latin-1 de reserva; `encoding=` força um codec específico.
- Arquivo curto demais ou sem campos declara erro na hora (`ValueError` nomeando o arquivo) — é o sinal de que o “`.dbf`” baixado não é DBF (HTML de erro, página de login).
- No lake, os mesmos arquivos entram pela spec com `reader="dbf"` (ver [Escrever no lake](escrever-no-lake.md)).

## Largura fixa: SITAB layouts DATASUS e SAS INPUT

Arquivos de largura fixa (SIGTAP, PNAD) não têm separador: cada campo mora num intervalo de posições. O módulo converte a **descrição de layout** em campos, e os campos em SQL DuckDB ou em spec do lake:

```python
from quantilica.analytics.fixed_width import (
    FixedField, fixed_width_sql, layout_from_datasus, layout_from_sas_input,
)

layout = layout_from_datasus(texto_da_tabela_layout)    # Coluna,Tamanho,Inicio,Fim,Tipo
layout_ibge = layout_from_sas_input(" @1 NOME $20. @21 VALOR 10.2 ")

sql = fixed_width_sql("dados/arquivo.txt", layout, encoding="latin-1")
df = duckdb.sql(sql).pl()
```

- `layout_from_datasus`: lê a tabela de layout do DATASUS (separador `,` ou `;`; linha de cabeçalho `Coluna/Nome/Campo` é ignorada). Heurística de tipo: `DEC`/`VAL`/`MOEDA` ou prefixo `vl_`/`val_` → `decimal` (escala 2); `NUM`/`INT` → `int`; resto → `str`. Confira a heurística contra o `Tipo` real da tabela antes de confiar.
- `layout_from_sas_input`: lê statements SAS `INPUT` (`@pos NOME $w.` caractere, `@pos NOME w.` inteiro, `@pos NOME w.d` decimal).
- `FixedField(name, start, width, kind="str", scale=0)`: `start` é **1-based** — a mesma convenção do SAS/DATASUS. Montar o layout na mão é legítimo quando não há tabela publicada.
- `fixed_width_sql(path, layout, encoding=)`: gera o `SELECT` DuckDB com `substr(column0, inicio, largura)` por campo, `TRY_CAST` para inteiros e divisão pela escala para decimais. É a forma de inspeção rápida; no conversor, o `DatasetSpec(reader="fixed_width", …)` usa o mesmo layout na escrita.

Cuidado clássico: arquivo de largura fixa quase sempre é **Latin-1 sem BOM** e sem quebra “limpa” por encoding — declarar `encoding="latin-1"` (ou `"detect"` na spec, com o fallback do escritor) em vez de deixar o default UTF-8 quebrar na primeira ocorrência de `ç`.

## Depois de ler: tipar é o próximo passo

Leitor nenhum adivinha tipo no lugar do contrato. O fluxo completo é:

1. Ler como texto (esta página).
2. Declarar o contrato tipado (`<id>.columns.toml`) — ver [Contratos de dados](../conceitos/contratos-de-dados.md).
3. Escrever com `LakeWriter`/`DatasetSpec` (ver [Escrever no lake](escrever-no-lake.md)).

Pular o passo 2 é como nascem os Parquets de texto puro que a norma do lake proíbe em dataset novo.

## Veja também

- [`quantilica-analytics`](../fundacoes/quantilica-analytics.md#leitura-de-formatos-do-governo) — a lista de recursos desta área.
- [Cenários e casos especiais §17](../normas/cli-fetchers/cenarios-e-casos.md) — encoding por membro de ZIP, promoção Latin-1→CP1252 e outras armadilhas de fonte.
- [Criar um coletor novo](novo-fetcher.md) — onde esses leitores entram no `lake.py` do coletor.
