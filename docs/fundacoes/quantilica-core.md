---
title: quantilica-core
description: Fundação domain-neutral de I/O para todos os coletores e pipelines Quantilica.
---

# `quantilica-core`

Biblioteca de utilitários **domain-neutral** que serve como base para todos os coletores e pipelines Quantilica. Centraliza rede resiliente, armazenamento atômico, proveniência criptográfica e logging estruturado — permitindo que cada pacote de domínio foque exclusivamente na lógica da sua fonte.

> **A regra de ouro é a neutralidade de domínio.** O `quantilica-core` não sabe o que é SIDRA, DATASUS ou Tesouro Nacional. Ele lida exclusivamente com abstrações técnicas (HTTP, FTP, storage, manifestos, contrato do lake, logging).

## Instalação

```bash
uv add quantilica-core
```

## Anatomia de um download Quantilica

Os três blocos de construção que todo coletor do ecossistema usa:

```python
from quantilica.core.http import HttpClient
from quantilica.core.storage import LocalStorage
from quantilica.core.manifests import DownloadManifest, write_manifest_sidecar

# 1. HTTP resiliente — retry com backoff exponencial
client = HttpClient(attempts=3)
response = client.get("https://servicodados.ibge.gov.br/api/v3/agregados/1705/metadados")

# 2. Storage atômico — escrita sem deixar arquivo corrompido em caso de falha
storage = LocalStorage("dados/raw")
stat = storage.write_bytes("sidra/agregado-1705.json", response.content)

# 3. Manifesto SHA-256 — proveniência criptográfica do artefato
manifest = DownloadManifest.from_file(
    source_id="ibge",
    dataset_id="sidra-1705",
    url="https://servicodados.ibge.gov.br/...",
    file_path=stat.path,
    producer="ibge-sidra-fetcher",
)
write_manifest_sidecar(stat.path, manifest)
```

Resultado em disco:

```
dados/raw/sidra/
├── agregado-1705.json
└── agregado-1705.json.manifest.json    ← schema v2: SHA-256, URL, timestamp, producer, source_meta
```

## Módulos

