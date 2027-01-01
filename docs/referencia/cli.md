---
title: Referência da CLI quantilica
description: "Todos os comandos da CLI quantilica: instalação de fontes, sync, check, convert e pipeline, lake, manifests, docs e registry, com opções e códigos de saída."
---

# Referência da CLI `quantilica`

Esta página lista cada comando da CLI `quantilica` com as opções, os valores padrão e os códigos de saída. O texto vem do `--help` da versão `0.35.0` do `quantilica-cli`; o `quantilica <comando> --help` da sua instalação é a fonte definitiva. Para um tour de uso, veja [`quantilica-cli`](../fundacoes/quantilica-cli.md); para as variáveis de ambiente que alguns comandos leem, [Variáveis de ambiente](variaveis-de-ambiente.md).

```bash
uv tool install quantilica-cli
quantilica --version        # ou -V
quantilica --help
```

```text
 Usage: quantilica [OPTIONS] COMMAND [ARGS]...

╭─ Commands ───────────────────────────────────────────────────────────────────────╮
│ install       Instala uma fonte de dados (fetcher) sob demanda.                  │
│ uninstall     Desinstala uma fonte de dados (fetcher).                           │
│ doctor        Verifica inconsistências entre o estado registrado e os plugins    │
│               instalados.                                                        │
│ health        Verifica a disponibilidade das fontes de dados (sondas HTTP leves).│
│ list-sources  Lista as fontes de dados instaladas ou disponíveis no repositório. │
│ docs          Documentação dos dados dos fetchers: verificar, gerar esquemas e   │
│               fichas.                                                            │
│ lake          Montar e auditar o lake: bruto local → select → build → audit.     │
│ manifests     Inspecionar manifestos de download (*.manifest.json) localmente.   │
│ registry      Registro dos fetchers instalados (ids, apelidos, fatos da fonte).  │
│ sources       Gerenciar e instalar fontes de dados (fetchers) sob demanda.       │
│ inpe          Coletor e conversor Lake Hive dos focos de queimadas do INPE ...   │
╰──────────────────────────────────────────────────────────────────────────────────╯
```

A última linha é um coletor instalado: cada fonte instalada vira um subcomando na raiz (`quantilica <fonte>`). A CLI também traz `--install-completion` e `--show-completion`, os de completar comandos no shell que o Typer oferece.

## Grupos de comandos

