---
title: Analista macroeconômico — caminho rápido na Quantilica
description: Indicadores, séries longas, painéis e relatórios. As 3 ferramentas e a receita inicial para quem faz acompanhamento macro do Brasil.
---

# Analista macroeconômico

Você acompanha PIB, IPCA, desemprego, juros e câmbio. Tira gráficos para reuniões semanais, escreve notas, alimenta modelos de projeção. Seu inimigo silencioso é dado obsoleto, série revisada sem aviso, e quinze fontes diferentes em quinze formatos.

## Suas três dores

| Dor | A ferramenta |
|---|---|
| Coletar IPCA, PIB, PNAD, IBC-Br sem virar especialista em URL do SIDRA | **[`ibge-sidra-fetcher`](../../fontes/ibge/ibge-sidra-fetcher.md)** |
| Yield curve, retorno de carteira de renda fixa, prêmio de risco fiscal | **[`tesouro-direto-fetcher`](../../fontes/tesouro/tesouro-direto-fetcher.md)** + **[`rtn-fetcher`](../../fontes/tesouro/rtn-fetcher.md)** |
| Reproduzir o número exato de um relatório anterior depois que a fonte revisou | **[Proveniência & Manifestos](../../conceitos/proveniencia.md)** |

## Por onde começar

1. **5 minutos:** baixe IPCA pelo [Quickstart aba IBGE](../../quickstart.md). Confirme que a API responde e que sua máquina está pronta.
2. **15 minutos:** rode a receita **[Curva de Phillips brasileira](../receitas/curva-phillips.md)** — IPCA × PNAD-C mensal, gráfico pronto.
3. **30 minutos:** monte o painel multi-fonte da receita **[Análise Econômica Multi-Fonte](../receitas/analise-economica-multi-fonte.md)** — IBGE + Tesouro + CAGED em um único fluxo.

### IPCA em 10 linhas

```python
from ibge_sidra_fetcher.fetcher import SidraClient
from ibge_sidra_fetcher.sidra import Parametro, Formato, Precisao
import polars as pl

param = Parametro(
    agregado="1737",               # IPCA, série histórica desde dez/1979
    territorios={"1": ["all"]},    # Brasil
    variaveis=["63"],              # variação mensal (%); 2265 = acumulado em 12 meses
    periodos=[],
    classificacoes={},
    formato=Formato.A,
    decimais={"": Precisao.M},
)
with SidraClient(timeout=60) as client:
    rows = client.get(param.url())

df = pl.DataFrame(rows[1:])  # a primeira linha é o cabeçalho descritivo
print(df.select(["D3N", "V"]).tail(12))  # últimos 12 meses
```

## O conceito que importa para você

> **[Reprodutibilidade](../../conceitos/principios.md#reprodutibilidade)** — o IBGE revisa séries históricas com frequência. Sem proveniência, o número do relatório de janeiro não bate com o número da auditoria de junho. Saiba como o manifesto SHA-256 resolve isso na página [Proveniência](../../conceitos/proveniencia.md).

## Padrões que economizam tempo

- **Cacheie metadados** com `save_agregado`/`load_agregado` — eles mudam pouco. Salve uma vez, recarregue do disco nas próximas execuções.
- **Filtre períodos no servidor** — não baixe a série inteira se você só precisa dos últimos 5 anos. Use `Parametro(periodos=["202301", ...])`.
- **Abra o cliente com `with` (ou `async with`)** — fora do gerenciador de contexto, cada requisição abre uma conexão nova: 1.154 ms contra 139 ms por requisição no `SidraClient`. O `AsyncSidraClient` não mostrou ganho consistente sobre o síncrono na busca de metadados de 8 agregados; veja a [medição](https://github.com/Quantilica/docs/tree/main/benchmarks).

## Caminho de aprofundamento

- [`quantilica-pipelines`](../../fundacoes/quantilica-pipelines.md) — catálogo de pipelines (macro, setorial e IBGE) prontos para carregar em PostgreSQL.
- [`quantilica-sql`](../../fundacoes/quantilica-sql.md) — quando seu fluxo virou pipeline e você quer warehouse com as revisões preservadas.
- [Todas as receitas](../receitas/index.md) — receitas que você pode parafrasear.
