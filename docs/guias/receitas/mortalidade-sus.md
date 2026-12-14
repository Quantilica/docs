---
title: Mortalidade infantil × cobertura SUS por município
description: Cruza microdados do SIM com população do SIDRA e cadastro CNES. DATASUS + IBGE em um pipeline reproduzível.
---

# Mortalidade infantil × cobertura SUS por município

> **Tempo estimado:** 30 minutos (depende do recorte). **Pacotes:** `datasus-fetcher`, `ibge-sidra-fetcher`, `polars`.

"Quantas crianças morreram antes de 1 ano no meu município — e quantos postos de saúde existem para cada 10 mil habitantes?" A pergunta que todo secretário de saúde faz (e teme) se responde com três sistemas oficiais que nunca conversaram entre si: SIM e CNES no DATASUS, população no IBGE. Vamos costurá-los num pipeline reproduzível e calcular a taxa por 1.000 nascidos vivos.

## O que você vai produzir

Uma tabela municipal com:

- **Óbitos infantis** (< 1 ano) por município (SIM/DATASUS).
- **Nascidos vivos** por município (SINASC/DATASUS) — denominador.
- **População total** por município (Censo 2022, IBGE).
- **Estabelecimentos SUS** por município (CNES/DATASUS).
- **Taxa por 1000 nascidos vivos** + densidade de equipamentos SUS por 10k habitantes.

## Setup

```bash
# como biblioteca, no seu projeto (o extra analysis traz Polars e o conversor do lake)
uv add "datasus-fetcher[analysis]" ibge-sidra-fetcher --index https://index.quantilica.com/simple/

# ou apenas a CLI, para o download e a conversão
quantilica install datasus --extra analysis
```

## A receita

### 1. Baixar e converter SIM, SINASC e CNES para um ano e uma UF

```bash
# Óbitos
quantilica datasus sync -o ./dados sim-do-cid10 --start 2022 --end 2022 --regions sp

# Nascidos vivos
quantilica datasus sync -o ./dados sinasc-dn --start 2022 --end 2022 --regions sp

# Cadastro de estabelecimentos
quantilica datasus sync -o ./dados cnes-st --start 2022-12 --end 2022-12 --regions sp

# Converte os três para o lake Parquet
quantilica datasus convert -i ./dados --lake ./lake
```

Os `.dbc` ficam em `dados/<dataset>/<período>/`, por exemplo `dados/sim-do-cid10/2022/sim-do-cid10_2022-sp@AAAAMMDD.dbc`, e o lake em `lake/datasus/<dataset>/`: `sim-do-cid10/ano=2022/`, `sinasc-dn/ano=2022/` e `cnes-st/ano=2022/mes=12/`. Os nomes das colunas ficam em minúsculas (`idade`, `codmunres`).

### 2. Baixar a população do SIDRA

```python
import polars as pl
from ibge_sidra_fetcher.fetcher import SidraClient
from ibge_sidra_fetcher.sidra import Formato, Parametro, Precisao

# População residente por município, Censo 2022 (agregado 9514, variável 93),
# no total de sexo, idade e forma de declaração da idade
with SidraClient(timeout=60) as client:
    param = Parametro(
        agregado="9514",
        territorios={"6": ["all"]},  # todos os municípios
        variaveis=["93"],
        periodos=["2022"],
        classificacoes={"2": ["6794"], "287": ["100362"], "286": ["113635"]},
        formato=Formato.A,
        decimais={"": Precisao.M},
    )
    rows = client.get(param.url())

populacao = (
    pl.DataFrame(rows[1:])  # a primeira linha é o cabeçalho descritivo
    .select(
        pl.col("D1C").str.slice(0, 6).alias("codigo_municipio"),  # 7 → 6 dígitos
        pl.col("V").cast(pl.Int64, strict=False).alias("populacao"),
    )
    .drop_nulls()
)
```

### 3. Abrir o lake do DATASUS

```python
from pathlib import Path

from quantilica.analytics.lake import scan_dataset

lake = Path("lake/datasus")
sim = scan_dataset(lake / "sim-do-cid10")
sinasc = scan_dataset(lake / "sinasc-dn")
cnes = scan_dataset(lake / "cnes-st")
```

`scan_dataset` devolve um `LazyFrame` e traz as partições Hive (`ano`, `mes`) como colunas. Para abrir um único `.dbc`, sem converter, use `datasus_fetcher.read_dbc("<arquivo>.dbc", dataset="sim-do-cid10")`, que devolve um DataFrame do Polars.

### 4. Calcular o indicador