Todos vivem em `quantilica.core.<módulo>`. A tabela lista a API pública de cada um; a assinatura completa está nas docstrings e no [repositório](https://github.com/Quantilica/quantilica-core).

| Módulo | O que faz |
|---|---|
| `http` | `HttpClient` e `AsyncHttpClient`: retentativas com backoff exponencial e jitter, retomada de download por `Range` (com `If-Range`, para nunca colar duas versões do arquivo), `download_with_manifest` (grava o arquivo, confere o tamanho e escreve o manifesto), política por host (`HostPolicy`), `head_or_get`, `is_remote_more_recent` e `remote_zip_members` |
| `ratelimit` | As peças por trás da `HostPolicy`: `TokenBucket` (espaçamento e rajada), `HostGuard` (penalidade de `429` por host) e `CircuitBreaker` (`CircuitOpenError`), mais `looks_like_maintenance_html` para páginas de manutenção |
| `retry` | `retry_call`, `with_retry`, as versões assíncronas e `exponential_delay`, para falhas de rede e erros transientes |
| `ftp` | `FtpClient`, `MonitoredFTP`, `ftp_connect`, `parse_ftp_list_line` (listagens UNIX e IIS) e `download_with_manifest` para as fontes em FTP |
| `ckan` | `CkanClient` (`status`, `package_show`, `iter_packages`) e `pick_resources`, para portais CKAN v3 |
| `odata` | Paginação OData por faixa de chave, nunca por `$skip`: `iter_odata_key_pages`, `iter_odata_rows`, `http_odata_fetcher` e `ODataPaginationError` quando a fonte ignora o `$filter` |
| `storage` | `LocalStorage` (escrita atômica por chave), `BaseDataRepository`, `StampedDataRepository` e `ConventionalDataRepository` (layout `{dataset_id}/` e nomes com carimbo `@AAAAMMDD`), `stamp_filename`, `build_stamped_filename`, `format_partition_token` e `validate_payload_signature` |
| `files` | Escrita atômica (`write_bytes_atomic`, `write_stream_atomic`, `write_text_atomic`), `sha256_file` e `sha256_stream`, `decompress_archive`, `extracted_archive`, `check_payload` e `check_free_space` |
| `manifests` | `DownloadManifest` (schema v2, `MANIFEST_VERSION = 2`), `DatasetManifest`, `RunManifest`, `ExecutionManifest` e os helpers do sidecar `<arquivo>.manifest.json` (`write_manifest_sidecar`, `read_manifest_sidecar`, `manifest_sidecar_path`) |
| `sync` | Sincronização incremental: `FreshnessPolicy`, as sondas `HttpFreshnessProbe` e `FtpFreshnessProbe`, `should_skip` e `is_manifest_valid` |
| `regeneration` | Detecta a fonte que regravou o arquivo sem mudar o dado (coluna com a hora de geração, `ETag` novo): `RegenerationRule`, `detect_regeneration` e `normalized_content_sha256` comparam o hash do conteúdo normalizado, guardado no manifesto (`content_sha256` e `normalizer`) |
| `lake` | Contrato do lake Hive: `lake_root`, `file_key`, `partition_dir`, `DatasetDescriptor` (`_dataset.json`), `LakeConverter` (o conversor que o coletor registra), `select_current` (a versão vigente de cada arquivo bruto), `materialize_view` e `dataset_lock` |
| `lake_profile` | Perfil de colunas de um dataset do lake lido só dos rodapés Parquet (linhas e nulos por período e coluna): `profile_from_lake` e `derivar_eras`. Exige o extra `docs` (PyArrow) |
| `identifiers` | A gramática do identificador de dataset ([norma](../normas/identificadores.md)): `check_dataset_id`, `check_lake_linkage`, `check_declared_outputs`, `derive_alias` e `entry_id` |
| `ledger` | Regras puras, sem banco e sem I/O, para decidir qual é a versão vigente de cada arquivo bruto coletado (o *ledger* guarda uma linha por versão) e qual é a assinatura dessa lista: `select_current`, `source_plan`, `plan_signature` e as exclusões (`Exclusions`) |
| `registry` | Modelo do registro público de fetchers (`registry.json`): `FetcherInfo` (os fatos da fonte, declarados no pacote), `build_registry`, `resolve_alias` e `check_unique` |
| `renames` | Protocolo de renomeação do bruto quando um coletor muda o esquema de nomes: grupo de pontos de entrada `quantilica.renomeacoes` (uma função `renomear(caminho)` por coletor), `load_rule`, `resolve` e `rewrite_manifest` |
| `docs` | Verificação da documentação dos dados dos fetchers ([norma](../normas/documentacao-dados.md)): `check_fetcher_docs`, `assert_fetcher_docs`, `parse_dataset_page`, `update_ficha` e `write_schema`. Exige o extra `docs`; é o que o `quantilica docs` usa |
| `cache` | `FileCache`: cache de conteúdo em disco, com metadados e `is_fresh` |
| `config` | `EnvSettings` (variáveis de ambiente com prefixo: `get`, `get_bool`, `get_int`, `path`, `require`) e `load_dotenv` |
| `dates` | `utc_now`, `to_utc`, `isoformat_utc`, `parse_iso_datetime`, `expand_year_range` e `year_month_partition` |
| `logging` | `get_logger`, `configure_logging`, `configure_cli_logging`, `bind_context` e `log_step`: logging estruturado padronizado |
| `exceptions` | Hierarquia comum a partir de `QuantilicaError`: `ConfigError`, `FetchError` (com `CorruptPayloadError`, `CkanError` e `TooManyRedirects`), `ParseError`, `StorageError`, `MetadataError` e `ValidationError` |

Extras: `quantilica-core[docs]` traz `pyyaml` e `pyarrow` para os módulos `docs` e `lake_profile`. O núcleo depende só de `httpx2` e `tqdm`.

## Manifestos de proveniência (`manifests` — Schema v2)

O módulo `quantilica.core.manifests` define o contrato de proveniência criptográfica na versão `MANIFEST_VERSION = 2`:

- **`DownloadManifest`**: manifesto individual por arquivo baixado (`<arquivo>.manifest.json`). Registra a identidade do recurso (`source_id`, `dataset_id`, `resource_id`, `url`, `path`), integridade (`sha256`, `size_bytes`, `fetched_at`), autoria (`producer`, `producer_version`), `manifest_version = 2` e **5 grupos opcionais de enriquecimento**:
  - `source_meta` (`SourceMetadata`): `etag`, `last_modified`, `published_at`, `expected_cadence`
  - `fingerprint` (`ContentFingerprint`): `content_type`, `schema_hash`, `row_count`, `column_count`, `temporal_extent`, `geographic_extent`
  - `lineage` (`Lineage`): `derived_from`, `pipeline_id`
  - `quality` (`QualitySignals`): `validation_status`, `null_ratio`, `diff_from_previous`
  - `execution` (`ExecutionInfo`): `duration_ms`, `retry_count`, `environment`, `data_license`
- **Helpers de sidecar**: `write_manifest_sidecar(target, manifest)`, `read_manifest_sidecar(target)`, `manifest_sidecar_path(target)` e `is_manifest_valid(manifest_path)` (em `quantilica.core.sync`).
- **Lotes e execuções**: `DatasetManifest` (snapshot de múltiplos `DownloadManifest`) e `RunManifest` / `ExecutionManifest` (rastreamento de início, fim e status de uma execução).

Para a anatomia completa do `.manifest.json` v2, tabelas de campos e exemplos de leitura, enriquecimento e injeção em Parquet, veja [Proveniência & Manifestos](../conceitos/proveniencia.md).

## Por que isso importa

Sem `quantilica-core`, cada fetcher precisaria:

- Escrever seu próprio retry com backoff.
- Lidar com falhas parciais de download (arquivo truncado no disco).
- Inventar um formato de proveniência (e raramente fazer SHA-256).
- Decidir um padrão de logging que ninguém mais segue.

Com o core, esses são problemas resolvidos uma vez para sempre. O fetcher fica enxuto e foca no que é específico da fonte — parsear o XML do Siscomex, navegar o FTP do DATASUS, traduzir o JSON do IBGE.

## Princípios

1. **Neutralidade de domínio** — o core nunca sabe que existe IBGE, DATASUS, INMET.
2. **Leveza** — dependências mínimas no núcleo; integrações pesadas ficam em [`quantilica-analytics`](quantilica-analytics.md).
3. **Estabilidade** — testes automatizados para HTTP, storage, manifestos, FTP, retry e sync.
4. **DX** — APIs tipadas e tratamento de erro consistente em toda a organização.

Veja também os [Princípios de Design](../conceitos/principios.md) do ecossistema como um todo.

## Repositório

[github.com/Quantilica/quantilica-core](https://github.com/Quantilica/quantilica-core) — MIT.
