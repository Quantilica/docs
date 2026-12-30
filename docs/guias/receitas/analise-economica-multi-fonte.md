---
title: "Receita: análise econômica multi-fonte"
description: IPCA do IBGE, yields do Tesouro Direto e salários de admissão do Novo CAGED num painel macroeconômico mensal — modularidade em prática.
---

# Receita: Análise Econômica Multi-Fonte

Quando o juro real sobe, o salário real acompanha — ou o emprego paga a conta? Nenhuma fonte isolada responde: o IPCA mora no IBGE, os yields no Tesouro, os salários no CAGED. Esta receita monta o painel macroeconômico mensal com três ferramentas independentes, sem dependências cruzadas — **[Modularidade](../../conceitos/principios.md#modularidade)** saindo do princípio abstrato para a prática.

## Objetivo

Responder à pergunta: **como a taxa real dos títulos públicos se relaciona com o salário real de admissão ao longo do tempo?**

Para isso precisamos de:

- IPCA acumulado em 12 meses e o número-índice do IPCA (para deflacionar) — inflação realizada, como proxy da expectativa.
- Yield médio mensal do Tesouro IPCA+ (indexado ao IPCA) e do Tesouro Prefixado.
- Salário mediano de admissão do Novo CAGED, mês a mês, a preços constantes.

## Pré-requisitos

```bash
# como biblioteca, no seu projeto
uv add ibge-sidra-fetcher "pdet-fetcher[analysis]" "tesouro-direto-fetcher[analysis]" polars --index https://index.quantilica.com/simple/

# ou a CLI, para os downloads
quantilica install tesouro-direto --extra analysis
quantilica install pdet --extra analysis
```

Para `pdet-fetcher`, é necessário ter o binário `7z` no `PATH` (descompressão `.7z`).

## Pipeline

### 1. Baixar os dados do Tesouro e do CAGED

```bash
quantilica tesouro-direto sync taxas-dos-titulos-ofertados-pelo-tesouro-direto -o data/tesouro

# Novo CAGED (2020 em diante): cerca de 3,5 GB de movimentações, um arquivo por mês
quantilica pdet sync novo-caged -o data/pdet
quantilica pdet convert -i data/pdet --lake lake --dataset novo-caged-mov
```

Para um teste com poucos meses, gere o plano com `quantilica pdet check novo-caged -o data/pdet --out plano.json`, deixe no JSON só os itens que quiser e baixe com `quantilica pdet sync --from-plan plano.json -o data/pdet`. O painel final cobre os meses que as três fontes têm em comum.

O Novo CAGED chega ao lake em `lake/pdet/novo-caged-mov/ano=<ano>/mes=<mês>/novo-caged-mov_<AAAAMM>.parquet`, com as colunas tipadas (saldo inteiro, salário decimal, códigos como texto).

### 2. Buscar o IPCA via SIDRA

```python
from pathlib import Path

import polars as pl
from ibge_sidra_fetcher.fetcher import SidraClient
from ibge_sidra_fetcher.sidra import Formato, Parametro, Precisao

# IPCA: agregado 1737, variáveis 2265 (acumulado em 12 meses) e 2266 (número-índice)
param = Parametro(
    agregado="1737",
    territorios={"1": ["all"]},
    variaveis=["2265", "2266"],
    periodos=[],
    classificacoes={},
    formato=Formato.A,
    decimais={"": Precisao.M},
)
with SidraClient(timeout=60) as client:
    rows = client.get(param.url())

ipca = (
    pl.DataFrame(rows[1:])  # a primeira linha é o cabeçalho descritivo
    .select(
        (pl.col("D3C") + "01").str.strptime(pl.Date, "%Y%m%d").alias("month"),  # AAAAMM
        pl.col("D2C").alias("variavel"),
        pl.col("V").cast(pl.Float64, strict=False).alias("valor"),
    )
    .drop_nulls()
    .pivot(on="variavel", index="month", values="valor")
    .rename({"2265": "ipca_12m", "2266": "indice_ipca"})
    .sort("month")
)
```

### 3. Yields do Tesouro Direto

```python
from tesouro_direto_fetcher import reader
from tesouro_direto_fetcher.constants import Column as C

prices = reader.read_prices(
    next(Path("data/tesouro").rglob("taxas-dos-titulos*.csv"))
)

# Taxa de compra média por mês: IPCA+ (NTN-B Principal) e Prefixado (LTN)
yields_monthly = (
    prices.lazy()
    .with_columns(pl.col(C.REFERENCE_DATE.value).dt.truncate("1mo").alias("month"))
    .filter(pl.col(C.BOND_TYPE.value).is_in(["Tesouro IPCA+", "Tesouro Prefixado"]))
    .group_by("month", C.BOND_TYPE.value)
    .agg(pl.col(C.BUY_YIELD.value).mean().alias("yield_avg"))
    .collect()
    .pivot(on=C.BOND_TYPE.value, index="month", values="yield_avg")
    .rename({"Tesouro IPCA+": "yield_ipca_mais", "Tesouro Prefixado": "yield_prefixado"})
    .sort("month")
)
```

### 4. Salário de admissão no Novo CAGED

```python
from quantilica.analytics.lake import scan_dataset

caged = scan_dataset(Path("lake/pdet/novo-caged-mov"))

salario_admissao = (
    caged.filter(pl.col("saldo_movimentacao") == 1)  # +1 = admissão
    .with_columns(
        pl.date(pl.col("ano"), pl.col("mes").cast(pl.Int32), 1).alias("month"),
        pl.col("valor_salario").cast(pl.Float64),
    )
    .filter(pl.col("valor_salario") > 0)
    .group_by("month")
    .agg(pl.col("valor_salario").median().alias("salario_admissao"))
    .sort("month")
    .collect()
)
```

O salário (`valor_salario`) já vem como decimal no lake; o `cast` para `Float64` só facilita a mediana. A mediana, e não a média, porque a coluna traz valores absurdos que distorcem a média.

### 5. Combinar e analisar

```python
painel = (
    ipca.join(yields_monthly, on="month", how="inner")
    .join(salario_admissao, on="month", how="inner")
    .sort("month")  # o join não garante ordem; o deflator e o pct_change dependem dela
    .with_columns(
        # taxa real ex-post do Prefixado: (1 + nominal) / (1 + IPCA em 12 meses) - 1
        (
            ((1 + pl.col("yield_prefixado") / 100) / (1 + pl.col("ipca_12m") / 100) - 1)
            * 100
        ).alias("yield_real_prefixado"),
        # salário a preços do último mês do painel
        (
            pl.col("salario_admissao")
            / pl.col("indice_ipca")
            * pl.col("indice_ipca").last()
        ).alias("salario_real"),
    )
    .with_columns(
        # taxa real contratada do IPCA+ menos a taxa real ex-post do Prefixado
        (pl.col("yield_ipca_mais") - pl.col("yield_real_prefixado")).alias("diferenca"),
        # variação do salário real em 12 meses (exige meses consecutivos no painel)
        pl.col("salario_real").pct_change(12).mul(100).alias("salario_real_12m"),
    )
)

print(painel.tail(12))
painel.write_parquet("data/macro_mensal.parquet")
```

## O que esta receita demonstra

- **Modularidade**: três pacotes (`ibge-sidra-fetcher`, `tesouro-direto-fetcher`, `pdet-fetcher`) sem dependências cruzadas, compostos na camada do usuário.
- **Idempotência**: as etapas de extração são seguras para re-rodar — `quantilica tesouro-direto sync` e `quantilica pdet sync` pulam o que já está baixado e atualizado, e o `convert` pula o que já está no lake.
- **Reprodutibilidade**: o painel sai de arquivos locais com manifesto SHA-256 ao lado; quem refizer a análise com os mesmos arquivos obtém os mesmos números.
- **Volume sob controle**: o Novo CAGED tem dezenas de milhões de movimentações; o `scan_dataset` avalia o filtro e a agregação de forma preguiçosa sobre o lake, e só o resultado mensal vai para a memória.

## Pegadinhas

- **IPCA em 12 meses e yields não são da mesma natureza.** A taxa real ex-post compara o yield de hoje com a inflação já passada; é uma aproximação da taxa real esperada, não a taxa real contratada. Para esta, use a do próprio Tesouro IPCA+.
- **Os yields do Tesouro são médias das taxas de compra do mês.** Títulos de vencimentos diferentes entram na mesma média; para a análise de prazo, filtre um vencimento.
- **CAGED é fluxo, não estoque.** O salário de admissão descreve quem entrou naquele mês, não o salário médio da economia. Para o estoque, existe a RAIS, anual e bem mais pesada (dezenas de GB para a série completa).

## Variações

- **Saldo de emprego**: some `saldo_movimentacao` por mês (admissões menos desligamentos) em vez do salário.
- **Adicionar PIB**: tabela SIDRA 1620 (índice de volume trimestral do PIB, variável 583; confira com `quantilica ibge-sidra info 1620`). Útil para testar a correlação do yield com o ciclo econômico.
- **Recortar por estado ou setor**: filtre o CAGED por `uf` (código IBGE de 2 dígitos) ou `secao` (seção da CNAE) antes de agregar.

## Saiba mais

- **[ibge-sidra-fetcher](../../fontes/ibge/ibge-sidra-fetcher.md)** — cliente SIDRA detalhado.
- **[tesouro-direto-fetcher](../../fontes/tesouro/tesouro-direto-fetcher.md)** — análise Tesouro Direto.
- **[pdet-fetcher](../../fontes/trabalho/pdet-fetcher.md)** — RAIS e CAGED.
- **[Cálculo de Retornos de Renda Fixa](../../conceitos/calculo-retornos-renda-fixa.md)** — matemática por trás de yield real, duration, FIFO.
- **[Arquitetura do Ecossistema](../../conceitos/arquitetura.md)** — padrão multi-fonte ELT.