```python
# SIM: o primeiro dígito de `idade` é a unidade; 0 a 3 (minutos, horas, dias, meses) = menos de 1 ano
obitos_infantis = (
    sim.filter(
        pl.col("idade").str.slice(0, 1).is_in(["0", "1", "2", "3"]),
        pl.col("tipobito") == "2",  # 2 = óbito não fetal
    )
    .group_by("codmunres")
    .agg(pl.len().alias("obitos_infantis"))
    .rename({"codmunres": "codigo_municipio"})
)

nascidos = (
    sinasc.group_by("codmunres")
    .agg(pl.len().alias("nascidos_vivos"))
    .rename({"codmunres": "codigo_municipio"})
)

# CNES: estabelecimentos com vínculo SUS (vinc_sus = "1")
estabelecimentos_sus = (
    cnes.filter(pl.col("vinc_sus") == "1")
    .group_by("codufmun")
    .agg(pl.len().alias("estabelecimentos_sus"))
    .rename({"codufmun": "codigo_municipio"})
)

painel = (
    nascidos.join(obitos_infantis, on="codigo_municipio", how="left")
    .join(estabelecimentos_sus, on="codigo_municipio", how="left")
    .collect()
    .join(populacao, on="codigo_municipio", how="inner")
    .with_columns(pl.col("obitos_infantis", "estabelecimentos_sus").fill_null(0))
    .with_columns(
        tmi_por_1000=pl.col("obitos_infantis") / pl.col("nascidos_vivos") * 1000,
        sus_por_10k=pl.col("estabelecimentos_sus") / pl.col("populacao") * 10_000,
    )
)

# Só municípios com pelo menos 100 nascidos vivos: abaixo disso a taxa oscila demais
print(
    painel.filter(pl.col("nascidos_vivos") >= 100)
    .sort("tmi_por_1000", descending=True)
    .head(20)
)
```

## O que está acontecendo

- **SIM `idade`** é um código de três dígitos: o primeiro é a unidade (`0` a `3`, de minutos a meses; `4`, anos; `5`, 100 anos ou mais) e os outros dois, a quantidade. Mortalidade infantil são os óbitos com unidade de `0` a `3`. Códigos iniciados em `4` já são de pessoas com 1 ano ou mais, e `999` é idade ignorada.
- **`codmunres`** (SIM e SINASC) e **`codufmun`** (CNES) são o **mesmo conceito**: o código IBGE de 6 dígitos do município. A nomenclatura do DATASUS varia entre sistemas.
- **População** do SIDRA usa o código IBGE de 7 dígitos; os 6 primeiros coincidem com o do DATASUS, e o join por `codigo_municipio` funciona depois do `str.slice(0, 6)`. O código `350000` (município ignorado) existe no SINASC e não na população: o `join` interno o deixa de fora.
- O resultado já é uma tabela municipal pronta para mapa coroplético ou regressão. Para outras UFs, repita o `sync` com outra sigla em `--regions` (a opção é repetível: `--regions sp --regions rj`).

## Pegadinhas

- **Códigos de município de 6 e de 7 dígitos.** SIM, SINASC e CNES usam 6 dígitos; o SIDRA usa 7 (com dígito verificador). Truncar o do SIDRA, como acima, é o caminho mais simples.
- **`idade` no SIM é codificada.** Não é número direto. O dicionário vem com `quantilica datasus sync sim-do-cid10 --docs` (e as tabelas auxiliares, com `--aux`).
- **Óbitos fetais.** O filtro `tipobito == "2"` do passo 4 deixa de fora os óbitos fetais (`1`); sem ele, natimortos entram na contagem de óbitos infantis.
- **CNES é foto mensal.** O dataset `cnes-st` mostra o estabelecimento no mês específico (aqui, dezembro de 2022). Para série, baixe vários meses e escolha a competência por município.
- **Mortalidade infantil é volátil em municípios pequenos.** Com poucas centenas de nascidos por ano, um único óbito move a taxa em vários pontos. Agregue por microrregião ou suavize com média móvel trianual.

## Variações

- **Razão de mortalidade materna** — use os óbitos maternos do dataset `sim-domat-cid10` divididos pelos nascidos do SINASC.
- **Mortalidade infantil por causa** — o dataset `sim-doinf-cid10` reúne os óbitos de menores de 1 ano; agregue por `causabas`.
- **Equidade regional** — junte com o IDHM (atlas Brasil) e veja desigualdade.

## Veja também

- [datasus-fetcher](../../fontes/saude/datasus-fetcher.md)
- [Cientista de dados de saúde pública](../perfis/cientista-saude.md) — atalhos para o seu perfil.
- [Proveniência](../../conceitos/proveniencia.md) — fundamental para auditar quais versões dos `.dbc` você usou.
