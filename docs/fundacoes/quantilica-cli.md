---
title: quantilica-cli
description: CLI unificada do Ecossistema Quantilica — descobre e despacha para fetchers instalados via entry points, sem dependência direta.
---

# `quantilica-cli`

CLI unificada que serve como ponto de entrada único para todos os fetchers do Ecossistema Quantilica. Descobre fetchers instalados via entry point `quantilica.fetchers` e os monta como subcomandos diretos na raiz (`quantilica <fonte>`). Não tem dependência direta de nenhum fetcher — você instala apenas os pacotes que vai usar.

A arquitetura híbrida (um plugin Typer por coletor, hospedado pela `quantilica-cli`) está descrita em detalhes em [Arquitetura de CLI](../conceitos/arquitetura.md#arquitetura-de-cli). Esta página foca em **como usar** o `quantilica-cli` no dia-a-dia.

## Instalação

```bash
uv tool install quantilica-cli
# Ou, sem uv, via pip:
pip install quantilica-cli
```

Em seguida, instale as fontes de dados (fetchers) que quiser usar diretamente pela CLI:

```bash
quantilica install comex
quantilica install rtn
# ...
```

O `quantilica-cli` faz o download da distribuição do fetcher a partir do índice estático e o registra automaticamente no ambiente.

## Uso

### Gerenciamento de Fontes de Dados

- **Instalar uma fonte:**
  ```bash
  quantilica install <fonte>
  ```
- **Instalar uma fonte com extras** (por exemplo, o `analysis`, que habilita os comandos `convert` e `pipeline`; vale também para uma fonte já instalada):
  ```bash
  quantilica install pdet --extra analysis
  ```
- **Desinstalar uma fonte:**
  ```bash
  quantilica uninstall <fonte>
  ```
- **Listar fontes instaladas:**
  ```bash
  quantilica list-sources
  ```
- **Listar todas as fontes conhecidas no repositório remoto:**
  ```bash
  quantilica list-sources --remote
  ```
- **Diagnosticar e recuperar fontes em caso de ambiente recriado:**
  ```bash
  quantilica doctor
  ```
  Confere se o estado registrado bate com os plugins instalados e informa, por fonte, se há conversor do lake. `quantilica sources install|uninstall|doctor` são os mesmos comandos dentro do subgrupo `sources`. `install` e `doctor` aceitam `--refresh` para baixar de novo o registro público, que fica em cache por 24 h.

### Executar um fetcher

```bash
quantilica <fonte> [opções...]
```

Cada `<fonte>` corresponde ao id do coletor no [registro público](https://index.quantilica.com/registry.json) (ex.: `comex`, `ibge-sidra`, `datasus`, `bcb-sgs`, `tesouro-direto`, `rtn`, `pdet`, `inmet`). Os nomes antigos continuam valendo como apelido (`sidra` e `ibge` para `ibge-sidra`, `td` para `tesouro-direto`). As opções e subcomandos disponíveis são definidos pelo próprio plugin Typer do fetcher — use `quantilica <fonte> --help` para vê-las.

Quase todos os coletores compartilham o mesmo conjunto de subcomandos, vindo do `FetcherApp`:

| Subcomando | O que faz |
|---|---|
| `list` | Lista o catálogo: cada grupo com as entradas (id, partição, extensão e URL) que o `sync` baixaria |
| `sync [grupos...]` | Baixa os grupos pedidos (sem argumento, todos), pulando o que está em dia. Opções: `-o/--output`, `--dry-run` (lista o que baixaria, sem baixar), `--workers`, `--force`, `--from-plan` (baixa só o que um plano do `check` marcou como `download`), `--verbose` e `--summary-json` |
| `check` | Compara o remoto com o local sem baixar e grava um plano que o `sync --from-plan` executa |
| `convert` | Converte o bruto para o lake Hive em Parquet (exige o extra `analysis`) |
| `pipeline` | `sync` e `convert` em sequência (também com o extra `analysis`) |
| `archive`, `backfill` | Existem só nos coletores que os registram: mover versões antigas para outro diretório (`archive`, como no `datasus`) e carga histórica com checkpoint (`backfill`, como no `loterias`) |

`ibge-sidra` e `bcb-sgs` têm comandos próprios; vale sempre o `--help` do coletor.

Exemplos:

```bash
quantilica comex --help
quantilica comex sync trade-exp
quantilica ibge-sidra info 1737
quantilica bcb-sgs series sync 432
```

### Resumo da coleta em JSON (`--summary-json`)

`sync --summary-json ARQUIVO` (e `pipeline --summary-json`) grava, ao terminar, um JSON atômico com os contadores que o comando também imprime, para quem precisa deles sem ler texto (um agendador, um painel, um teste):

```bash
quantilica comex sync trade-exp --summary-json resumo.json
```

Entre os campos: `status` (`success`, `partial`, `interrupted` ou `failed`), `exit_code`, `total`, `succeeded`, `failed`, `downloaded`, `skipped`, `bytes_downloaded` e a lista `errors`. A opção nunca muda o código de saída. O contrato completo está no docstring de `quantilica.cli.summary`.

### Comandos do próprio host

Além de `install`, `uninstall`, `list-sources` e `doctor`:

| Comando | O que faz |
|---|---|
| `quantilica health` | Sondas HTTP leves nas fontes que declaram um endereço de sonda no registro. `--json`, `--fail-fast` e `--timeout` (padrão 5 s). Veja o [status das fontes](../status.md) |
| `quantilica manifests list` | Varre um diretório (`-r/--root`) atrás de `*.manifest.json`; filtra por `--source`, `--dataset` e `--since` (`7d`, `24h` ou uma data) |
| `quantilica manifests show <alvo>` | Mostra todos os campos de um manifesto (aceita o `.manifest.json` ou o arquivo de dados) |
| `quantilica manifests status` | Resume cada dataset: número de coletas, última coleta e idade |
| `quantilica lake select\|build\|audit\|propor-contrato\|rotular` | Monta e audita o lake de Parquet, rascunha contratos de colunas e junta rótulos de domínio (seção abaixo) |
| `quantilica docs check\|schema\|variaveis\|update` | Documentação dos dados dos fetchers: verifica, gera os esquemas de referência e as tabelas de variáveis, e reescreve a ficha técnica (seção abaixo) |
| `quantilica registry export` | Exporta o registro dos fetchers instalados (ids, apelidos, fatos da fonte). `--json`, `--strict` (falha em fetcher sem info, duplicidade ou distribuição fora da regra `<id>-fetcher`) e `--ecossistema` (junta o `registro.toml` do ecossistema) |
| `quantilica sql ...` | Os comandos do [quantilica-sql](quantilica-sql.md), quando instalado (entra pelo grupo de entry points `quantilica.commands`) |

## Lake: `select`, `build` e `audit`

`quantilica lake` monta e audita o lake de Parquet a partir de um bruto local, sem banco de dados. O fluxo é bruto local, `select`, `build` e `audit`:

```bash
# 1. visão só com a versão vigente de cada arquivo (hardlink; cai em symlink e em cópia)
quantilica lake select --raw /dados/bruto --out /dados/vigente --exclude excluir.txt

# 2. conversão em Parquet, por fonte e dataset, em processos separados; retoma uma execução interrompida
quantilica lake build --input /dados/vigente --lake /dados/lake --workers 4 --memory 12GB

# 3. auditoria: rodapés, proveniência (sha256), cobertura, estrutura e leitores
quantilica lake audit --lake /dados/lake --input /dados/vigente --json-file auditoria.json
```

- `select` só precisa do `quantilica-core` (`--mode` escolhe `hardlink`, `symlink` ou `copy`). `build` e `audit` usam o [`quantilica-analytics`](quantilica-analytics.md#motor-do-lake-hive), que entra com o extra `lake` (`uv add "quantilica-cli[lake]" --index https://index.quantilica.com/simple/`); sem ele esses dois comandos avisam o que instalar e saem com código 1.
- `build` aceita `--sources`, `--datasets`, `--profile`, `--workers`, `--memory`, `--threads`, `--scratch`, `--force`, `--if-converter-older` (reconverte só o que uma revisão anterior do conversor gravou) e `--retry-errors` (refaz só o que falhou). Sai com 1 se alguma tarefa falhar e com 130 se interrompido; rodar de novo retoma.
- `audit` sai com 0 se o lake for aprovado e com 1 se houver achados. `--json` imprime o relatório no stdout, `--json-file` o grava; `--ledger` confere a proveniência também contra uma exportação do ledger, `--no-readers` e `--no-integrity` pulam as etapas caras, e `--exceptions` lista brutos sabidamente sem Parquet. Opt-ins: `--colunas` (com `--cast-nulls-max-frac`) confere nomes/tipos de colunas contra a norma e o contrato, e `--dominios` (com `--contratos`) confere se os domínios declarados existem no lake. As categorias de achado estão em [Montar o lake numa máquina nova](../guias/lake-maquina-nova.md#como-ler-o-relatório).
- `propor-contrato` rascunha o contrato de colunas (TOML) e o mapa de renomeação de um dataset já convertido — só leitura, com cada decisão justificada e cada dúvida marcada `# REVISAR` ([fluxo completo](../guias/migrar-para-contrato-tipado.md)).
- `rotular` devolve um dataset com os rótulos dos códigos juntados pelos domínios do contrato (`sexo` → `sexo_rotulo`), com épocas e níveis opcionais, sem alterar o lake ([passo a passo](../guias/rotular-com-dominios.md)).

## Documentação dos dados: `quantilica docs`

Para quem mantém um coletor: o extra `docs` (`uv add "quantilica-cli[docs]"`) habilita a verificação da [documentação dos dados](../normas/documentacao-dados.md).

- `quantilica docs check <repo>`: confere a estrutura das páginas `docs/datasets/<id>.md` do repositório do coletor (seções, partições, dicionário de variáveis); sai com 1 se houver erro. `--source` indica o id da fonte.
- `quantilica docs schema <fonte> --lake <dir> --out <docs/datasets>`: grava os `<id>.schema.json` de referência lendo o lake (`--dataset` limita a um dataset).
- `quantilica docs variaveis <repo>`: regenera a tabela “Variáveis” de cada página a partir do contrato de colunas (com `--check` só verifica; `--legenda` também escreve a legenda derivada).
- `quantilica docs update <repo>`: reescreve a ficha técnica das páginas a partir do cabeçalho.

O fluxo completo de manutenção das páginas de dados está em [Documentar os dados](../guias/documentar-dados.md).

### Versão

```bash
quantilica --version
quantilica -V
```

## Como um fetcher é descoberto

Cada fetcher do ecossistema registra seu plugin Typer no `pyproject.toml`:

```toml
[project.entry-points."quantilica.fetchers"]
comex = "comex_fetcher.plugin:app"
```

Na inicialização, `quantilica-cli` itera os entry points do grupo `quantilica.fetchers`, importa o `typer.Typer` exportado por cada um e o monta diretamente na raiz como `quantilica <nome>`. Falhas de carga são reportadas como aviso (não derrubam a CLI).

Para registrar um novo fetcher como plugin:

1. Crie `src/<nome>_fetcher/plugin.py` com um objeto `app: typer.Typer`.
2. Declare o entry point no `pyproject.toml` do pacote.
3. Reinstale (`uv pip install -e .`) — o plugin aparece automaticamente no próximo `quantilica list-sources`.

A diretriz é que `typer` e `rich` **não** apareçam em `[project].dependencies` do fetcher — são fornecidas pelo host `quantilica-cli`. Veja [Arquitetura de CLI](../conceitos/arquitetura.md#arquitetura-de-cli) para a justificativa.

## Saiba mais

- [Arquitetura de CLI](../conceitos/arquitetura.md#arquitetura-de-cli) — racional da CLI híbrida e estado de padronização de cada fetcher
- [Arquitetura do Ecossistema](../conceitos/arquitetura.md) — como `quantilica-cli` se encaixa no quadro geral
