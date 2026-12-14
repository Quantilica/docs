---
title: Variáveis de ambiente
description: "Variáveis de ambiente do quantilica-core, da CLI, do motor do lake e de alguns coletores, com padrão, quem as lê e exemplo de uso."
---

# Variáveis de ambiente

Nenhuma variável é obrigatória: sem elas valem os padrões abaixo. Quando existe uma opção de linha de comando equivalente (`--workers`, `--lake`, `--scratch`...), a opção vale mais que a variável, e a variável vale mais que o padrão.

As variáveis são lidas no ambiente do processo. Defina-as com `export` no shell ou na frente do comando:

```bash
export QUANTILICA_LAKE_DIR=~/dados/lake
QUANTILICA_SYNC_WORKERS=2 quantilica comex sync trade-exp -o ~/dados/bruto/comex
```

As opções dos comandos estão em [Referência da CLI](cli.md). Os padrões de pasta (`/data/<fonte>` para o bruto, a pasta do lake) são os da norma de [Padronização de Lake Hive](../normas/lake.md).

## Onde ficam os dados

O lake é resolvido em ordem: `QUANTILICA_LAKE_DIR`; senão `$QUANTILICA_DATA_DIR/lake`; senão `$XDG_DATA_HOME/quantilica/lake`; senão `~/.local/share/quantilica/lake`. Variável vazia vale como ausente.

| Variável | Padrão | Quem lê | O que faz |
|---|---|---|---|
| `QUANTILICA_LAKE_DIR` | `$QUANTILICA_DATA_DIR/lake` | `quantilica-core`; é o padrão de `--lake` nos comandos `convert` e `pipeline` de todo coletor | Raiz do lake Hive: `<raiz>/<fonte>/<dataset>/...` |
| `QUANTILICA_DATA_DIR` | sem valor | `quantilica-core` | Pasta de dados do usuário; o lake fica em `<pasta>/lake` quando `QUANTILICA_LAKE_DIR` não está definida |
| `XDG_DATA_HOME` | `~/.local/share` | `quantilica-core` | Variável padrão do XDG: a base do caminho `quantilica/lake` quando nenhuma das duas acima existe |

```bash
# o lake num disco de dados, para todos os coletores desta sessão
export QUANTILICA_LAKE_DIR=/dados/lake
quantilica pdet convert -i /dados/bruto/pdet        # grava em /dados/lake/pdet/...
```

O padrão de `-o/--output` do `sync` (a pasta do bruto) não vem de variável: é `/data/<fonte>`, a convenção de montagem da norma de [CLI dos coletores](../normas/cli-fetchers/plugin.md).

## Conversão e construção do lake

Valem para `convert`, `pipeline`, `lake build` e para quem usa o `quantilica-analytics` diretamente. O `lake build` define estas variáveis por conta própria nos processos de cada tarefa, a partir de `--scratch`, `--memory`, `--threads` e `--if-converter-older`.

| Variável | Padrão | Quem lê | O que faz |
|---|---|---|---|
| `QUANTILICA_LAKE_SCRATCH` | temporário do sistema (`TMPDIR`) ou a pasta de staging do dataset | `quantilica-analytics`, `quantilica-cli`, coletores | Pasta de trabalho da conversão: extração de ZIP e 7z, temporário do DuckDB, derramamento do Polars (`POLARS_TEMP_DIR`) e a visão temporária das versões vigentes. Use um disco rápido; para a visão por links, no mesmo volume do bruto e fora da pasta dele. Equivale a `lake build --scratch` |
| `QUANTILICA_DUCKDB_MEMORY` | sem valor (padrão do DuckDB) | `quantilica-analytics`, `quantilica-sql` | Limite de memória de cada conexão DuckDB: número com unidade (`64GB`, `512MiB`, `80%`). Valor inválido é erro. Equivale a `lake build --memory` |
| `QUANTILICA_DUCKDB_THREADS` | sem valor (padrão do DuckDB) | `quantilica-analytics`, `quantilica-sql` | Número de threads de cada conexão DuckDB (inteiro maior ou igual a 1). Equivale a `lake build --threads` |
| `QUANTILICA_IF_CONVERTER_OLDER` | desligada | `quantilica-analytics`, `quantilica-cli` | Com `1`, `true`, `yes` ou `on`, reconverte só o que foi gravado por uma revisão anterior do conversor. Equivale a `--if-converter-older` |
| `QUANTILICA_LAKE_REHASH` | desligada | `quantilica-core` | Com qualquer valor que não seja vazio, `0`, `false`, `no` ou `off`, recalcula o SHA-256 de cada arquivo bruto em vez de confiar no manifesto lateral (`.manifest.json`) |