| Comando | Para quê | Seção |
|---|---|---|
| `install`, `uninstall`, `list-sources`, `doctor`, `sources` | Instalar e conferir os coletores | [Gerenciar fontes](#gerenciar-fontes) |
| `<fonte> list`, `check`, `sync`, `convert`, `pipeline` (e `archive`, `backfill`) | Coletar e converter uma fonte | [Comandos de um coletor](#comandos-de-um-coletor) |
| `health` | Sondar se as fontes oficiais respondem | [`health`](#health) |
| `manifests list`, `show`, `status` | Inspecionar os manifestos de download | [`manifests`](#manifests) |
| `lake select`, `build`, `audit` | Montar e auditar o lake | [`lake`](#lake) |
| `docs check`, `schema`, `update` | Documentação dos dados de um coletor | [`docs`](#docs) |
| `registry export` | Exportar o registro dos coletores instalados | [`registry export`](#registry-export) |

## Códigos de saída

Os códigos seguem a convenção do Typer e são os mesmos em todos os comandos que usam o código:

| Código | Significado |
|---|---|
| `0` | Sucesso |
| `1` | Falha: argumento ou grupo inválido, catálogo vazio, erro de conversão, achados na auditoria, nada baixou |
| `2` | Uso incorreto da linha de comando (argumento obrigatório ausente, opção inexistente); no `manifests show`, manifesto não encontrado |
| `3` | `sync` e `pipeline`: download parcial. Parte dos arquivos baixou e parte falhou; o que baixou está íntegro em disco |
| `130` | Interrompido (`Ctrl+C`); o `lake build` retoma de onde parou ao rodar de novo |

## Gerenciar fontes

Os coletores não vêm com a CLI: são instalados sob demanda, a partir do índice de pacotes da Quantilica. `<fonte>` é o id do coletor no [registro público](https://index.quantilica.com/registry.json) (`comex`, `ibge-sidra`, `pdet`...) ou um apelido (`sidra`, `td`).

### `install`

```bash
quantilica install pdet
quantilica install pdet --extra analysis     # habilita convert e pipeline
```

| Opção | Padrão | Descrição |
|---|---|---|
| `SOURCE` | obrigatório | Fonte a instalar |
| `--extra`, `-e` | nenhum | Extra do pacote a instalar junto (`analysis`, para `convert` e `pipeline`); repetível, aceita lista separada por vírgula. Vale também para uma fonte já instalada |
| `--no-exec` | desligada | Não re-executa a CLI depois de instalar (por padrão ela recarrega para enxergar os plugins novos) |
| `--refresh` | desligada | Baixa de novo o registro público, ignorando o cache de 24 h |

Sai com `1` se não houver permissão de escrita no ambiente Python ou se a instalação falhar. Fonte já instalada, sem `--extra` novo, só avisa e sai com `0`.

### `uninstall`

```bash
quantilica uninstall pdet
```

Recebe `SOURCE` e `--refresh` (os mesmos de `install`). Sai com `1` se a desinstalação falhar.

### `list-sources`

```bash
quantilica list-sources            # fontes instaladas
quantilica list-sources --remote   # todas as fontes conhecidas
```

```text
                                  Fontes instaladas
┏━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Comando         ┃ Descrição                                                   ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ quantilica inpe │ Coletor e conversor Lake Hive dos focos de queimadas do ... │
└─────────────────┴─────────────────────────────────────────────────────────────┘
```

Com `--remote`, a tabela lista fonte, pacote e se está instalada. Se o índice não responder, a CLI usa o cache do registro e os coletores instalados, e diz isso.

### `doctor`

```bash
quantilica doctor
```

Confere se as fontes registradas em `state.toml` estão instaladas, reinstala as que sumiram (ambiente recriado) e informa, por fonte, se há conversor do lake:

```text
✓ Todas as fontes registradas estão instaladas e ativas.

Lake (conversor quantilica.lake):
 - inpe: ✓ lake: sim
```

Aceita `--refresh`. Sai sempre com `0`; leia a saída para saber se algo falhou.

### `sources`

`quantilica sources install`, `sources uninstall` e `sources doctor` são os mesmos comandos acima, dentro do subgrupo `sources`.

## Comandos de um coletor

Todo coletor montado pelo `FetcherApp` oferece o mesmo conjunto, com as mesmas opções (a norma está em [Padronização de CLI para Fetchers](../normas/cli-fetchers.md)). Os exemplos desta seção usam o coletor `inpe`; troque pelo seu.

```bash
quantilica inpe --help
```

```text
 Coletor e conversor Lake Hive dos focos de queimadas do INPE (Programa Queimadas)

 Commands: sync, check, list, convert, pipeline
```

| Comando | O que faz |
|---|---|
| `list` | Lista o catálogo: cada grupo com as entradas que o `sync` baixaria |
| `check` | Compara o remoto com o local sem baixar e grava um plano |
| `sync` | Baixa os grupos pedidos (sem argumento, todos), pulando o que está em dia |
| `convert` | Converte o bruto para o lake Hive (exige o extra `analysis`) |
| `pipeline` | `sync` e `convert` em sequência (também exige o extra `analysis`) |
| `archive`, `backfill` | Só nos coletores que os registram (`archive` move versões antigas; `backfill` faz carga histórica com checkpoint) |

`ibge-sidra` e `bcb-sgs` têm, além disso, comandos próprios (`quantilica ibge-sidra info 1737`, `quantilica bcb-sgs series sync 432`); vale o `--help` deles. Cada coletor também instala um executável com o próprio nome (`inpe-fetcher`) que aceita os mesmos comandos, sem passar pelo `quantilica`.

### `list`

```bash
quantilica inpe list
```

Opção: `--verbose`. Imprime uma tabela por grupo (`ID`, `Partição`, `Extensão`, `URL`) e o total de entradas.

### `sync`

```bash
quantilica comex sync trade-exp -o /dados/bruto/comex
quantilica comex sync --dry-run
```

| Opção | Padrão | Descrição |
|---|---|---|
| `GRUPOS...` | todos | Grupos (ou apelidos de grupo) a baixar; `quantilica <fonte> list` mostra os válidos |
| `--output`, `-o` | `/data/<fonte>` | Pasta de saída do bruto |
| `--dry-run` | desligada | Lista o que baixaria, sem baixar nada |
| `--workers` | `4` (variável `QUANTILICA_SYNC_WORKERS`) | Downloads em paralelo (inteiro maior ou igual a 1) |
| `--from-plan` | nenhum | Baixa só as entradas com ação `download` de um plano gravado por `check` (ignora a seleção de grupos) |
| `--force` | desligada | Ignora a checagem de frescor local e baixa todas as entradas selecionadas |
| `--verbose` | desligada | Logs detalhados |
| `--summary-json` | nenhum | Grava, ao terminar, um resumo da execução em JSON (veja abaixo) |

Códigos de saída: `0` tudo certo; `3` download parcial; `1` nada baixou ou erro antes de baixar (grupo desconhecido, catálogo vazio, plano inválido); `130` interrompido. Um `404` numa entrada marcada como ainda não publicada (período corrente) não é erro: a entrada conta como pulada.

O fluxo de duas etapas, útil para agendar a decisão separada do download:

```bash
quantilica comex check --out plano.json   # só verifica, não baixa
quantilica comex sync --from-plan plano.json
```

#### `--summary-json`

`sync --summary-json ARQUIVO` e `pipeline --summary-json ARQUIVO` gravam, de forma atômica e também quando o comando falha, um JSON com os mesmos contadores que o texto mostra. A opção nunca muda o código de saída. Exemplo real (um dos dois arquivos pedidos ainda não existia na fonte):

```json
{
  "schema_version": 1,
  "tool": "quantilica-cli",
  "tool_version": "0.35.0",
  "fetcher": "exemplo",
  "command": "sync",
  "status": "partial",
  "exit_code": 3,
  "dry_run": false,
  "total": 2,
  "succeeded": 1,
  "failed": 1,
  "downloaded": 1,
  "skipped": 0,
  "bytes_downloaded": 44,
  "skipped_items": [],
  "empty_groups": [],
  "errors": [
    {"id": "vendas_2026", "message": "HTTP 404 while fetching http://.../vendas_2026.csv"}
  ],
  "errors_truncated": false,
  "error": null
}
```

| Campo | Significado |
|---|---|
| `status` | `success` (saída 0), `partial` (3), `interrupted` (130) ou `failed` |
| `total`, `succeeded`, `failed` | Entradas tentadas, concluídas sem erro (inclui as que já estavam em dia) e com erro |
| `downloaded`, `skipped`, `bytes_downloaded` | O que foi transferido de fato, o que estava em dia e os bytes; `null` quando o coletor baixa por código próprio |
| `skipped_items` | Entradas deixadas de baixar de propósito (`pending-publication`) |
| `empty_groups` | Grupos pedidos que vieram vazios enquanto outros tinham entradas |
| `errors` | Lista de `{id, message}` (até 100; `errors_truncated` indica corte) |
| `error` | Motivo de uma falha que não é de arquivo (plano inválido, grupo desconhecido) |

Também há `started_at`, `finished_at` e `duration_seconds`. O esquema completo está no docstring de `quantilica.cli.summary`.

### `check`

```bash
quantilica inpe check -o /dados/bruto/inpe
quantilica inpe check --out plano.json
```

| Opção | Padrão | Descrição |
|---|---|---|
| `GRUPOS...` | todos | Grupos a verificar |
| `--output`, `-o` | `/data/<fonte>` | Pasta do bruto local, para comparar |
| `--workers` | `4` | Verificações paralelas |
| `--json` | desligada | Imprime o plano em JSON (entrada do `sync --from-plan`) |
| `--out` | nenhum | Grava o plano JSON neste arquivo (atômico) e imprime só um resumo; vale mais que `--json` |
| `--verbose` | desligada | Logs detalhados |

Cada entrada recebe uma ação: `download` (há o que baixar), `skip-up-to-date` (o local está em dia) ou `skip-unavailable` (a fonte respondeu `404` em todos os endereços da entrada, ou a listagem da fonte falhou). Sai com `1` se o grupo for desconhecido, o catálogo vier vazio ou o plano não puder ser gravado.

```text
                      Verificação remoto × local (check)
┏━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┓
┃ Dataset ┃ ID          ┃ Ação             ┃ Motivo      ┃ Remoto            ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━┩
│ vendas  │ vendas_2025 │ skip-up-to-date  │ local-fresh │ 2026-12-14 (44 B) │
│ vendas  │ vendas_2026 │ skip-unavailable │ remote-404  │ —                 │
└─────────┴─────────────┴──────────────────┴─────────────┴───────────────────┘
```

### `convert`

```bash
quantilica pdet convert -i /dados/bruto/pdet
quantilica pdet convert -i /dados/bruto/pdet --lake /dados/lake --dataset novo-caged-mov
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--input`, `-i` | `/data/<fonte>` | Pasta de origem, com os arquivos brutos |
| `--lake`, `--output`, `-o` | `QUANTILICA_LAKE_DIR` (`~/.local/share/quantilica/lake` sem a variável) | Raiz do lake de destino |
| `--dataset` | todos | Converte só este dataset; repetível |
| `--force` | desligada | Reconverte mesmo que o SHA-256 coincida |
| `--if-converter-older` | desligada | Reconverte só os arquivos gravados por uma revisão anterior do conversor (ignora conversores sem revisão) |
| `--verbose` | desligada | Logs detalhados |

Termina com um resumo (`convertidos`, `pulados`, `erros`). Sai com `1` se houver erro de conversão, se a pasta de entrada não existir ou se o extra `analysis` não estiver instalado (a mensagem traz o comando `quantilica install <fonte> --extra analysis`).

### `pipeline`

```bash
quantilica pdet pipeline --dry-run
quantilica pdet pipeline -o /dados/bruto/pdet --lake /dados/lake
```

Faz o `sync` (passo 1/2) e o `convert` (passo 2/2, que lê a pasta de saída do passo 1). Aceita `GRUPOS...`, `--output`/`-o`, `--lake` (alias `--parquet-dir`), `--workers`, `--dry-run`, `--verbose` e `--summary-json` com o significado de `sync` e `convert`; o resumo e o código de saída do arquivo são os do download. Com `--dry-run`, só lista o plano e não converte. Se o `sync` terminar parcial (`3`), o `convert` roda mesmo assim e o `pipeline` devolve `3` no fim; um `sync` que falha por completo interrompe o pipeline.

### `archive` e `backfill`

Dois comandos de alguns coletores. `archive` aceita `-i/--input`, `-o/--output` e `--verbose`. `backfill` aceita `-o/--output`, `--resume/--restart` (retoma do checkpoint em `<saida>/.backfill/`, por padrão, ou recomeça) e `--verbose`, além de opções próprias de cada coletor; use o `--help` do coletor.

## `health`

```bash
quantilica health
quantilica health --json --timeout 10
```

Faz uma sonda HTTP leve (`HEAD`, com `GET` de reserva) em cada fonte que declara um endereço de sonda no registro público e mostra uma tabela com status, código HTTP e latência.

| Opção | Padrão | Descrição |
|---|---|---|
| `--json` | desligada | Saída em JSON, com `status` (`ok` ou `degraded`) e a lista `sources` |
| `--fail-fast` | desligada | Interrompe na primeira falha e sai com `1` |
| `--timeout` | `5.0` | Tempo limite, em segundos, de cada sonda |

Sem `--fail-fast` a saída é `0`, mesmo com fontes fora do ar: a tabela e o campo `status` do JSON dizem o que respondeu. O [status das fontes](../status.md) traz a leitura editorial.

## `manifests`

Cada arquivo baixado tem um manifesto ao lado (`<arquivo>.manifest.json`, com SHA-256, URL e datas; veja [Proveniência & Manifestos](../conceitos/proveniencia.md)). Estes comandos o leem sem rede.

```bash
quantilica manifests list -r /dados/bruto --since 7d
quantilica manifests show /dados/bruto/exemplo/vendas/vendas_2025@20261214.csv
quantilica manifests status -r /dados/bruto --source exemplo
```

| Comando | Opções | O que faz |
|---|---|---|
| `manifests list` | `--root`, `-r` (padrão `.`), `--source`, `--dataset`, `--since` (`7d`, `24h` ou uma data) | Tabela de manifestos achados sob a pasta (`Fonte`, `Dataset`, `Arquivo`, `Coletado em`, `Tamanho`) |
| `manifests show ALVO` | `ALVO`: o `.manifest.json` ou o arquivo de dados | Todos os campos de um manifesto. Sai com `2` se não achar o manifesto e com `1` se não conseguir lê-lo |
| `manifests status` | `--root`, `-r` (padrão `.`), `--source` | Resume cada dataset: coletas, última coleta e idade |

```text
                              Estado dos datasets
┏━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━┓
┃ Fonte   ┃ Dataset ┃ Coletas ┃ Última coleta    ┃ Idade ┃ Situação ┃
┡━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━┩
│ exemplo │ vendas  │       1 │ 2026-12-14 13:46 │    0m │ —        │
└─────────┴─────────┴─────────┴──────────────────┴───────┴──────────┘
```

## `lake`

Monta e audita o lake de Parquet a partir de um bruto local, sem banco de dados. O fluxo é bruto local, `select`, `build` e `audit`; a estrutura do lake está em [Padronização de Lake Hive](../normas/lake.md).

```bash
quantilica lake select --raw /dados/bruto --out /dados/vigente
quantilica lake build  --input /dados/vigente --lake /dados/lake --workers 4 --memory 12GB
quantilica lake audit  --lake /dados/lake --input /dados/vigente --json-file auditoria.json
```

`select` só precisa do `quantilica-core`. `build` e `audit` usam o [`quantilica-analytics`](../fundacoes/quantilica-analytics.md), que entra com o extra `lake` (`uv tool install "quantilica-cli[lake]" --index https://index.quantilica.com/simple/ --index-strategy unsafe-best-match`; veja [Montar o lake numa máquina nova](../guias/lake-maquina-nova.md)); sem ele, os dois avisam o que instalar e saem com `1`.

### `lake select`

Cria a visão vigente: uma pasta só com a versão mais recente de cada arquivo bruto (o bruto guarda todas as versões, nada se apaga). Fontes cujo conversor escolhe a versão por conta própria entram com todas as versões.

| Opção | Padrão | Descrição |
|---|---|---|
| `--raw` | obrigatório | Pasta do bruto, uma subpasta por fonte |
| `--out` | obrigatório | Pasta da visão vigente |
| `--mode` | `hardlink` | Como os arquivos entram na visão: `hardlink`, `symlink` ou `copy`; se um falhar, recua para o seguinte, nessa ordem |
| `--exclude` | nenhum | Arquivo de texto com um SHA-256 ou caminho relativo por linha (linhas vazias e `#` são ignoradas) que não devem ir ao lake |

```text
✓ Visão em vigente
  arquivos:   2
  criados:    hardlink=2 symlink=0 copy=0
  mantidos:   0
  excluídos:  0
  removidos:  0
```

### `lake build`

Converte a visão vigente em Parquet, por fonte e dataset, em processos separados. O estado fica em `<lake>/.build/`; rodar de novo retoma uma execução interrompida.

| Opção | Padrão | Descrição |
|---|---|---|
| `--input`, `-i` | obrigatório | Visão vigente (saída do `select`), uma pasta por fonte |
| `--lake`, `-o` | obrigatório | Raiz do lake |
| `--sources` | todas com conversor | Fontes a construir, separadas por vírgula |
| `--dataset`, `--datasets` | todos da fonte | Datasets a construir, separados por vírgula |
| `--profile` | nenhum | Perfil de recursos: `batch` (6 processos, 14 GB cada) ou `monolithic` (1 processo, 64 GB) |
| `--workers` | metade dos núcleos, no máximo 4 | Processos em paralelo; vale mais que o perfil |
| `--memory` | padrão do DuckDB | Limite de memória do DuckDB por tarefa (`12GB`); vale mais que o perfil |
| `--threads` | padrão do DuckDB | Threads do DuckDB por tarefa |
| `--scratch` | temporário do sistema | Pasta de trabalho (extração e DuckDB); use um disco rápido |
| `--force` | desligada | Refaz todas as tarefas e reconverte tudo |
| `--if-converter-older` | desligada | Reconverte só o que uma revisão anterior do conversor gravou |
| `--retry-errors` | desligada | Refaz só as tarefas que falharam na execução mais recente |
| `--no-disk-check` | desligada | Não compara o espaço livre com a estimativa antes de converter |
| `--allow-sleep` | desligada | Não impede a suspensão do sistema durante a obra |

Sai com `1` se alguma tarefa falhar ou se faltar espaço em disco, e com `130` se for interrompido. Ao fim, imprime um resumo por fonte:

```text
lake build 20261214T134711Z (1s)
  exemplo: converted=1 skipped=0 errors=0 | tasks ok=1 failed=0 already_done=0
  result: ok
✓ Lake em /dados/lake.
```

### `lake audit`

Audita o lake: rodapés dos Parquets, proveniência (SHA-256 do bruto), cobertura, estrutura e leitores (DuckDB, Polars e PyArrow). Sai com `0` se o lake é aprovado e com `1` se houver achados.

| Opção | Padrão | Descrição |
|---|---|---|
| `--lake` | obrigatório | Raiz do lake a auditar |
| `--input`, `-i` | nenhum | Visão vigente (ou bruto) de onde o lake saiu; liga as checagens de proveniência e cobertura |
| `--ledger` | nenhum | Exportação do ledger de coletas (opcional), para conferir a proveniência também contra ela |
| `--sources` | todas | Audita só estas fontes, separadas por vírgula |
| `--no-readers` | desligada | Pula a leitura de cada dataset pelos três motores (a etapa cara) |
| `--no-integrity` | desligada | Lê só o rodapé dos Parquets, não o último grupo de linhas |
| `--exceptions` | nenhum | Arquivo de texto com caminhos brutos (aceita padrões `fnmatch`) sabidamente sem Parquet, como os corrompidos na fonte |
| `--rehash` | desligada | Recalcula o SHA-256 do bruto em vez de confiar no manifesto |
| `--workers` | o dobro dos núcleos, no máximo 32 | Threads que leem os rodapés |
| `--colunas` / `--no-colunas` | desligada | Opt-in: confere também as colunas (nome fora do padrão, tipo proibido ou instável entre arquivos, divergência do contrato) — ver [Como ler o relatório de auditoria](../guias/lake-maquina-nova.md#4-auditoria-quantilica-lake-audit) |
| `--cast-nulls-max-frac` | `0.001` | Fração máxima de valores virados `null` por falha de cast (`quantilica.cast_nulls`) antes de virar achado `cast_nulls_alto`; só vale com `--colunas` |
| `--dominios` / `--no-dominios` | desligada | Confere se cada `dominio`/`dominios_agrupamento` declarado nos contratos de colunas existe no lake (dataset e tabela); a ausência é o achado `dominio_inexistente`, que reprova |
| `--contratos` | nenhum | Contrato `.columns.toml`, pasta de contratos ou repositório de fetcher (`src/<pacote>/contratos/`) para `--dominios`; repetível; sem `--dominios`, é erro de uso |
| `--json` | desligada | Imprime o relatório em JSON no stdout, no lugar do texto |
| `--json-file` | nenhum | Grava o relatório em JSON neste arquivo (o texto continua no stdout, a menos que `--json` também seja dado) |

```text
Auditoria do lake /dados/lake: APROVADO
  1 Parquets em 1 datasets, 1 linhas, 0 membros de arquivos agrupados; 0.1s
  cobertura: 1 arquivos vigentes de fontes com conversor, 1 com Parquet, 0 ignorados
```

Achados informativos (hoje só `schema_version_ausente`, de Parquet gravado antes do rodapé de versão) aparecem no resumo mas não reprovam a saída. O catálogo completo de categorias e o que fazer com cada uma está em [Como ler o relatório](../guias/lake-maquina-nova.md#como-ler-o-relatório).

### `lake propor-contrato`

Rascunha o contrato de colunas (TOML) e o mapa de renomeação de um dataset **já convertido**, lendo o rodapé e uma amostra do Parquet mais recente. Cada decisão vem justificada num comentário e cada dúvida marcada com `# REVISAR`; o resultado é rascunho para revisão humana — o lake só é lido, nunca alterado. O fluxo completo está em [Migrar para contrato tipado](../guias/migrar-para-contrato-tipado.md).

```bash
quantilica lake propor-contrato datasus --dataset sim-do
# gera contratos-propostos/sim-do.columns.toml e sim-do.renomeacoes.json
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--dataset` | todos da fonte | Dataset a propor; repetível ou separado por vírgula |
| `--lake` | `QUANTILICA_LAKE_DIR` | Raiz do lake (só leitura) |
| `--out` | `contratos-propostos/` | Pasta dos rascunhos; nunca dentro do lake |
| `--amostra` | `50000` | Máximo de linhas lidas do Parquet mais recente de cada dataset |
| `--maior-arquivo-mb` | `256` | Acima disso, Parquet grande só é lido por row groups que caibam no limite (nunca inteiro) |

### `lake rotular`

Devolve um dataset com os rótulos dos códigos juntados pelos domínios declarados no contrato (a partir do dataset `dominio-colunas` da fonte): `sexo` ganha `sexo_rotulo` ao lado do código, que permanece. Código sem rótulo fica com rótulo nulo e o comando informa quantos por coluna; tabela hierárquica nunca aumenta o número de linhas. Passo a passo em [Rotular com domínios](../guias/rotular-com-dominios.md).

```bash
quantilica lake rotular datasus sim-do -p ano=2022 -c sexo -o sim-2022.csv
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--lake` | `QUANTILICA_LAKE_DIR` | Raiz do lake (só leitura) |
| `-c`, `--coluna` | todas ligadas a um domínio | Coluna a rotular; repetível ou separada por vírgula |
| `--agrupamentos` | desligada | Junta também os domínios não principais (`dominios_agrupamento`: faixa, capítulo, região), como `<coluna>_<tabela>` |
| `--niveis` | desligada | Tabela hierárquica: uma coluna `<coluna>_rotulo_n<k>` por nível (`n0` = o mais amplo), além do rótulo mais específico |
| `--data-da-linha` | — | Vigência do domínio pela data de cada linha (coluna); data nula vale o vigente |
| `--data-referencia` | vigente | Vigência nesta data (`AAAA-MM-DD`, pontas inclusivas); nulo/aberto não encerra |
| `-p`, `--particao` | todas | Só esta partição/valor (`CHAVE=VALOR`); repetível; vírgula vale “um destes” |
| `-n`, `--limite` | 20 na tela | Máximo de linhas |
| `--tudo` | desligada | Com `--saida`, aceita materializar o dataset inteiro sem `--particao` nem `--limite` |
| `-o`, `--saida` | tela | Arquivo `.parquet`/`.csv` (pela extensão); nunca dentro do lake |
| `--formato` | pela extensão | Formato da saída |

## `docs`

Para quem mantém um coletor: verifica e gera a [documentação dos dados](../normas/documentacao-dados.md). Exige o extra `docs` (`uv add "quantilica-cli[docs]"`, ou `quantilica-core[docs]` no grupo `dev` do coletor).

```bash
quantilica docs check .
quantilica docs schema exemplo --lake /dados/lake --out docs/datasets
quantilica docs variaveis .
quantilica docs update .
```

| Comando | Argumentos e opções | O que faz |
|---|---|---|
| `docs check REPO` | `REPO`: raiz do repositório do coletor (a pasta que contém `docs/`); `--source`: id da fonte (padrão: o entry point do `pyproject.toml` ou o campo `fonte` das páginas) | Confere a estrutura das páginas `docs/datasets/<id>.md`: seções, partições, dicionário de variáveis. Sai com `1` se houver erro; avisos não reprovam |
| `docs schema FONTE` | `--lake` (obrigatório): raiz do lake; `--out` (obrigatório): pasta `docs/datasets` do coletor; `--dataset`: limita a um dataset (repetível) | Grava os `<id>.schema.json` de referência lendo o lake |
| `docs variaveis REPO` | `--dataset`: limita a um dataset (repetível); `--check`: só verifica, não grava, sai com `1` se alguma tabela difere; `--legenda`/`--no-legenda`: também escreve a legenda derivada do contrato logo abaixo do título da seção | Regenera a tabela “Variáveis” de cada página a partir do contrato de colunas (`src/<pacote>/contratos/<id>.columns.toml`) e do `<id>.schema.json` ao lado; o resto da página fica como está. Passo a passo em [Documentar os dados](../guias/documentar-dados.md) |
| `docs update REPO` | `REPO`, como acima | Reescreve a ficha técnica das páginas a partir do cabeçalho |

```text
✓ vendas: gravado (3 colunas, 1 arquivos)          # docs schema
✓ 1 dataset(s) de exemplo documentado(s); 0 aviso(s).   # docs check
```

## `registry export`

Exporta o registro dos coletores instalados no ambiente (id, apelidos, órgão, cadência, frescor e se há conversor do lake). É o que alimenta o registro público.

```bash
quantilica registry export
quantilica registry export --json
quantilica registry export --strict
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--json` | desligada | Saída em JSON puro no stdout (`{"version": 2, "fetchers": [...], "sha256": ...}`) |
| `--strict` | desligada | Sai com `1` se algum coletor não declarar `FetcherInfo`, não carregar, repetir id ou apelido, ou fugir da regra de nome `<id>-fetcher` |
| `--ecossistema` | nenhum | Junta o arquivo `registro.toml` do ecossistema (a terceira camada do registro); uso de quem mantém o índice |

```text
                                      Registro de fetchers (1)
┏━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━┓
┃ Id   ┃ Apelidos ┃ Órgão                 ┃ Cadência ┃ Redistrib. ┃ Frescor          ┃ Info ┃ Lake ┃
┡━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━┩
│ inpe │ -        │ Instituto Nacional de │ daily    │ -          │ head_or_manifest │ sim  │ sim  │
│      │          │ Pesquisas Espaciais   │          │            │                  │      │      │
│      │          │ (INPE)                │          │            │                  │      │      │
└──────┴──────────┴───────────────────────┴──────────┴────────────┴──────────────────┴──────┴──────┘
```

## Saiba mais

- [`quantilica-cli`](../fundacoes/quantilica-cli.md): instalação e o tour de uso.
- [Padronização de CLI para Fetchers](../normas/cli-fetchers.md): o vocabulário de comandos e o `FetcherApp`.
- [Criar um coletor novo](../guias/novo-fetcher.md): o passo a passo que usa `list`, `check`, `sync`, `convert` e `docs`.
- [Variáveis de ambiente](variaveis-de-ambiente.md): o que muda sem passar opção.
