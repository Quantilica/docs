---
title: Estiagem no Nordeste — mais de 25 anos de INMET
description: Série climática horária do BDMEP para medir a tendência de precipitação por estado do Nordeste. Só inmet-fetcher, Polars e Altair.
---

# Estiagem no Nordeste — mais de 25 anos de INMET

> **Tempo estimado:** 15 minutos (depois do download inicial). **Pacotes:** `inmet-fetcher`, `polars`, `altair`.

No sertão, um ano sem chuva não é estatística — é caminhão-pipa, lavoura perdida, migração. O BDMEP, o banco de dados meteorológicos do INMET, guarda as leituras horárias das estações automáticas desde 2000, e responde à pergunta que todo pesquisador do semiárido faz: está chovendo menos do que antes? Vamos baixar as séries, filtrar as estações nordestinas e medir a tendência.

## O que você vai produzir

Um gráfico da precipitação anual média por estado do Nordeste, com a reta de tendência, ao longo da série do BDMEP.

## Setup

```bash
# como biblioteca, no seu projeto
uv add "inmet-fetcher[analysis]" altair --index https://index.quantilica.com/simple/

# ou apenas a CLI, para o download e a conversão
quantilica install inmet --extra analysis
```

## A receita

### 1. Baixar e converter

O BDMEP publica um ZIP por ano, de 2000 até o ano corrente. O `sync` sem filtro baixa todos (cerca de 2 GB; um ano recente pesa de 90 a 120 MB), e o `convert` os grava no lake em Parquet, um arquivo por ano:

```bash
quantilica inmet sync bdmep -o ./dados --workers 8
quantilica inmet convert -i ./dados --lake ./lake
```

O resultado fica em `lake/inmet/bdmep/ano=<ano>/inmet-bdmep_<ano>.parquet`. Para testar a receita antes do download inteiro, `quantilica inmet check bdmep -o ./dados --out plano.json` gera o plano de download; apague do JSON os anos que não quer e rode `quantilica inmet sync --from-plan plano.json -o ./dados`. A receita funciona com qualquer conjunto de anos que passe de cinco, que é o mínimo para a reta de tendência.

### 2. Chuva anual por estação, depois por estado

```python
from pathlib import Path

import altair as alt
import polars as pl
from quantilica.analytics.lake import scan_dataset

bdmep = scan_dataset(Path("lake/inmet/bdmep"))

nordeste = ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"]

# Chuva por estação e ano; só estações com ao menos 80% das horas do ano medidas
por_estacao = (
    bdmep.filter(pl.col("sigla_uf").is_in(nordeste))
    .group_by("sigla_uf", "ano", "codigo_wmo")
    .agg(
        pl.col("precipitacao_total").sum().alias("mm_ano"),
        pl.col("precipitacao_total").count().alias("horas_medidas"),
    )
    .filter(pl.col("horas_medidas") >= 0.8 * 8760)
)

# Média das estações de cada UF, por ano
chuva_anual = (
    por_estacao.group_by("sigla_uf", "ano")
    .agg(pl.col("mm_ano").mean(), pl.len().alias("estacoes"))
    .sort("sigla_uf", "ano")
    .collect()
)
```

O `scan_dataset` lê o lake de forma preguiçosa e traz `ano`, a partição Hive, como coluna (`int`). O INMET já chega tratado pelo conversor: colunas em `snake_case`, `data_hora_observacao` em UTC e a ausência de medida (`-9999` ou campo vazio, conforme o ano) como nulo, de modo que `sum` e `count` ignoram as horas sem leitura.

### 3. Reta de tendência por estado

```python
# Mínimos quadrados por UF: inclinação = cov(ano, chuva) / var(ano)
tend = (
    chuva_anual.filter(pl.len().over("sigla_uf") >= 5)
    .with_columns(
        (pl.cov("ano", "mm_ano") / pl.col("ano").var()).over("sigla_uf").alias("mm_por_ano")
    )
    .with_columns(
        (
            pl.col("mm_ano").mean().over("sigla_uf")
            + pl.col("mm_por_ano") * (pl.col("ano") - pl.col("ano").mean().over("sigla_uf"))
        ).alias("tendencia")
    )
)

print(tend.group_by("sigla_uf").agg(pl.col("mm_por_ano").first(), pl.col("estacoes").max()))
```

A coluna `mm_por_ano` é a inclinação da reta (milímetros a mais ou a menos por ano) e `estacoes` conta quantas estações entraram na média de cada ano.

### 4. Plotar

```python
base = alt.Chart().encode(x=alt.X("ano:O", title="Ano"))
chuva = base.mark_line(point=True).encode(y=alt.Y("mm_ano:Q", title="mm/ano"))
reta = base.mark_line(strokeDash=[6, 4], color="gray").encode(y="tendencia:Q")

(
    alt.layer(chuva, reta, data=tend)
    .properties(width=220, height=160)
    .facet("sigla_uf:N", columns=3)
    .properties(title="Chuva anual média por estação — Nordeste")
    .save("estiagem.html")
)
```

O Altair aceita o DataFrame do Polars direto, sem passar por pandas.

## O que está acontecendo

- O `inmet-fetcher` converteu o BDMEP para Parquet particionado por ano; o filtro por UF e a agregação rodam sobre o lake sem carregar a série inteira na memória.
- A soma é feita por estação e depois tirada a média por estado. Somar todas as estações de um estado em uma só conta misturaria a chuva com o número de estações, que cresce no tempo.
- A tendência linear simples é só ilustrativa — para análise climática séria, use Mann-Kendall ou Theil-Sen.

## Pegadinhas

- **Cobertura desigual.** A rede automática começa pequena: o ZIP de 2000 tem 5 estações e o de 2006, 154; o de 2025, 594 arquivos. A coluna `estacoes` mostra isso por estado, e a média por UF de um ano com uma única estação é a chuva de um ponto, não do estado.
- **Só estações automáticas.** O BDMEP entregue por este fetcher traz as estações automáticas, com leitura horária; não inclui as estações convencionais do INMET.
- **Precipitação horária.** A coluna `precipitacao_total` é o total horário em mm; o acumulado do ano é a soma das horas com medida. Estações com falhas longas somam menos do que choveu, e por isso a receita descarta as com menos de 80% das horas do ano.
- **Estações se mudam.** Alguns códigos mudaram de localização ao longo do tempo. O `inmet-fetcher` preserva o código WMO, mas confira latitude e longitude antes de assumir continuidade.
- **El Niño domina a variabilidade.** 2015-16 e 2023 são anos atípicos. Para tendência, considere os ciclos.

## Variações

- **Mapa coroplético** — agregue por município (usando o município mais próximo de cada estação) e plote com `geopandas`.
- **Compare com produção agrícola** — junte com a PAM via `ibge-sidra-fetcher` e olhe a correlação chuva × safra.
- **Anomalia padronizada** — calcule `(valor - média) / dp` por estação para visualizar secas relativas.

## Veja também

- [inmet-fetcher](../../fontes/clima/inmet-fetcher.md)
- [Princípios — Performance](../../conceitos/principios.md#performance) — por que processar Parquet com Polars é rápido para esse volume.