```bash
# conversão com teto de memória e temporários num disco rápido
QUANTILICA_DUCKDB_MEMORY=16GB QUANTILICA_DUCKDB_THREADS=4 \
QUANTILICA_LAKE_SCRATCH=/rapido/tmp \
  quantilica pdet convert -i /dados/bruto/pdet
```

## Downloads

Estas variáveis configuram o cliente HTTP padrão (`default_client()`), usado pelos coletores no `sync` e no `check`. Um coletor com cliente próprio pode ter outros padrões; a página dele diz.

| Variável | Padrão | Quem lê | O que faz |
|---|---|---|---|
| `QUANTILICA_SYNC_WORKERS` | `4` | `quantilica-cli` | Downloads em paralelo do `sync` e do `pipeline`. A opção `--workers` vale mais |
| `QUANTILICA_HTTP_ATTEMPTS` | `5` | `quantilica-cli` | Tentativas por requisição (inteiro) |
| `QUANTILICA_HTTP_TIMEOUT` | `180.0` | `quantilica-cli` | Tempo limite de cada requisição, em segundos |
| `QUANTILICA_HTTP_RETRY_DELAY` | `2.0` | `quantilica-cli` | Espera inicial entre tentativas, em segundos; cresce a cada falha (recuo exponencial) |
| `QUANTILICA_HTTP_MAX_RESUMES` | `1000` | `quantilica-cli` | Teto de retomadas, com progresso, de um download interrompido. Vazia vale como ausente |
| `QUANTILICA_SSL_VERIFY` | verificação ligada | `quantilica-core` | `0`, `false`, `no`, `off`, `disable` ou `disabled` desligam a verificação do certificado TLS (o log avisa); `1`, `true`, `yes`, `on`, `enable` ou `enabled` a mantêm; um caminho existente é usado como pacote de autoridades certificadoras |
| `QUANTILICA_CA_BUNDLE` | sem valor | `quantilica-core` | Caminho de um arquivo ou pasta de autoridades certificadoras; se existir, vale mais que `QUANTILICA_SSL_VERIFY` |
| `QUANTILICA_TMP_MAX_AGE_HOURS` | `48` | `quantilica-core` | Idade, em horas, a partir da qual um `.tmp` órfão de download interrompido, ao lado do arquivo de destino, é apagado antes de um novo download. Zero ou negativo desliga a limpeza; valores abaixo de `6` e valores inválidos voltam ao padrão, com aviso |

```bash
# fonte lenta e instável: mais tentativas e prazo maior por requisição
QUANTILICA_HTTP_ATTEMPTS=8 QUANTILICA_HTTP_TIMEOUT=300 quantilica datasus sync
```

!!! warning "Desligar a verificação TLS é decisão sua, caso a caso"
    Alguns servidores públicos entregam a cadeia de certificados incompleta. Prefira `QUANTILICA_CA_BUNDLE` com o certificado intermediário a `QUANTILICA_SSL_VERIFY=0`, e nunca deixe a verificação desligada como padrão do seu ambiente.

## Instalação de coletores

| Variável | Padrão | Quem lê | O que faz |
|---|---|---|---|
| `QUANTILICA_INDEX_URL` | `https://index.quantilica.com/simple/` | `quantilica-cli` | URL base do índice de pacotes de onde `quantilica install` baixa os coletores. A URL do registro público (`registry.json`) é derivada dela |
| `QUANTILICA_CONFIG_DIR` | `~/.config/quantilica` | `quantilica-cli` | Pasta do arquivo `state.toml`, em que a CLI registra as fontes instaladas (`quantilica doctor` o lê). Útil para isolar um ambiente de testes |

```bash
# um estado limpo, sem tocar nas fontes que você já instalou
QUANTILICA_CONFIG_DIR=$(mktemp -d) quantilica doctor
```

## Carga em PostgreSQL

Para o [`quantilica-sql`](../fundacoes/quantilica-sql.md) e os pipelines do [`quantilica-pipelines`](../fundacoes/quantilica-pipelines.md).

