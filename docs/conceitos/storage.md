---
title: Convenções de armazenamento dos fetchers
description: Nomenclatura de arquivos, estrutura de pastas e semântica da flag -o em todos os fetchers da Quantilica.
---

# Convenções de Armazenamento — Fetchers

Esta página cobre a perspectiva do **usuário final**: como os arquivos são nomeados, como as pastas são organizadas e como a flag `-o` funciona. Para a perspectiva do **contribuidor** (como implementar essas convenções num novo fetcher), veja [Padronização de CLI](../normas/cli-fetchers.md).

Este documento define os padrões de nomenclatura de arquivos, estrutura de pastas e interface CLI adotados por todos os pacotes fetcher da Quantilica.

---

## Nomenclatura de Arquivos

O nome de cada arquivo baixado incorpora um timestamp extraído do servidor de origem (cabeçalho `Last-Modified` ou equivalente). A função `stamp_filename()` de `quantilica.core.storage` implementa o padrão.

### Formato

```
{base}@{timestamp}.{ext}
```

O separador entre a base e o timestamp é sempre `@`. A base codifica o conjunto de dados e a partição; o timestamp indica quando o arquivo foi publicado na origem, não quando foi baixado.

### Precisão do timestamp

| Precisão | Formato | Quando usar |
|---|---|---|
| `date` (padrão) | `YYYYMMDD` | Fontes com granularidade diária |
| `datetime` | `YYYYMMDDTHHMMSS` | Fontes com múltiplas versões no mesmo dia |

Quando o servidor não retorna timestamp, o arquivo é salvo sem `@` — sem inventar uma data.

### Exemplos por pacote

| Pacote | Exemplo de nome |
|---|---|
| `comex-fetcher` | `exp_2023@20240315.csv` |
| `datasus-fetcher` | `sih-rd_202001-sp@20250218.dbc` |
| `inmet-fetcher` | `bdmep-2023@20240101.zip` |
| `pdet-fetcher` | `caged-2020-mov_202401@20240315.7z` |
| `rtn-fetcher` | `serie-historica_2024-03@20240315T101500.xlsx` |
| `tesouro-direto-fetcher` | `taxas@20240315T101530.csv` |

