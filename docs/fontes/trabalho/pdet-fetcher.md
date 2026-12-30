---
title: pdet-fetcher — Microdados RAIS e CAGED
description: Baixa e converte microdados RAIS (censo anual) e CAGED (fluxos mensais) do PDET. Mais de 60 GB de histórico laboral brasileiro.
---

# Mercado de Trabalho Brasileiro (PDET)

**pdet-fetcher** busca, lê e converte microdados do PDET (Plataforma de Disseminação de Estatísticas do Trabalho), hospedada pelo Ministério do Trabalho.

Cobre a **RAIS** (censo anual de emprego) e o **CAGED** (fluxos mensais de emprego), englobando tanto o formato legado (até 2019) quanto o novo (2020+).

!!! warning "Pegadinhas da fonte oficial"

    - **CAGED mudou em 2020.** Schema, encoding (`latin-1` para `utf-8`) e nomes de colunas variam drasticamente entre o legado (`caged`) e o atual (`novo-caged`).
    - **CSVs são irregulares ("ragged").** Linhas com número variável de colunas, delimitador `;` falho, encoding `latin-1` mesclado com lixo invisível. O `read_csv` nativo do Pandas falhará silenciosamente ou quebrará. O fetcher possui tratativas robustas para varrer as impurezas.
    - **Formato `.7z` é nativo.** Os arquivos vêm em 7-Zip. Você *precisa* do binário `7z` instalado no sistema (`apt-get install p7zip-full` ou `brew install p7zip`), caso contrário as funções de conversão quebrarão com erro de subprocesso.
    - **Volumes Inviáveis em RAM.** Um único ano da RAIS tem dezenas de milhões de vínculos, e o arquivo compactado de 2023 no FTP já passa de 3 GB. **Nunca carregue tudo em memória** usando `pd.read_csv()`. Sempre converta para Parquet e use LazyFrames.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install pdet
# Com suporte a leitura e conversão para o lake Parquet:
quantilica install pdet --extra analysis

# Ou como biblioteca no seu projeto
uv add pdet-fetcher --index https://index.quantilica.com/simple/
uv add 'pdet-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

**Requisitos:** Python 3.12+, o extra `analysis` (`quantilica install pdet --extra analysis` ou `uv add 'pdet-fetcher[analysis]' --index https://index.quantilica.com/simple/`) para conversão e leitura (`convert`, `pipeline`, `columns`, `reader`), e o CLI `7z` no seu `PATH`.

## CLI Oficial (Ambiente Unificado)

Para operar a extração, prefira utilizar a CLI unificada `quantilica`:

```bash
# Sincroniza RAIS e CAGED por completo (download)
quantilica pdet sync -o ./data

# Pipeline completo: sincroniza os .7z brutos e já converte tudo para Parquet
quantilica pdet pipeline -o ./data --parquet-dir ./parquet

# Listar os schemas de colunas de um dataset específico
quantilica pdet columns rais-vinculos -i ./data -o ./schemas
```

---

## Datasets Disponíveis (Grupos e Datasets)

Os argumentos do subcomando `sync` (assim como `pipeline` e `check`) são os três grupos do PDET:

- **`rais`** — Censo anual, baixando **`rais-vinculos`** (vínculos empregatícios formais) e **`rais-estabelecimentos`** (características do CNPJ empregador).
- **`caged`** — CAGED legado (até 2019), baixando **`caged`** (fluxos mensais) e **`caged-ajustes`** (declarações fora do prazo).
- **`novo-caged`** — Novo CAGED (2020+), baixando **`novo-caged-mov`** (movimentações), **`novo-caged-for`** (fora do prazo) e **`novo-caged-exc`** (exclusões).

Já `columns` e `convert --dataset` aceitam nomes de datasets individuais (em `columns`, `novo-caged` agrupa os três datasets do Novo CAGED).

---

## Cookbook Analítico: Lendo a gigantesca RAIS sem estourar a memória

Uma vez que você baixou a base da RAIS e do CAGED usando o `quantilica pdet pipeline` (que já converte os `.7z` irregulares para o lake Parquet particionado, com as colunas tipadas pelo contrato: códigos como texto, valores, datas e indicadores já convertidos), você lidará com dezenas de gigabytes em disco.

A melhor maneira de analisar fluxos de trabalho é usar a API Lazy do Polars (ou DuckDB). O Polars criará um grafo de execução e enviará os filtros de agregação **diretamente para o motor de leitura do Parquet**, trazendo para a RAM apenas os poucos bytes necessários da tabela final.

```python
from pathlib import Path

import polars as pl
from quantilica.analytics.lake import scan_dataset

# Mapeia os vínculos da RAIS no lake Hive (particionado por ano e região).
# O esquema muda entre os anos (a CNAE 2.0 só existe a partir de 2004);
# `scan_dataset` unifica as colunas de todos os arquivos.
df_rais = scan_dataset(Path("lake/pdet/rais-vinculos"))

# Qual foi o salário médio por sexo no setor de TI (CNAE 6204-0) até 2022?
# (No lake, as séries antigas e as republicações recentes usam os mesmos nomes
# e a remuneração já vem como decimal, sem conversão de texto.)
analise_ti = (
    df_rais
    .filter(pl.col("ano") <= 2022)
    .filter(pl.col("codigo_cnae_2_subclasse").str.starts_with("62040"))  # Filtro executado direto no disco!
    .group_by(["ano", "codigo_sexo"])
    .agg(
        pl.col("valor_remuneracao_media_nominal").mean().alias("salario_medio"),
        pl.len().alias("total_trabalhadores"),
    )
    .sort(["ano", "codigo_sexo"])
    .collect()  # O processamento massivo só ocorre aqui
)

print(analise_ti)
```

## Binário `pdet-fetcher`

O pacote também instala o comando `pdet-fetcher`, equivalente a `quantilica pdet`. Ele não dispensa o host: depende do `quantilica-cli` e, sem ele, imprime `Instale via "quantilica install pdet"` e sai com código 1.

```bash
pdet-fetcher sync -o ./data
pdet-fetcher convert -i ./data -o ./parquet
```

Você também pode utilizar as rotinas de limpeza via Python, que já corrigem os encondings e os delimitadores defeituosos:

```python
from pathlib import Path
from pdet_fetcher.reader import read_rais, read_caged

# Isso aplicará o mapeamento de colunas do ano, a detecção do separador e a conversão de 0/1 para Boolean.
df_vinculos = read_rais(Path("data/rais_2023_vinculos.csv"), year=2023, dataset="vinculos")
df_mov_caged = read_caged(Path("data/cagedmov_202401.csv"), date=202401, dataset="novo-caged-mov")
```

## Saiba Mais

- **[Arquitetura do Ecossistema](../../conceitos/arquitetura.md)** — Design do sistema
- **[PDET Oficial](https://pdet.mte.gov.br/microdados-rais-e-caged)** — Fonte governamental