| Variável | Padrão | O que faz |
|---|---|---|
| `DATABASE_URL` | `postgresql://postgres@localhost:5432/dados` | String de conexão do PostgreSQL de destino |
| `QUANTILICA_STORAGE_ROOT` | `./data` | Raiz dos dados baixados |
| `QUANTILICA_STAGING_DIR` | temporário do sistema | Pasta de staging de arquivos grandes |
| `QUANTILICA_ANALYTICS_SCHEMA` | `analytics` | Schema de destino dos pipelines analíticos (a opção `--target-schema` do `run` vale mais) |

O `quantilica-sql` também lê `QUANTILICA_LAKE_DIR`, mas, sem ela, usa `lake` ao lado de `QUANTILICA_STORAGE_ROOT` (o pai dessa pasta mais `/lake`), e não `QUANTILICA_DATA_DIR`. Use sempre uma senha de ambiente, nunca uma senha escrita no comando:

```bash
export DATABASE_URL='postgresql://<usuario>:<senha>@localhost:5432/dados'
```

## Variáveis de um coletor

Poucos coletores têm variáveis próprias. As que são de uso do usuário:

| Coletor | Variável | Padrão | O que faz |
|---|---|---|---|
| [`capes`](../fontes/educacao/capes-fetcher.md) | `CAPES_ADDRESS_FAMILY` | `ipv4` | Família de endereços das conexões: `ipv4`, `ipv6` ou `auto` (o sistema escolhe). O servidor da CAPES responde bem mais devagar por IPv6 |
| [`datasus`](../fontes/saude/datasus-fetcher.md) | `DATASUS_DECODE_WORKERS` | metade dos núcleos, no máximo 4 | Quantos arquivos o `convert` decodifica em paralelo; `1` volta ao modo serial |
| `datasus` | `DATASUS_DECODE_MEMORY_MB` | automático | Teto, em MB, da soma das estimativas de memória dos arquivos em decodificação; sem valor ou `0`, vale o automático |
| `datasus` | `DATASUS_DECODE_MARGIN_MB` | `3072` | Folga de memória, em MB, que deve sobrar antes de admitir mais um arquivo; valor negativo desliga a checagem |
| [`ipeadata`](../fontes/ipea/ipeadata-fetcher.md) | `IPEADATA_FETCHER_ALLOW_PRUNE` | desligada | Com `1`, libera o descarte, no `convert`, de séries que o bruto visível não tem mais. Sem ele, se faltam mais séries do que o maior entre 25 e 2% das conhecidas (uma visão parcial do bruto), o `convert` converte o que pode, não descarta nada e termina com um erro explicativo |
| [`rfb-cnpj`](../fontes/empresas/rfb-cnpj-fetcher.md) | `RFB_CNPJ_FETCHER_REHASH` | desligada | Com qualquer valor não vazio, recalcula o SHA-256 dos ZIPs em vez de confiar no manifesto lateral |
| [`sigtap`](../fontes/saude/sigtap-fetcher.md) | `SIGTAP_LAKE_PRUNE` | desligada | Com `1`, o `convert` remove do lake a competência ou o ano cujo ZIP de origem não está mais no bruto; sem isso, o que está sem ZIP é mantido, com aviso |
| [`pgfn`](../fontes/tesouro/pgfn-fetcher.md) e [`bcb-microdados`](../fontes/bcb/bcb-microdados-fetcher.md) | `PGFN_DISCOVER`, `BCB_DISCOVER` | `1` | Com `0`, `false` ou `no`, desligam a descoberta de arquivos na listagem da fonte (uso em testes offline); no `bcb-microdados`, os grupos que só existem por descoberta ficam sem catálogo |
| [`siconfi`](../fontes/tesouro/siconfi-fetcher.md) | `SICONFI_API_URL` | a API do Tesouro Nacional | Troca o endereço base da API (uso em testes) |
| [`inep`](../fontes/educacao/inep-fetcher.md) e [`transparencia-sp`](../fontes/governo/transparencia-sp-fetcher.md) | `QUANTILICA_7Z` | procura `7z`, `7z.exe` e `7zz` no `PATH` | Caminho do executável do 7-Zip, para ler arquivos `.7z` e `.rar` |

## Saiba mais

- [Referência da CLI](cli.md): opções que têm variável equivalente.
- [Padronização de Lake Hive](../normas/lake.md): como a pasta do lake é resolvida.
- [`quantilica-core`](../fundacoes/quantilica-core.md) e [`quantilica-cli`](../fundacoes/quantilica-cli.md): onde as variáveis são lidas.
