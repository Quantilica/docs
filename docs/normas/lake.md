---
title: Padronização de Lake Hive (Parquet)
description: "Norma técnica do layout particionado Hive, metadados, descritor _dataset.json, garantias de atomicidade e integração com quantilica-cli e quantilica-analytics."
---

# Padronização de Lake Hive (Parquet)

Esta norma técnica estabelece o padrão canônico para o lago de dados particionado em formato Parquet no ecossistema Quantilica. Define a convenção de diretórios baseada no padrão Hive, a estrutura do descritor de conjunto de dados (`_dataset.json`), os metadados de rodapé obrigatórios, as garantias de atomicidade e concorrência na escrita via `LakeWriter`, a interoperabilidade entre motores analíticos (DuckDB, Polars e PyArrow) e a integração com coletores (`fetchers`) e com a interface de linha de comando (`quantilica-cli`).

---

## 1. Visão Geral e Princípios Fundamentais

O ecossistema adota uma arquitetura em três camadas fundamentais para o processamento de dados públicos:

1. **Camada Bruta (`raw` — Imutável, "Nada se Apaga")**: Armazena os artefatos originais obtidos diretamente dos portais governamentais (arquivos compactados em formatos como `.zip` ou `.7z`, tabelas em `.csv`, `.txt`, `.dbf`, entre outros). Opera em regime estritamente *append-only*: cada versão publicada pela fonte é gravada com seu carimbo `@timestamp` (`{base}@{YYYYMMDD}.{ext}`) e acompanhada de um manifesto de proveniência (`.manifest.json`) contendo a URL de origem, o carimbo de data/hora do download e o hash SHA-256. Republicações ou retificações governamentais geram novos arquivos brutos lado a lado, sem jamais apagar ou sobrescrever versões históricas anteriores. A seleção da versão vigente para conversão ao Lake é feita deterministicamente por `select_current()` (`quantilica.core.lake`).
2. **Camada de Lake (`lake`)**: Armazena os dados descompactados, normalizados e convertidos para arquivos colunares Parquet particionados segundo o layout Hive. É projetada para análise massiva em disco local ou armazenamento compartilhado.
3. **Camada de Serviço (PostgreSQL, opcional)**: para quem quiser servir dados a aplicações, guarda séries consolidadas, agregados e tabelas de consulta direta. O `quantilica-sql` oferece adaptadores opcionais que carregam as fontes num PostgreSQL de sua escolha.

### Princípio da separação de carga

O banco de dados relacional (PostgreSQL), quando usado, guarda apenas séries e agregados compactos para consultas diretas. Bases volumosas de microdados (como RAIS, CAGED, DATASUS, CVM, INEP e CNPJ da Receita Federal) não devem ser carregadas integralmente no PostgreSQL. Essas bases residem no Lake Hive em Parquet, preservando a eficiência computacional e a capacidade transacional do banco de dados.

### Desacoplamento arquitetural

O Lake Hive é uma camada conceitual do ecossistema, não um pacote de software isolado. Qualquer ferramenta ou coletor que respeite o layout e o contrato de metadados pode gravar no lago; qualquer motor analítico ou aplicação que suporte o padrão Parquet/Hive pode ler o lago sem precisar conhecer o coletor que originou o arquivo.

---

## 2. Convenção de Diretórios e Nomenclatura

### Raiz do Lake

A raiz do lago é resolvida pela função `lake_root()` de `quantilica.core.lake`, respeitando a seguinte ordem de precedência:

1. Variável de ambiente `QUANTILICA_LAKE_DIR`;
2. Subdiretório `lake` apontado por `QUANTILICA_DATA_DIR` (`$QUANTILICA_DATA_DIR/lake`);
3. Caminho padrão no diretório de dados do usuário, pela convenção XDG: `$XDG_DATA_HOME/quantilica/lake` ou, sem essa variável, `~/.local/share/quantilica/lake`.

Variável vazia vale como não definida.

### Estrutura de diretórios

Dentro da raiz, a hierarquia organiza-se por fonte de dados (`source_id`), conjunto de dados (`dataset_id`) e níveis sucessivos de partição no formato Hive (`chave=valor`). O `<dataset_id>` segue a gramática (kebab-case, sem período, até 40 caracteres) e é o mesmo nome da pasta do bruto e da página de documentação dos dados; as exceções (coleção, parte, variante) estão em [Identificadores de dataset](identificadores.md). Colunas e chaves de partição continuam em `snake_case`:

```
$QUANTILICA_LAKE_DIR/
└── <source_id>/
    └── <dataset_id>/
        ├── _dataset.json
        ├── .lock
        ├── .tmp/
        └── <k1>=<v1>/
            └── [<k2>=<v2>/...]
                └── <file_key>[-NNN].parquet
```

Cada conjunto de dados possui, em sua raiz:

- `_dataset.json`: Arquivo obrigatório de metadados que descreve o schema, as chaves de partição e os tipos associados.
- `.lock`: Arquivo de lock cooperativo utilizado durante operações de escrita concorrente.
- `.tmp/`: Diretório temporário de trabalho no mesmo sistema de arquivos, viabilizando movimentações atômicas de publicação.

### Regras de nomenclatura e sanitização

- **Chaves de partição (`key`)**: Devem seguir estritamente o formato snake_case ASCII minúsculo correspondente à expressão regular `^[a-z][a-z0-9_]*$`. Exemplo: `ano`, `mes`, `regiao`, `uf`.
- **Valores de partição (`value`)**: Devem conter apenas caracteres alfanuméricos ASCII, ponto, sublinhado ou hífen, correspondentes à expressão regular `^[0-9A-Za-z._-]+$`. Os valores `.` e `..` são expressamente proibidos por violarem o confinamento de diretórios.
- **Partições nulas ou faltantes**: Quando um arquivo ou registro não possui valor para uma determinada chave de partição, o valor do diretório deve ser obrigatoriamente a constante canônica do Hive:
  ```
  __HIVE_DEFAULT_PARTITION__
  ```
- **Identificador de arquivo (`file_key`)**: O nome base do arquivo Parquet corresponde ao `file_key` extraído pela função `file_key()` de `quantilica.core.lake`. Essa função remove extensões compostas brutas (como `.csv`, `.tsv`, `.7z`, `.zip`, `.tar.gz`) e sufixos de carimbo de download iniciados por `@` (como `@20261021`). Exemplo: o arquivo `novo-caged-mov_2024-01@20260513.7z` gera o arquivo `novo-caged-mov_2024-01.parquet`.
- **Identificador composto para arquivos multi-membro e planilhas multi-aba (`composite_file_key`)**: Quando um único arquivo bruto (`.zip`, `.7z` ou `.xlsx`) contém múltiplos membros ou abas distintos que são convertidos separadamente para o mesmo diretório de partição, o nome base de cada Parquet deve ser formado por `composite_file_key(raw_file, member)` no formato `<file_key>__<member_slug>.parquet` (com duplo sublinhado `__` separando o identificador do pacote bruto e o identificador sanitizado do membro interno). Isso garante rastreabilidade individual e impede que a conversão de um membro sobrescreva os demais membros do mesmo pacote.
- **Particionamento em partes (`-NNN`)**: Quando um arquivo gerador é subdividido em blocos menores (para atender a um limite máximo de tamanho em bytes), os arquivos recebem um sufixo numérico de três dígitos a partir de `001`: `<file_key>-001.parquet`, `<file_key>-002.parquet`, etc. Se não houver divisão, o arquivo é gravado sem sufixo numérico: `<file_key>.parquet`.
- **Resolução da versão bruta vigente (`select_current`)**: Como a camada bruta preserva todas as revisões históricas sem deleção ("nada se apaga"), um mesmo diretório bruto pode conter múltiplas safras de um mesmo `file_key` (ex.: `novo-caged-mov_2024-01@20260401.7z` e `novo-caged-mov_2024-01@20260513.7z`). A função `select_current()` (e `materialize_view()`) de `quantilica.core.lake` agrupa os candidatos por diretório relativo + `file_key()` e elege a versão de maior carimbo `@AAAAMMDD` / `@AAAAMMDDTHHMMSS` (tratando arquivos sem `@` como a versão mais antiga), mantendo arquivos gêmeos de formatos distintos da mesma versão e seu `.manifest.json`. Assim, o acervo bruto retém 100% da memória histórica, enquanto o Lake Hive materializa apenas a versão vigente em `<file_key>.parquet` (registrando nos metadados do Parquet qual arquivo bruto `@timestamp` e qual `origin_sha256` a geraram).

### Regra fundamental de não redundância

> **Regra de ouro:** As colunas que compõem o caminho de partição Hive **NÃO** podem ser armazenadas como colunas de dados dentro do arquivo Parquet físico.

Motores analíticos compatíveis com particionamento Hive (DuckDB, Polars e PyArrow) extraem as colunas de partição dinamicamente a partir dos nomes dos diretórios no momento da leitura. Duplicar essas colunas no payload interno dos arquivos Parquet desperdiça espaço em disco, sobrecarrega a descompressão e gera inconsistências de schema. O checker de conformidade (`check_dataset`) recusa sumariamente datasets que apresentem colunas de partição no interior dos arquivos físicos.

Para assegurar conformidade sem sobrecarregar os coletores, o `LakeWriter` realiza o **descarte automático e preventivo** (*drop*) de quaisquer colunas da fonte cujo nome coincida com as chaves de partição do conjunto de dados (`partition_keys`) antes de gravar os arquivos Parquet físicos (tanto no motor DuckDB quanto no Polars). O contrato de schema (`DataContract`) pode declarar essas colunas como campos do modelo conceitual sem que isso cause erro na persistência física colunar.

---

## 3. Metadados Obrigatórios do Parquet

Cada arquivo Parquet persistido no lake deve conter um conjunto padronizado de chaves de metadados no rodapé do arquivo (*footer KV metadata*), sob o prefixo `quantilica.*`.

