---
title: quantilica-analytics
description: Camada analítica da Quantilica — leitura multi-formato, conversão Parquet tipada e proveniência injetada.
---

# `quantilica-analytics`

Camada de processamento e padronização analítica da Quantilica. Transforma arquivos brutos baixados pelos coletores em ativos analíticos prontos para consumo — Parquet tipado, com proveniência embarcada no próprio header do arquivo.

> **Por que separado do core?** Porque processamento analítico exige Polars, PyArrow e DuckDB — somando 50 MB+ de dependências binárias. Quem só quer baixar dados não deveria pagar esse preço. A divisão `quantilica-core` (leve) / `quantilica-analytics` (pesado) é deliberada.

## Instalação

```bash
uv add quantilica-analytics --index https://index.quantilica.com/simple/

# com o extra geo (geopandas, pyogrio, pyproj e shapely): shapefile, GeoPackage, reprojeção e saneamento de geometria
uv add "quantilica-analytics[geo]" --index https://index.quantilica.com/simple/
```

## Da bagunça ao Parquet em uma chamada

Você baixou um arquivo com um coletor Quantilica. Ao lado dele há um `.manifest.json`. Para converter para Parquet com proveniência preservada:

```python
from quantilica.core.manifests import DownloadManifest
from quantilica.analytics.reader import read_brazilian_csv
from quantilica.analytics.writer import to_parquet

manifest = DownloadManifest.from_file(
    source_id="ibge",
    dataset_id="sidra",
    url="https://servicodados.ibge.gov.br/...",
    file_path="data/raw/dataset.csv",
    producer="my-pipeline",
)

df = read_brazilian_csv("data/raw/dataset.csv")
to_parquet(df, "data/processed/dataset.parquet", manifest=manifest)
```

O `.parquet` resultante já contém, no próprio header (key-value metadata):

- O SHA-256 do arquivo bruto original.
- A URL de origem e o `producer` que baixou.
- O timestamp do download.
- A identidade do contrato (id e versão), se um `DataContract` foi usado — ver seção abaixo.

Isso é **prova de proveniência**: meses depois, você consegue provar exatamente qual versão do dado oficial foi usada em uma análise. Reprodutibilidade que sobrevive a mudanças silenciosas das fontes.

## Recursos

