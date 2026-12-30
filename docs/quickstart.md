---
title: Quickstart — Dados públicos brasileiros em 5 minutos
description: Instale uma ferramenta Quantilica, baixe um dataset real e analise. Cinco caminhos prontos para IBGE, Tesouro, Saúde, Clima e BCB.
---

# Comece em 5 minutos

Cinco caminhos prontos para baixar e analisar um dataset público real, do zero. Escolha o domínio mais próximo do seu trabalho — todos seguem o mesmo padrão.

## Pré-requisitos

- **Python 3.12+**
- **[uv](https://github.com/astral-sh/uv)** para gerenciar ambientes (recomendado).

```bash
# Instala a CLI unificada
uv tool install quantilica-cli

# Instala o fetcher desejado sob demanda
quantilica install comex
```

Para usar os fetchers como bibliotecas Python dentro do seu projeto:

```bash
uv add comex-fetcher --index https://index.quantilica.com/simple/
```

---

=== "IBGE — IPCA"

    Baixa os metadados completos do IPCA (agregado 1737, série histórica desde dezembro de 1979) e mostra a estrutura: variáveis, períodos disponíveis e localidades cobertas.

    ```bash
    uv add ibge-sidra-fetcher --index https://index.quantilica.com/simple/
    ```

    ```python
    from ibge_sidra_fetcher.fetcher import SidraClient

    with SidraClient() as client:
        agregado = client.get_agregado(1737)  # IPCA

        print(f"Agregado: {agregado.nome}")
        print(f"Periodicidade: {agregado.periodicidade.frequencia}")
        print(f"Variáveis: {len(agregado.variaveis)}")
        print(f"Períodos disponíveis: {len(agregado.periodos)}")
        print(f"Localidades cobertas: {len(agregado.localidades)}")

        for p in agregado.periodos[-5:]:
            print(f"  {p.id}  ({p.data_inicio} → {p.data_fim})")
    ```

    Saída esperada: o nome do agregado, frequência mensal, 6 variáveis (número-índice, variação mensal e variações acumuladas em 3 meses, 6 meses, no ano e em 12 meses), mais de 500 períodos mensais (um a mais a cada mês), uma localidade (o Brasil) e os últimos 5 períodos com data de início e fim já parseadas. O mesmo resumo sai pela CLI com `quantilica ibge-sidra info 1737` e `quantilica ibge-sidra periods 1737`.

    **Próximos passos:**

    - [Construa uma URL `/values` SIDRA com `Parametro`](fontes/ibge/ibge-sidra-fetcher.md)
    - [Carregue tudo em PostgreSQL com `quantilica-sql`](fundacoes/quantilica-sql.md#sidra-ibge_sidra)
    - [Use um pipeline pronto do catálogo](fundacoes/quantilica-pipelines.md)

=== "Tesouro — Yield Curve"

    Baixa o histórico completo de taxas e preços do Tesouro Direto via API CKAN, lê com Polars e plota a yield curve por tipo de título.

    ```bash
    uv add "tesouro-direto-fetcher[analysis]" --index https://index.quantilica.com/simple/
    ```

    ```python
    from pathlib import Path
    from tesouro_direto_fetcher import reader, plot

    # Baixe antes pela CLI: quantilica tesouro-direto sync taxas-dos-titulos-ofertados-pelo-tesouro-direto -o ./dados
    dest = Path("./dados")

    csv = next(dest.rglob("taxas-*.csv"))
    df = reader.read_prices(csv)

    chart = plot.plot_prices(df, bond_type="Tesouro Selic", variable="buy_yield")
    chart.save("selic.html")
    ```

    Saída esperada: o CSV em `./dados/taxas-dos-titulos-ofertados-pelo-tesouro-direto/` (com o manifesto ao lado), um DataFrame com colunas tipadas (`bond_type`, `maturity_date`, `reference_date`, `buy_yield`, `sell_yield`, `buy_price`, `sell_price`, `base_price`) e um arquivo `selic.html` com a curva pronta para abrir no navegador.

    **Próximos passos:**

    - [Calcule retornos GIPS-compliant](conceitos/calculo-retornos-renda-fixa.md)
    - [Combine com o RTN para a foto fiscal mensal](fontes/tesouro/rtn-fetcher.md)

=== "Saúde — DATASUS"

    Baixa os microdados do SIH-RD (Internações Hospitalares) de São Paulo para o primeiro trimestre de 2024 e converte para Parquet. O recorte por período e UF importa: o DATASUS publica centenas de gigabytes, e cada mês do SIH-RD de São Paulo pesa cerca de 17 MB.

    A descompactação do formato `.dbc` do DATASUS usa uma extensão nativa em Rust, que já vem compilada nos pacotes (Linux, macOS e Windows, Python 3.12 ou superior): não há compilador nem dependência de sistema para instalar.

    ```bash
    quantilica install datasus --extra analysis
    # para rodar os trechos Python no seu projeto: uv add "datasus-fetcher[analysis]" --index https://index.quantilica.com/simple/
    ```

    ```bash
    quantilica datasus sync sih-rd \
        -o ./dados \
        --start 2024-01 \
        --end 2024-03 \
        --regions sp \
        --threads 4

    quantilica datasus convert -i ./dados --lake ./lake
    ```

    Para ver o que seria baixado antes (arquivos e tamanhos), acrescente `--dry-run` ao `sync`.

    Saída esperada: um arquivo `.dbc` por mês e UF, em `./dados/sih-rd/<AAAAMM>/sih-rd_<AAAAMM>-sp@<AAAAMMDD>.dbc`, cada um com o manifesto SHA-256 ao lado; e o Parquet em `./lake/datasus/sih-rd/ano=2024/mes=01/sih-rd_202401.parquet` (um por mês).

    ```python
    from pathlib import Path

    import polars as pl
    from quantilica.analytics.lake import scan_dataset

    sih = scan_dataset(Path("lake/datasus/sih-rd"))

    # Diagnósticos principais mais frequentes
    print(
        sih.group_by("diag_princ")
        .agg(pl.len().alias("internacoes"), pl.col("val_tot").sum().alias("valor_total"))
        .sort("internacoes", descending=True)
        .head(5)
        .collect()
    )
    ```

    Para abrir um único `.dbc` sem converter o diretório, use `datasus_fetcher.read_dbc` (extra `analysis`):

    ```python
    from datasus_fetcher import read_dbc

    df = read_dbc("dados/sih-rd/202401/sih-rd_202401-sp@20250209.dbc", dataset="sih-rd")
    ```

    **Próximos passos:**

    - [Veja os datasets disponíveis para download](fontes/saude/datasus-fetcher.md) (113 no catálogo, de SIM e SINASC a SIA, CNES e SINAN)
    - [Cruze óbitos do SIM com população do SIDRA](guias/receitas/mortalidade-sus.md)

=== "Clima — INMET"

    O BDMEP publica um ZIP por ano, de 2000 até hoje: cerca de 2 GB no total, e de 90 a 120 MB para um ano recente. O `sync` sem filtro baixa todos; aqui você gera o plano, fica com dois anos e converte para Parquet, com encoding, cabeçalhos e valores ausentes já tratados.

    ```bash
    quantilica install inmet --extra analysis
    # para rodar o trecho Python no seu projeto: uv add "inmet-fetcher[analysis]" --index https://index.quantilica.com/simple/
    ```

    ```bash
    # Plano com todos os ZIPs; o recorte fica com 2022 e 2023
    quantilica inmet check bdmep -o ./dados --out plano.json
    python -c "import json; p = json.load(open('plano.json')); p['items'] = [i for i in p['items'] if i['entry']['year'] in (2022, 2023)]; json.dump(p, open('plano.json', 'w'))"

    quantilica inmet sync --from-plan plano.json -o ./dados
    quantilica inmet convert -i ./dados --lake ./lake
    ```

    Para baixar tudo, use `quantilica inmet sync -o ./dados --workers 4`; `--dry-run` lista os arquivos sem baixar.

    Saída esperada: os ZIPs em `./dados/bdmep/<ano>/` e um Parquet por ano em `./lake/inmet/bdmep/ano=<ano>/inmet-bdmep_<ano>.parquet`, com colunas em `snake_case`, `data_hora_observacao` em UTC e ausência de medida como nulo.

    ```python
    from pathlib import Path

    import polars as pl
    from quantilica.analytics.lake import scan_dataset

    bdmep = scan_dataset(Path("lake/inmet/bdmep"))

    # Temperatura média do ar por UF e ano
    print(
        bdmep.group_by("sigla_uf", "ano")
        .agg(pl.col("temperatura_ar").mean())
        .sort("sigla_uf", "ano")
        .collect()
    )
    ```

    Para ler direto dos ZIPs, com filtros por UF, estação e período, sem passar pelo lake, use `inmet_fetcher.read` (extra `analysis`).

    **Próximos passos:**

    - [Filtrar por estação e período](fontes/clima/inmet-fetcher.md)
    - [Séries climáticas do Nordeste](guias/receitas/estiagem-nordeste.md)

=== "BCB — Câmbio e Selic"

    Baixa séries macroeconômicas do SGS/BCB — câmbio USD/BRL diário e Selic acumulada no mês — como JSONs com manifesto de proveniência.

    ```bash
    quantilica install bcb-sgs
    ```

    ```bash
    # Câmbio USD/BRL (série 1, diária — varredura retroativa ano a ano)
    quantilica bcb-sgs series sync 1 -f D -o ./dados

    # Selic acumulada no mês (série 4390)
    quantilica bcb-sgs series sync 4390 -f M -o ./dados
    ```

    Saída esperada: um JSON por série em `./dados/`, cada um acompanhado de manifesto SHA-256. A série 11 (taxa Selic diária) é diária; para juntar com séries mensais, use a 4390, como na [receita da taxa real](guias/receitas/taxa-real-ipca-selic.md). Descubra outros IDs com `quantilica bcb-sgs series search "<termo>"`.

    **Próximos passos:**

    - [Catálogo completo de metadados e séries importantes](fontes/bcb/bcb-sgs-fetcher.md)
    - [Carregue em PostgreSQL com histórico de revisões](fundacoes/quantilica-sql.md#bcb-sgs-bcb_sgs)
    - [Use um pipeline pronto do catálogo](fundacoes/quantilica-pipelines.md)

---

## Outras fontes

Os cinco caminhos acima são portas de entrada. O ecossistema cobre ainda comércio exterior ([Comex](fontes/comex/comex-fetcher.md)), mercado de trabalho ([CAGED/RAIS](fontes/trabalho/pdet-fetcher.md)), aviação civil ([ANAC](fontes/aviacao/anac-fetcher.md)), petróleo e combustíveis ([ANP](fontes/petroleo/anp-fetcher.md)), educação ([INEP](fontes/educacao/inep-fetcher.md)) empresas ([RFB-CNPJ](fontes/empresas/rfb-cnpj-fetcher.md)), mercado de capitais ([CVM](fontes/mercado-capitais/cvm-fetcher.md)) e eleições ([TSE](fontes/politica/tse-fetcher.md)) — todos instaláveis com `quantilica install <fonte>`.

---

## O que vem junto, de graça

Toda ferramenta Quantilica entrega o mesmo conjunto de garantias — você não precisa pedir:

- **Retry automático** com backoff exponencial em qualquer erro de rede.
- **Proveniência SHA-256** em manifestos `.manifest.json` ao lado de cada arquivo baixado.
- **Saída tipada** em Parquet (via [`quantilica-analytics`](fundacoes/quantilica-analytics.md)) ou dataclasses Python.
- **Logging estruturado** consistente em toda a stack.
- **Idempotência** — rodar duas vezes não baixa duas vezes.

Esses comportamentos vêm do pacote de fundação [`quantilica-core`](fundacoes/quantilica-core.md). Você nunca precisa configurar isso à mão.

---

## Próximos passos

1. **[Princípios de Design](conceitos/principios.md)** — entenda por que o sistema tem essa forma.
2. **[Receitas](guias/receitas/index.md)** — receitas que combinam múltiplos domínios.
3. **[Arquitetura](conceitos/arquitetura.md)** — como `-fetcher`, `-sql` e `-pipelines` se conectam.
