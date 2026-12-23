---
title: Padronização de pyproject.toml
description: Convenções canônicas para pyproject.toml nos pacotes Quantilica — licença, tipagem, build backend, dependency-groups, ruff e pytest.
---

# Padronização de `pyproject.toml`

Este documento define as convenções adotadas no `pyproject.toml` dos pacotes Quantilica. Cada pacote é um **repositório git independente**, distribuído de forma standalone (PyPI ou índice próprio; ver [Publicação e Release](publicacao.md)) — portanto o `pyproject.toml` de cada um é **auto-contido**.

---

## 1. Metadados de distribuição (pacotes publicáveis)

Todo pacote publicável declara:

```toml
[project]
name = "meu-pacote"
version = "0.1.0"                  # SemVer canônico (MAJOR.MINOR.PATCH)
license = "MIT"                    # PEP 639 (expressão SPDX)
license-files = ["LICENSE"]
classifiers = [
    # ... sem "License :: OSI Approved :: ..." (redundante sob PEP 639)
    "Typing :: Typed",             # se o pacote envia py.typed (PEP 561)
]

[build-system]
requires = ["hatchling>=1.27"]     # >=1.27 para suporte a PEP 639
build-backend = "hatchling.build"
```

- **Versão (`version`):** adere estritamente a [SemVer 2.0.0](https://semver.org/lang/pt-BR/). O bump de versão segue a [Política Canônica de Versionamento](publicacao.md#4-versionamento-semver-e-política-de-bump).
- **Licença — PEP 639:** use a expressão SPDX (`license = "MIT"`) + `license-files`, **não** a forma antiga `license = { file = "LICENSE" }` nem o classifier `License :: OSI Approved :: MIT License`. Requer `hatchling>=1.27`.
- **Exceção — backend `maturin` (extensão nativa):** fetchers com extensão nativa compilada usam `maturin` como backend em vez de `hatchling`, mantendo os demais campos PEP 639 iguais (`license = "MIT"` + `license-files`, classifier `Typing :: Typed` quando aplicável). Hoje, o único caso é o `datasus-fetcher` (módulo Rust `_datasus_dbc`): `requires = ["maturin>=1.5,<2.0"]`, `build-backend = "maturin"`, com `[tool.maturin] python-source = "src"` e `module-name` apontando para o módulo nativo (ver `datasus-fetcher/pyproject.toml`). A extensão usa a ABI estável (`abi3-py312` na feature do `pyo3`), então um wheel por plataforma serve do Python 3.12 em diante; o workflow reutilizável `.github/workflows/wheels.yml` o compila para Linux (x86_64 e aarch64, `manylinux2014`), macOS e Windows, e o `publish.yml` anexa todos ao Release. Troque o classifier `Operating System :: OS Independent` pelos sistemas atendidos.
- **Tipagem — PEP 561:** um pacote tipado envia um arquivo marcador `py.typed` (vazio) em `src/<pacote>/py.typed` e declara o classifier `Typing :: Typed`. Sem o marcador, consumidores com mypy/pyright não enxergam os tipos. Os dois andam juntos: ou tem ambos, ou nenhum.
- **`uv.lock` em bibliotecas:** bibliotecas e fetchers **nunca versionam `uv.lock`** no repositório. O lockfile é restrito a aplicações web, que o versionam para deploys reproduzíveis.

---

## 2. Dependências de desenvolvimento — `[dependency-groups]`

Use **sempre** `[dependency-groups]` (PEP 735) para declarar dependências de desenvolvimento. Não use `[project.optional-dependencies]` para esse fim.

```toml
[dependency-groups]
dev = [
    "pytest>=8.0",
    "ruff>=0.9.0",
]
```

### Por que não `[project.optional-dependencies]`?

`[project.optional-dependencies]` é projetado para **extras de runtime** instaláveis pelo usuário final (ex: `uv add "pacote[postgres]"`). Usar esse mecanismo para dependências de desenvolvimento é um abuso semântico — esses extras aparecem nos metadados publicados do pacote e não fazem sentido fora do contexto de desenvolvimento.

`[dependency-groups]` foi introduzido exatamente para separar esse caso: dependências que só existem durante o desenvolvimento e não integram os metadados de distribuição.

### Instalando o grupo de desenvolvimento

```bash
# ambiente com vários pacotes (uv workspace): instala tudo, incluindo dev  # hygiene-ok
uv sync --all-packages

# pacote isolado
uv sync --dev
```

### Quando `[project.optional-dependencies]` é correto

Use `[project.optional-dependencies]` somente para extras que o **usuário** pode instalar opcionalmente em produção:

```toml
[project.optional-dependencies]
# Pisos ilustrativos: cada fetcher declara o piso que a sua suíte comprova (seção 5)
analysis = [
    "polars>=1.0.0",
    "quantilica-analytics>=0.16.0",
]
```

Exemplos corretos:
- **Fetchers** usam a tag `analysis` para dependências analíticas pesadas (como `quantilica-analytics`, `polars` ou `pandas`), já que fetchers são focados primariamente em extração leve. Subcomandos analíticos (como `convert` ou `pipeline`) devem tratar a ausência dessas dependências graciosamente.
- **Declare `polars` explicitamente no extra `analysis`** sempre que um módulo do pacote importar `polars` diretamente (`import polars` / `from polars import ...` em `reader`, `contracts`, `wrangling` ou equivalentes). Não dependa da transitividade via `quantilica-analytics`: o pin transitivo pode mudar e o pacote quebra fora de um ambiente que reúne vários pacotes. Referência conforme: `cvm-fetcher` declara `"polars>=X.Y"` ao lado de `"quantilica-analytics>=X.Y"` no extra `analysis`.

**Fetchers não declaram `typer` nem `rich`, nem em `[project.dependencies]` nem num extra** (um `cli = [...]`, por exemplo): os dois vêm do host `quantilica-cli`, que monta o `plugin.py`, e o fetcher também não depende do `quantilica-cli` em runtime. O que os testes do `plugin.py` precisam entra só no grupo `dev` (o `quantilica-cli` e, conforme o caso, `typer` e `rich`). Ver [Publicação e Release](publicacao.md#5-cadeia-de-dependências-e-cascata-upstream-downstream) e [Padronização de CLI](cli-fetchers.md).

O teste canônico da importabilidade sem o extra e a mensagem de erro exigida para módulos analíticos estão em [Padronização de CLI](cli-fetchers/plugin.md#35-comandos-analíticos-e-dependências-opcionais).

---

## 3. Configuração do ruff

Como cada pacote é um **repositório independente publicado standalone**, a configuração do ruff vive no próprio `pyproject.toml` — para que `ruff check`/`ruff format --check` (rodados pelo CI `test.yml` dentro do repo) apliquem as regras sem depender de um arquivo externo ao repositório.

```toml
[tool.ruff]
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

# Overrides locais, quando necessário:
[tool.ruff.lint.per-file-ignores]
"src/meu_pacote/cli.py" = ["B008"]   # typer.Option/Argument como default é idiomático
"tests/test_algo.py" = ["E402"]      # imports fora do topo por necessidade de mock
```

- `line-length = 88`, `select = ["E", "F", "I", "UP", "B"]` — valores canônicos do ecossistema.
- Um `ruff.toml` na raiz de um repositório-pai que reúna vários pacotes serve à conveniência de rodar o linter de uma vez durante o desenvolvimento; ele **não** substitui o `[tool.ruff]` de cada pacote, que é o que acompanha o pacote publicado.

## 4. Pytest, cobertura, tipos e índices

### pytest

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["-p", "no:cacheprovider"]
```

O template de fetcher acrescenta `pythonpath = ["src"]`.

### Cobertura

```toml
[tool.coverage.run]
source = ["meu_pacote"]

[tool.coverage.report]
fail_under = 80
show_missing = true
skip_covered = true
```

O workflow reutilizável de testes roda `pytest --cov` e reprova a execução abaixo do `fail_under` (ver [Publicação e Release](publicacao.md#2-workflows-de-ci)). `source` é o nome do módulo importável, não o da distribuição.

### pyright

```toml
[tool.pyright]
typeCheckingMode = "basic"
include = ["src"]
```

### uv: versão mínima e índices

```toml
[tool.uv]
required-version = ">=0.9"

# Índices: o uv procura em ordem e para no primeiro que tem o pacote
# (index-strategy padrão first-index). O PyPI vem antes, então o índice
# da Quantilica só é consultado para o que não está no PyPI (quantilica-analytics).
[[tool.uv.index]]
name = "pypi"
url = "https://pypi.org/simple/"

[[tool.uv.index]]
name = "quantilica"
url = "https://index.quantilica.com/simple/"
```

- **`required-version`** impede que um `uv` antigo resolva o projeto de outro jeito.
- **`[[tool.uv.index]]`: PyPI primeiro, índice próprio depois.** O índice próprio é um site estático que responde 503 de vez em quando a um pacote que não hospeda; com o PyPI antes, ele só é consultado para o que o PyPI não tem. Por isso o CI e o `uv sync` do repositório não precisam de `--index` na linha de comando.
- **Sem `[tool.uv.sources]`.** Um `{ workspace = true }` ou uma fonte de índice no `pyproject.toml` do pacote quebra o `uv run` num ambiente que reúne vários pacotes e o CI de um repositório isolado (ver a regra 3 em [Publicação e Release](publicacao.md#2-workflows-de-ci)). <!-- hygiene-ok -->
- O modelo completo, com o grupo `dev`, está no `fetcher-template` (`pyproject.toml.jinja`); `copier update` leva as mudanças aos fetchers. O `fail_under = 80` da cobertura é acrescentado por repositório.

## 5. Pisos das dependências

O piso é a versão mínima que o `pyproject.toml` declara (`polars>=1.20`). Ele é uma promessa: quem instala o pacote com essa versão, e não com a mais nova, espera que tudo funcione. A CI comum só resolve a versão mais recente de cada dependência, então um piso que o código já não suporta passa despercebido até o primeiro usuário com um ambiente antigo.

### Regras

1. **Suba o piso no mesmo commit em que o código passa a usar algo novo da dependência.** Vale para as dependências internas (`quantilica-core`, `quantilica-analytics`, `quantilica-cli`) e para as externas que o pacote usa de forma relevante (`polars`, `pyarrow`, `duckdb`, `httpx2`). Não é "sempre subir": sem recurso novo em uso, o piso fica onde está. O piso declarado é a **menor versão com a qual a suíte passa**, e não a versão que estava instalada quando o código foi escrito.
2. **A CI testa o piso.** O workflow reutilizável de testes tem a entrada `piso` (`blocking`, `informative` ou `off`; padrão `blocking`). Por padrão ela instala as dependências diretas nas menores versões que o `pyproject.toml` permite (`uv sync --resolution lowest-direct --no-sources`) e roda a suíte **em cada versão do Python da matriz do evento** (a completa, `python-versions`, na tag, no agendamento e no dispatch; a reduzida, `python-versions-quick`, no push e no PR). Um piso falso reprova a CI. Rodar só na menor versão não basta: um piso sem roda para o Python novo (o `pyarrow>=15.0.0`, que não tem roda para o 3.13) só falha rodando o piso nele.
3. **Antes de taguear um release, a suíte passa sem as fontes locais dos pacotes e num ambiente isolado.** Dentro de um repositório que reúne vários pacotes, o `uv run` resolve as dependências internas a partir do código local e esconde falhas: um recurso ainda não publicado do `quantilica-core`, ou outra versão do `polars`, só aparece quando o pacote é instalado a partir do registro. O comando está em [Antes de taguear](#antes-de-taguear). Confira também a versão que foi de fato resolvida (`python -c 'import polars; print(polars.__version__)'`) e cuidado com um `uv.lock` não versionado criado dentro de um worktree: ele fixa versões antigas e esconde o problema.

### Ajustar o job `piso` no `test.yml`

O job vem ligado e bloqueante: o `test.yml` que chama o workflow reutilizável, fixado por SHA como as demais (ver [Publicação e Release](publicacao.md#2-workflows-de-ci)), não precisa de linha `piso`. O job de piso existe a partir do commit `dada9abc77373864c148e99ce60a0d57002a6ead` do `Quantilica/.github`, mas só roda na menor versão do Python; o piso em matriz (uma execução por versão) existe a partir do commit `dc6df42a0a08aeed9dcee9e4f59f94a7da232472`, e **o piso bloqueante por padrão a partir do commit `606e5da6a60b162811ca2ccca4e446b87cc3666c`**. Use este ou um posterior. Só acrescente `piso` ao `with:` para sair do padrão:

```yaml
jobs:
  test:
    uses: Quantilica/.github/.github/workflows/python-tests.yml@dc6df42a0a08aeed9dcee9e4f59f94a7da232472
    with:
      extras: "analysis"
      # Exceção temporária: piso ainda não medido neste repositório.
      piso: informative
```

- **`blocking` é o padrão.** Sem a linha `piso`, um piso falso reprova a CI (e a publicação, que chama o mesmo workflow, não segue).
- **`informative` é exceção temporária.** O job roda e aparece na página do PR, mas não reprova o workflow. Use só num repositório cujo piso ainda não foi medido, com um comentário que diga o motivo, e volte ao padrão (apague a linha) assim que o piso estiver correto e o job verde.
- **`off` desliga o job.**
- O job herda `extras`, `groups`, `apt-packages`, `env-vars` e `pytest-args` do job de testes comum.
- **Uma execução por versão.** O job se chama `Piso das dependências (Python X.Y)` e o `informative`/`blocking` vale para cada versão: no `informative` nenhuma reprova (o aviso fica no passo que falhou); no `blocking` reprova a versão que falhar. O push e o PR rodam o piso só nas versões da matriz reduzida (3.12 e 3.14); a versão que só está na completa (hoje o 3.13) aparece na tag e no agendamento semanal.

### Como achar o piso certo

Rode a suíte localmente nas menores versões, num ambiente descartável e sem as fontes locais dos pacotes:

```bash
uv run --isolated --no-sources --resolution lowest-direct --group dev --extra analysis pytest -q
```

Para uma versão nova do Python, acrescente `--python 3.13` (ou `3.14`) ao comando: o erro típico é uma dependência sem roda para aquela versão, e a correção é subir o piso até a primeira versão que tem. Se falhar, leia o erro (um argumento que não existe na versão antiga, um módulo ausente), suba **a dependência responsável** até a menor versão que passa e repita. Registre a mudança no `pyproject.toml` e, se o piso de uma dependência interna subir, no `CHANGELOG.md`. Para os extras, troque `--extra analysis` pelos que o pacote declara.

Exemplo real: um fetcher declarava `polars>=1.0.0`, mas gravava Parquet com um argumento (`metadata=`) que só existe em versões mais novas. A CI comum nunca viu o erro; o job de piso falhou com `DataFrame.write_parquet() got an unexpected keyword argument 'metadata'`, e o piso tem de subir até a versão que aceita o argumento.

### Antes de taguear

A suíte do release roda sem as fontes locais dos pacotes, num ambiente que o `uv` cria e descarta, com as dependências resolvidas a partir do registro:

```bash
uv run --isolated --no-sources --group dev --extra analysis pytest -q
```

Se o release sobe um piso, rode também o comando de piso da seção anterior. Os dois têm de passar antes da tag.

### Em avaliação

Um **teto** de compatibilidade para as dependências internas na série 0.x (`quantilica-core<0.40`, por exemplo) ainda está em avaliação. Não há regra: não declare tetos por conta própria.
