---
title: Configuração por variáveis de ambiente
description: Variáveis de ambiente do quantilica-sql e as QUANTILICA_* do core, do cli e do analytics (lake, HTTP, sincronização), e o legado dos config.ini.
---

# Configuração por variáveis de ambiente

As ferramentas do ecossistema não têm um arquivo de configuração global. O que se ajusta vem de **opções de linha de comando** e de **variáveis de ambiente**; quando os dois existem, a opção explícita vence a variável, e a variável vence o padrão do comando. Esta página lista as variáveis públicas, por pacote.

!!! warning "Os `config.ini` dos pacotes legados"

    Os pacotes `bcb-sgs-sql` e `sidra-sql`, hoje arquivados, guardavam a conexão com o banco num `config.ini` (em `~/.config/quantilica/<ferramenta>/` e na pasta de trabalho) e tinham um subcomando `config set|get|list`. O [quantilica-sql](../fundacoes/quantilica-sql.md#configuração), que os substitui, não usa `config.ini`: a configuração é a das variáveis abaixo.

---

## `quantilica-sql`: banco e armazenamento

| Variável | Padrão | Para quê |
|---|---|---|
| `DATABASE_URL` | `postgresql://postgres@localhost:5432/dados` | URL de conexão do PostgreSQL. A forma `postgresql+psycopg://` é aceita e normalizada. |
| `QUANTILICA_STORAGE_ROOT` | `./data` | Raiz dos dados brutos baixados pelos fetchers. |
| `QUANTILICA_LAKE_DIR` | `<pai de QUANTILICA_STORAGE_ROOT>/lake` (com o padrão `./data`, fica `./lake`; difere do padrão do core) | Raiz do lake de Parquet, para os comandos `quantilica sql lake`. |
| `QUANTILICA_STAGING_DIR` | diretório temporário do sistema | Staging de arquivos grandes durante a carga (`--staging-dir` na linha de comando). |
| `QUANTILICA_ANALYTICS_SCHEMA` | `analytics` | Schema de destino dos pipelines (`--target-schema` na linha de comando). |
| `POSTGRES_TABLESPACE_DADOS`, `POSTGRES_TABLESPACE_RFB` | `pg_default` | Tablespaces das tabelas de dados e das tabelas da Receita Federal. `quantilica sql tablespaces` lista as da instância. |

```bash
export DATABASE_URL='postgresql://<usuario>:<senha>@localhost:5432/dados'
export QUANTILICA_STORAGE_ROOT=/dados/bruto
quantilica sql load sidra --source-path "$QUANTILICA_STORAGE_ROOT/ibge-sidra" --all
```

---

## `quantilica-core`, `quantilica-cli` e `quantilica-analytics`: `QUANTILICA_*`

### Onde ficam os dados

| Variável | Padrão | Para quê |
|---|---|---|
| `QUANTILICA_LAKE_DIR` | `$QUANTILICA_DATA_DIR/lake` | Raiz do lake. É o destino padrão do `convert`, do `pipeline` e de `quantilica lake`. |
| `QUANTILICA_DATA_DIR` | `$XDG_DATA_HOME/quantilica` ou `~/.local/share/quantilica` | Base dos dados do usuário; o lake fica em `lake/` dentro dela. Ordem completa em [Padronização de Lake Hive](lake.md#raiz-do-lake). |
| `QUANTILICA_CONFIG_DIR` | `~/.config/quantilica` | Pasta do `state.toml`, o registro das fontes instaladas com `quantilica install`. |
| `QUANTILICA_INDEX_URL` | `https://index.quantilica.com/simple/` | Índice de onde `quantilica install` baixa os fetchers. |

Variável de diretório vazia vale como não definida.

### Download e rede

| Variável | Padrão | Para quê |
|---|---|---|
| `QUANTILICA_SYNC_WORKERS` | `4` | Downloads paralelos do `sync` (`--workers` na linha de comando vence a variável). |
| `QUANTILICA_HTTP_ATTEMPTS` | `5` | Tentativas por requisição do cliente padrão dos fetchers. |
| `QUANTILICA_HTTP_TIMEOUT` | `180` (segundos) | Tempo limite de cada requisição. |
| `QUANTILICA_HTTP_RETRY_DELAY` | `2.0` (segundos) | Espera-base entre tentativas, com recuo exponencial. Os três `QUANTILICA_HTTP_*` também limitam, por teto, a sonda de frescor do `sync` e do `check`. |
| `QUANTILICA_HTTP_MAX_RESUMES` | padrão do cliente | Teto de retomadas, com progresso, de um download interrompido. |
| `QUANTILICA_CA_BUNDLE` | — | Caminho de um pacote de autoridades certificadoras próprio, para fontes com cadeia de certificados incompleta. |
| `QUANTILICA_SSL_VERIFY` | verificação ligada | `0`, `false`, `no` ou `off` desliga a verificação TLS; um caminho vale como pacote de autoridades. Desligar é uma saída de emergência para um host com certificado quebrado, nunca um padrão. |

### Lake: conversão, auditoria e recursos

| Variável | Padrão | Para quê |
|---|---|---|
| `QUANTILICA_LAKE_SCRATCH` | temporário do sistema | Diretório de trabalho: extração de ZIP e 7z e temporários do DuckDB e do Polars. Aponte para um SSD com espaço (`--scratch` no `lake build`). |
| `QUANTILICA_DUCKDB_MEMORY` | padrão do DuckDB | Limite de memória do DuckDB, com unidade (`8GB`, `512MiB`, `80%`). Valor inválido é erro, não é ignorado. |
| `QUANTILICA_DUCKDB_THREADS` | padrão do DuckDB | Threads do DuckDB (inteiro, 1 ou mais). |
| `QUANTILICA_IF_CONVERTER_OLDER` | desligado | Valor verdadeiro: o `convert` reconverte só os arquivos gravados por uma revisão anterior do conversor (`--if-converter-older`). |
| `QUANTILICA_LAKE_REHASH` | desligado | Valor verdadeiro (qualquer um que não seja vazio, `0`, `false`, `no` ou `off`): recalcula o SHA-256 do bruto em vez de confiar no manifesto ao lado. |
| `QUANTILICA_TMP_MAX_AGE_HOURS` | `48` | Idade mínima, em horas, para limpar um `.tmp` órfão de uma escrita interrompida. Aceita 6 ou mais; zero ou negativo desliga a limpeza. |

---

## Veja também

- [quantilica-sql](../fundacoes/quantilica-sql.md#configuração): a configuração do motor SQL em contexto.
- [Padronização de Lake Hive](lake.md): a raiz do lake, o layout e a escrita atômica.
- [Montar o lake numa máquina nova](../guias/lake-maquina-nova.md): `--workers`, `--memory` e `--scratch` na prática.
- [Convenções de Armazenamento](../conceitos/storage.md): onde os fetchers salvam os dados brutos.
- [bcb-sgs-sql](../fontes/bcb/bcb-sgs-sql.md) e [sidra-sql](../fontes/ibge/sidra-sql.md): páginas históricas dos pacotes legados.
