---
title: Criar um coletor novo
description: "Passo a passo para criar um coletor com o fetcher-template: catálogo, bruto, lake, documentação dos dados, testes, pisos de dependência e release."
---

# Criar um coletor novo

Este guia leva uma fonte de dados públicos do zero até a primeira release, a partir do [`fetcher-template`](https://github.com/Quantilica/fetcher-template). O exemplo é uma fonte inventada, o `exemplo` (Instituto Exemplo de Estatística), com um dataset anual de vendas em CSV. Os comandos e os trechos de código foram executados num pacote gerado pelo template; os nomes, os endereços e os valores são fictícios.

Cada passo resume o que a norma pede e aponta para a página que a define. Em caso de dúvida, vale a norma: [CLI dos coletores](../normas/cli-fetchers.md), [Identificadores de dataset](../normas/identificadores.md), [Lake Hive](../normas/lake.md), [Documentação dos dados](../normas/documentacao-dados.md), [`pyproject.toml`](../normas/pyproject.md), [CHANGELOG.md](../normas/changelog.md) e [Publicação e Release](../normas/publicacao.md).

## Antes de começar

- **Ferramentas.** Python 3.12 ou mais novo e o [`uv`](https://docs.astral.sh/uv/). O `copier` roda sem instalação, com `uvx copier`.
- **A fonte.** Abra antes uma issue de nova fonte (veja [Contribuir](../contribuir.md#2-sugerir-uma-nova-fonte-de-dados)), com o endereço oficial, o formato, a periodicidade e a licença. Confira a [política de dados e licenças](../politica-de-dados.md): a licença e a redistribuição vão para o `FetcherInfo` do coletor.
- **O nome.** O id do coletor é o nome do repositório sem `-fetcher`, em kebab-case ASCII (`exemplo` gera `exemplo-fetcher`). O nome diz quem publica o dado, não a tecnologia, e renomear depois custa um [renome em cadeia](../normas/publicacao.md#7-renomear-um-fetcher). As regras para fontes estaduais e municipais estão em [Nomes de fetchers](../normas/cli-fetchers.md#nomes-de-fetchers).
- **O princípio.** O coletor espelha o que a fonte publica: baixa o arquivo como veio, guarda cada versão ao lado da anterior (nada se apaga; veja [Convenções de armazenamento](../conceitos/storage.md)) e converte sem descartar colunas. O inventário de dados pessoais vai na documentação, no campo `dados_pessoais`.

## 1. Gerar o pacote

```bash
uvx copier copy --vcs-ref main gh:Quantilica/fetcher-template exemplo-fetcher
cd exemplo-fetcher
```

!!! warning "Use `--vcs-ref main`"
    Sem a opção, o `copier` usa a última versão marcada do template (hoje, `v0.3.0`), que é anterior à pasta `docs/`, ao `tests/test_docs.py` e ao `DataRepository` herdado do core descritos aqui. Com `--vcs-ref main` você recebe a estrutura atual. Depois que o template ganhar uma versão nova, a opção deixa de ser necessária.

O `copier` pergunta o que não tem padrão e confirma o resto:

| Pergunta | O que responder | Exemplo |
|---|---|---|
| `source_id` | Id da fonte: minúsculas, dígitos e hífens | `exemplo` |
| `source_name` | Nome da instituição ou da fonte, por extenso | `Instituto Exemplo` |
| `package_name`, `package_slug` | Distribuição e módulo; os padrões (`<id>-fetcher`, `<id>_fetcher`) seguem a regra de nomes | `exemplo-fetcher`, `exemplo_fetcher` |
| `description` | Descrição curta, usada no `pyproject.toml` e na ajuda da CLI | padrão do template |
| `orgao` | Órgão responsável pelos dados (vai para o `FetcherInfo`) | `Instituto Exemplo de Estatística (IEE)` |
| `licenca` | Licença de uso dos dados; o padrão é "sem licença declarada; dados públicos pela LAI e pelo Decreto 8.777/2016" | padrão do template |
| `homepage` | Página oficial da fonte (`http://` ou `https://`) | `https://dados.exemplo.gov.br/` |
| `cadencia` | `daily`, `weekly`, `monthly`, `quarterly`, `yearly` ou `irregular` (a fonte não tem periodicidade fixa) | `yearly` |
| `dominio` | Domínio temático, ou vazio | `economia` |
| `author_name`, `author_email` | Autoria do pacote: o padrão é o do mantenedor do template, troque pelo seu | |
| `has_lake` | O pacote converte para o lake? (padrão: sim) | `true` |
| `domain`, `protocol` | Anotações que ficam só no arquivo de respostas do `copier`; não geram arquivo | |

Para repetir sem perguntas, passe as respostas com `--data` e use `--defaults`:

```bash
uvx copier copy --vcs-ref main --defaults \
  --data source_id=exemplo --data source_name="Instituto Exemplo" \
  --data orgao="Instituto Exemplo de Estatística (IEE)" \
  --data homepage="https://dados.exemplo.gov.br/" --data cadencia=yearly \
  --data dominio=economia \
  gh:Quantilica/fetcher-template exemplo-fetcher
```

Em seguida, ligue os hooks de git, crie o ambiente e rode a suíte que já vem pronta:

```bash
git init
git config core.hooksPath .githooks     # ruff antes de cada commit e de cada push
uv sync --group dev --extra analysis
uv run pytest -q
```

Antes do primeiro commit, rode `uv run ruff format .` e `uv run ruff check .`: o template ainda gera arquivos fora do formato (um teste sai sem a quebra de linha final, e a docstring de `__init__.py` estoura as 88 colunas quando o nome da fonte é longo), e o CI reprova.

## 2. O que o template gera

```text
exemplo-fetcher/
├── pyproject.toml            # metadados, extras, entry points, ruff e pytest
├── README.md  CHANGELOG.md  LICENSE
├── .copier-answers.yml       # respostas do copier, para `copier update`
├── .githooks/                # pre-commit e pre-push (ruff)
├── .github/
│   ├── workflows/            # test.yml, publish.yml, public-hygiene.yml
│   └── dependabot.yml
├── docs/
│   ├── README.md             # página da fonte
│   └── datasets/             # uma página por dataset, mais o .schema.json
├── src/exemplo_fetcher/
│   ├── __init__.py           # __version__, lido do pacote instalado
│   ├── cli.py                # wrapper fino: o comando exemplo-fetcher
│   ├── plugin.py             # FetcherInfo, FetcherApp, convert e pipeline
│   ├── catalog.py            # os grupos (um por dataset) e as entradas
│   ├── _catalog_base.py      # DatasetEntry, make_entry, annual_datasets...
│   ├── storage.py            # DataRepository (onde o bruto fica)
│   ├── lake.py               # conversor para o lake (extra analysis)
│   └── py.typed
└── tests/
```

Depois de gerado, o código e o texto são do coletor. O `copier update` só mantém a infraestrutura (workflows, `dependabot.yml`, `.gitignore`, hooks e o arquivo de respostas); nunca sobrescreve `src/`, `tests/`, `docs/`, `README.md`, `CHANGELOG.md` nem `pyproject.toml`.

## 3. Declarar a fonte: `plugin.py`

O `plugin.py` monta a CLI do coletor com o `FetcherApp` do `quantilica-cli` e declara os fatos da fonte no `FetcherInfo`. É o **único** módulo do coletor que importa `quantilica.cli`; os demais não conhecem o host (norma em [Plugin para o quantilica-cli](../normas/cli-fetchers/plugin.md)). O `typer` e o `rich` não entram nas dependências do pacote: o host os fornece.

```python
fetcher = FetcherApp(
    name="exemplo",
    help="Coletor e conversor Lake Hive de dados abertos de Instituto Exemplo",
    info=FetcherInfo(
        id="exemplo",
        nome="Instituto Exemplo",
        orgao="Instituto Exemplo de Estatística (IEE)",
        licenca="Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016",
        homepage="https://dados.exemplo.gov.br/",
        cadencia="yearly",
        dominio="economia",
    ),
    groups_dict=GROUPS,
    aliases_dict={alias: [canon] for alias, canon in GROUP_ALIASES.items()},
    list_datasets=list_datasets,
    path_builder=path_builder,
    default_output=Path("/data/exemplo"),
)
```

O `FetcherInfo` é a primeira das três camadas do registro público do ecossistema: o `quantilica registry export` o lê de cada coletor instalado. Os campos:

| Campo | Obrigatório | Conteúdo |
|---|---|---|
| `id` | sim | O id canônico (`exemplo`); o teste de identidade confere que bate com a distribuição e o repositório |
| `nome` | sim | Nome legível da fonte |
| `aliases` | não | Nomes alternativos, antigos ou curtos (`td`, `sidra`); cada um funciona como `quantilica <apelido>` |
| `orgao` | sim, para o teste do template | Órgão que publica os dados |
| `licenca` | recomendada | Licença ou termo de uso, em texto |
| `homepage` | recomendada | Página oficial (`http://` ou `https://`) |
| `cadencia` | recomendada | `daily`, `weekdays`, `weekly`, `monthly`, `quarterly`, `yearly` ou `irregular`; `irregular` declara que não há prazo de frescor, diferente de não informar |
| `dominio` | não | Domínio temático livre (`economia`, `fiscal`, `saude`...) |
| `redistribuicao` | não | `aberta` ou `restrita`; sem valor, a fonte ainda não foi avaliada. Uma fonte `restrita` pode ser coletada e convertida por quem usa o coletor, mas o ecossistema não exibe nem oferece os dados dela para download (veja [Política de dados](../politica-de-dados.md)) |
| `restricao_nota` | não | Motivo curto da marca de redistribuição |

O template pergunta só `id`, `nome`, `orgao`, `licenca`, `homepage`, `cadencia` e `dominio`; `aliases`, `redistribuicao` e `restricao_nota` entram à mão quando preciso.

### Entry points

O `pyproject.toml` liga o pacote ao ecossistema por grupos de entry points:

| Grupo | O que registra | No template | Quando |
|---|---|---|---|
| `quantilica.fetchers` | O plugin: `exemplo = "exemplo_fetcher.plugin:app"` monta o comando `quantilica exemplo` | gerado | Sempre |
| `quantilica.lake` | O conversor: `exemplo = "exemplo_fetcher.lake:converter"`, descoberto por `quantilica doctor`, `lake build` e `convert` | gerado (`has_lake`) | Quando o coletor converte para o lake |
| `quantilica.renomeacoes` | A regra `renomear(caminho)` antigo-para-novo | comentado | Só quando uma versão muda pasta, prefixo ou `dataset_id` do bruto já coletado ([§1.6](../normas/cli-fetchers.md#16-mudar-o-esquema-de-nomes-do-bruto)); sai na mesma versão e é testada com nomes reais |
| `quantilica.commands` | Um comando de raiz que não é um coletor (o `quantilica sql`) | não se aplica | Não use em coletores |

O `[project.scripts]` também declara o executável `exemplo-fetcher`, que aponta para o `cli.py`. Sem o `quantilica-cli` instalado, ele sai com `1` e manda instalar a fonte com `quantilica install exemplo`.

O `plugin.py` gerado já registra `convert` e `pipeline` com `fetcher.command_convert(convert)` e `fetcher.command_pipeline(convert)`. Os dois importam o `lake.py` só quando rodam; sem o extra `analysis`, saem com `1` e a instrução `quantilica install exemplo --extra analysis`, sem traceback. O coletor ganha de graça `list`, `check` e `sync` (veja a [Referência da CLI](../referencia/cli.md#comandos-de-um-coletor)):

```bash
uv run quantilica exemplo --help        # sync, check, list, convert, pipeline
```

## 4. Descrever o catálogo: `catalog.py`

O catálogo diz **o que existe** na fonte e onde baixar. Cada chave de `GROUPS` é um **dataset**, e o nome do grupo é o `dataset_id`, o mesmo da pasta do bruto, da pasta do lake e da página de documentação. A gramática do identificador ([Identificadores de dataset](../normas/identificadores.md#3-gramática)): kebab-case, sem período, sem repetir o id da fonte, até 40 caracteres. O tema ou apelido de vários grupos (`padrao`) vai em `GROUP_ALIASES`, nunca numa pasta que mistura datasets.

```python
from ._catalog_base import DatasetEntry, GroupInfo, annual_datasets

GROUPS: dict[str, dict[str, Any]] = {
    "vendas": {
        "name": "Vendas por ano",
        "entries": [
            e.to_dict()
            for e in annual_datasets(
                "vendas",
                name_template="Vendas {year}",
                url_template="https://dados.exemplo.gov.br/vendas/vendas_{year}.csv",
                start_year=2023,
            )
        ],
    },
}

GROUP_ALIASES: dict[str, str] = {
    "padrao": "vendas",
}
```

O `_catalog_base.py` traz as peças para montar as entradas: `make_entry` (uma entrada), `static_dataset` (arquivo único) e `annual_datasets` (um arquivo por ano). O `id` de cada entrada **não se escreve à mão**: é calculado (`entry_id`) como o nome do arquivo bruto sem o carimbo e sem a extensão.

```bash
uv run quantilica exemplo list
```

```text
                            vendas — Vendas por ano
┏━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ ID          ┃ Partição ┃ Extensão ┃ URL                                      ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ vendas_2023 │ 2023     │ csv      │ https://dados.exemplo.gov.br/vendas/ven… │
│ vendas_2024 │ 2024     │ csv      │ https://dados.exemplo.gov.br/vendas/ven… │
│ vendas_2025 │ 2025     │ csv      │ https://dados.exemplo.gov.br/vendas/ven… │
│ vendas_2026 │ 2026     │ csv      │ https://dados.exemplo.gov.br/vendas/ven… │
└─────────────┴──────────┴──────────┴──────────────────────────────────────────┘
4 dataset(s) no catálogo.
```

!!! tip "A entrada do período corrente"
    `annual_datasets` gera entradas até o ano corrente, e a fonte pode ainda não ter publicado o arquivo do ano. Um `404` conta como erro e o `sync` sai com `3` (download parcial). Marque a entrada que a fonte ainda não publicou com `pending_publication`: o `404` passa a contar como "pulada", sem erro.

    ```python
    GROUPS["vendas"]["entries"][-1]["pending_publication"] = True
    ```

Fontes que não são um arquivo por URL (FTP, CKAN, APIs paginadas, serviços OGC) descobrem as entradas dentro de `list_datasets`, e o `check` acusa a falha de descoberta sem derrubar o plano. Os arquétipos e a estratégia de cada um estão em [Cenários e casos especiais](../normas/cli-fetchers/cenarios-e-casos.md).

## 5. O bruto: `storage.py`, `sync` e `check`

O `DataRepository` herda de `ConventionalDataRepository`, do `quantilica-core`, e **não sobrescreve** `path_for_entry`: a convenção de nomes é do core. Cada arquivo baixado vira:

```text
<saída>/<dataset_id>/<dataset_id>_<token>[_<slug>]@<carimbo>.<ext>
<saída>/<dataset_id>/<dataset_id>_<token>[_<slug>]@<carimbo>.<ext>.manifest.json
```

Por exemplo, `vendas/vendas_2025@20261214.csv` e o manifesto ao lado, com SHA-256, URL de origem e datas ([Proveniência & Manifestos](../conceitos/proveniencia.md)). O `<token>` segue a gramática de partição do core (`2026`, `2026-S1`, `2026-T3`, `2026-03`...) e o carimbo `@AAAAMMDD` é a data da versão (a do `Last-Modified` da fonte; sem ele, o arquivo fica sem carimbo, `vendas_2025.csv`). Uma versão nova convive com a antiga: o bruto é só de acréscimo ([Convenções de armazenamento](../conceitos/storage.md)).

O download passa sempre pelo caminho do `FetcherApp` (cliente HTTP resiliente, escrita atômica, manifesto): não escreva streaming próprio sem manifesto. `check` e `sync` já funcionam com o catálogo:

```bash
uv run quantilica exemplo check vendas -o /dados/bruto/exemplo --out plano.json
uv run quantilica exemplo sync vendas -o /dados/bruto/exemplo --summary-json resumo.json
```

O `check` compara o remoto com o local sem baixar; o `sync --from-plan plano.json` baixa só o que o plano marcou. As opções e os códigos de saída estão na [Referência da CLI](../referencia/cli.md#sync).

## 6. O lake: `lake.py`

O `lake.py` é a **única fronteira** do coletor com o lake e com as bibliotecas pesadas (Polars, DuckDB, `quantilica-analytics`), que ficam atrás do extra `analysis` ([Lake Hive](../normas/lake.md#74-fronteira-do-módulo-lakepy-e-extra-opcional)). O caminho mais curto para arquivos tabulares é declarar um `DatasetSpec` por dataset e deixar o `SpecLakeConverter` fazer o resto:

```python
import re
from pathlib import Path

from quantilica.analytics.lake import DatasetSpec, SpecLakeConverter

from exemplo_fetcher import __version__

SOURCE_ID = "exemplo"

_ANO = re.compile(r"_(\d{4})(?=[@.])")


def ano_do_nome(path: Path) -> dict[str, str | int | None]:
    """``ano`` de ``vendas_2025@20260115.csv`` ou ``vendas_2025.csv``."""
    achado = _ANO.search(path.name)
    if achado is None:
        raise ValueError(f"sem ano no nome: {path.name}")
    return {"ano": int(achado[1])}


SPECS: dict[str, DatasetSpec] = {
    "vendas": DatasetSpec(
        dataset_id="vendas",
        partition_keys=("ano",),
        partitions_from=ano_do_nome,
        separator=";",
        encoding="utf-8",
        required=("produto", "valor"),
    ),
}

converter = SpecLakeConverter(SOURCE_ID, SPECS, version=__version__)
```

(O `lake.py` gerado também traz o `try`/`except ImportError` que transforma a falta do extra numa mensagem com a instrução de instalação; mantenha-o.)

O `DatasetSpec` declara o `dataset_id`, as chaves de partição, como obtê-las do nome do arquivo (`partitions_from`), o leitor (DuckDB por padrão; também Polars, largura fixa, Parquet e DBF), a codificação, o separador, as colunas obrigatórias (`required`: a conversão falha se alguma faltar, o que denuncia mudança de leiaute na fonte) e as renomeações de colunas. O `converter` implementa o contrato `datasets()` e `convert()` que o ecossistema descobre pelo entry point `quantilica.lake`. Códigos com zeros à esquerda e identificadores alfanuméricos têm de ficar como texto no lake (veja [Preservação de zeros à esquerda e códigos alfanuméricos](../normas/lake.md#92-preservação-de-zeros-à-esquerda-e-códigos-alfanuméricos-plstring)).

```bash
uv run quantilica exemplo convert -i /dados/bruto/exemplo -o /dados/lake
```

```text
convertidos  1
pulados      0
erros        0
✓ Conversão concluída em /dados/lake.
```

O resultado segue o layout Hive, com o descritor `_dataset.json` de cada dataset e o `file_key` do arquivo bruto no nome do Parquet:

```text
lake/exemplo/vendas/_dataset.json
lake/exemplo/vendas/ano=2025/vendas_2025.parquet
```

O `datasets()` do conversor lista **tudo** o que ele grava no lake e só o que grava ([Identificadores](../normas/identificadores.md#46-declaração-completa-de-datasets)). Arquivos com várias tabelas, vários arquivos para um dataset e variantes têm regras próprias em [Relações entre bruto e lake](../normas/identificadores.md#4-relações-entre-bruto-e-lake). Para ler o resultado, veja [Ler o lake com DuckDB e Polars](consumir-o-lake.md).

## 7. Documentar os dados

Todo coletor documenta, no próprio repositório, os dados que baixa e converte. Um coletor novo já nasce com a pasta `docs/`:

```text
docs/
  README.md                    # a fonte: órgão, sistema, como e quando publica
  datasets/
    vendas.md                  # uma página por dataset
    vendas.schema.json         # esquema de referência do lake (gerado)
```

**`docs/README.md`** apresenta o órgão e o sistema, lista os datasets numa tabela (com o link para `datasets/<dataset_id>.md`), descreve como e quando a fonte publica e registra as quebras que valem para mais de um dataset.

**`docs/datasets/<dataset_id>.md`** tem um cabeçalho YAML de campos fixos e nove seções, nesta ordem. O cabeçalho da página `vendas`, no exemplo:

````markdown
---
dataset:
  id: vendas
  fonte: exemplo
  titulo: "Vendas por produto"
  resumo: "Uma linha por venda registrada, com produto, valor e data."
  orgao: Instituto Exemplo de Estatística (IEE)
  pagina_oficial: https://dados.exemplo.gov.br/
  licenca: "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016"
  periodicidade: anual
  cobertura: {inicio: "2023", fim: em-curso}
  unidade: "uma venda"
  granularidade: {espacial: "nacional", temporal: "dia"}
  formato_bruto: "CSV em UTF-8, separador `;`, decimal com vírgula"
  lake: {estado: convertido, particoes: [ano], chave: [], colunas: 3}
  unidades_de_medida: {valor: "R$"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-14
  versao_fetcher: 0.1.0
---

# Vendas por produto

## Resumo
## Ficha técnica
<!-- gerado:ficha -->
## Origem e coleta
## Conteúdo
## Variáveis
| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `produto` | `produto` | texto | Nome do produto vendido | texto | todo |
## No lake
## Cuidados de uso
## Exemplos
## Referências
````

O dicionário de **variáveis** é escrito à mão e cobre todas as colunas do esquema; a **ficha técnica** é gerada do cabeçalho. O `lake.estado` é um destes: `convertido`, `parcial` (com `lake.falta` descrevendo o que falta), `so-bruto` (coletado e não convertido) ou `catalogado` (conhecido e não coletado). Os campos e as seções estão em [Documentação dos dados](../normas/documentacao-dados.md).

Antes de rodar `docs update` e `docs check`, acrescente o PyYAML (o `test_docs.py` gerado também o exige; o template ainda não o declara): ponha `quantilica-core[docs]` no grupo `dev` do `pyproject.toml` e rode `uv sync --group dev --extra analysis` de novo.

```toml
[dependency-groups]
dev = [
    # ...
    "quantilica-core[docs]>=0.33.0",
]
```

Dois comandos do `quantilica` ajudam (veja [`docs`](../referencia/cli.md#docs)): o esquema de referência sai de uma conversão real e a ficha técnica é reescrita a partir do cabeçalho.

```bash
uv run quantilica docs schema exemplo --lake /dados/lake --out docs/datasets
uv run quantilica docs update .
uv run quantilica docs check .
```

```text
✓ vendas: gravado (3 colunas, 1 arquivos)
✓ vendas.md: atualizada
✓ 1 dataset(s) de exemplo documentado(s); 0 aviso(s).
```

O teste gerado, `tests/test_docs.py`, chama `assert_fetcher_docs` do `quantilica-core` em modo estrito: falta de página, esquema sem página, cabeçalho fora do formato, seção faltando ou fora de ordem, partições que divergem do conversor e dicionário que não cobre as colunas reprovam o CI. A página é pública: nada de máquinas, caminhos locais ou agendamentos. Quando uma mudança altera o que o coletor baixa ou como converte, a página afetada muda **no mesmo commit**.

## 8. Testes

A suíte gerada cobre o que a norma exige de qualquer coletor:

| Arquivo | O que confere |
|---|---|
| `test_catalog.py` | Cada grupo é um `dataset_id` válido; o arquivo bruto segue a norma (pasta igual ao grupo, prefixo igual à pasta, id igual ao nome sem carimbo); o trimestre é `T3`, nunca `T03`; o `DataRepository` herda do core |
| `test_registry_info.py` | O `FetcherInfo` está declarado e a distribuição e o repositório seguem a regra `<id>-fetcher` |
| `test_cli_import_guard.py` | Sem o host (`typer`, `rich`, `quantilica`), o `cli.py` sai com `1` e a instrução de instalação; um erro de importação interno do plugin não é engolido |
| `test_convert_import_guard.py` | Sem o extra `analysis`, `convert` sai com `1`, sem traceback e sem `pip install` |
| `test_lake.py` | O conversor declara o `source_id` e converte uma pasta vazia sem erro |
| `test_docs.py` | A documentação dos dados, como na seção anterior |

Acrescente os seus: o parser e o conversor, com arquivos pequenos em `tests/fixtures/` ou criados em `tmp_path`, sem rede. Um teste de conversão do exemplo:

```python
def test_converte_vendas(tmp_path: Path) -> None:
    """Um CSV anual vira um Parquet em ``ano=<ano>``."""
    pasta = tmp_path / "raw" / "vendas"
    pasta.mkdir(parents=True)
    (pasta / "vendas_2025@20260115.csv").write_text(
        'produto;valor\narroz;"10,50"\n', encoding="utf-8"
    )

    res = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert res.converted == 1
    assert not res.errors
    parquets = (tmp_path / "lake" / "exemplo" / "vendas").rglob("*.parquet")
    assert [p.parent.name for p in parquets] == ["ano=2025"]
```

Antes de cada commit: `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`. A meta é 80% de cobertura em código novo, e o `pyright` roda como aviso na CI (veja [Contribuir](../contribuir.md#padrões-técnicos-para-prs-em-código)).

## 9. README e CHANGELOG

- **`README.md`**: o gerado já traz instalação (`quantilica install exemplo`, com e sem o extra), uso da CLI, como verificar a atestação do build e a licença. Complete com uma seção de datasets e o que a fonte tem de particular; o padrão está em [Padrão de Documentação](../normas/escrita.md).
- **`CHANGELOG.md`**: formato [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e [SemVer](https://semver.org/lang/pt-BR/), com a entrada `## [0.1.0] - AAAA-MM-DD` já criada. Escreva o efeito para quem usa o pacote, não o diff. O repositório é público, e o histórico fica para sempre: o changelog, o README e as mensagens de commit **não citam** planos internos, infraestrutura, repositórios privados nem caminhos de máquina ([o que um changelog nunca cita](../normas/changelog.md#51-o-que-um-changelog-nunca-cita)). O workflow `public-hygiene.yml`, gerado com o pacote, confere isso a cada push e PR.

## 10. Pisos de dependências e suíte isolada

O piso de uma dependência é a **menor versão com a qual a suíte passa**, não a versão que estava instalada quando você escreveu o código. A CI comum só resolve as versões mais novas e não vê um piso falso; por isso o `test.yml` gerado chama o workflow compartilhado com `piso: informative`, que instala as menores versões que o `pyproject.toml` permite. Teste na sua máquina, num ambiente que o `uv` cria e descarta, sem as fontes locais:

```bash
uv run --isolated --no-sources --resolution lowest-direct --group dev --extra analysis pytest -q
```

O piso do template é um ponto de partida. O template ainda gera `quantilica-analytics>=0.7.0`, mas o `lake.py` gerado já usa o `DatasetSpec`, que só existe a partir da 0.9.0 do `quantilica-analytics`: com o piso gerado a suíte falha já no pacote recém-criado. Suba o piso para `>=0.9.0` logo depois de gerar o pacote, **no mesmo commit** em que o código passou a usar o `DatasetSpec`. Repita o comando até a suíte passar, suba o piso da dependência responsável e acrescente o motivo ao `CHANGELOG.md` quando a dependência for interna. Quando o piso estiver correto, troque `informative` por `blocking` no `test.yml` ([Habilitar o job piso](../normas/pyproject.md#habilitar-o-job-piso-no-testyml)).

Antes de cada tag, a mesma checagem sem as fontes locais, com as dependências resolvidas a partir do registro:

```bash
uv run --isolated --no-sources --group dev --extra analysis pytest -q
```

## 11. Publicar a primeira versão

Os coletores seguem o **Fluxo B** da norma de [Publicação e Release](../normas/publicacao.md): uma release no GitHub com o wheel e o sdist, e um índice próprio de pacotes (não o PyPI). O usuário instala com `quantilica install exemplo`.

Os passos 2 a 6 dependem de quem mantém a organização (repositório, segredos, tag e índice); preparar o pacote e abrir o PR do registro é com você.

1. **O repositório.** `Quantilica/exemplo-fetcher`, público, com o nome da distribuição. A criação do repositório na organização, os segredos do GitHub (o `INDEX_DISPATCH_TOKEN`, que avisa o índice de uma release nova, e a lista de termos do `public-hygiene`) e a primeira release dependem de quem mantém a organização. Abra a issue de nova fonte ([Contribuir](../contribuir.md#2-sugerir-uma-nova-fonte-de-dados)) e ofereça o pacote pronto.
2. **O CI verde.** `test.yml` (matriz reduzida, Python 3.12 e 3.13, no push e no PR; completa, com o 3.14, na tag e no agendamento semanal) e `public-hygiene.yml`.
3. **A versão.** A entrada do `CHANGELOG.md` existe antes da tag; a versão do `pyproject.toml` bate com ela. O commit de release altera só esses dois arquivos, separado dos commits de funcionalidade (veja o [isolamento do commit de release](../normas/publicacao.md#43-regra-de-isolamento-absoluto-do-commit-de-release-zero-feature-release)).
4. **A tag.** `git tag v0.1.0 && git push origin v0.1.0`. O `publish.yml` compila o wheel e o sdist, extrai o `METADATA`, atesta a procedência (SLSA) e cria a release no GitHub; depois avisa o índice. A release leva o wheel, o `.metadata` e o sdist.
5. **O registro e o índice.** Para o coletor entrar no índice e no registro público, o id ganha uma seção no `registro.toml` do repositório [`quantilica-index`](https://github.com/Quantilica/quantilica-index), por PR (`docs_pasta` indica a seção da fonte neste site). A página `fontes/<pasta>/exemplo-fetcher.md` deste site é conferida contra o registro nos dois sentidos, e a documentação dos dados do coletor é importada no build, a partir da última tag.
6. **A conferência.** O índice atualiza, em geral, em poucos minutos depois do aviso. Num ambiente limpo:

```bash
uv tool install quantilica-cli
quantilica install exemplo --extra analysis
quantilica exemplo list
gh attestation verify exemplo_fetcher-0.1.0-py3-none-any.whl --repo Quantilica/exemplo-fetcher
```

## Checklist final

- [ ] O id respeita a regra de nomes e o `FetcherInfo` está completo (órgão, licença, `homepage`, cadência; `redistribuicao` avaliada).
- [ ] Cada grupo do catálogo é um `dataset_id` válido, e o `id` das entradas vem de `entry_id`, não do teclado.
- [ ] O `DataRepository` não sobrescreve `path_for_entry`, e o download passa pelo `FetcherApp` (com manifesto).
- [ ] `typer`, `rich` e `quantilica-cli` fora de `[project.dependencies]`; `polars` e `quantilica-analytics` só no extra `analysis`; o `quantilica.cli` só é importado em `plugin.py`.
- [ ] Os entry points `quantilica.fetchers` e `quantilica.lake` estão no `pyproject.toml`; a regra `quantilica.renomeacoes` só existe se uma versão renomeia o bruto.
- [ ] `datasets()` do conversor lista tudo o que ele grava no lake, e só isso.
- [ ] `docs/README.md` e uma página por dataset, com o esquema de referência; `quantilica docs check .` sem erro e `tests/test_docs.py` em `strict=True`; `quantilica-core[docs]` no grupo `dev`.
- [ ] A página de dados, o `README.md` e o `CHANGELOG.md` sem termos internos, caminhos de máquina, tokens ou nomes de repositórios privados.
- [ ] `uv run ruff check . && uv run ruff format --check . && uv run pytest -q` passam.
- [ ] Pisos revisados: a suíte passa com `--resolution lowest-direct` e com `--isolated --no-sources`.
- [ ] Entrada do `CHANGELOG.md` e versão do `pyproject.toml` conferem; a tag é `vX.Y.Z`.
- [ ] A release tem o wheel, o `.metadata` e o sdist; `quantilica install <id>` funciona num ambiente limpo.

## Saiba mais

- [Padronização de CLI para Fetchers](../normas/cli-fetchers.md) e o [checklist de novos fetchers](../normas/cli-fetchers.md#12-checklist-para-novos-fetchers).
- [Referência da CLI](../referencia/cli.md) e [Variáveis de ambiente](../referencia/variaveis-de-ambiente.md).
- [`quantilica-core`](../fundacoes/quantilica-core.md), [`quantilica-analytics`](../fundacoes/quantilica-analytics.md) e [`quantilica-cli`](../fundacoes/quantilica-cli.md): as bibliotecas que o coletor usa.
- [Contribuir](../contribuir.md): issues, PRs e padrões do repositório.