| Chave | Descrição | Exemplo |
|---|---|---|
| `quantilica.lake.layout_version` | Versão do layout Hive do lago | `"1"` |
| `quantilica.source_id` | Identificador canônico da fonte de dados | `"pdet"` |
| `quantilica.dataset_id` | Identificador do conjunto de dados | `"rais-vinculos"` |
| `quantilica.file_key` | Chave única do arquivo bruto original | `"rais-vinculos_2024-sul"` |
| `quantilica.converted_at` | Carimbo de data/hora da conversão em UTC (ISO 8601) | `"2026-10-27T03:00:00Z"` |
| `quantilica.origin_sha256` | Hash SHA-256 do arquivo bruto de origem | `"a3f1b...8e4"` |
| `quantilica.origin_file` | Nome completo do arquivo original no disco bruto | `"rais-vinculos_2024-sul@20260513.7z"` |
| `quantilica.format_version` | Versão do formato de dados analítico | `"1"` |
| `quantilica.spec_version` | Versão da especificação técnica de dados | `"1"` |
| `quantilica.converter` | Identificador do módulo conversor | `"pdet-fetcher"` |
| `quantilica.writer` | Nome e versão da biblioteca responsável pela escrita | `"quantilica-analytics/0.2.0"` |
| `quantilica.contract.id` | Identificador do contrato de schema (`DataContract`), se houver | `"rais-vinculos"` |
| `quantilica.contract.version` | Versão do contrato de schema aplicado | `"1"` |
| `quantilica.cast_nulls` | Dicionário serializado em JSON com contagem de valores convertidos para nulo via `TRY_CAST` | `{"remuneracao_media": 14}` |
| `quantilica.schema_version` | Versão da norma de colunas com que o arquivo foi gravado ([§9.4](#94-colunas-nomes-tipos-nulos-e-opções-do-parquet)); chave opcional, ausente nos arquivos gravados antes dela | `"2"` |

Esses metadados viabilizam auditorias determinísticas de proveniência, validação de frescor e verificação automática de integridade sem a necessidade de ler as linhas de dados.

---

## 4. Descritor `_dataset.json`

O arquivo `_dataset.json` localiza-se na raiz de cada conjunto de dados (`$QUANTILICA_LAKE_DIR/<source_id>/<dataset_id>/_dataset.json`). Ele define a identidade do dataset, as chaves de partição, os tipos de dados declarados para cada partição e o modelo de conversão.

### Estrutura do documento (`layout_version = 1`)

```json
{
  "source_id": "pdet",
  "dataset_id": "rais-vinculos",
  "alias": "rais_vinculos",
  "layout_version": 1,
  "partition_keys": [
    "ano",
    "regiao"
  ],
  "partition_types": {
    "ano": "int",
    "regiao": "varchar"
  },
  "partition_source": "file",
  "contract_id": "rais-vinculos",
  "contract_version": 1,
  "converter": "pdet-fetcher",
  "schema_version": 2
}
```

### Detalhamento dos campos

- `source_id` (*string*): Identificador da fonte coletora.
- `dataset_id` (*string*): Identificador do conjunto de dados específico.
- `alias` (*string*): Nome da view em SQL e DuckDB, **derivado** do `dataset_id` trocando `-` por `_` (`rais-vinculos` gera `rais_vinculos`); a view fica no esquema da fonte (`<fonte>.<alias>`). Não se escolhe à mão.
- `layout_version` (*inteiro*): Versão do contrato de layout, atualmente fixado em `1`.
- `partition_keys` (*lista de strings*): Chaves ordenadas que formam a estrutura de diretórios Hive. A ordem da lista reflete a profundidade hierárquica dos diretórios (`k1/k2/...`).
- `partition_types` (*objeto*): Mapeamento entre cada chave de partição e o respectivo tipo lógico declarado, tirado do vocabulário de tipos descrito abaixo. Garante que valores como `mes=09` ou `uf=SP` não sejam interpretados erroneamente ou percam zeros à esquerda durante a leitura. Chaves omitidas assumem `"varchar"` por padrão. As chaves de partição conhecidas já têm o tipo definido em `CANONICAL_PARTITION_TYPES` (`quantilica.core.lake`): `partition_types_for(chaves)` devolve esse tipo para cada chave e `"varchar"` para as demais.
- `partition_source` (*string*): Origem das partições. Atualmente `"file"` (partições derivadas da identidade ou nome do arquivo de origem) ou `"rows"` (partições derivadas dos valores das linhas).
- `contract_id` (*string | null*): Identificador do contrato de schema associado ao dataset.
- `contract_version` (*inteiro | null*): Versão do contrato de schema.
- `converter` (*string | null*): Nome do componente de software responsável pela conversão.
- `schema_version` (*inteiro | omitido*): Versão da norma de colunas dos Parquets do dataset (`SCHEMA_VERSION` em `quantilica.core.lake`). `2` é o Parquet tipado, com nomes conformados ([§9.4](#94-colunas-nomes-tipos-nulos-e-opções-do-parquet)). O campo é opcional: só aparece no arquivo quando preenchido, e descritor sem ele (dataset gravado antes da norma) continua válido e vale como Parquet sem tipagem declarada. Leitores ignoram chaves que não conhecem. O campo dos descritores é gravado dataset a dataset, na reconstrução da fonte.

O descritor é manipulado e gravado atomicamente por meio da classe `DatasetDescriptor` de `quantilica.core.lake`.

### Tipos das chaves de partição e vocabulário de tipos

São duas coisas distintas, em dois pacotes:

- **`CANONICAL_PARTITION_TYPES`** (`quantilica.core.lake`) é um dicionário **chave de partição → tipo** com as chaves que o ecossistema já usa: `ano` → `int`; `mes`, `trimestre`, `semestre`, `uf`, `regiao` e `periodo` → `varchar`. É o que `partition_types_for` consulta para preencher o `partition_types` do `_dataset.json` de um conversor novo; chave fora do dicionário cai em `varchar`.
- **O vocabulário de tipos** que o `partition_types` aceita vive no `quantilica-analytics` (`_PARTITION_TYPES`, em `quantilica.analytics.lake`) e é o suportado simultaneamente por DuckDB, Polars e PyArrow. Um tipo fora dele faz o leitor e o `check_dataset` falharem com `LakeError`.

| Tipo declarado | Aliases aceitos | Tipo DuckDB (`hive_types`) | Tipo Polars | Tipo PyArrow | Uso típico em partições |
|---|---|---|---|---|---|
| `varchar` | `string`, `str` | `VARCHAR` | `pl.String` | `pa.string()` | `uf`, `regiao`, `mes` (`"01"`..`"12"`), `trimestre` (`"T1"`..`"T4"`), `semestre` (`"S1"`/`"S2"`), `periodo`, códigos |
| `int` | `integer`, `bigint`, `int64` | `BIGINT` | `pl.Int64` | `pa.int64()` | `ano` (`2024`), `eleicao` |
| `smallint` | `int16` | `SMALLINT` | `pl.Int16` | `pa.int16()` | Partições numéricas compactas |
| `double` | `float`, `float64` | `DOUBLE` | `pl.Float64` | `pa.float64()` | Partições numéricas contínuas |
| `date` | — | `DATE` | `pl.Date` | `pa.date32()` | `data_referencia` (`YYYY-MM-DD`) |
| `boolean` | `bool` | `BOOLEAN` | `pl.Boolean` | `pa.bool_()` | Flags binárias de partição |

O valor da coluna `trimestre` é `"T1"`..`"T4"` (sem zero à esquerda), e o token de partição que o nome do arquivo bruto carrega é `AAAA-T1`..`AAAA-T4`. Os dois usam `T`; o mês continua com zero (`"01"`..`"12"`, `AAAA-MM`). `AAAA-T1` não é data ISO: a ISO 8601-2 usa `AAAA-33`..`AAAA-36` e a RFC 3339 não define trimestre.

---

## 5. Garantias de Atomicidade e Concorrência (`LakeWriter`)

A escrita no lago é realizada prioritariamente pela classe `LakeWriter` de `quantilica.analytics.lake`, que assegura robustez operacional e integridade transacional contra interrupções de processo e concorrência local.

### 5.1 Escrita temporária e publicação atômica

Todo arquivo Parquet é inicialmente gravado em um subdiretório temporário de trabalho (`.tmp/`) com extensão temporária (`.parquet.tmp`), residindo **obrigatoriamente no mesmo filesystem** do diretório final de destino. O uso da extensão temporária durante o staging é obrigatório: arquivos Parquet nunca devem ser nomeados como `*.parquet` dentro de `.tmp/`, pois motores como DuckDB e Polars realizam a expansão de globs recursivos (`dataset_dir/**/*.parquet`) e capturariam partes intermediárias incompletas em diretórios ocultos durante a escrita.

Uma vez concluída e verificada a escrita, a publicação para o caminho definitivo é realizada por meio da chamada de sistema `os.replace` (semântica POSIX atômica), renomeando do arquivo temporário `.parquet.tmp` para o nome final `.parquet`. Dessa forma, leitores concorrentes nunca encontram arquivos Parquet incompletos, corrompidos ou parcialmente transferidos.

### 5.2 Publicação de arquivos particionados em múltiplas partes

Quando um conjunto de dados é fatiado em múltiplas partes (`-001`, `-002`, ..., `-NNN`), o `LakeWriter` realiza a publicação das partes na **ordem numérica decrescente** (da maior para a menor). Como a validação de integridade (`origin_matches`) exige que as partes formem uma sequência completa a partir de `001`, uma eventual falha no processo de publicação deixa o conjunto em estado incompleto, impedindo que leitores consumam dados parciais e forçando uma reconversão limpa na execução seguinte.

### 5.3 Expurgo de partes órfãs

Caso uma execução anterior tenha gerado quatro partes (`-001` a `-004`) e uma nova execução dos mesmos dados gere apenas duas partes (`-001` e `-002`), o `LakeWriter` apaga automaticamente as partes residuais excedentes (`-003` e `-004`). Isso previne a ocorrência de linhas duplicadas em consultas agregadas subsequentes.

### 5.4 Idempotência estrita

Antes de processar qualquer conversão, o `LakeWriter` inspeciona as partes existentes no diretório de destino por meio da função `origin_matches()`. A escrita é descartada imediatamente (`skipped`) caso:

1. As partes formem uma sequência completa sem lacunas;
2. Todas as partes tenham sido gravadas na mesma execução (`converted_at` idêntico);
3. O hash `origin_sha256`, o `layout_version` e a versão do contrato correspondam aos valores atuais do arquivo bruto.

A flag `--force` permite sobrepor a verificação de frescor e forçar a reconversão integral quando necessário.

### 5.5 Locks cooperativos por conjunto de dados

O acesso de escrita a cada dataset é protegido pelo context manager `dataset_lock(dataset_dir)` (`quantilica.core.lake`). O mecanismo utiliza `fcntl.flock` no modo exclusivo sobre o arquivo `.lock` localizado na raiz do conjunto de dados. Isso assegura que múltiplos processos executando tarefas concorrentes aguardem sua vez sem corromper o diretório. Leitores analíticos não tomam locks e operam de forma não bloqueante.

---

## 6. Interoperabilidade de Motores Analíticos

O Lake Hive do ecossistema Quantilica foi projetado para interoperabilidade fluida entre os principais motores analíticos do ecossistema de dados em Python:

### DuckDB

O DuckDB atua como motor primário de streaming para ingestão e conversão de arquivos volumosos (CSV, TXT, delimitadores customizados, codificações legadas como Latin-1/CP1252 e descompressão de arquivos compactados `.zip` e `.7z`).

- **Leitura**: Deve ser realizada com particionamento Hive ativado e com os tipos das partições expressos conforme declarado no `_dataset.json`:
  ```sql
  SELECT * FROM read_parquet(
      'lake/pdet/rais-vinculos/**/*.parquet',
      hive_partitioning = true,
      hive_types = {'ano': 'BIGINT', 'regiao': 'VARCHAR'}
  );
  ```
- **Views automatizadas**: O helper `duckdb_view_sql(dataset_dir)` gera o comando `CREATE OR REPLACE VIEW` tipado e formatado automaticamente para qualquer dataset do lago.
- **Escrita em lotes**: Utiliza `COPY (...) TO ... (FORMAT parquet, COMPRESSION zstd, FILE_SIZE_BYTES ...)` para fatiamento de alto desempenho sem saturação de memória RAM.

### Polars

O Polars é utilizado tanto para leitura sob demanda quanto para escrita estruturada de conjuntos manipulados via DataFrames.

- **Leitura**: A função `scan_dataset(dataset_dir)` de `quantilica.analytics.lake` carrega o dataset de forma preguiçosa (*lazy*), aplicando o schema Hive configurado:
  ```python
  from quantilica.analytics.lake import scan_dataset

  lf = scan_dataset(caminho_dataset)
  resultado = lf.filter(pl.col("ano") == 2024).collect()
  ```
- **Escrita**: `LakeWriter.write_polars()` suporta `DataFrame` e `LazyFrame`. Quando o plano de execução permite streaming, utiliza `data.sink_parquet()`, minimizando a pegada de memória do processo.

### PyArrow

O PyArrow oferece compatibilidade total na leitura de datasets particionados via API nativa:

```python
import pyarrow.dataset as pa_ds

particionamento = pa_ds.partitioning(
    schema=pa.schema([("ano", pa.int64()), ("regiao", pa.string())]),
    flavor="hive"
)
dataset = pa_ds.dataset(caminho_dataset, format="parquet", partitioning=particionamento)
total_linhas = dataset.count_rows()
```

---

## 7. Integração com Fetchers e CLI

### 7.1 Registro de Entry Points no `pyproject.toml`

Todo pacote coletor que produz ou alimenta o lake deve registrar seu conversor no grupo de entry points `quantilica.lake`:

```toml
[project.entry-points."quantilica.lake"]
<source_id> = "<modulo>.lake:converter"
```

Exemplo real em `pdet-fetcher/pyproject.toml`:

```toml
[project.entry-points."quantilica.lake"]
pdet = "pdet_fetcher.lake:converter"
```

A descoberta é realizada dinamicamente pelo ecossistema por meio de `quantilica.core.lake.load_lake_converter(source_id)`.

### 7.2 Comandos padronizados no `FetcherApp`

O `FetcherApp` (`quantilica.cli.sdk`) disponibiliza decorators padronizados para integrar os fluxos de conversão à interface CLI dos fetchers:

- `fetcher.command_convert(func)`: Registra o subcomando canônico `convert`. A função associada recebe `(input_dir, lake_dir, dataset=None, force=False)`.
- `fetcher.command_pipeline(func)`: Registra o subcomando canônico `pipeline`. Executa a sincronização de dados brutos (`sync`) no passo 1/2 e dispara a conversão para o lake (`convert`) no passo 2/2.

Exemplo de uso em `plugin.py` (o esqueleto completo do `FetcherApp`, com `info`, está em [Plugin para o `quantilica-cli`](cli-fetchers/plugin.md#32-cabeçalho-obrigatório)):

```python
from pathlib import Path

from quantilica.cli.sdk import FetcherApp

fetcher = FetcherApp(
    name="pdet-fetcher",
    help="Microdados do PDET.",
    info=...,  # FetcherInfo da fonte
    groups_dict=GROUPS,
    aliases_dict=GROUP_ALIASES,
    list_datasets=list_datasets,
)

def convert(input_dir: Path, lake_dir: Path, dataset: list[str] | None = None, force: bool = False):
    from pdet_fetcher import lake
    return lake.converter.convert(input_dir, lake_dir, datasets=dataset, force=force)

fetcher.command_convert(convert)
fetcher.command_pipeline(convert)
```

### 7.3 Flags canônicas de conversão

Os subcomandos `convert` e `pipeline` expõem opções homogêneas em todos os coletores do ecossistema:

| Opção | Atalho | Padrão | Descrição |
|---|---|---|---|
| `--input` | `-i` | `/data/<fonte>` | Diretório contendo os arquivos brutos baixados |
| `--lake` | `-o`, `--output` | `lake_root()` | Diretório raiz do Lake Hive |
| `--dataset` | — | `None` (todos) | Filtro de dataset(s) específico(s) a converter (repetível) |
| `--force` | — | `False` | Força a reconversão ignorando hash SHA-256 existente |
| `--if-converter-older` | — | `False` | Reconverte só os arquivos gravados por uma revisão anterior do conversor |
| `--verbose` | — | `False` | Habilita saída detalhada de logging e diagnóstico |

### 7.4 Fronteira do módulo `lake.py` e extra opcional

Conforme as normas arquiteturais do ecossistema, os coletores são ferramentas leves de extração. O processamento de dados e a escrita no lake residem obrigatoriamente no módulo `lake.py` do coletor, sob a dependência opcional `[analysis]`.

Caso o usuário invoque `convert` ou `pipeline` sem o extra instalado, a CLI intercepta o `ImportError` e emite uma mensagem com a instrução de instalação adequada (`quantilica install <fonte> --extra analysis`), encerrando com código de saída 1 de maneira limpa.

### 7.5 Isenção de `[analysis]` e `lake.py` para coletores de séries JSON puras

Coletores cuja fonte primária entrega exclusivamente **séries temporais ou agregados leves em formato JSON** via API REST — especificamente **`ibge-sidra-fetcher`** (API de Agregados do IBGE) e **`bcb-sgs-fetcher`** (Sistema Gerenciador de Séries Temporais do Banco Central) — são **isentos** de declarar o extra opcional `[analysis]`, o módulo `lake.py` e o entry point `quantilica.lake`.

A justificativa arquitetural decorre do princípio da separação de carga ([§1](#1-visão-geral-e-princípios-fundamentais)): essas duas fontes produzem séries macroeconômicas e agregadas compactas que podem ser carregadas diretamente num banco de dados relacional (PostgreSQL) pelos adaptadores opcionais do `quantilica-sql`, não constituindo bases volumosas de microdados brutos que demandem estágio intermediário no Lake Hive em Parquet.

---

## 8. Verificação e Conformidade (`check_dataset`)

A conformidade de qualquer conjunto de dados no lago pode ser verificada programaticamente com a função `check_dataset` de `quantilica.analytics.lake`:

```python
from quantilica.analytics.lake import check_dataset

inconsistencias = check_dataset(caminho_dataset)
if inconsistencias:
    for erro in inconsistencias:
        print(f"Não conformidade detectada: {erro}")
else:
    print("Dataset 100% conforme com a especificação de Lake Hive.")
```

### Validações executadas

A função `check_dataset` realiza as seguintes auditorias sequenciais:

1. **Validação do descritor**: Verifica a presença, sintaxe JSON e integridade de campos do arquivo `_dataset.json`, bem como a compatibilidade da versão de layout (`layout_version = 1`).
2. **Conformidade da hierarquia Hive**: Percorre a árvore de diretórios conferindo se os níveis atendem ao padrão `chave=valor` na ordem exata definida em `partition_keys`.
3. **Nomenclatura e continuidade das partes Parquet**: Garante que os arquivos sigam a convenção `<file_key>[-NNN].parquet` e que, caso haja múltiplas partes, a numeração seja contígua a partir de `001`.
4. **Metadados de rodapé obrigatórios**: Inspeciona os footers Parquet assegurando a presença de todas as chaves obrigatórias (`quantilica.*`) e a correspondência com o descritor.
5. **Verificação de não redundância de partição**: Confirma que nenhuma das chaves de partição do caminho físico esteja gravada como coluna de dados dentro do Parquet.
6. **Paridade cruzada de motores**: Executa uma leitura completa utilizando DuckDB, Polars e PyArrow, conferindo se todos os três motores reportam exatamente a mesma contagem de linhas e preservam os tipos de partição declarados.

Qualquer discrepância encontrada é retornada como item em uma lista de erros. A lista vazia indica conformidade plena com o padrão.

Conferência das colunas (nome fora do padrão, tipo proibido, tipo instável entre arquivos do mesmo dataset, divergência entre o contrato de colunas e o rodapé, `cast_nulls` acima do limite): descrita em [§9.4](#94-colunas-nomes-tipos-nulos-e-opções-do-parquet).

---

## 9. Modelagem de Dados, Evolução de Layout e Casos Especiais

Para o guia completo de cenários de coleta e conversão, consulte também [Cenários, arquétipos de fonte e casos especiais](cli-fetchers/cenarios-e-casos.md).

### 9.1 Tratamento de *Schema Drift* e múltiplas eras históricas

Bases históricas de microdados brasileiros (como RAIS, CAGED, ENEM, Censo Escolar e declarações regulatórias da CVM) frequentemente mudam de layout ao longo dos anos: colunas são adicionadas, renomeadas ou descontinuadas entre safras.

Para manter a leitura unificada em todo o dataset via `scan_dataset()` e DuckDB:

- **Contrato unificado**: define o superconjunto canônico de colunas, com nome no lake e tipo fixo, na nomenclatura da [§9.4](#94-colunas-nomes-tipos-nulos-e-opções-do-parquet). Contratos em Python (`DataContract`) e contratos em TOML (`<dataset_id>.columns.toml`) valem igualmente.
- **Mapeamento de aliases históricos**: os sinônimos por era (`nome_na_fonte`, no contrato TOML) traduzem nomes legados de safras antigas para os nomes canônicos antes da escrita.
- **Preenchimento explícito com `NULL` tipado**: colunas ausentes em determinada era histórica devem ser projetadas como `NULL` com o tipo do contrato (`pl.lit(None, dtype=...)` no Polars ou `CAST(NULL AS <TIPO>)` no DuckDB), assegurando que todos os arquivos Parquet do dataset compartilhem o mesmo schema PyArrow. Coluna do contrato nunca é gravada com o tipo `null`.

### 9.2 Preservação de zeros à esquerda e códigos alfanuméricos (`pl.String`)

Todos os identificadores cadastrais, códigos geográficos, postais e classificações estatísticas devem ser modelados como **`pl.String`** (`VARCHAR` no DuckDB / `pa.string()` no PyArrow), **nunca** como inteiros (`Int32`/`Int64`):

- **Identificadores fiscais e pessoais**: `cnpj` (14 posições, compatível com o formato alfanumérico `[0-9A-Z]{12}[0-9]{2}` instituído pela Receita Federal a partir de 2026), `cnpj_cpf` (CNPJ ou CPF na mesma coluna), `cnpj_basico`, `cnpj_ordem`, `cnpj_dv`, `cpf`.
- **Códigos territoriais e postais**: `codigo_municipio_ibge`, `codigo_uf_ibge`, `cep` (8 dígitos, preservando o zero inicial de CEPs como `01001000`).
- **Classificadores econômicos e ocupacionais**: `cnae`, `cbo`, `ncm`, `sh4`, `cfop`, `codigo_inep_escola`, `codigo_cnes`.

Na ingestão de arquivos texto (`.csv`/`.txt`), a leitura bruta deve desativar a inferência numérica precoce (`all_varchar = true` no DuckDB ou `infer_schema_length = 0` no Polars) e só depois aplicar os tipos declarados no contrato de colunas. O texto é o estágio de leitura, não o formato do Parquet gravado: o Parquet sai com os tipos do contrato ([§9.4](#94-colunas-nomes-tipos-nulos-e-opções-do-parquet)), e coluna sem tipo declarado não é aceita no dataset.

### 9.3 Dados geoespaciais vetoriais (`geom_wkb` e Bounding Box)

Conjuntos de dados contendo geometrias vetoriais (polígonos, linhas ou pontos provenientes de Shapefiles, GeoJSON, GML ou serviços OGC WFS) seguem a representação canônica abaixo no Lake Hive:

1. **Geometria em WKB (`geom_wkb`)**: armazenada na coluna `geom_wkb` com tipo binário (`pa.binary()` / `pl.Binary`) no formato padrão **Well-Known Binary (WKB)**, referenciada em **SIRGAS 2000 (`EPSG:4674`)** ou **WGS 84 (`EPSG:4326`)** na ordem de eixos `(longitude, latitude)`.
2. **Envelope espacial explícito (*Bounding Box*)**: acompanhada obrigatoriamente de quatro colunas numéricas `Float64` (`DOUBLE`):
   - `bbox_minx`
   - `bbox_miny`
   - `bbox_maxx`
   - `bbox_maxy`

Um dataset com geometria usa o contrato de colunas só para as colunas de atributo: `geom_wkb`, `geom_status`, `geom_wkb_original` e `bbox_*` passam direto (ver [§9.4](#94-colunas-nomes-tipos-nulos-e-opções-do-parquet), nomes reservados).

Essa estrutura permite filtragem espacial rápida por *predicate pushdown* sobre as estatísticas de `row group` do Parquet em qualquer motor analítico, sem exigir extensões geoespaciais para consultas tabulares ou filtros de caixa delimitadora.

### 9.4 Colunas: nomes, tipos, nulos e opções do Parquet

Esta seção é a norma das **colunas de dados** gravadas no Parquet do lake (as chaves de partição seguem a [seção 2](#2-convenção-de-diretórios-e-nomenclatura)). Ela vale para todo dataset novo e para cada fonte existente quando for reconstruída: o lake de uma fonte só passa a seguir a norma na reconstrução dela ([regra de migração](#regra-de-migração-das-colunas)).

A explicação didática do contrato de colunas — exemplo completo, casamento de cabeçalho, parsers, política de falha e hash de reconversão — está em [Contratos de dados](../conceitos/contratos-de-dados.md). Em caso de divergência, vale esta norma.

O Parquet do lake é **tipado**: cada coluna tem um tipo fixo, igual em todos os arquivos do dataset, declarado num **contrato de colunas**. Não existe "coluna sem tipo fica em texto".

#### Nomes

- **Forma**: `snake_case` ASCII minúsculo, expressão regular `^[a-z][a-z0-9_]*$`, no máximo 63 caracteres, em português. Sem acento, espaço, hífen nem maiúscula.
- **Descritivos**: o nome diz o que a coluna é, sem abreviação que não esteja no glossário abaixo (`valor_total_pago`, não `vl_tot_pg`). O nome original da fonte fica registrado no contrato (`nome_na_fonte`), não no Parquet.
- **Prefixos semânticos**:

| Prefixo | Uso | Tipo típico |
|---|---|---|
| `data_*` | dia de calendário (`data_nascimento`, `data_emissao`) | `date32` |
| `data_hora_*` | instante (`data_hora_evento`) | `timestamp[us]` |
| `hora_*` | hora do dia, sem data (`hora_inicio`) | `time64[us]` |
| `valor_*` | quantia monetária (`valor_pago`) | `decimal(p,s)` |
| `quantidade_*` | contagem (`quantidade_vinculos`) | `int32` ou `int64` |
| `percentual_*` | proporção em pontos percentuais (`percentual_desconto`) | `float64` |
| `codigo_*` | código de classificação ou identificador (`codigo_cnae`) | `string` |
| `nome_*` | nome por extenso (`nome_municipio`) | `string` |
| `descricao_*` | texto descritivo ou rótulo de um código | `string` |
| `sigla_*` | sigla (`sigla_uf`) | `string` |

- **Flags booleanas** têm nome de predicado: `ativo`, `possui_deficiencia`, `foi_cancelado`. Nunca `flag_x` nem `ind_x`.
- **Nomes reservados** (têm significado fixo e não são usados para outra coisa): `_origem` (arquivo de origem de cada linha), `geom_wkb`, `geom_status`, `geom_wkb_original` e `bbox_minx`, `bbox_miny`, `bbox_maxx`, `bbox_maxy` ([§9.3](#93-dados-geoespaciais-vetoriais-geom_wkb-e-bounding-box)). Colunas reservadas **não se declaram no contrato** (é erro de definição). Quando a fonte as traz, o conversor as grava intactas, com o tipo e o valor originais, depois das colunas do contrato e na ordem da fonte; elas não são extras (`colunas_extras = "erro"` não as recusa) e nunca viram texto (`manter_normalizada` não as converte). `geom_wkb` fica binário e `bbox_*` `float64` quando a fonte é um frame Polars; vindo de CSV o conversor lê texto e grava texto.
- **Sem duplicação com a partição**: coluna que já é chave de partição não entra no Parquet ([seção 2](#regra-fundamental-de-não-redundância)).

#### Glossário conformado

Conceitos que aparecem em muitas fontes têm **um só nome e um só tipo** em todo o lake. O contrato de um dataset que traz o conceito usa exatamente este nome; um nome novo para o mesmo conceito é erro.

| Nome | Tipo | Regra |
|---|---|---|
| `ano` | `int32` | ano de calendário com quatro dígitos |
| `mes` | `int32` | 1 a 12 |
| `competencia` | `date32` | primeiro dia do mês de referência (`2026-03-01`) |
| `sigla_uf` | `string` | 2 letras maiúsculas |
| `codigo_uf` | `string` | 2 dígitos do IBGE |
| `codigo_municipio_ibge` | `string` | 7 dígitos, com zeros à esquerda |
| `nome_municipio` | `string` | nome como a fonte publica |
| `cnpj` | `string` | 14 posições, só dígitos e letras, sem máscara |
| `cnpj_cpf` | `string` | documento do agente que a fonte publica ora como CNPJ (14 posições), ora como CPF (11), na mesma coluna; sem máscara. Use `cnpj` só quando a coluna é só CNPJ |
| `cnpj_basico` | `string` | 8 posições |
| `cpf` | `string` | sem máscara; mascarado ou parcial na fonte, espelha-se como veio |
| `cep` | `string` | 8 dígitos, com zeros à esquerda |
| `latitude`, `longitude` | `float64` | graus decimais, WGS 84 |
| `valor` | `decimal(p,s)` ou `float64` | tipo declarado no contrato ([decimal ou float](#decimal-ou-float)) |

Dentro do dataset, `ano` e `mes` coincidem com as partições de mesmo nome quando existirem; nesse caso a coluna não é gravada no Parquet (seção 2), e o glossário vale para o nome da partição.

#### Regras de tipo por categoria

| Categoria | Tipo no Parquet | Observação |
|---|---|---|
| Códigos e identificadores (CNPJ, CPF, CEP, CNAE, NCM, CBO, CFOP, códigos IBGE, CID) | `string` | Nunca inteiro: preserva zeros à esquerda e alfanuméricos ([§9.2](#92-preservação-de-zeros-à-esquerda-e-códigos-alfanuméricos-plstring)). Vale também para código que parece decimal (`95.02`) |
| Texto | `string` | Sempre `string`, **nunca `large_string`**, e nunca tipo `dictionary` do Arrow |
| Contagens | `int32`; `int64` se o intervalo declarado não cabe em `int32` | O intervalo é decisão do contrato, não de cada arquivo |
| Medidas e percentuais | `float64` | |
| Quantias monetárias e valores exatos | `decimal(p,s)` | `p` e `s` declarados no contrato |
| Datas | `date32` | Formatos declarados (abaixo) |
| Instantes | `timestamp[us]` | Fuso conforme abaixo |
| Hora do dia | `time64[us]` | Tipo `time`; formato `hms`, `hm`, `hms_ou_hm`, `hhmm`, `hh` ou `hora_h` no contrato ([hora do dia](#hora-do-dia)); nome `hora_*` |
| Flags com domínio conhecido | `bool` | Domínio `S`/`N`, `Sim`/`Não`, `0`/`1` |
| Flag cujo domínio tem letra de legenda ou sigilo (`x`, `*`, `-`) | `string` | Não se perde o símbolo da fonte |
| Baixa cardinalidade | `string` | O dicionário do Parquet já cobre; sem tipo `dictionary` no Arrow |

Nenhuma coluna é gravada com o tipo `null`: uma coluna vazia num arquivo leva o tipo do contrato.

#### Códigos como `string`

Códigos de classificação e identificadores são `string` mesmo quando só têm dígitos. Conversão para inteiro destrói zeros à esquerda (o CEP `01001000` viraria `1001000`) e quebra diante de códigos alfanuméricos (o CNPJ alfanumérico da Receita Federal). `cnpj`, `cpf` e `cnpj_cpf` são `string` sem máscara e sem regra de dados pessoais: o conversor espelha o que a fonte publica ([espelhamento fiel](cli-fetchers/cenarios-e-casos.md#182-espelhamento-fiel-da-fonte-pública-sem-filtragem-no-coletor)).

#### Booleanos

`bool` só quando o domínio inteiro da coluna é conhecido e cabe em dois valores. O contrato lista os valores verdadeiros (`verdadeiro = ["S", "Sim"]`) e os falsos (`falso = ["N", "Não"]`); o casamento ignora caixa e acento. Valor fora das duas listas e das sentinelas conta como falha de cast ([política de falha](#nulos-sentinelas-e-falha-de-cast)). Coluna com domínio maior (`S`, `N`, `x`) fica `string`.

#### Datas e formatos

Data é `date32`. O contrato declara o **formato** da data na fonte; o conversor não adivinha:

| Formato | Exemplo na fonte | Resultado |
|---|---|---|
| `ymd` | `2026-03-15`, `20260315` | 2026-03-15 |
| `dmy` | `15/03/2026` | 2026-03-15 |
| `aaaamm` | `202603`, `2026-03`, `2026/03`, `2026.03` | 2026-03-01 (primeiro dia do mês) |
| `mmaaaa` | `03/2026`, `03-2026`, `03.2026` | 2026-03-01 (primeiro dia do mês; mês de 2 dígitos e ano de 4) |
| `ymd_zero` | `2026-03-15`, `2026-03-15T00:00:00`, `2026-03-15 00:00:00.000`, `2019-01-31T00:00:00Z`, `2024-05-01T00:00:00-03:00` | 2026-03-15 (hora, minuto e segundo todos zero; outra hora é falha, nunca truncada; `Z` ou deslocamento `±HH[:MM]` só depois da hora, e a data é a parte local escrita, sem conversão de fuso) |
| `dmy_zero` | `15/03/2026`, `15/03/2026 00:00:00`, `15/03/2026 00:00:00Z` | 2026-03-15 (idem) |
| `sas_zero` | `15JAN2020`, `15JAN2020:00:00:00`, `15MAI2020`, `15MAY2020` | 2020-01-15 (mês de 3 letras em português ou inglês, qualquer caixa; hora, minuto e segundo todos zero; outra hora é falha, nunca truncada) |
| `dmy_mmm2` | `01/mar/12`, `01-MAR-12` | 2012-03-01 (mês de 3 letras em português ou inglês; ano de 2 dígitos com pivô 50: 00–49 → 2000–2049, 50–99 → 1950–1999; ano de 4 dígitos é falha, use `dmy` ou `mmm-aaaa`) |
| `dmy_mmm4` | `14-Dez-2007`, `14/dez/2007`, `5-jul-2010` | 2007-12-14 (dia de 1 ou 2 dígitos; mês de 3 letras em português ou inglês, qualquer caixa; separador `-` ou `/`; ano de 4 dígitos). É o irmão de ano longo do `dmy_mmm2`, que recusa o ano de 4 dígitos: a coluna que mistura `14-Dez-2007` e `14-dez-07` declara `["dmy_mmm4", "dmy_mmm2"]` |
| `ddmmaaaa` | `15032026` | 2026-03-15 (exatamente 8 dígitos, sem separador; dia e mês validados) |
| `dmmaaaa` | `5032026` | 2026-03-05 (exatamente 7 dígitos: o zero à esquerda do dia se perdeu, como numa planilha que gravou a data como número; só ano `19xx`/`20xx`) |
| `ddmaaaa` | `1092014` | 2014-09-10 (exatamente 7 dígitos: dia de 2 dígitos e o zero à esquerda do **mês** se perdeu; só ano `19xx`/`20xx`; nunca combine com `dmmaaaa` na mesma coluna sem critério, pois 7 dígitos admitem as duas leituras) |
| `mdy` | `9/21/2014`, `09-21-2014` | 2014-09-21 (mês primeiro, depois dia, ambos com 1 ou 2 dígitos, e ano de 4 dígitos; separadores `/`, `-` ou `.`) |
| `dmy2` | `31/12/21`, `1/2/03` | 2021-12-31 (também com `-` e `.`; ano de 2 dígitos: **exige `pivo_ano`**; ano de 4 dígitos é falha, use `dmy`) |
| `ddmmaa` | `211226` | 2026-12-21 (exatamente 6 dígitos, sem separador; ano de 2 dígitos: **exige `pivo_ano`**; dia e mês validados, então `290223` é falha). **5 dígitos (`10405`) não são lidos por este formato:** o zero perdido pode ser o do dia (01/04/05) ou o do mês (10/4/05), e adivinhar escolheria uma data errada em silêncio |
| `dmmaa` | `10405` | 2005-04-01 (exatamente 5 dígitos: o zero perdido é o do **dia**; **exige `pivo_ano`**; o mês que não existe nessa leitura, `25705`, é falha). **Só se declara depois de conferir** que nenhum valor da coluna só cabe na outra leitura (mês de um dígito) e, de preferência, que a mesma entidade aparece em outro arquivo com a data completa; a leitura é uma decisão do contrato, registrada na descrição da coluna, com a contagem |
| `aammdd` | `240131` | 2024-01-31 (exatamente 6 dígitos, sem separador, ano primeiro; ano de 2 dígitos: **exige `pivo_ano`**) |
| `aamm` | `9902` | 1999-02-01 (exatamente 4 dígitos, competência com ano de 2 dígitos, primeiro dia do mês: **exige `pivo_ano`**) |
| `mmm-aaaa` | `mar-2026`, `Mar/2026` | 2026-03-01 (meses em português ou inglês abreviados) |
| `serial_excel` | `46096` | data pelo calendário serial do Excel (origem 1899-12-30) |

##### Ano de dois dígitos: `pivo_ano`

Os formatos de ano de dois dígitos (`dmy2`, `ddmmaa`, `dmmaa`, `aammdd`, `aamm`, `sas2`; também o `dmy_mmm2` e o `dmy_mmm2_opt`, que sem `pivo_ano` seguem com 50) leem o ano pela chave `pivo_ano` da coluna (inteiro de 1 a 99): o ano **abaixo** do pivô é `20aa` e, **a partir** dele, `19aa` (`pivo_ano = 50`: `49` é 2049 e `50` é 1950; `pivo_ano = 30`: `29` é 2029 e `30` é 1930). `dmy2`, `ddmmaa`, `dmmaa`, `aammdd`, `aamm` e `sas2` sem `pivo_ano` são erro de definição, e `pivo_ano` em coluna sem formato de ano de dois dígitos também; numa lista de formatos o pivô é um só. **O pivô se escolhe com a distribuição real da coluna**, não por convenção: o ano de dois dígitos que a fonte traz tem de cair longe do pivô (um intervalo vazio entre o último `20aa` e o primeiro `19aa` observados) e o pivô fica dentro dele; a descrição da coluna diz o intervalo medido. Entra no `contract.sha256` só nas colunas que o declaram.

Data que só informa o mês (`aaaamm`, `aamm`, `mmaaaa`, `mmm-aaaa`) vira o **primeiro dia do mês**, e a coluna se chama `competencia` ou `data_competencia`. Data impossível (`31/02/2026`) é falha de cast. `ymd_zero` e `dmy_zero` servem para fontes que gravam a data como instante com hora zerada; uma hora diferente de zero é falha de cast. `sas_zero` serve para datas gravadas pelo SAS como `DATE9` ou como `DATETIME` com hora zerada; havendo hora real, a coluna é `timestamp` com formato `sas` ou `dmy_hms`.

##### Mais de um formato na mesma coluna

Quando uma coluna mistura formatos entre as eras do arquivo, o contrato declara uma lista: `formato = ["dmy_zero", "sas_zero", "dmy_mmm2"]`. Os formatos são tentados em ordem e o primeiro que reconhece o valor vence; o valor só é falha de cast se nenhum casar. Os formatos devem ser mutuamente exclusivos; a ordem só decide quando dois casam com o mesmo texto (`202412` é `aaaamm` e `serial_excel`). **Formatos que leem os mesmos dígitos não ficam na mesma lista (erro de definição):** `ddmmaa` não pode ficar junto de `serial_excel`, `aaaamm` nem `aammdd`, e `dmmaa` não pode ficar junto de `serial_excel`. Seis dígitos como `290223` não existem como data em `ddmmaa`, mas são um número de série válido (2694-08-07) em `serial_excel`, um mês e ano em `aaaamm` ou uma data em `aammdd`: na lista, a data impossível de um formato sairia do outro como uma data qualquer, sem contar como falha. Se a coluna mistura de verdade, separe-a em duas ou escolha um só formato e deixe o resto virar nulo e ser contado. (Os pares mais antigos que já se sobrepõem, como `aaaamm` e `serial_excel`, ficam como estão.) Uma lista de um item equivale ao formato simples. A lista, na ordem, entra no `contract.sha256`.

##### Critério de datas e faixa plausível (`data_minima` e `data_maxima`)

Coluna que a fonte define como data fica com o tipo `date` (ou `timestamp`/`timestamp_utc`, quando há hora real). Sujeira de preenchimento ou erro histórico na fonte não é motivo para rebaixar a coluna para `string`: o valor que não converte segue a [política de falha de cast](#nulos-sentinelas-e-falha-de-cast), vira nulo e é contado em `quantilica.cast_nulls`.

**Quando manter `texto_*`.** A coluna só permanece como `string` (`texto_*`) quando o texto original carrega informação que o tipo `date` não representa:

- **datas parciais**, com dia ou mês zerados ou só o ano (como `DTOBITO` e `DTNASC` do SIM e do SINASC no DATASUS);
- **datas misturadas com códigos de outro domínio** na mesma coluna (como `DT_MOTCOB` no SIA-PS e no SIA-SAD, que mistura datas com códigos de motivo/CID);
- **sentinelas de data com significado próprio** que o consumidor precisa distinguir de ausência (como `900001` ou ano `9000` no CNES para indicar equipe não desativada ou ausência de portaria);
- **datas sem ano** (`dd/mm`, como as doses vacinais `DT_DOSE_*` do `sinan-antr`), em que o ano não deve ser inferido.

Quando parte relevante dos valores é data completa válida (os três primeiros casos acima), a coluna original fica como `texto_*` **e** ganha uma coluna derivada `data_*` (ou `competencia_*`) do tipo `date` ao lado, marcada com `derivada = true` ([Colunas derivadas](#colunas-derivadas)), nula onde o texto é parcial, sentinela ou inválido.

**Faixa plausível.** Colunas `date`, `timestamp` e `timestamp_utc` podem declarar `data_minima` e `data_maxima` no contrato (em outros tipos é erro de definição):

- Ambas aceitam data ISO fixa `AAAA-MM-DD` (em TOML, também literal de data nativa); `data_minima` posterior a `data_maxima` é erro de definição.
- `data_maxima` aceita também a palavra `"geracao"`: o conversor informa a data de geração do arquivo bruto por `DataContract.com_geracao(data)` (no DATASUS, a data do carimbo `@AAAAMMDD` do nome do bruto); quando o conversor não informa data (`None`), a coluna fica sem limite superior.
- As duas pontas são **inclusivas** e a comparação é sempre pelo dia (em `timestamp_utc`, pelo dia em UTC).
- Um valor convertido fora de `[data_minima, data_maxima]` vira **nulo** e conta como **falha de cast** em `quantilica.cast_nulls` e `quantilica.cast_report`, entrando na checagem de `max_invalid_frac` exatamente como um valor que não converte. A regra vale tanto na leitura de texto (DuckDB e Polars) quanto no cast direto de colunas que já chegam tipadas.
- Em uma lista de formatos (`formato = [...]`), a faixa é aplicada a cada formato antes do `COALESCE`: se o primeiro formato produz uma data fora da faixa, o formato seguinte ainda pode tentar ler o texto.
- `data_minima` e `data_maxima` **entram no `contract.sha256`** apenas nas colunas que as declaram. Com `data_maxima = "geracao"`, o que entra no hash é a palavra `"geracao"`, de modo que a data de cada arquivo não altera a assinatura do contrato.

Como referência, o DATASUS adota `1850-01-01` para nascimento, `1900-01-01` para eventos da vida do paciente anteriores ao sistema (vacina, tratamento anterior, primeira diálise, alvará, portaria), `1975-01-01` para eventos do próprio sistema e `data_maxima = "geracao"` (omitida em datas de fim, vencimento, validade ou previsão).

#### Limpeza de texto

Coluna `string` pode declarar uma **limpeza** que o conversor aplica nos dois motores, no lugar de código ad hoc do fetcher. Só vale para `tipo = "string"` (em outro tipo é erro de definição) e entra no `contract.sha256`, porque muda o dado:

| `limpeza` | Efeito | Exemplo |
|---|---|---|
| `aparar` | tira espaço, tabulação e quebra de linha das duas pontas, **antes** de procurar vazio e sentinelas (`" - "` casa a sentinela `-`; texto só de espaços vira nulo) | `NORDESTE       ` → `NORDESTE` |
| `digitos` | tira tudo que não é dígito `0-9`; **qualquer letra no valor é falha de cast** (nunca é descartada em silêncio) e sem nenhum dígito também | `33.000.167/0001-01` → `33000167000101`; `12.ABC.345/01DE-35` → falha |
| `alfanumerico` | tira a máscara (tudo que não é `0-9A-Za-z`) e converte as letras para maiúsculas; letra fora de `A-Z` (`É`) é falha de cast; sem nenhum caractere é falha | `12.abc.345/01de-35` → `12ABC34501DE35` |

`digitos` serve a CPF e CEP; `alfanumerico`, ao CNPJ, que a Receita Federal já emite com letras (`[0-9A-Z]{12}[0-9]{2}`). Um `float` que chega tipado continua sendo falha (`1.0` não é código).

Com `limpeza = "digitos"` ou `"alfanumerico"`, três chaves opcionais controlam o comprimento:

- `tamanho = N` (1 a 64): um valor **só de dígitos** é completado com zeros à esquerda até `N` posições; um valor com letra precisa ter exatamente `N` caracteres; mais que `N` é falha de cast. Serve a CNPJ (`14`), CPF (`11`) e CEP (`8`) que a fonte grava com máscara.
- `minimo = M` (1 a `tamanho`; só com `tamanho`): um valor com **menos de `M` caracteres é falha de cast em vez de ser completado**. Sem ele, `28020` (5 dígitos) viraria o CEP `00028020`, que não é um CEP da fonte. Use `minimo = tamanho - 1` no CEP (só repõe o zero inicial perdido: 7 dígitos) e `minimo = 11` no CNPJ (11 a 13 dígitos é zero à esquerda perdido; menos que isso é suspeito).
- Uma falha de comprimento ou de conteúdo segue a [política de falha](#nulos-sentinelas-e-falha-de-cast): vira nulo, conta em `quantilica.cast_nulls` e derruba a conversão acima de `max_invalid_frac` (aumente-o na coluna, e só nela, quando a fonte tem erros de digitação conhecidos e documentados).

Cuidado: `digitos` e `alfanumerico` descartam a máscara (um CPF parcial `***.456.789-**` viraria `456789`); sem `tamanho` nada barra isso, por isso o `tamanho` é a forma recomendada para identificadores. `limpeza`, `tamanho` e `minimo` entram no `contract.sha256`.

```toml
[[coluna]]
nome = "cnpj"
nome_na_fonte = ["CNPJ_FUNDO"]
tipo = "string"
limpeza = "alfanumerico"
tamanho = 14
minimo = 11
descricao = "CNPJ do fundo, sem máscara."
```

#### Instantes e fuso

Instante é `timestamp[us]` (microssegundos).

Formatos de instante: `iso`, `dmy_hms` e `sas` (`15JAN2020:13:45:30`, segundos obrigatórios, sem fuso; vale para `timestamp` e `timestamp_utc`, este lendo sem fuso como UTC). Hora até 23, minuto e segundo até 59. Com **hora opcional** (a coluna é `timestamp` porque algumas linhas trazem hora real e as demais só a data, que vale meia-noite): `dmy_opt_hms` (`15/01/2020` ou `15/01/2020 13:45:30`), `ymd_opt_hms` (`2024-01-15` ou `2024-01-15 13:45:30`) e `sas_opt` (`15JAN2020` ou `15JAN2020:13:45:30`) e `dmy_mmm2_opt` (`01/mar/12`, `01-mar-12` ou `01/mar/12 13:45:30`; mês de 3 letras em português ou inglês, ano de 2 dígitos com pivô 50, segundos obrigatórios quando há hora, sem fuso); fração de segundo até 6 dígitos. Em colunas que misturam `dd/mm/aaaa`, `dd/mmm/aa` e SAS e têm algumas linhas com hora real, declare `timestamp` com a lista `formato = ["dmy_opt_hms", "dmy_mmm2_opt", "sas_opt"]`; como `date` essas linhas virariam falha. Com a data separada por hífen: `dmy_hms_hifen` (`31-12-2024 23:59:59`) e `dmy_opt_hms_hifen` (`31-12-2024` ou `31-12-2024 23:59:59`, só a data vale meia-noite).

- Quando a fonte traz o fuso (offset ou `Z`), o valor é convertido para **UTC** e o contrato declara `timestamp_utc`.
- Quando a fonte não traz fuso, o valor é gravado **sem fuso** (`timestamp`), e a descrição da coluna no contrato e na documentação do dataset diz que é o horário de Brasília (UTC-3) da fonte, sem conversão.
- Um mesmo dataset não mistura os dois casos numa coluna.

#### Hora do dia

O tipo `time` guarda a hora sem data (`time64[us]`, sem fuso) e exige `formato`. A hora vai até 23 (`24:00:00` é falha), minuto e segundo até 59. Coluna que mistura data e hora é `timestamp`; `hora_*` é só hora.

| Formato | Exemplo na fonte | Resultado |
|---|---|---|
| `hms` | `13:45:30`, `9:05:00.5` | 13:45:30 (fração até 6 dígitos) |
| `hm` | `13:45` | 13:45:00 |
| `hms_ou_hm` | `13:45`, `13:45:30` | os dois acima |
| `hhmm` | `0730`, `1945` | 07:30 (exatamente 4 dígitos; `2400` e `1960` são falha; com o zero à esquerda perdido, `730`, **não** converte) |
| `hh` | `13` | 13:00:00 (exatamente 2 dígitos, a hora cheia; `7` não converte) |
| `hora_h` | `15h00`, `7h30`, `13h`, `23H00` | 15:00, 07:30, 13:00, 23:00 (1 ou 2 dígitos de hora, `h` em qualquer caixa e 2 dígitos de minuto, ou só a hora cheia; `24h`, `23h60`, `15h5`, `15h00min` e `15 h 00` são falha) |

Os formatos aceitam lista (`["hms_ou_hm", "hhmm", "hh", "hora_h"]`) e não se sobrepõem entre si: cada um lê um desenho de dígitos diferente. **Antes de declarar `hhmm` e `hh`, confira que os dígitos soltos da coluna são mesmo hora do dia** (e não dias, minutos ou uma quantidade): um `16` lido como `16:00` é uma decisão do contrato, que deve citar a conferência (a mesma entidade aparecendo noutro arquivo com `16:00`). O valor que não é hora (`09:0016:00`, dois horários colados; `2:30 PM`; `14:00h`) é falha de cast, nunca um palpite.

#### Decimal ou float

- **`decimal(p,s)`** para quantia monetária e para todo valor que precisa de soma exata (`valor_pago`, `saldo`). `p` (dígitos totais) e `s` (casas) saem do contrato e cobrem o maior valor observado com folga; o separador decimal da fonte (vírgula, ponto, milhar) é declarado no contrato.
- **`float64`** para medidas físicas, taxas e percentuais (`temperatura`, `percentual_inadimplencia`), e para a coluna `valor` quando o contrato declara que o valor é uma medida, não uma quantia.
- Trocar uma coluna de `float64` para `decimal` altera somas nos consumidores; a troca é decisão do contrato revisada junto com os consumidores.

Formatos numéricos aceitos em `float64` e `decimal(p,s)` (o separador é o declarado em `separador_decimal`): decimal sem parte inteira (`,64`, `-,5`, `.5`) vale e nunca é ambíguo; notação científica usa o separador da coluna (`2,99E-2`, `1.5e3`); em `decimal(p,s)` o valor só vale se couber exatamente em `s` casas, sem arredondar (`2,99E-2` falha em `decimal(18,2)` e vale em `decimal(18,4)`). Inteiros não aceitam notação científica nem fração não nula. Sem `separador_decimal`, `1,000` e `1.234` são ambíguos e contam como falha. `separador_decimal = "ambos"` (só `float64` e `decimal(p,s)`) declara que a coluna usa `.` ou `,` como separador decimal e nunca separador de milhar: `-12,5`, `12.5`, `,5` e `1,5E-3` valem; `1,000` vale 1,0 e `1.234` vale 1,234; `1.234,56`, `1,234.56`, `1,2,3` e `1.2.3` são falha. É escolha explícita do contrato, que assume que a fonte nunca usa milhar; inteiros não aceitam `ambos`.

**Espaço como separador de milhar** (`separador_milhar = "espaco"`, em `int32`, `int64`, `float64` e `decimal(p,s)`): `2 154,00` vale 2154,00. O separador é um espaço, um espaço não separável (U+00A0) ou um espaço não separável estreito (U+202F) entre grupos de **exatamente três dígitos**; as casas decimais seguem o `separador_decimal` da coluna (`","`, `"."`; sem declarar ou `"ambos"`, qualquer um) e `1 234,567` e `1 234.567` valem 1234,567 (o espaço já é o milhar, então o outro separador é o decimal). Soma-se às regras da coluna e não tira nenhuma (`1.008,00` segue valendo, no modo automático). Falham, e contam: grupo que não tem três dígitos (`2 15`, `2  154`), mistura de ponto e espaço (`1 234.567,8`), inteiro sem o grupo inicial de 1 a 3 dígitos (`1234 567`) e o espaço estreito nas pontas ou junto do prefixo. A coluna que mistura `2.706,10`, `2,963.26` e `2 154,00` fica no modo automático com `separador_milhar = "espaco"`. Só entra no `contract.sha256` e no TOML da coluna que o declara.

#### Coordenadas em graus, minutos e segundos

`float64` com `formato` lê a coordenada em graus, minutos e segundos como **graus decimais** (sul e oeste negativos), no datum da própria fonte: o motor não transforma a referência, então a descrição da coluna diz qual é (SIRGAS 2000, WGS 84 ou "a fonte não declara"): `dms_lat` e `dms_lon` para o desenho com marcas e `dms_lat_dp` e `dms_lon_dp` para o desenho com dois-pontos. O valor não é arredondado: é `(graus * 3600 + minutos * 60 + segundos) / 3600`, uma só divisão de uma soma exata de segundos. Nos dois motores o resultado é o mesmo, bit a bit.

| Formato | Exemplo na fonte | Resultado |
|---|---|---|
| `dms_lat` | `23°32'51"S`, `23 32 51.2 S`, `-23 32 51.2` | -23.5475 (graus de 1 a 3 dígitos, minutos e segundos de 1 ou 2, fração dos segundos até 9 dígitos com ponto ou vírgula; as marcas são `°`, `'`, `"` e variantes, ou só espaços; hemisfério `N` ou `S`, uma letra, antes dos graus, depois dos segundos ou entre os segundos e as aspas, **ou** um sinal, exatamente um dos dois) |
| `dms_lon` | `046°38'20"E`, `46 38 20 W` | 46.6389 (igual, com `E W L O`) |
| `dms_lat_dp` | `-12:29:43,653`, `12:29:43S` | -12.4955 (graus, minutos e segundos separados por dois-pontos, **sem marcas**, segundos com vírgula ou ponto; hemisfério como sinal **ou** letra, exatamente um dos dois: `12:29:43` sozinho é falha) |
| `dms_lon_dp` | `-48:10:05,2`, `48:10:05W` | -48.1681 (igual, eixo de longitude) |

São falha de cast (contam em `quantilica.cast_nulls`, nunca nulo silencioso): sem hemisfério nem sinal, sinal junto com letra, duas letras, letra do outro eixo (`E` numa latitude: indica a coluna trocada), segundos ausentes, graus ou minutos decimais, forma compacta (`233251S`), minutos ou segundos a partir de 60 e valor fora de ±90 (latitude) ou ±180 (longitude). **São formatos distintos de propósito:** `dms_lat` e `dms_lon` não aceitam dois-pontos e os `_dp` não aceitam marcas nem espaços, para que um contrato já existente nunca mude de resultado ao ganhar um irmão; uma coluna que mistura os dois desenhos precisa de um tratamento prévio no conversor. `dms_*` e `dms_*_dp` não combinam com `separador_decimal`, `separador_milhar`, `remover_prefixo` nem `remover_sufixo` (erro de definição) e só valem em `float64`, um por coluna. Os nomes são `latitude` e `longitude` (glossário), e a descrição da coluna diz quando a fonte traz também a coordenada decimal, que é a preferida.

#### Nulos, sentinelas e falha de cast

- **Nulo** é a ausência de valor; texto vazio vira nulo em toda coluna que não é `string`. Em `string`, o vazio é nulo também quando o contrato o lista em `sentinelas`.
- **Sentinelas são declaradas por coluna** (`sentinelas = ["-", "NI", "99999999"]`) e viram nulo. Não existe sentinela global: `-9999` pode ser um valor legítimo em outra coluna ou fonte. Em coluna de código, o valor de "ignorado" (`9`, `99`, `999999`) **não** entra em `sentinelas`: ele é valor do domínio ([Domínios como dado](#domínios-como-dado)).
- **Falha de cast** é um valor que não é sentinela nem nulo e não converte para o tipo da coluna, ou uma data/instante convertida fora de `[data_minima, data_maxima]`. A fração tolerada por coluna é `max_invalid_frac` (padrão `0.001`, isto é, 0,1% dos valores tentados — não nulos e não sentinelas — do arquivo), configurável no `[dataset]` (padrão de todas as colunas) ou em cada `[[coluna]]`.
    - Acima do limite, a conversão **falha** com erro que diz a coluna, o tipo, a fração e até cinco valores de exemplo. Nada é gravado.
    - Abaixo ou no limite, o valor vira nulo e a contagem entra no rodapé, em `quantilica.cast_nulls` (`{"data_nascimento": 3}`) e `quantilica.cast_report` (`{"data_nascimento": {"falhas": 3, "tentados": 5000, "limite": 0.001}}`). Nada se perde em silêncio.
- Coluna com `cast_nulls` acima do limite no rodapé é achado da auditoria ([seção 8](#8-verificação-e-conformidade-check_dataset)).

##### Fontes que nunca recusam arquivo (`max_invalid_frac = 1.0`)

Uma fonte com sujeira histórica espalhada por muitos arquivos pode optar por **nunca recusar um arquivo por falha de cast**, declarando `max_invalid_frac = 1.0` na seção `[dataset]` do contrato. Como a checagem falha apenas quando `falhas / max(tentados, 1) > limite` e `falhas <= tentados`, o limite `1.0` nunca barra o arquivo — nem em coluna 100% inválida, nem em coluna declarada `obrigatoria = true` (`obrigatoria` exige apenas que a coluna exista na fonte). Todo valor que não converte ou cai fora da faixa continua virando nulo e sendo registrado em `quantilica.cast_nulls` e `quantilica.cast_report` no rodapé do Parquet.

O padrão do ecossistema continua sendo `0.001`. Adotar `max_invalid_frac = 1.0` traz um **risco explícito**: sem recusa, uma mudança de formato ou de layout na fonte — ou um `formato` mal declarado no contrato — pode transformar uma coluna inteira em nulos sem interromper a conversão. Por isso, a opção só deve ser usada quando o custo de deixar arquivos inteiros fora do lake supera esse risco (como no DATASUS, em que o limite de 0,1% recusava 4.918 arquivos de 16 conjuntos por valores inválidos em colunas de data), sempre precedida de medição das frações de falha no bruto real para corrigir formatos por era antes da conversão, e acompanhada pela leitura de `quantilica.cast_nulls` e `quantilica.cast_report` nos rodapés.

#### Colunas derivadas

Quando um campo da fonte precisa ser decodificado ou desdobrado para uso analítico sem descartar o valor original, o conversor pode gerar **colunas derivadas** antes da conformação ao contrato, mantendo a coluna bruta no dataset. Exemplos do DATASUS: a decodificação da idade em `idade_unidade`, `idade_quantidade` e `idade_anos` (preservando `codigo_idade`, `codigo_unidade_idade` etc.) e a extração de `data_*` a partir de `texto_*` em colunas com datas parciais ou mistas.

No contrato TOML, a coluna derivada declara duas chaves opcionais:

- `derivada = true` (booleano; padrão `false`);
- `derivada_de = ["CAMPO_1", "CAMPO_2"]` (lista de nomes não vazios dos campos ou colunas da fonte dos quais o valor sai; **obrigatória** quando `derivada = true`).

Ambas são chaves **só de documentação** e **ficam fora do `contract.sha256`**: alterá-las não reconverte o lake. Como a lógica de derivação roda no conversor antes do contrato, uma correção nessa lógica não muda a assinatura do contrato e exige subir a revisão do conversor (ou usar `--force`) para regravar arquivos já existentes.

#### Domínios como dado

Códigos de classificação permanecem brutos (`string`) nas tabelas de dados ([Códigos como `string`](#códigos-como-string)), inclusive os códigos de "ignorado" ou "não informado", que não viram nulo por sentinela. Em vez de substituir o código pelo rótulo dentro da tabela de fatos — o que perde o código, funde "ignorado" com ausência e obriga a reconverter a base a cada correção de rótulo —, as tabelas de códigos e rótulos podem ser gravadas no próprio lake como **datasets de domínio**, com vigência temporal quando a fonte publicar versões históricas.

No DATASUS, por exemplo, os arquivos `.cnv` e `.dbf` dos pacotes auxiliares do TabWin viram os datasets `dominio-comum` (tabelas compartilhadas com conteúdo idêntico entre sistemas) e `dominio-<sistema>` (tabelas próprias de cada sistema), além de `dominio-colunas` e `dominio-epocas`, gerados a partir dos contratos (com `quantilica.generated_from` no rodapé) para permitir rotulagem por junção sem ler arquivos TOML: o primeiro traz o vínculo de cada coluna codificada e o segundo, para as colunas cujo código muda de sentido com o tempo, a tabela de cada período.

No contrato de colunas de cada dataset de dados, o vínculo entre uma coluna codificada e sua tabela de domínio é declarado por cinco chaves opcionais:

- `dominio = "<dataset>/<tabela>"`: tabela principal de rótulos no formato `<dataset>/<tabela>` em minúsculas (`^[a-z0-9][a-z0-9_.-]*/[a-z0-9][a-z0-9_.-]*$`; ex.: `dominio = "dominio-sia/sexo"`).
- `dominio_posicao` e `dominio_tamanho`: inteiros `>= 1` opcionais (**só válidos quando `dominio` está declarado**), indicando a posição inicial (base 1) e o comprimento da fatia do valor quando só parte de um código composto corresponde ao domínio.
- `dominios_agrupamento = ["<dataset>/<tabela>", ...]`: lista opcional de tabelas de agrupamento (faixas, capítulos, regiões) no mesmo formato `<dataset>/<tabela>`.
- `dominios_por_epoca = [{dominio = "<dataset>/<tabela>", desde = "AAAA[-MM]", ate = "AAAA[-MM]"}, ...]`: a tabela de cada período, no lugar de `dominio` quando o código muda de sentido com o tempo. Os períodos vêm em ordem, sem sobreposição, com as pontas inclusivas; `desde` ou `ate` ausente é intervalo aberto, e linha fora de todos os períodos fica sem rótulo.

Todas essas chaves são **só de documentação e ficam fora do `contract.sha256`**: preencher, revisar ou corrigir domínios nos contratos não altera a assinatura e não reconverte os Parquets de dados.

#### Contrato de colunas

Cada dataset do lake tem um **contrato de colunas**, a fonte única da verdade de nomes e tipos. Fica no repositório do fetcher, no pacote, como `<dataset_id>.columns.toml` (formato exportável para ODCS), e estende o `DataContract` de `quantilica.analytics.schema`: contratos em Python já existentes (campos em `DataContract.fields`, esquema em `to_polars_schema()`) continuam valendo sem mudança. O conversor lê o contrato e aplica a **mesma** conversão nos dois motores de escrita (DuckDB e Polars).

```toml
[dataset]
id = "fi-extrato"            # dataset_id, igual ao do lake
contract_version = 2         # sobe a cada mudança de nome, tipo ou domínio

[[coluna]]
nome = "data_competencia"                    # nome no lake
nome_na_fonte = ["DT_COMPTC", "dt_comptc"]   # sinônimos por era
tipo = "date"
formato = "ymd"
sentinelas = ["-", ""]
max_invalid_frac = 0.001
descricao = "Data de competência do informe."

[[coluna]]
nome = "valor_patrimonio_liquido"
nome_na_fonte = ["VL_PATRIM_LIQ"]
tipo = "decimal(18,2)"
descricao = "Patrimônio líquido do fundo no dia."
unidade = "R$"

[[coluna]]
nome = "possui_cotista_exclusivo"
nome_na_fonte = ["FUNDO_EXCLUSIVO"]
tipo = "bool"
verdadeiro = ["S"]
falso = ["N"]
descricao = "Indica fundo exclusivo."
```

| Chave | Obrigatória | Conteúdo |
|---|---|---|
| `nome` | sim | nome no lake, conforme esta seção |
| `nome_na_fonte` | sim | lista de nomes na fonte, por era; o casamento ignora caixa, acento e espaços |
| `tipo` | sim | `string`, `int32`, `int64`, `float64`, `decimal(p,s)`, `date`, `timestamp`, `timestamp_utc` ou `bool` |
| `formato` | para `date`, `timestamp` e `timestamp_utc` | formato de leitura ([datas](#datas-e-formatos)) |
| `sentinelas` | não | valores que viram nulo |
| `limpeza` | não | `aparar` ou `digitos`, só para `string` ([limpeza de texto](#limpeza-de-texto)) |
| `tamanho` | não | com `digitos`, comprimento do resultado (zeros à esquerda; mais dígitos é falha) |
| `verdadeiro`, `falso` | para `bool` | domínios do booleano |
| `formato` (lista) | não | `["dmy_mmm4", "dmy_mmm2"]`: os formatos são tentados em ordem ([mais de um formato](#mais-de-um-formato-na-mesma-coluna)) |
| `pivo_ano` | com `dmy2`, `ddmmaa`, `dmmaa`, `aammdd`, `aamm` ou `sas2` | 1 a 99: o ano de dois dígitos abaixo dele é `20aa`, o resto `19aa` ([ano de dois dígitos](#ano-de-dois-dígitos-pivo_ano)) |
| `data_minima`, `data_maxima` | não | faixa plausível (`AAAA-MM-DD`; `data_maxima` aceita `"geracao"`) em `date`, `timestamp` e `timestamp_utc`; entram no `contract.sha256` ([faixa plausível](#critério-de-datas-e-faixa-plausível-data_minima-e-data_maxima)) |
| `separador_decimal` | para número não inteiro | `","`, `"."` ou `"ambos"` |
| `separador_milhar` | não | `"espaco"`, em coluna numérica: `2 154,00` ([formatos numéricos](#decimal-ou-float)) |
| `max_invalid_frac` | não | padrão `0.001` (também no `[dataset]`; `1.0` nunca recusa o arquivo) |
| `descricao` | sim | o que a coluna é |
| `unidade` | não | unidade de medida ou moeda |
| `chave_cruzamento` | não | `true` se a coluna serve para cruzar com outros datasets |
| `dominio` | não | `<dataset>/<tabela>` da tabela de domínio; só documentação, fora do `contract.sha256` ([domínios como dado](#domínios-como-dado)) |
| `dominio_posicao`, `dominio_tamanho` | não | com `dominio`, posição inicial (base 1) e tamanho da fatia do código; fora do `contract.sha256` |
| `dominios_agrupamento` | não | lista de `<dataset>/<tabela>` de tabelas de agrupamento; fora do `contract.sha256` |
| `dominios_por_epoca` | não | lista de `{dominio, desde, ate}`: a tabela de cada período, no lugar de `dominio`; fora do `contract.sha256` |
| `derivada`, `derivada_de` | não | `derivada = true` exige `derivada_de` (campos/colunas de origem); só documentação, fora do `contract.sha256` ([colunas derivadas](#colunas-derivadas)) |
| `anos` | não | `[primeiro, ultimo]`: a entrada vira uma [série anual](#serie-anual), uma coluna por ano; exige o marcador `{ano}` em `nome` e em cada `nome_na_fonte` |

**Casamento do cabeçalho.** O cabeçalho da fonte casa, ignorando caixa, acento e pontuação, com `nome_na_fonte` ou com o nome da própria coluna. O nome da coluna é sinônimo **só dela**, e um `nome_na_fonte` declarado por outra coluna tem **prioridade** sobre ele: com `cnpj` e `cnpj_basico` (`nome_na_fonte = ["CNPJ"]`) no mesmo contrato, o cabeçalho `CNPJ` vai para `cnpj_basico`, e `cnpj` só recebe o seu `nome_na_fonte` (por exemplo `CNPJ_FUNDO`). É erro de definição duas colunas declararem o mesmo `nome_na_fonte`, ou terem nomes que só diferem em pontuação (`ano_mes` e `anomes`).

Nomes de colunas do contrato são únicos e seguem a regra de nomes acima. O mesmo contrato alimenta a tabela `Variáveis` e o `schema.json` da [documentação dos dados](documentacao-dados.md).

**Colunas ausentes na era do arquivo.** Uma coluna declarada no contrato que não existe no cabeçalho de um arquivo bruto (por exemplo, um campo introduzido apenas em anos posteriores) **não** é gravada como coluna inteira de nulos naquele Parquet: ela é omitida do arquivo e registrada no rodapé em `quantilica.missing_columns`. Assim os rodapés permanecem enxutos em contratos largos, a evolução de esquema por período no perfil diferencia coluna inexistente de coluna toda nula, e leitores que unem arquivos por nome (`union_by_name` no DuckDB, `scan_dataset` no Polars) recompõem a união com o tipo do contrato.

<a id="serie-anual"></a>
**Série anual.** Quando a fonte publica uma coluna por ano (`ANO 2025`, `ANO 2026`...), o contrato declara a série inteira em uma entrada, em vez de uma entrada por ano:

```toml
[[coluna]]
nome = "valor_ano_{ano}"
nome_na_fonte = ["ANO {ano}"]
anos = [2000, 2099]
tipo = "float64"
separador_decimal = ","
descricao = "Valor da linha em {ano}, na unidade da coluna unidade."
```

- O marcador `{ano}` aparece exatamente uma vez em `nome` e em cada `nome_na_fonte`, e pode aparecer em `descricao`. As demais chaves valem para todas as colunas da série.
- Uma coluna da fonte pertence à série quando o cabeçalho, com o casamento de sempre (sem caixa, acento, espaço nem pontuação), é o modelo com quatro dígitos no lugar do marcador. `ANO 20266` não casa e segue a regra de `colunas_extras`.
- `anos[0]` é o primeiro ano esperado e `anos[1]` é um teto de guarda (recomendado `2099`). Um ano que casa o modelo mas está fora de `anos` é **erro em qualquer política de `colunas_extras`**.
- Cada ano presente vira uma coluna, igual à que seria declarada à mão, **na posição da entrada no contrato e em ordem crescente de ano**.
- Em `quantilica.missing_columns` entram os anos de `anos[0]` até o maior ano que o arquivo trouxe e que não vieram. Um arquivo sem nenhuma coluna da série não lista ano algum.
- O `quantilica.contract.sha256` é o da definição (o modelo e `anos`): não muda quando a fonte publica um ano novo, então a chegada do ano não reconverte os arquivos antigos.
- Duas séries do mesmo contrato não podem ter o mesmo modelo, e nenhuma coluna comum pode ter nome que a série também produziria.
- Só ano de quatro dígitos. Não há série mensal nem trimestral.

O coletor que lê `contract.fields` por conta própria recebe o modelo, não as colunas: resolva o contrato contra o cabeçalho (`contract.resolve(colunas)`) antes. Um contrato com `anos` exige `quantilica-analytics` e `quantilica-core` com suporte à série; em versão anterior a leitura falha com `chaves desconhecidas ['anos']`.

#### `schema_version` e `contract_version`

- **`schema_version`** é a versão desta norma de colunas. O valor `2` é o Parquet tipado e conformado. Vai no `_dataset.json` ([seção 4](#4-descritor-_datasetjson)) e no rodapé de cada arquivo (`quantilica.schema_version`). A chave é opcional: dataset gravado antes da norma não a traz, e a leitura continua válida.
- **`contract_version`** é a versão do contrato de colunas daquele dataset, já gravada como `quantilica.contract.version` ([seção 3](#3-metadados-obrigatórios-do-parquet)). Sobe a cada alteração de nome, tipo ou domínio de uma coluna. Arquivos do mesmo dataset com `contract_version` diferentes indicam reconstrução incompleta.

#### Opções do Parquet

Uma única função de opções no motor de escrita define como todo Parquet do lake é gravado, nos dois motores:

- **Compressão** `zstd`, com **nível explícito** (o nível é fixado por benchmark e registrado na função; não se usa o padrão implícito do motor).
- **Estatísticas** de coluna ligadas (base do *predicate pushdown*).
- **Dicionário** ligado, o que torna dispensável um tipo `dictionary` para colunas de baixa cardinalidade.
- **Row group** explícito de **122.880 linhas**, salvo benchmark em contrário.
- **`string`** (UTF-8), não `large_string`, para todo texto.

#### Regra de migração das colunas

Renomear ou retipar colunas muda o schema físico dos arquivos. Por isso:

- A mudança exige a **reconstrução da fonte** a partir do bruto ([seção 10](#10-trocar-o-layout-do-conversor-ou-renomear-datasets)), nunca `--force` por cima do lake existente. Reconverter por cima mistura, por `union_by_name`, colunas de nome antigo e novo no mesmo dataset, cada uma com nulos onde a outra tem valor.
- Cada fonte é reconstruída **junto com** a adaptação dos consumidores (publicações, marts, documentação, catálogo). Não há dois layouts em paralelo no mesmo lake.
- A documentação do dataset registra, na seção "No lake", os nomes antigos e novos e a data da reconstrução.

---

---

## 10. Trocar o layout do conversor ou renomear datasets

A conversão incremental nunca remove Parquet antigo: o que ela grava soma-se ao que já está no lake. Por isso uma mudança que altera o nome ou o lugar dos arquivos do lake deixa o dataset misto se for aplicada por cima do que existe. Entram nesse caso:

- mudança das chaves de partição ou do `file_key` do Parquet (o `file_key` vem do nome do arquivo bruto, então renomear o bruto, como em [Mudar o esquema de nomes do bruto](cli-fetchers.md#16-mudar-o-esquema-de-nomes-do-bruto), troca o nome de todos os Parquets da fonte);
- mudança do `dataset_id` de um dataset, conforme [Identificadores de dataset](identificadores.md#8-mudar-um-nome-existente).

Regras:

- **Reconstrução da fonte.** O lake da fonte é reconstruído por inteiro, a partir do bruto, em vez de convertido por cima. Os Parquets do layout antigo saem como obsoletos, e o descarte exige confirmação explícita, porque numa troca de layout a quase totalidade dos arquivos antigos é obsoleta.
- **Dataset que o conversor deixou de declarar.** Seu `_dataset.json` e a pasta saem do lake junto com os Parquets. Só os datasets da própria fonte são tocados: o que está em `datasets()` do conversor fica.
- **O conversor lê os nomes novos antes da reconstrução.** O `lake.py` do fetcher reconhece os nomes novos do bruto (padrões de período no nome do arquivo, resolução do dataset pela pasta, valores de partição que derivam do nome) na mesma versão que publica a regra de renomeação; sem isso a reconstrução converte o bruto renomeado com o código antigo e traz de volta os ids antigos e períodos duplicados.
- **Conferência.** Depois da reconstrução, `check_declared_outputs` ([Identificadores de dataset](identificadores.md#7-verificação)) não pode apontar dataset gravado e não declarado nem o contrário.
