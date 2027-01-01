---
title: Geoespacial no lake
description: Como gravar e consultar geometrias no lake com geom_wkb e bbox, usando extract_wkb_and_bbox do quantilica-analytics e o filtro por envelope.
---

# Geoespacial no lake

Dataset com geometria usa o [contrato de colunas](../conceitos/contratos-de-dados.md) **só para as colunas de atributo**. As colunas espaciais são **reservadas** — não se declaram no contrato (é erro de definição) e passam direto:

| Coluna | Tipo | Papel |
|---|---|---|
| `geom_wkb` | binário (WKB little-endian) | A geometria (ponto, linha, polígono e multi-*) |
| `bbox_minx`, `bbox_miny`, `bbox_maxx`, `bbox_maxy` | `float64` | Envelope espacial explícito, para filtrar por estatísticas de row group |
| `geom_status` | `string` | Só com saneamento: `valida`, `reparada`, `vazia`, `ausente`, `irreparavel` |
| `geom_wkb_original` | binário | Só com saneamento: o WKB da fonte, nas feições reparadas/irreparáveis |

O CRS é **SIRGAS 2000 (`EPSG:4674`)** ou **WGS 84 (`EPSG:4326`)**, em ordem de eixos `(longitude, latitude)`. O WKB **não carrega SRID**: quem grava declara o CRS nos metadados do dataset.

## Extrair geometria e bbox

```python
from quantilica.analytics.geo import extract_wkb_and_bbox

df = extract_wkb_and_bbox("limites.geojson")          # propriedades viram colunas
df = extract_wkb_and_bbox("malha.shp")                # shapefile exige o extra geo
df = extract_wkb_and_bbox(feat_list, make_valid=True) # GeoJSON em memória, saneado
```

- Entradas: caminho ou dict `FeatureCollection`, ou lista de feições. GeoJSON funciona sem extras; shapefile, GeoPackage, FlatGeobuf, KML e GML exigem `quantilica-analytics[geo]` (geopandas + pyogrio) — sem ele, `ImportError` dizendo o que instalar.
- `target_epsg=4674` (padrão) é o CRS das saídas. A origem é `source_epsg` quando informada, senão o `crs` declarado na fonte, senão WGS 84 (padrão do GeoJSON). `4326` e `4674` contam como o mesmo sistema e **nada é reprojetado** entre eles; os demais casos reprojetam com `pyproj`.
- As propriedades da fonte viram colunas do frame, e `geom_wkb` + as quatro `bbox_*` são anexadas. Feição sem geometria utilizável sai com WKB e bbox **nulos** — nunca erro de leitura.
- Com `make_valid=True`, cada geometria passa pelo saneamento estilo `ST_MakeValid` (método `structure`, sem manter o que colapsa; exige `shapely >= 2.1`) e o frame ganha `geom_status`/`geom_wkb_original`. Uma propriedade da fonte com um desses nomes levanta `ValueError` — renomeie-a antes.
- Nenhum caso de saneamento levanta exceção: resumo por status sai no log (`warning` se houver irreparável).

Para uma geometria GeoJSON avulsa, sem arquivo:

```python
from quantilica.analytics.geo import geometry_to_wkb, sanitize_geometry

wkb = geometry_to_wkb({"type": "Point", "coordinates": [-43.2, -22.9]})
saneada = sanitize_geometry(geom)         # .status, .wkb, .original_wkb, .bbox
wkb_ok = geometry_to_wkb(geom, make_valid=True)
```

`geometry_to_wkb` sem `make_valid` não precisa de shapely (converte os seis tipos comuns gravando as coordenadas como vieram, inclusive inválidas); com `make_valid=True`, devolve `None` quando não há geometria utilizável.

## Status de saneamento

| `geom_status` | Significado | WKB/bbox |
|---|---|---|
| `valida` | Já era válida; sai idêntica | WKB final, sem original |
| `reparada` | Anel fechado, buraco descartado, ou `make_valid` aplicado (polígono pode virar multipolígono) | WKB reparado + original preservado |
| `vazia` | Geometria sem nenhuma coordenada | nulos |
| `ausente` | Sem `geometry` ou sem `coordinates` | nulos |
| `irreparavel` | Tipo não suportado (incl. `GeometryCollection`), coordenadas não-numéricas/NaN, anel curto demais, colapso total | nulos; original quando montável |

Só X e Y valem: Z e M são descartados antes de qualquer conferência.

## Gravar no lake

O frame de `extract_wkb_and_bbox` vai ao lake com contrato **só das colunas de atributo**:

```toml
[[coluna]]
nome = "codigo_municipio_ibge"
tipo = "string"
limpeza = "digitos"
tamanho = 7
```

```python
writer.write_polars(df, fonte_geojson, partitions={"ano": 2024})
```

Comportamento das reservadas (definido na norma):

- Não são “extras”: `colunas_extras = "erro"` não as recusa, e `manter_normalizada` nunca as converte para texto.
- **De CSV**, o conversor lê texto e grava texto. **De frame Polars**, `geom_wkb` fica binário e `bbox_*` fica `float64` quando a fonte já traz esses tipos — é o caminho de `extract_wkb_and_bbox`.
- Entram **depois** das colunas do contrato, na ordem da fonte.

## Consultar por envelope

As quatro colunas `bbox_*` filtram por sobreposição de envelope usando as estatísticas dos row groups — sem extensão espacial, em qualquer motor:

```sql
SELECT codigo_municipio_ibge
FROM read_parquet('lake/exemplo/malha/**/*.parquet')
WHERE bbox_maxx >= -43.8 AND bbox_minx <= -43.0
  AND bbox_maxy >= -23.2 AND bbox_miny <= -22.4;
```

Overlap de envelope é pré-filtro, não teste geométrico: polígonos que só se tocam pela caixa delimitadora voltam e precisam do teste fino (na sua ferramenta espacial) sobre o `geom_wkb` dos candidatos.

## Dimensões geográficas canônicas

Para códigos IBGE (não geometria), o mesmo módulo expõe as dimensões municipais/UF prontas:

```python
from quantilica.analytics import get_dim_geo, get_dim_uf, mun_6_to_7

mun = get_dim_geo()   # uma linha por município oficial (com DV 7 dígitos)
codigo7 = mun_6_to_7(220191)  # DATASUS 6 dígitos -> IBGE 7, oficial inclusive nas exceções ao Módulo 10
```

## Veja também

- [Padronização de Lake Hive §9.3](../normas/lake.md#93-dados-geoespaciais-vetoriais-geom_wkb-e-bounding-box) — a norma das colunas reservadas.
- [`quantilica-analytics`](../fundacoes/quantilica-analytics.md#geografia-geo) — dimensões, DV IBGE e saneamento.
- [Contratos de dados](../conceitos/contratos-de-dados.md#casamento-de-cabeçalho) — por que reservadas não se declaram.
