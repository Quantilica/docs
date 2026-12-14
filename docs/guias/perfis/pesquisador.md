---
title: Pesquisador acadêmico — caminho rápido na Quantilica
description: Séries longas, snapshots versionados, reprodutibilidade defensável em peer review. A stack Quantilica para ciência rigorosa.
---

# Pesquisador acadêmico

Você publica em journals, defende tese, ou produz nota técnica que será lida em audiência pública. Reprodutibilidade não é luxo — é requisito de defesa. Sua dor é específica: provar, três anos depois, que o número da Tabela 4 veio de uma versão exata do dado oficial que, na época, era diferente da atual.

## Suas três dores

| Dor | A ferramenta |
|---|---|
| Provar com qual versão de dado uma análise foi feita | **[Proveniência & Manifestos](../../conceitos/proveniencia.md)** |
| Reproduzir um paper de 2019 com dados de 2019, não de 2026 | **[`quantilica-sql`](../../fundacoes/quantilica-sql.md#sidra-ibge_sidra)** (versões por arquivo e `dados_em`) |
| Séries longas com revisões silenciosas do IBGE/DATASUS | **[`quantilica-core`](../../fundacoes/quantilica-core.md)** (manifestos SHA-256) |

## Por onde começar

1. **5 minutos:** leia [Proveniência & Manifestos](../../conceitos/proveniencia.md). É o coração metodológico do ecossistema para o seu caso de uso.
2. **15 minutos:** baixe um dataset (Quickstart [IBGE](../../quickstart.md) ou [Saúde](../../quickstart.md)) e abra o `.manifest.json` que ficou ao lado. É exatamente isso que você anexa ao apêndice de replicação.
3. **30 minutos:** se você trabalha com IBGE, suba o `quantilica-sql` em PostgreSQL e carregue o bruto com `--historico` — `dados_em('2024-01-15', '<tabela>')` reproduz um snapshot histórico exato (veja a receita [Time Travel](../receitas/time-travel.md)).

### Auditar uma análise pelo manifesto

```python
import json
from pathlib import Path

# Manifesto gravado automaticamente ao lado de cada download (<arquivo>.manifest.json)
manifest = json.loads(
    Path("data/ibge-sidra/t-7060/t-7060_p-202610_f-a_n1-all_v-all_c315-all@20261112.json.manifest.json").read_text()
)

print(manifest["sha256"])      # hash SHA-256 do arquivo baixado
print(manifest["url"])         # URL exata da fonte
print(manifest["fetched_at"])  # momento do download (UTC)
print(manifest["producer"])    # pacote que gerou o dado
print(manifest["source_meta"]["last_modified"])  # data de modificação informada pela fonte

# Cole esses valores no apêndice de replicação do paper
```

O campo `producer_version` existe no esquema do manifesto, mas os manifestos que o `sync` grava hoje o trazem vazio (`null`): anote a versão do fetcher na metodologia você mesmo (`uv pip show <pacote>`).

```sql
-- Reproduzir snapshot histórico exato (quantilica-sql, tabela 1737 do SIDRA)
SELECT *
FROM ibge_sidra.dados_em(DATE '2024-01-15', '1737');  -- data de corte do paper e a tabela
```

## O conceito que importa para você

> **[Reprodutibilidade](../../conceitos/principios.md#reprodutibilidade)** — toda transformação é determinística e auditável. Manifesto SHA-256, hash embarcado no Parquet, versão de cada arquivo (`modificacao`, `sha256`) preservada no warehouse. É a infraestrutura mínima para que outro pesquisador, em outra década, refaça seus números sem chamar você.

## Padrões para defesa de tese

- **Versione manifestos no git do paper.** O arquivo bruto pode estar no Zenodo, em S3, no HD externo. Mas o `.manifest.json` (SHA-256 + URL + timestamp) entra no repositório de replicação. É leve e suficiente.
- **Anexe a query SQL com `dados_em(snapshot_date, tabela)`.** Se você usa o `quantilica-sql`, deixe explícita a data de corte. O grupo do referee consegue reproduzir mesmo se o IBGE revisar a série amanhã.
- **Sempre cite a versão do fetcher.** O manifesto guarda o `producer`, mas não a versão (`producer_version` vem vazio): registre-a você, com `uv pip show <pacote>`. Reportar isso na metodologia é o mínimo defensável.
- **Cuidado com agregações pré-pandemia.** Vários datasets têm quebras estruturais em 2020. Sinalize datas de corte ou use dummies — não esconda.

## Caminho de aprofundamento

- [Proveniência & Manifestos](../../conceitos/proveniencia.md) — time travel real.
- [Princípios de Design](../../conceitos/principios.md) — todos os cinco; reprodutibilidade só funciona se os outros quatro também.
- [`quantilica-sql` — SIDRA](../../fundacoes/quantilica-sql.md#sidra-ibge_sidra) — versões por arquivo e snapshots históricos com `dados_em`.
