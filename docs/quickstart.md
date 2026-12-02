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

    Baixa os metadados completos do IPCA-15 (agregado 1705) e mostra a estrutura: períodos disponíveis, localidades cobertas, variáveis.

    ```bash
    uv add ibge-sidra-fetcher --index https://index.quantilica.com/simple/
    ```

    ```python
    from ibge_sidra_fetcher.fetcher import SidraClient

    with SidraClient() as client:
        agregado = client.get_agregado(1705)  # IPCA-15

        print(f"Agregado: {agregado.nome}")
        print(f"Periodicidade: {agregado.periodicidade.frequencia}")
        print(f"Períodos disponíveis: {len(agregado.periodos)}")
        print(f"Localidades cobertas: {len(agregado.localidades)}")

        ultimos = agregado.periodos[-5:]
        for p in ultimos:
            print(f"  {p.id}  ({p.data_inicio} → {p.data_fim})")
    ```

    Saída esperada: nome do agregado, frequência mensal, ~84 períodos, dezenas de localidades, e os últimos 5 períodos com data de início e fim já parseados.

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

    # Baixe antes pela CLI: quantilica td sync taxas-dos-titulos-ofertados-pelo-tesouro-direto -o ./dados
    dest = Path("./dados")

    csv = next(dest.rglob("taxas-*.csv"))
    df = reader.read_prices(csv)

    chart = plot.plot_prices(df, bond_type="Tesouro Selic", variable="buy_yield")
    chart.save("selic.html")
    ```

    Saída esperada: CSV baixado em `./dados/`, DataFrame com colunas tipadas, e um arquivo `selic.html` com a curva pronta para abrir no navegador.

    **Próximos passos:**

    - [Calcule retornos GIPS-compliant](conceitos/calculo-retornos-renda-fixa.md)
    - [Combine com o RTN para a foto fiscal mensal](fontes/tesouro/rtn-fetcher.md)

=== "Saúde — DATASUS"

    Baixa os microdados do SIH-RD (Internações Hospitalares) para São Paulo nos últimos 3 anos. Sem dependências externas — `datasus-fetcher` roda em Python puro.

    ```bash
    quantilica install datasus
    ```

    ```bash
    quantilica datasus sync sih-rd \
        -o ./dados \
        --start 2022-01 \
        --end 2024-12 \
        --regions sp \
        --threads 4
    ```

    Saída esperada: dezenas de arquivos `.dbc` em `./dados/sih-rd/`, com retry automático, verificação de integridade e versionamento por data.

    Para abrir os `.dbc`, use o leitor `pyreaddbc` ou a conversão via [`quantilica-analytics`](fundacoes/quantilica-analytics.md).

    **Próximos passos:**

    - [Liste todos os 113 datasets disponíveis](fontes/saude/datasus-fetcher.md)
    - [Cruze óbitos do SIM com população do SIDRA](guias/receitas/index.md)

=== "Clima — INMET"

    Baixa um intervalo de anos do BDMEP em paralelo, com encoding e cabeçalhos já tratados, e exporta direto em Parquet.

    ```bash
    quantilica install inmet
    ```

    ```bash
    quantilica inmet sync -o ./dados --workers 4
    inmet-fetcher read -o ./dados --uf SP,RJ --save-as sudeste.parquet
    ```

    Saída esperada: ZIPs anuais baixados, dados unificados em `sudeste.parquet` com colunas em `snake_case`, `datetime` nativo e valores nulos limpos.

    **Próximos passos:**

    - [Filtrar por estação e período](fontes/clima/inmet-fetcher.md)
    - [Series climáticas históricas + IPCA agrícola](guias/receitas/index.md)

=== "BCB — Câmbio e Selic"

    Baixa séries macroeconômicas do SGS/BCB — câmbio USD/BRL diário e Selic mensal — como JSONs com manifesto de proveniência.

    ```bash
    quantilica install bcb-sgs
    ```

    ```bash
    # Câmbio USD/BRL (série 1, diária — varredura retroativa ano a ano)
    quantilica bcb-sgs series sync 1 -f D -o ./dados

    # Selic mensal (série 11)
    quantilica bcb-sgs series sync 11 -f M -o ./dados
    ```

    Saída esperada: JSONs por série em `./dados/`, cada um acompanhado de manifesto SHA-256. Descubra outros IDs com `quantilica bcb-sgs series search "<termo>"`.

    **Próximos passos:**

    - [Catálogo completo de metadados e séries importantes](fontes/bcb/bcb-sgs-fetcher.md)
    - [Carregue em PostgreSQL com histórico de revisões](fundacoes/quantilica-sql.md#bcb-sgs-bcb_sgs)
    - [Use um pipeline pronto do catálogo](fundacoes/quantilica-pipelines.md)

---

## Outras fontes

Os cinco caminhos acima são portas de entrada. O ecossistema cobre ainda comércio exterior ([Comex](fontes/comex/comex-fetcher.md)), mercado de trabalho ([CAGED/RAIS](fontes/trabalho/pdet-fetcher.md)), aviação civil ([ANAC](fontes/aviacao/anac-fetcher.md)), petróleo e combustíveis ([ANP](fontes/petroleo/anp-fetcher.md)), educação ([INEP](fontes/educacao/inep-fetcher.md)) empresas ([RFB-CNPJ](fontes/empresas/rfb-cnpj-fetcher.md)), mercado de capitais ([CVM](fontes/mercado-capitais/cvm-fetcher.md) e [B3](fontes/mercado-capitais/b3-fetcher.md)) e eleições ([TSE](fontes/politica/tse-fetcher.md)) — todos instaláveis com `quantilica install <fonte>`.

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
2. **[Cookbook](guias/receitas/index.md)** — receitas que combinam múltiplos domínios.
3. **[Arquitetura](conceitos/arquitetura.md)** — como `-fetcher`, `-sql` e `-pipelines` se conectam.
