---
title: quantilica-sdk
description: SDKs oficiais da API v2 da Quantilica em Python (quantilica.api) e R (quantilica) para séries temporais, revisões, busca, lote, painéis e SDMX.
---

# `quantilica-sdk` — SDKs oficiais da API v2

Clientes oficiais para consumir a [API v2 da Quantilica](https://quantilica.com/developers) em **Python** e **R** a partir de um único repositório (`Quantilica/quantilica-sdk`).

| Linguagem | Pacote | Instalação |
|---|---|---|
| Python (>= 3.12) | `quantilica-sdk` (módulo `quantilica.api`) | `uv add quantilica-sdk` |
| R (>= 4.1) | `quantilica` | `pak::pak("Quantilica/quantilica-sdk/r")` |

## Python (`quantilica.api`)

O pacote usa o namespace `quantilica.api` (sem `__init__.py` no nível `quantilica`), convivendo no mesmo ambiente com `quantilica-core` e `quantilica-cli`.

```bash
uv add quantilica-sdk
# Extras opcionais para DataFrames:
uv add "quantilica-sdk[polars]"
uv add "quantilica-sdk[pandas]"
```

```python
import os
from quantilica.api import Quantilica

q = Quantilica(api_key=os.environ["QUANTILICA_API_KEY"])

# Metadados e observações (IPCA mensal, BCB-SGS 433)
serie = q.series("bcb:433")
print(serie.metadata()["label"])

obs = serie.observations(start="2024-01-01", ops="yoy_pct")
df = obs.to_polars()  # ou obs.to_pandas()

# Valores como o portal os conhecia (vintage) e eventos de revisão
obs_vintage = serie.observations(vintage="2025-04-01")
revs = serie.revisions(since="2025-01-01", limit=500)

# Lote, busca e painéis
lote = q.batch(["bcb:432", "bcb:433"], start="2024-01-01")
q.search(query="ipca", source="bcb")
q.dashboards(slug="meu-painel", data=True)
```

## R (`quantilica`)

Retorna `tibble`s prontos para `dplyr`/`ggplot2`, lendo `QUANTILICA_API_KEY` do ambiente por padrão.

```r
# install.packages("pak")
pak::pak("Quantilica/quantilica-sdk/r")

library(quantilica)

client <- quantilica_client()
quantilica_series(client, "bcb:433")$label
ipca <- quantilica_observations(client, "bcb:433", start = "2024-01-01", ops = "yoy_pct")
revs <- quantilica_revisions(client, "bcb:433", since = "2025-01-01")
lote <- quantilica_batch(client, c("bcb:432", "bcb:433"), start = "2024-01-01")
```

## Comportamento padrão

- **Repetição e cota:** retentativa automática com backoff e respeito a `Retry-After` em HTTP `429`/`5xx`; erro tipado quando a cota mensal se esgota.
- **Cache condicional:** suporte a `ETag` (`If-None-Match` / `304 Not Modified`) sem custo redundante de payload.
- **SDMX 2.1.0:** `format="sdmx-json"` para conjuntos publicados (`cs:` e `panel:`) e `structure()` sem envio de credencial.