- **Leitores dos formatos do governo**: CSV de dados abertos, `read_dbf` e `read_dbc` (DBF e DBC do DATASUS) e os layouts de largura fixa (veja [Leitura](#leitura-de-formatos-do-governo) abaixo).
- **Fallback de encoding**: se o encoding pedido falhar, recua para `latin-1` — sem ter que adivinhar.
- **Parquet otimizado**: compressão `zstd` e metadados de proveniência. `partition_by` não é suportado, porque a escrita é atômica.
- **Data Contracts**: validação preventiva de schema — erro imediato se a fonte oficial alterar o layout.
- **Proveniência injetada**: manifesto do `quantilica-core` embutido no header do Parquet.
- **Motor do lake Hive**: escrita particionada com troca atômica, conversão por especificação, construção retomável e auditoria (veja [Lake](#motor-do-lake-hive) abaixo).
- **Geografia**: dimensões canônicas de municípios e UFs, códigos IBGE de 6 e 7 dígitos e utilitários de geometria (veja [Geo](#geografia-geo)).

## Data Contracts

Um `DataContract` declara as colunas e tipos esperados de um dataset. Serve para dois fins:

- **Travar tipos antes de gravar Parquet.** `contract.cast(df)` força cada coluna ao dtype declarado, garantindo que Parquets do mesmo dataset tenham schemas idênticos entre execuções.
- **Detectar regressões da fonte oficial.** `contract.validate(df)` falha imediatamente se a fonte mudar nome de coluna ou tipo — você nunca grava um Parquet corrompido.

### Definindo um contrato

```python
import polars as pl
from quantilica.analytics.schema import DataContract, Field

SGS_CONTRACT = DataContract(
    dataset_id="bcb-sgs",
    fields=[
        Field(name="series_id", dtype=pl.Int64),
        Field(name="date", dtype=pl.Date),
        Field(name="value", dtype=pl.Float64, required=False),
        Field(name="date_end", dtype=pl.Date, required=False),
    ],
    metadata={"source": "bcb", "system": "sgs"},
)
```

`required=False` permite que a coluna esteja ausente (mas, quando presente, o tipo é validado).

### Cast: travar tipos na ingestão

```python
df = pl.DataFrame({"series_id": [11, 11], "date": [...], "value": [4.5, 4.6]})
df = SGS_CONTRACT.cast(df)
# Garante series_id=Int64, date=Date, value=Float64
to_parquet(df, "output.parquet", manifest=manifest)
```

O `cast` fixa o dtype independentemente da amostra: sem ele, o tipo depende do que o Polars infere de cada arquivo, e Parquets do mesmo dataset podem sair com schemas divergentes.

### Validate: falhar cedo quando a fonte muda

```python
import pytest

def test_sgs_schema_did_not_drift():
    df = pl.read_parquet("output.parquet")
    SGS_CONTRACT.validate(df)  # ValueError ou TypeError se schema mudou
```

Quando o BCB renomear `valor` para `value_eur` em uma série, o teste falha — você descobre antes de a análise downstream produzir lixo silencioso.

### O que `validate()` faz e o que não faz

| Cobre | Não cobre |
|---|---|
| Presença de colunas obrigatórias | Range de valores (`x > 0`, `x < 100`) |
| Tipo de cada coluna | Regex / formato de string |
| Not-null por coluna (`nullable=False`) | |
| `DataFrame` ou `LazyFrame` | |

Para validações de valor, combine `DataContract` com Polars expressions ou Pydantic na camada de aplicação.

### Contratos no ecossistema

Cada fetcher que grava Parquet define e aplica seu próprio `DataContract`, documentado na
página do pacote correspondente (ex.: [`inmet-fetcher`](../fontes/clima/inmet-fetcher.md),
[`rtn-fetcher`](../fontes/tesouro/rtn-fetcher.md)) — os writers Parquet aplicam o `cast()` antes de
gravar. Adaptadores de fonte puros como o [`bcb-sgs-fetcher`](../fontes/bcb/bcb-sgs-fetcher.md) não
embutem Parquet nem contratos: a serialização fica a cargo da camada de ETL.

Os contratos que o lake escreve hoje são os **tipados em TOML** (`<dataset_id>.columns.toml`, lidos com `DataContract.from_toml`): renomeiam sinônimos por era, parseiam o texto bruto (datas, decimais, coordenadas) da mesma forma no DuckDB e no Polars e registram `contract.sha256` e `cast_nulls` no rodapé do Parquet. O exemplo desta seção é o contrato Python, mantido para validação simples fora do lake. Conceito, anatomia, política de falha e armadilhas: [Contratos de dados](../conceitos/contratos-de-dados.md). A norma é a [§9.4 do lake](../normas/lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet).

## Leitura de formatos do governo

- `read_brazilian_csv` e `read_csv_resilient`: CSV de dados abertos (separador `;`, decimal `,`, codificação incerta, linhas quebradas); `normalize_brazilian_numbers`.
- `quantilica.analytics.dbf`: `read_dbf` (dBase, sem dependências extras) e `read_dbc` (DBC do DATASUS; precisa de `datasus-dbc` ou `pyreaddbc` e diz o que instalar quando falta). Os valores saem como texto, e a tipagem fica a cargo do contrato.
- `quantilica.analytics.fixed_width`: layouts de largura fixa (`layout_from_datasus`, `layout_from_sas_input`, `FixedField`) e a consulta DuckDB que os lê (`fixed_width_sql`).

Passo a passo com exemplos em [Ler formatos do governo](../guias/ler-formatos-do-governo.md).

## Motor do lake Hive

O contrato de layout do lake (raiz, `file_key`, caminhos Hive, `_dataset.json`) mora no `quantilica-core`; o que exige Polars e DuckDB mora aqui, em `quantilica.analytics.lake` e nos módulos `lake_build`, `lake_audit` e `lake_publish`. É o que a CLI usa em `quantilica lake build` e `quantilica lake audit` ([quantilica-cli](quantilica-cli.md#lake-select-build-e-audit)).

| API | O que faz |
|---|---|
| `LakeWriter` | Escreve um arquivo bruto no lake, de forma idempotente por `file_key` (mesmo `sha256`, versão de layout e de contrato é pulado). Dois motores: DuckDB (`write_duckdb`: CSV/TXT em streaming, ZIP e 7z, qualquer encoding) e Polars (`write_polars`). Publica com `os.replace`, mantém o `_dataset.json` e segura o lock do dataset. Também grava arquivos agrupados (`write_group`, `write_member`) e remove o que o bruto vigente deixou de justificar (`prune_outputs`) |
| `DatasetSpec` e `convert_with_specs` | Descrevem, em tabela, como ler cada dataset bruto (leitor, encoding, separador, cabeçalho, renomeações, contrato, membros) e convertem tudo para o lake; `SpecLakeConverter` é o `LakeConverter` padrão montado sobre essa tabela, e `ConvertResult` resume o que foi convertido, pulado ou falhou |
| `scan_dataset`, `duckdb_view_sql`, `check_dataset` | Leitura preguiçosa de um dataset com as partições Hive como colunas (Polars), a `VIEW` DuckDB tipada pelo descritor (`union_by_name`) e a verificação de conformidade (nomes Hive, rodapé `quantilica.*`, e DuckDB, Polars e PyArrow contando as mesmas linhas); lista vazia significa conforme |
| `lake_build` | Constrói o lake a partir do bruto vigente, uma tarefa por `(fonte, dataset)`, cada uma em seu processo, retomável; tarefas da maior para a menor, com checagem de espaço em disco |
| `lake_audit` | Audita rodapés e integridade dos Parquets, proveniência (`sha256` contra os manifestos ou um ledger), cobertura contra o bruto, estrutura e leitores; devolve um `AuditReport` com `AuditFinding` |
| `lake_publish` | Marcador `_em-atualizacao.json` (a fonte está sendo atualizada), manifesto do build `_build.json` (todo Parquet da fonte com o tamanho) e arquivo de estado da auditoria, para um leitor saber o que está publicado |

Para quem **escreve** com essas peças: [Escrever no lake](../guias/escrever-no-lake.md) (spec, escrita direta e agrupada), [Migrar para contrato tipado](../guias/migrar-para-contrato-tipado.md) (rascunho com `lake propor-contrato` e reconstrução da fonte) e [Rotular com domínios](../guias/rotular-com-dominios.md).

## Geografia (`geo`)

- `get_dim_geo()` e `get_dim_uf()`: dimensões canônicas, uma linha por município (5.571 na versão 0.20.0) e por UF (27), com `DIM_GEO_CONTRACT` e `DIM_UF_CONTRACT`.
- `mun_6_to_7`, `mun_7_to_6` e `calc_ibge_dv`: o código de município do IBGE entre 6 dígitos (DATASUS) e 7 (com o dígito verificador). Desde a 0.20.0, `mun_6_to_7` devolve o código oficial também para os 9 municípios cujo dígito foge do Módulo 10 (`IBGE_DV_EXCEPTIONS`).
- `extract_wkb_and_bbox(...)`: GeoJSON, e com o extra `geo` também shapefile, GeoPackage, FlatGeobuf, KML e GML, para um DataFrame com `geom_wkb` e as colunas de bbox, já reprojetado para `target_epsg` (padrão 4674, SIRGAS 2000). Com `make_valid=True` (0.20.0) cada geometria é saneada no estilo do `ST_MakeValid` do PostGIS (`method=structure`, sem manter o que colapsa): o resultado ganha `geom_status` (`valida`, `reparada`, `vazia`, `ausente` ou `irreparavel`) e `geom_wkb_original` (o WKB da fonte nas feições `reparada` e `irreparavel`), e nenhum caso levanta erro. Exige `shapely` (>= 2.1, no extra `geo`).
- `sanitize_geometry(geom)` faz o mesmo para uma geometria GeoJSON e devolve `SanitizedGeometry(status, wkb, original_wkb, bbox)`; `geometry_to_wkb(geom, make_valid=True)` devolve só o WKB saneado.

Passo a passo de gravar e consultar esse resultado no lake em [Geoespacial no lake](../guias/geoespacial-no-lake.md).

```python
from quantilica.analytics import get_dim_geo, mun_6_to_7

mun = get_dim_geo()      # uma linha por município oficial
mun_6_to_7(220191)       # 2201919: o código oficial, não o do Módulo 10 puro
```

## Quando NÃO usar

- Se você só precisa **baixar** um arquivo, fique com [`quantilica-core`](quantilica-core.md). Mais leve, sem Polars.
- Se você já tem um pipeline Polars/Arrow estabelecido e não quer adotar nosso padrão de Parquet — o `to_parquet()` é opinativo de propósito.

## Princípios

1. **Reuso de boilerplate** — a lógica de lidar com `latin-1` e separador `;` do governo brasileiro é escrita **uma vez**.
2. **Interoperabilidade Parquet** — todos os arquivos gerados por `to_parquet` seguem o mesmo padrão, permitindo SQL via DuckDB sobre múltiplos datasets sem conflito de tipos.
3. **Proveniência embarcada** — o arquivo Parquet é auto-suficiente. Não precisa de um JSON ao lado para provar de onde veio.

Veja também:

- [Parquet + Polars](../conceitos/parquet-polars.md) — o porquê do formato.
- [Princípios de Design](../conceitos/principios.md) — Reprodutibilidade e Sem Mágica.

## Repositório

[github.com/Quantilica/quantilica-analytics](https://github.com/Quantilica/quantilica-analytics) — MIT.