!!! note "Competência mensal: `AAAAMM` ou `AAAA-MM`"

    A [gramática canônica](#gramática-canônica-de-particionamento-format_partition_token) abaixo escreve o mês como `AAAA-MM`. Os coletores mais antigos, como `datasus-fetcher` e `pdet-fetcher`, ainda gravam a competência sem hífen (`202001`, pela função `year_month_partition` do `quantilica-core`), como na tabela acima; o hífen vale para os coletores novos e para o que passar por uma renomeação do bruto.

### Implementação

```python
from quantilica.core.storage import stamp_filename

# Precisão date (padrão)
stamp_filename("exp_2023", "csv", date(2024, 3, 15))
# → "exp_2023@20240315.csv"

# Precisão datetime
stamp_filename("serie-historica_2024-03", "xlsx", datetime(2024, 3, 15, 10, 15), precision="datetime")
# → "serie-historica_2024-03@20240315T101500.xlsx"

# Sem timestamp
stamp_filename("taxas", "csv", None)
# → "taxas.csv"
```

### Gramática canônica de particionamento (`format_partition_token`)

Quando um conjunto de dados é distribuído em múltiplos arquivos por recorte temporal ou geográfico, o nome base (`{base}`) incorpora o token de partição separado do nome da pasta (`{pasta}`, igual ao `dataset_id`, coleção ou parte — ver [Identificadores de dataset](../normas/identificadores.md)) por sublinhado (`_`), com um `{slug}` opcional para distinguir arquivos remotos na mesma partição, construído via `build_stamped_filename()` e `format_partition_token`:

```
{pasta}_{partition_token}[_{slug}]@{timestamp}.{ext}
```

| Recorte da partição | Gramática do token (`format_partition_token`) | Exemplo de arquivo bruto |
|---|---|---|
| Sem partição (arquivo único) | *(omitido)* | `taxas@20240315.csv` |
| Anual (`year`) | `{year}` (`YYYY`) | `exp_2023@20240315.csv` |
| Semestral (`year`, `semester`) | `{year}-S{semester}` (ex.: `2025-S1`) | `ca-combustiveis_2025-S1@20250815.csv` |
| Trimestral (`year`, `quarter`) | `{year}-T{quarter}` (ex.: `2026-T3`) | `sida_2026-T3@20261012.zip` |
| Mensal (`year`, `month`) | `{year}-{month:02d}` | `novo-caged-mov_2024-01@20240315.7z` |
| Diário (`year`, `month`, `day`) | `{year}-{month:02d}-{day:02d}` | `cotahist_2026-10-27@20261027.zip` |
| Temporal + UF / Região | `{periodo}-{uf_ou_regiao}` (minúsculo) | `sih-rd_2020-01-sp@20240115.dbc`, `rais-vinculos_2024-sul@20260513.7z` |

O trimestre usa `T1`..`T4` **sem zero à esquerda**: `2026-T3`, nunca `2026-T03`. É convenção deste projeto — `AAAA-T1` não é uma data ISO 8601 (a ISO 8601-2 usa `AAAA-33`..`AAAA-36`, e a RFC 3339 não define trimestre). `AAAA-Q1` só existe em formatos de intercâmbio que o exigem, como o SDMX.

### Posicionamento de `@YYYYMMDD` antes de extensões compostas

O carimbo `@YYYYMMDD` (ou `@YYYYMMDDTHHMMSS`) posiciona-se **sempre imediatamente antes da extensão completa do arquivo** — inclusive quando o arquivo possui extensão composta de compressão (como `.csv.gz`, `.tar.gz`, `.json.zst`):

- **Correto**: `cotacoes_2024@20250110.csv.gz` (sidecar: `cotacoes_2024@20250110.csv.gz.manifest.json`)
- **Incorreto**: `cotacoes_2024.csv@20250110.gz`

Na etapa de conversão para o [Lake Hive](../normas/lake.md), a função `file_key()` de `quantilica.core.lake` remove iterativamente todas as extensões brutas da lista canônica (`.gz`, `.csv`, `.zip`, `.7z`, `.tar`, etc.) e, ao final, descarta o sufixo `@YYYYMMDD`, restituindo de forma determinística a chave limpa `cotacoes_2024` para gerar `cotacoes_2024.parquet`.

### Preservação histórica e imutabilidade da camada bruta ("nada se apaga")

Um objetivo central da Quantilica é possibilitar e facilitar o **arquivamento e a preservação histórica de dados públicos brutos**. O padrão `{base}@{timestamp}.{ext}` garante que o diretório bruto funcione como um acervo **imutável e *append-only***:

- **Coexistência de revisões:** quando um órgão público retifica ou republica um arquivo histórico com uma nova data de modificação, o coletor grava um novo arquivo ao lado do existente (ex.: `exp_2023@20240315.csv` e `exp_2023@20240620.csv`), cada um com seu próprio `.manifest.json`. **Nada se apaga e nenhuma revisão anterior é sobrescrita.**
- **Seleção determinística para o Lake (`select_current`):** enquanto a camada bruta preserva todas as safras históricas já publicadas, a função `select_current()` de `quantilica.core.lake` inspeciona as versões disponíveis para cada `file_key()` e elege deterministicamente a revisão vigente (maior `@timestamp`) para alimentar a conversão do Lake Hive.

```mermaid
flowchart LR
    subgraph Raw ["Camada Bruta (/data/<fonte>)"]
        F["{dataset_id}/{dataset_id}_{particao}@{YYYYMMDD}.{ext}"]
        M["{dataset_id}/{dataset_id}_{particao}@{YYYYMMDD}.{ext}.manifest.json"]
        F --- M
    end

    subgraph Key ["Extração de Identidade (quantilica.core.lake)"]
        FK["file_key() remove .{ext} compostas e @{YYYYMMDD}"]
    end

    subgraph Lake ["Camada Lake Hive ($QUANTILICA_LAKE_DIR)"]
        P["<source_id>/<dataset_id>/<k1>=<v1>/{dataset_id}_{particao}.parquet"]
        D["<source_id>/<dataset_id>/_dataset.json"]
    end

    Raw --> Key --> Lake
```

---

## Estrutura de Pastas

Os arquivos são organizados em pastas diretamente nomeadas pelo `dataset_id`, sem camada intermediária de categoria (sem `raw/`/`processed/`/`docs/`). Esta é a estrutura adotada por todos os fetchers e implementada pelo método `BaseDataRepository.dataset_path()` do `quantilica-core`.

### Princípio

```
{output}/
├── {dataset_id}/
│   ├── {partição}/      ← opcional; usada quando há agrupamento temporal ou geográfico
│   │   └── arquivo@timestamp.ext
│   └── arquivo@timestamp.ext
└── ...
```

O diretório raiz (`{output}`) é o único caminho fornecido pelo usuário. A estrutura interna é de responsabilidade exclusiva do pacote.

### API do quantilica-core

```python
from quantilica.core.storage import BaseDataRepository

class FooRepository(BaseDataRepository):
    def file_path(self, dataset_id: str, filename: str) -> Path:
        return self.dataset_path(dataset_id, filename)
        # → {root}/{dataset_id}/{filename}
```

Categorias adicionais (documentação, dados processados, etc.) são responsabilidade do fetcher — use `self.storage.path_for(...)` diretamente.

### Subpasta por ano ou competência

O repositório bruto de cada coletor estende `BaseDataRepository` (`quantilica.core.storage`), cujo método `path_for_entry(entry, ..., subdir_by_year=False)` decide o caminho de uma entrada do catálogo. Com `subdir_by_year=True` e uma entrada que tenha `year` (ou `ano`), o arquivo vai para `{output}/{dataset_id}/{ano}/` em vez de `{output}/{dataset_id}/`.

| Situação | Layout em disco |
|---|---|
| `subdir_by_year=False` (padrão do `BaseDataRepository`) | `{output}/{dataset_id}/{dataset_id}_{particao}@{YYYYMMDD}.{ext}` |
| `subdir_by_year=True` (padrão do `pdet-fetcher`) | `{output}/{dataset_id}/{ano}/{dataset_id}_{particao}@{YYYYMMDD}.{ext}` |
| `datasus-fetcher` | pasta de partição própria: `{dataset_id}/{AAAAMM}/` nos datasets mensais e `{dataset_id}/{AAAA}/` nos anuais |
| `ConventionalDataRepository` (core 0.33 em diante) | sempre sem subpasta por ano: `<pasta>_<token>[_<slug>]@<carimbo>.<ext>` direto em `{dataset_id}/` |

`antt-fetcher` e `bcb-sgs-fetcher` aceitam o parâmetro só por compatibilidade de assinatura e o ignoram. A subpasta existe para evitar diretórios planos com dezenas de milhares de arquivos (competência mensal × 27 UFs dá 324 arquivos por ano); para o leitor, o que vale é o `dataset_id` no primeiro nível e o `{base}@{timestamp}.{ext}` do arquivo.

### Manifesto de proveniência v2 (`DownloadManifest` e `dataset_id`)

Todo arquivo bruto salvo em `{output}/{dataset_id}/` é acompanhado de um arquivo sidecar `{arquivo}.manifest.json` no schema v2 (`MANIFEST_VERSION = 2` de `quantilica.core.manifests`).

O manifesto registra obrigatoriamente o **`dataset_id`** canônico ao lado do `source_id`, permitindo auditoria de proveniência e vinculação direta com o descritor `_dataset.json` do Lake Hive, além dos 5 grupos opcionais de enriquecimento da v2 (`source_meta`, `fingerprint`, `lineage`, `quality` e `execution` — veja a especificação completa em [Proveniência & Manifestos](proveniencia.md#a-anatomia-de-um-manifesto-schema-v2)):

```json
{
  "dataset_id": "exp",
  "fetched_at": "2026-10-20T14:22:10Z",
  "manifest_version": 2,
  "path": "/data/comex/exp/exp_2024@20240315.csv",
  "producer": "comex-fetcher",
  "producer_version": "2.8.2",
  "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "size_bytes": 184520910,
  "source_id": "comex",
  "source_meta": {
    "etag": "\"65f41a-2b10c\"",
    "last_modified": "Fri, 15 Mar 2024 12:00:00 GMT"
  },
  "url": "https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/ncm/EXP_2024.csv"
}
```

### Exemplos por pacote

**comex-fetcher**
```
{output}/
├── exp/
│   └── exp_2023@20240315.csv
├── imp/
│   └── imp_2023@20240315.csv
├── exp-mun/
├── imp-mun/
├── auxiliary-tables/
│   └── ncm@20240315.csv
├── repetro/
└── validacao/
```

**datasus-fetcher**
```
{output}/
├── sih-rd/
│   ├── 202001/
│   │   └── sih-rd_202001-sp@20250218.dbc
│   └── 202002/
├── sinasc-dn/
│   └── 2023/
│       └── sinasc-dn_2023-sp@20250218.dbc
├── _documentacao/
│   ├── sih/
│   │   └── estrutura@20240115.pdf
│   └── sinasc/
└── _auxiliar/
    └── sih/
        └── cid10@20240115.dbf
```

Documentação e tabelas auxiliares são agrupadas pelo **sistema** (ex: `sih`, `cnes`), não pelo subsistema (ex: `sih-rd`, `cnes-dc`), pois um mesmo conjunto de documentos cobre todos os subsistemas de um sistema. O prefixo `_` faz essas pastas aparecerem antes das pastas de dados em qualquer ordenação alfabética e evita nomes reservados do Windows (como `aux`).

Para a estrutura detalhada de todos os demais pacotes (`inmet-fetcher`, `pdet-fetcher`, `rtn-fetcher`, `tesouro-direto-fetcher`), veja a seção de exemplos em [Padronização de CLI](../normas/cli-fetchers.md).

---

## Interface CLI

A convenção é expor o diretório de saída pelo argumento `-o` / `--output`, com o valor padrão `/data/<id>` em todos os coletores (tabela abaixo). Consulte `quantilica <fonte> --help` para ver as opções de cada comando.

Para especificações detalhadas sobre a implementação desse argumento, as opções do parser e regras adicionais de interface, consulte o guia de [Padronização de CLI](../normas/cli-fetchers.md).

### Padrões de Diretório por Pacote

Abaixo estão os diretórios de saída padrão (`default` de `--output`) dos 30 coletores do registro:

| Pacote | Diretório Padrão (`--output`) |
|---|---|
| `anac-fetcher` | `/data/anac` |
| `aneel-fetcher` | `/data/aneel` |
| `anp-fetcher` | `/data/anp` |
| `antt-fetcher` | `/data/antt` |
| `b3-fetcher` | `/data/b3` |
| `bcb-microdados-fetcher` | `/data/bcb-microdados` |
| `bcb-sgs-fetcher` | `/data/bcb-sgs` |
| `camara-fetcher` | `/data/camara` |
| `capes-fetcher` | `/data/capes` |
| `comex-fetcher` | `/data/comex` |
| `cvm-fetcher` | `/data/cvm` |
| `datasus-fetcher` | `/data/datasus` |
| `ibge-referencia-fetcher` | `/data/ibge-referencia` |
| `ibge-sidra-fetcher` | `/data/ibge-sidra` |
| `inep-fetcher` | `/data/inep` |
| `infosiga-fetcher` | `/data/infosiga` |
| `inmet-fetcher` | `/data/inmet` |
| `inpe-fetcher` | `/data/inpe` |
| `ipeadata-fetcher` | `/data/ipeadata` |
| `loterias-fetcher` | `/data/loterias` |
| `ons-fetcher` | `/data/ons` |
| `pdet-fetcher` | `/data/pdet` |
| `pgfn-fetcher` | `/data/pgfn` |
| `rfb-cnpj-fetcher` | `/data/rfb-cnpj` |
| `rtn-fetcher` | `/data/rtn` |
| `siconfi-fetcher` | `/data/siconfi` |
| `sigtap-fetcher` | `/data/sigtap` |
| `tesouro-direto-fetcher` | `/data/tesouro-direto` |
| `transparencia-sp-fetcher` | `/data/transparencia-sp` |
| `tse-fetcher` | `/data/tse` |

O padrão é sempre `/data/<id>`, com o id do coletor no registro (o `FetcherApp` o deriva do nome do pacote quando o plugin não declara outro). O `-o`/`--output` sobrescreve em qualquer um.

---

*Atualizado em: 14 de dezembro de 2026*
