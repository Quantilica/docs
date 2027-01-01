---
title: Ler o lake com DuckDB e Polars
description: "Como consultar o lake de Parquet particionado em Hive com DuckDB e Polars: layout, descritor, proveniência, partições, versão vigente, tipos e erros comuns."
---

# Ler o lake com DuckDB e Polars

> **Tempo estimado:** 15 minutos. **Pacotes:** `duckdb` e `polars`; para os atalhos desta página, também `quantilica-analytics` e `quantilica-sql[lake]`.

O lake é a camada de Parquet particionado em Hive onde moram os dados volumosos do ecossistema (microdados do DATASUS, RAIS e CAGED, CNPJ da Receita Federal e outros). Este guia é o lado de **quem consome**: já existe um lake no disco e você quer ler, filtrar e agregar. Para montar um lake do zero, veja [Montar o lake numa máquina nova](lake-maquina-nova.md); o contrato completo está em [Padronização de Lake Hive](../normas/lake.md).

Os exemplos usam um lake sintético da fonte `exemplo`, com dois datasets: `vendas` (particionado por `ano` e `mes`) e `lojas` (sem partição, tudo em texto). Os caminhos são relativos a uma pasta `lake/`; troque pela raiz do seu lake (veja [Onde está o lake](#onde-esta-o-lake)). As saídas mostradas são as de uma execução real desses exemplos.

## O que instalar {#o-que-instalar}

Ler o lake não exige nada do ecossistema: o layout é Parquet com partições Hive, e qualquer leitor que entenda isso serve.

| Para | Instale |
|---|---|
| Ler com DuckDB e Polars | `uv add duckdb polars pyarrow` |
| `scan_dataset`, `duckdb_view_sql` e `check_dataset` | `quantilica-analytics` |
| Uma view DuckDB por dataset (`<fonte>.<alias>`) | `quantilica-sql` com o extra `lake` |
| `select_current` e `lake_root` | `quantilica-core` (já vem com os dois acima) |

O `quantilica-analytics` e o `quantilica-sql` estão no índice da Quantilica, não no PyPI:

```bash
uv add quantilica-analytics "quantilica-sql[lake]" \
    --index https://index.quantilica.com/simple/ \
    --index-strategy unsafe-best-match
```

O `quantilica-sql` instala também o driver do PostgreSQL (`psycopg`), mas a leitura do lake não abre conexão com banco nenhum.

## Onde está o lake {#onde-esta-o-lake}

A raiz do lake sai, nesta ordem, de:

1. a variável de ambiente `QUANTILICA_LAKE_DIR`;
2. `$QUANTILICA_DATA_DIR/lake`;
3. `$XDG_DATA_HOME/quantilica/lake` ou, sem essa variável, `~/.local/share/quantilica/lake`.

Variável vazia vale como ausente (a lista das variáveis do ecossistema está na [referência de variáveis de ambiente](../referencia/variaveis-de-ambiente.md)). Para ver o que o seu ambiente resolve:

```python
from quantilica.core.lake import lake_root

print(lake_root())
```

Os comandos `convert` e `pipeline` dos coletores gravam nessa raiz, a menos que você passe `--lake`. Se você montou o lake em outro lugar, aponte a variável para ele (por exemplo, `export QUANTILICA_LAKE_DIR=/dados/lake`) e os atalhos abaixo passam a achá-lo.

## O que há dentro do lake {#layout}

O caminho de um Parquet diz de onde ele veio e a que partição pertence:

```text
lake/
└── exemplo/                          # fonte (source_id)
    ├── lojas/                        # dataset (dataset_id)
    │   ├── _dataset.json
    │   └── lojas.parquet
    └── vendas/
        ├── _dataset.json             # descritor: partições, tipos, alias
        ├── ano=2025/                 # partição Hive: chave=valor
        │   ├── mes=01/
        │   │   └── vendas_2025-01.parquet    # <file_key>[-NNN].parquet
        │   └── mes=02/
        │       └── vendas_2025-02.parquet
        └── .lock                     # trava de escrita: ignore
```

- **`<fonte>/<dataset>/`**: a fonte é o id do coletor (`inmet`, `pdet`, `datasus`); o dataset é o `dataset_id` da [norma de identificadores](../normas/identificadores.md), o mesmo nome da página de documentação dos dados.
- **`chave=valor/`**: cada nível de pasta é uma partição. A chave é `snake_case` (`ano`, `mes`, `uf`); um valor ausente aparece como `__HIVE_DEFAULT_PARTITION__`.
- **`<file_key>[-NNN].parquet`**: o nome do Parquet é o do arquivo bruto sem a extensão e sem o carimbo `@AAAAMMDD` (`vendas_2025-01@20250320.csv` gera `vendas_2025-01.parquet`). Um arquivo grande pode virar várias partes (`-001`, `-002`...), e um arquivo bruto com vários membros gera `<file_key>__<membro>.parquet`.
- **`.tmp/` e `.lock`** são do escritor: o primeiro guarda arquivos `.parquet.tmp` durante a escrita (o glob `**/*.parquet` não os alcança) e o segundo é a trava. Leitores não precisam deles.

As colunas de partição **não** estão dentro dos arquivos Parquet: o motor as reconstrói a partir dos nomes das pastas. Lendo um arquivo solto você não as vê:

```python
import polars as pl

print(pl.read_parquet("lake/exemplo/vendas/ano=2025/mes=01/vendas_2025-01.parquet").columns)
```

```text
['uf', 'valor']
```

Para ter `ano` e `mes`, leia o dataset inteiro com o particionamento Hive ligado (veja as seções de [DuckDB](#duckdb) e [Polars](#polars)).

### O descritor `_dataset.json` {#descritor}

Todo dataset tem um `_dataset.json` na raiz. É ele que diz quais pastas são partições e que tipo cada uma tem:

```json
{
  "source_id": "exemplo",
  "dataset_id": "vendas",
  "alias": "vendas",
  "partition_keys": ["ano", "mes"],
  "partition_types": {"ano": "int", "mes": "varchar"},
  "partition_source": "file",
  "contract_id": null,
  "contract_version": null,
  "converter": "exemplo-fetcher",
  "layout_version": 1
}
```

(O arquivo real traz as listas em várias linhas.) `alias` é o nome da view SQL do dataset, derivado do `dataset_id` trocando `-` por `_` (`rais-vinculos` vira `rais_vinculos`). `partition_types` usa o vocabulário `varchar`, `int`, `smallint`, `double`, `date` e `boolean`; veja a [norma](../normas/lake.md#4-descritor-_datasetjson) para os campos um a um. Ler o descritor é só ler um JSON:

```python
import json
from pathlib import Path

descritor = json.loads(Path("lake/exemplo/vendas/_dataset.json").read_text(encoding="utf-8"))
print(descritor["alias"], descritor["partition_keys"], descritor["partition_types"])
```

```text
vendas ['ano', 'mes'] {'ano': 'int', 'mes': 'varchar'}
```

### De onde veio cada Parquet: a proveniência {#proveniencia}

O rodapé de cada Parquet carrega chaves `quantilica.*` com a origem do dado: o arquivo bruto (`origin_file`), o SHA-256 dele (`origin_sha256`), a data da conversão (`converted_at`) e o conversor, entre outras. A tabela completa está na [norma](../normas/lake.md#3-metadados-obrigatórios-do-parquet) e a ideia em [Proveniência & Manifestos](../conceitos/proveniencia.md). O DuckDB lê esse rodapé sem abrir os dados:

```python
import duckdb

duckdb.sql("""
    select regexp_extract(file_name, '[^/]+$') as arquivo,
           max(decode(value)) filter (where decode(key) = 'quantilica.origin_file') as origem,
           left(max(decode(value)) filter (where decode(key) = 'quantilica.origin_sha256'), 12) as sha256
    from parquet_kv_metadata('lake/exemplo/vendas/**/*.parquet')
    group by file_name
    order by file_name
""").show()
```

```text
┌────────────────────────┬─────────────────────────────┬──────────────┐
│        arquivo         │           origem            │    sha256    │
│        varchar         │           varchar           │   varchar    │
├────────────────────────┼─────────────────────────────┼──────────────┤
│ vendas_2025-01.parquet │ vendas_2025-01@20250320.csv │ 17315bb7314b │
│ vendas_2025-02.parquet │ vendas_2025-02@20250310.csv │ a37022900a90 │
└────────────────────────┴─────────────────────────────┴──────────────┘
```

Com isso você sabe qual versão do arquivo bruto está no lake (aqui, a de 2025-01 é a de 20 de março) e consegue conferir o hash contra o `.manifest.json` do bruto.

## Achar o dataset certo {#achar-o-dataset}

O identificador de um dataset é `<fonte>/<dataset_id>`. Quatro caminhos levam até ele:

1. **As páginas de dados.** Cada coletor com documentação publicada tem, na página da fonte, uma seção **Dados** com uma página por dataset: a ficha técnica (partições, chave, cobertura, licença), o dicionário de todas as variáveis, os cuidados de uso e uma consulta de exemplo. Por exemplo, [`inmet/bdmep`](../fontes/clima/inmet-fetcher/dados/datasets/bdmep.md), dentro da página do [inmet-fetcher](../fontes/clima/inmet-fetcher.md). A ficha traz o estado do dataset no lake (`convertido`, `parcial`, `so-bruto` ou `catalogado`; veja o [glossário](../glossario.md#estado-de-dataset)): só os dois primeiros têm Parquet. O catálogo de coletores está em [Fontes de dados](../fontes/index.md).
2. **O catálogo do coletor.** `quantilica <fonte> list` mostra os grupos do coletor e as entradas que o `sync` baixaria; o nome do grupo é o do dataset no caso comum, em que uma pasta do bruto alimenta um dataset do lake ([Identificadores de dataset](../normas/identificadores.md#4-relações-entre-bruto-e-lake)):

    ```text
    $ quantilica inmet list
              bdmep — Banco de Dados Meteorológicos para Ensino e Pesquisa
    ┏━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
    ┃ ID         ┃ Partição ┃ Extensão ┃ URL                                       ┃
    ┡━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
    │ bdmep-2000 │ 2000     │ zip      │ https://portal.inmet.gov.br/uploads/dado… │
    ```

3. **O que já está no disco.** Com o `quantilica-sql[lake]`, `quantilica sql lake status` lista fonte, dataset, número de arquivos e tamanho (a raiz sai de `QUANTILICA_LAKE_DIR` ou de `--lake`):

    ```text
    ┏━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━┳━━━━━┓
    ┃ Fonte   ┃ Dataset ┃ Arquivos ┃ MB  ┃
    ┡━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━╇━━━━━┩
    │ exemplo │ lojas   │ 1        │ 0.0 │
    │ exemplo │ vendas  │ 2        │ 0.0 │
    ```

    Sem o pacote, basta listar os descritores:

    ```python
    from pathlib import Path

    for descritor in sorted(Path("lake").glob("*/*/_dataset.json")):
        print(descritor.parent.relative_to("lake").as_posix())
    ```

    ```text
    exemplo/lojas
    exemplo/vendas
    ```

4. **O esquema real das colunas.** `quantilica docs schema <fonte> --lake <raiz> --out <pasta>` lê o lake e grava um `<dataset>.schema.json` por dataset, com as partições, as colunas, os tipos e o período de cada coluna (precisa de `quantilica-core[docs]`; a opção `--dataset` limita a um dataset). É o mesmo arquivo que as páginas de dados usam para conferir o dicionário de variáveis. Sem o comando, `describe` no DuckDB ou `collect_schema()` no Polars respondem a mesma pergunta (veja abaixo).

## Ler com DuckDB {#duckdb}

### Direto, com `read_parquet`

```python
import duckdb

duckdb.sql("""
    select ano, mes, sum(valor) as total, count(*) as linhas, count(valor) as com_valor
    from read_parquet(
        'lake/exemplo/vendas/**/*.parquet',
        hive_partitioning = true,
        hive_types = {'ano': 'INTEGER', 'mes': 'VARCHAR'}
    )
    group by all
    order by all
""").show()
```

```text
┌───────┬─────────┬────────┬────────┬───────────┐
│  ano  │   mes   │ total  │ linhas │ com_valor │
│ int32 │ varchar │ double │ int64  │   int64   │
├───────┼─────────┼────────┼────────┼───────────┤
│  2025 │ 01      │  225.0 │      3 │         3 │
│  2025 │ 02      │  200.0 │      3 │         2 │
└───────┴─────────┴────────┴────────┴───────────┘
```

Três cuidados valem para todo dataset:

- **Um dataset por glob.** O caminho vai até a pasta do dataset (`lake/<fonte>/<dataset>/**/*.parquet`). Um glob que pegue mais de um dataset junta esquemas diferentes e falha ([erros comuns](#erros-comuns)).
- **`hive_partitioning = true`** transforma as pastas `chave=valor` em colunas.
- **`hive_types`** fixa o tipo das partições, como no descritor. Sem ele o DuckDB infere o tipo pelos valores que encontra: `mes=01` e `mes=02` ficam texto, mas um recorte que só tenha `mes=10` e `mes=11` viria como inteiro, e o tipo da coluna mudaria conforme o pedaço lido.

`describe` mostra o esquema sem ler os dados:

```python
import duckdb

duckdb.sql("""
    describe select * from read_parquet('lake/exemplo/vendas/**/*.parquet', hive_partitioning = true)
""").show()
```

### Uma view por dataset, tipada pelo descritor

O `quantilica-analytics` gera o `CREATE VIEW` com os tipos e as opções certas (`hive_types` do descritor e `union_by_name`, que junta as colunas de todos os arquivos):

```python
from pathlib import Path

import duckdb
from quantilica.analytics.lake import duckdb_view_sql

con = duckdb.connect()
con.execute(duckdb_view_sql(Path("lake/exemplo/vendas")))
con.sql("select uf, valor, ano, mes from vendas where mes = '01' order by uf").show()
```

A view leva o `alias` do descritor; passe `view_name` para outro nome. Ela vale para um dataset por vez.

### Todas as views de uma vez: `<fonte>.<alias>`

O `quantilica-sql[lake]` percorre a raiz do lake e cria uma view por dataset, num esquema com o nome da fonte (`-` vira `_`, então `rfb-cnpj` vira `rfb_cnpj`). Cada view traz também a coluna `_arquivo`, com o nome do Parquet de origem de cada linha:

```python
from quantilica_sql.lake import connect_lake

con = connect_lake()   # usa lake_root(); passe um Path para outra raiz
con.sql("select * from exemplo.vendas order by ano, mes, uf").show()
con.sql("""
    select ano, mes, sum(valor) as total
    from exemplo.vendas
    group by all
    order by all
""").show()
```

```text
┌───────┬─────────┬────────┐
│  ano  │   mes   │ total  │
│ int64 │ varchar │ double │
├───────┼─────────┼────────┤
│  2025 │ 01      │  225.0 │
│  2025 │ 02      │  200.0 │
└───────┴─────────┴────────┘
```

`connect_lake` respeita `QUANTILICA_DUCKDB_MEMORY` (por exemplo, `8GB` ou `80%`) e `QUANTILICA_DUCKDB_THREADS`. Numa conexão que você abre à mão com `duckdb.connect()`, essas variáveis não valem: use `SET memory_limit = '8GB'`. O resultado sai como tabela do Polars com `.pl()` (precisa do `pyarrow`).

## Ler com Polars {#polars}

`scan_parquet` é preguiçoso: monta o plano e só lê o que a consulta pede. Passe o glob de **um** dataset, ligue o particionamento Hive e declare o tipo das partições:

```python
import polars as pl

lf = pl.scan_parquet(
    "lake/exemplo/vendas/**/*.parquet",
    hive_partitioning=True,
    hive_schema={"ano": pl.Int64, "mes": pl.String},
)
print(lf.collect_schema())
print(
    lf.group_by("ano", "mes")
    .agg(pl.col("valor").sum().alias("total"), pl.len().alias("linhas"))
    .sort("ano", "mes")
    .collect()
)
```

```text
Schema({'uf': String, 'valor': Float64, 'ano': Int64, 'mes': String})
shape: (2, 4)
┌──────┬─────┬───────┬────────┐
│ ano  ┆ mes ┆ total ┆ linhas │
│ ---  ┆ --- ┆ ---   ┆ ---    │
│ i64  ┆ str ┆ f64   ┆ u32    │
╞══════╪═════╪═══════╪════════╡
│ 2025 ┆ 01  ┆ 225.0 ┆ 3      │
│ 2025 ┆ 02  ┆ 200.0 ┆ 3      │
└──────┴─────┴───────┴────────┘
```

Sem o `hive_schema`, o Polars infere o tipo das partições, e `mes=01` vira o inteiro `1`: o zero à esquerda se perde e `pl.col("mes") == "01"` falha com `cannot compare string with numeric type (i64)`. O atalho do `quantilica-analytics` já lê o descritor e aplica os tipos declarados:

```python
from pathlib import Path

import polars as pl
from quantilica.analytics.lake import scan_dataset

lf = scan_dataset(Path("lake/exemplo/vendas"))
print(lf.filter(pl.col("mes") == "01").select("uf", "valor", "ano", "mes").collect())
```

`scan_dataset` também resolve um problema que `scan_parquet` sozinho tem: quando os arquivos de um dataset não têm o mesmo esquema (uma coluna que a fonte passou a publicar em anos recentes, um tipo que mudou), ele lê arquivo por arquivo e combina por nome de coluna, com nulos onde a coluna não existe. O `scan_parquet` puro adota o esquema do primeiro arquivo e recusa os demais.

## Partições e pushdown {#particoes-e-pushdown}

Filtrar por uma coluna de partição faz o motor **pular arquivos** sem abri-los; filtrar por uma coluna comum usa as estatísticas de cada grupo de linhas do Parquet para pular pedaços; escolher só as colunas de que precisa evita ler e descomprimir o resto. É por isso que o desenho do filtro importa mais do que a máquina. O plano mostra o efeito. No DuckDB:

```python
import duckdb

consulta = """
    select sum(valor)
    from read_parquet(
        'lake/exemplo/vendas/**/*.parquet',
        hive_partitioning = true,
        hive_types = {'ano': 'INTEGER', 'mes': 'VARCHAR'}
    )
    where mes = '01'
"""
print(duckdb.sql("explain " + consulta).fetchall()[0][1])
```

```text
╭─ Read Parquet ───────────╮
│ Function: READ_PARQUET   │
│ Projections: valor       │
│ File Filters: mes = '01' │
│ Scanning Files: 1/2      │
│ ~3 rows                  │
╰──────────────────────────╯
```

(O plano completo tem mais dois nós, a projeção e a soma; aqui está o da leitura.) `Scanning Files: 1/2` diz que um dos dois arquivos nem foi aberto, e `Projections: valor` que só a coluna pedida foi lida. No Polars, `lf.filter(pl.col("mes") == "01").select("valor").sum().explain()` lista só o Parquet da partição `mes=01` no `SCAN` e `PROJECT 2/4 COLUMNS` (o `valor` mais a coluna do filtro).

Regras práticas:

- Filtre pelas **colunas de partição** sempre que a pergunta permitir (`ano`, `mes`, `uf`...): a página de dados do dataset lista quais são.
- Selecione só as colunas necessárias; evite `select *` em dataset grande.
- Em Polars, prefira `scan_*` e `lazy()` a `read_*`, e `collect(engine="streaming")` quando o resultado não cabe na memória. Mais detalhes em [Parquet + Polars](../conceitos/parquet-polars.md#workflows-eficientes-em-memória).

## Versão vigente e viagem no tempo {#versao-vigente}

O lake guarda **uma versão por arquivo bruto: a vigente**. Quando a fonte republica um arquivo, o coletor grava a versão nova ao lado da antiga no bruto, cada uma com o seu carimbo `@AAAAMMDD` e o seu `.manifest.json`; nada se apaga ([Convenções de Armazenamento](../conceitos/storage.md)). Quem decide qual versão alimenta o lake é a função `select_current` do `quantilica-core`, que agrupa os arquivos por pasta e `file_key` e fica com o de maior carimbo (arquivo sem carimbo é o mais antigo; formatos gêmeos da mesma publicação ficam juntos):

```python
from quantilica.core.lake import select_current

# select_current(paths, *, exclude=None, root=None) -> list
print(select_current([
    "exemplo/vendas/vendas_2025-01@20250210.csv",
    "exemplo/vendas/vendas_2025-01@20250320.csv",
]))
```

```text
['exemplo/vendas/vendas_2025-01@20250320.csv']
```

Na linha de comando é o `quantilica lake select --raw <bruto> --out <vigente>`, que monta uma pasta só com as versões vigentes (por hardlink, sem ocupar espaço) e é o passo que antecede o `build`. O Parquet do lake é regravado quando a versão vigente muda: `vendas_2025-01.parquet` passou a vir de `@20250320`, como mostra o rodapé na [seção de proveniência](#proveniencia).

O lake **não tem** uma função "como era em tal data". As duas saídas estão uma camada abaixo:

- **Qual versão alimentou a minha análise?** Guarde o `origin_file` e o `origin_sha256` do rodapé (consulta acima) e o `.manifest.json` do bruto. O manifesto prova o conteúdo; veja a [receita de time travel](receitas/time-travel.md).
- **Reconstruir o lake como estava numa data.** Escolha as versões do bruto até a data de corte e construa um lake à parte com elas. O carimbo é a data em que a **fonte** publicou o arquivo, não a de download (a de download está em `fetched_at` do manifesto):

    ```python
    import re
    from pathlib import Path

    from quantilica.core.lake import select_current

    raiz = Path("bruto")   # a raiz do bruto: uma pasta por fonte
    todos = sorted(p.relative_to(raiz).as_posix() for p in raiz.rglob("*") if p.is_file())


    def ate(corte: str) -> list[str]:
        """Arquivos publicados até `corte` (AAAAMMDD); sem carimbo, entram."""
        return [p for p in todos if not (m := re.search(r"@(\d{8})", p)) or m[1] <= corte]


    print(select_current(ate("20250301")))   # como a fonte estava em 2025-03-01
    print(select_current(todos))             # vigente hoje

    # Uma pasta só com a seleção de 2025-03-01 (hardlink; entre volumes, use shutil.copy2)
    destino = Path("bruto-2025-03-01")
    for rel in select_current(ate("20250301")):
        (destino / rel).parent.mkdir(parents=True, exist_ok=True)
        (destino / rel).hardlink_to(raiz / rel)
    ```

    ```text
    ['exemplo/lojas/lojas@20250301.csv', 'exemplo/vendas/vendas_2025-01@20250210.csv']
    ['exemplo/lojas/lojas@20250301.csv', 'exemplo/vendas/vendas_2025-01@20250320.csv', 'exemplo/vendas/vendas_2025-02@20250310.csv']
    ```

    A pasta nova (com os manifestos, que `select_current` mantém quando estão na lista) é a entrada de um `build` que grava num lake diferente do atual: `quantilica lake build --input bruto-2025-03-01 --lake lake-2025-03-01`. O `build` usa o conversor instalado de cada fonte (`quantilica install <fonte> --extra analysis`). O passo a passo do `select`, do `build` e do `audit` está em [Montar o lake numa máquina nova](lake-maquina-nova.md).
- **Banco de dados.** Para o SIDRA carregado no PostgreSQL com o `quantilica-sql`, a função `dados_em(data, tabela)` já faz a consulta no tempo: veja [Reproduzir um paper de 2019](receitas/time-travel.md).

## Tipos e nulos {#tipos-e-nulos}

- **Partições** têm o tipo do descritor (`int`, `varchar`...). Códigos como `mes="01"` ou `uf="SP"` são texto de propósito. Declare o tipo ao ler (`hive_types`, `hive_schema`) ou use os atalhos que o fazem por você.
- **Colunas de dados** têm o tipo fixo do [contrato de colunas](../conceitos/contratos-de-dados.md) do dataset (página de dados, seção "No lake"): nos datasets com contrato tipado, o Parquet já chega com data, decimal e inteiros convertidos — incluindo vírgula decimal, prefixos como `R$` e sentinelas da fonte. Nos datasets sem contrato tipado, as colunas podem chegar como **texto**, com vírgula decimal e marcadores como `n/d`; nesse caso, o exemplo abaixo converte tolerando o que não for número. Identificadores com zero à esquerda (CNPJ, CEP, códigos do IBGE, CBO, NCM) ficam sempre como texto: **não** converta para inteiro.

    ```python
    import duckdb
    import polars as pl

    duckdb.sql("""
        select codigo,
               try_cast(replace(faturamento, ',', '.') as double) as faturamento
        from read_parquet('lake/exemplo/lojas/**/*.parquet')
    """).show()

    print(
        pl.scan_parquet("lake/exemplo/lojas/**/*.parquet")
        .with_columns(pl.col("faturamento").str.replace(",", ".").cast(pl.Float64, strict=False))
        .collect()
    )
    ```

    ```text
    ┌─────────┬─────────────┐
    │ codigo  │ faturamento │
    │ varchar │   double    │
    ├─────────┼─────────────┤
    │ 00123   │      1234.5 │
    │ 00456   │       980.0 │
    │ 07890   │        NULL │
    └─────────┴─────────────┘
    ```

    O `n/d` virou nulo (`try_cast` e `strict=False` devolvem nulo em vez de falhar), e `00123` continuou com os zeros.
- **Nulo não é zero.** Valor ausente na fonte vira nulo no lake, segundo a regra do conversor (o INMET, por exemplo, publica `-9999` ou campo vazio, e ambos viram nulo; está na página de dados do `bdmep`). `sum`, `avg` e `mean` ignoram nulos, e `count(coluna)` conta só os preenchidos, enquanto `count(*)` conta as linhas: na consulta do DuckDB acima, `mes = 02` tem 3 linhas e 2 valores.
- **Coluna ausente na era do arquivo.** Num dataset com contrato tipado, a coluna declarada que a fonte não publicou naquele ano **não** vira coluna toda nula: ela é omitida do Parquet e registrada em `quantilica.missing_columns`. Leitores que unem por nome (`union_by_name`, `scan_dataset`) recompõem a coluna como nulos com o tipo do contrato — ausente no arquivo é diferente de coluna presente e toda nula.
- **Conversão com perda.** Quando o conversor aplica um tipo e algum valor não converte, o rodapé do Parquet guarda a contagem por coluna em `quantilica.cast_nulls` (um JSON; a chave só existe quando houve valores convertidos para nulo) e o detalhamento em `quantilica.cast_report`. Se a sua conta depende de uma coluna, confira o rodapé e a seção "No lake" da página do dataset.

## Desempenho {#desempenho}

O ganho vem do formato (colunar, comprimido, com estatísticas) e das partições; [Parquet + Polars](../conceitos/parquet-polars.md) mostra os números medidos de CSV contra Parquet. Em dataset grande:

- Reduza o que lê: partição no filtro, colunas listadas, `limit` ao explorar.
- Agregue no motor e leve para o Python só o resultado. No DuckDB, `COPY (select ...) TO 'saida.parquet' (FORMAT parquet)` grava o agregado sem passar pela memória do Python.
- Limite memória e threads do DuckDB quando dividir a máquina com outras tarefas: `QUANTILICA_DUCKDB_MEMORY` e `QUANTILICA_DUCKDB_THREADS` (em `connect_lake`) ou `SET memory_limit` e `SET threads` (em conexão própria).
- Um dataset com colunas que mudaram ao longo dos anos lê um pouco mais devagar com `union_by_name` (uma leitura de rodapé por arquivo). É o custo de enxergar todas as colunas.

## Erros comuns {#erros-comuns}

### `Hive partition mismatch`, `schema mismatch in glob` e `extra column in file outside of expected schema` {#erro-glob}

O glob pegou arquivos de datasets diferentes (por exemplo, `lake/**/*.parquet`, que junta `lojas` e `vendas`), ou de um mesmo dataset cujas colunas mudaram entre os arquivos. Lendo `lake/**/*.parquet` do lake de exemplo, as mensagens reais são:

```text
Binder Error: Hive partition mismatch between file "lake/exemplo/lojas/lojas.parquet" and
"lake/exemplo/vendas/ano=2025/mes=01/vendas_2025-01.parquet"
```

```text
SchemaError: extra column in file outside of expected schema: uf, hint: specify this column in the schema,
or pass extra_columns='ignore' in scan options. File containing extra column:
'lake/exemplo/vendas/ano=2025/mes=01/vendas_2025-01.parquet'.
```

A primeira é do DuckDB e a segunda do Polars. Quando o problema é um mesmo dataset com colunas que mudaram de um arquivo para outro, o DuckDB diz (caminhos abreviados):

```text
Invalid Input Error: Failed to read file ".../ano=2025/c.parquet": schema mismatch in glob:
column "a" was read from the original file ".../ano=2025/a.parquet", but could not be found in
file ".../ano=2025/c.parquet".
Candidate names: c
If you are trying to read files with different schemas, try setting union_by_name=True
```

Leia um dataset por vez. Se o esquema variar dentro do dataset, use `union_by_name = true` no DuckDB (a view do `duckdb_view_sql` e o `connect_lake` já usam) ou o `scan_dataset` no Polars.

### A partição `mes` virou `1`, ou o filtro `mes = '01'` falha ou não acha nada {#erro-zero-a-esquerda}

O tipo da partição foi inferido (inteiro) em vez de lido do descritor. Declare `hive_types` no DuckDB, `hive_schema` no Polars, ou use `duckdb_view_sql`, `connect_lake` e `scan_dataset`.

### As colunas `ano` e `mes` não existem {#erro-colunas-de-particao}

Você leu um Parquet solto (`read_parquet` de um arquivo) ou esqueceu `hive_partitioning`. As colunas de partição vêm do caminho, não do arquivo. Leia o dataset pelo glob da pasta, com o particionamento ligado.

### `Catalog Error: Table with name "exemplo.vendas" does not exist because schema "exemplo" does not exist` {#erro-lake-vazio}

O `connect_lake` olhou para uma raiz sem dados: `QUANTILICA_LAKE_DIR` aponta para o lugar errado ou o lake ainda não foi montado. Confira com `print(lake_root())` e com `ls` na raiz. Atenção: o `connect_lake` cria a pasta `.tmp` dentro da raiz, mesmo que ela não existisse, então um caminho digitado errado deixa uma pasta vazia para trás.

### O lake está sendo atualizado {#erro-atualizacao}

O `lake build` cria `<fonte>/_em-atualizacao.json` antes de escrever qualquer coisa da fonte e `<fonte>/_build.json`, com o tamanho de cada Parquet, quando a fonte termina sem falhas. O critério de "publicado" é o `_build.json` conferir com os Parquets presentes. O marcador só sai pela API (`lake_audit(clear_marker=True)`, depois de uma auditoria aprovada) ou quando um build não muda nada; o `quantilica lake audit` da CLI não o remove, então um marcador antigo não prova que o lake está incompleto. Depois de copiar um lake de outra máquina, compare o `_build.json` com o que chegou. O `.parquet` nunca aparece pela metade: a escrita é feita num `.parquet.tmp` e publicada por troca atômica.

### Falta de memória {#erro-memoria}

Veja [Desempenho](#desempenho). No Polars, use `scan_parquet` e `collect(engine="streaming")`. No DuckDB, limite a memória: o valor aceita unidade (`64GB`, `512MiB`, `80%`), e um valor mal escrito é recusado com uma mensagem como `QUANTILICA_DUCKDB_MEMORY='muito' inválido: use tamanho com unidade (ex.: 64GB, 512MiB, 80%)`.

### Dados pessoais {#erro-dados-pessoais}

O lake espelha a fonte pública sem mascarar colunas, inclusive as que identificam pessoas em microdados publicados pelo órgão. A página de dados de cada dataset lista essas colunas (campo `dados_pessoais`). O uso é responsabilidade de quem consome: leia a [política de dados](../politica-de-dados.md).

## Veja também

- [Montar o lake numa máquina nova](lake-maquina-nova.md): o outro lado, de quem constrói e audita o lake
- [Padronização de Lake Hive](../normas/lake.md): layout, rodapé, descritor e garantias de escrita
- [Convenções de Armazenamento](../conceitos/storage.md): carimbo `@AAAAMMDD` e a camada bruta
- [Parquet + Polars](../conceitos/parquet-polars.md): por que Parquet e como ler com eficiência
- [Proveniência & Manifestos](../conceitos/proveniencia.md): o que o rodapé e o `.manifest.json` provam
- [Referência da CLI](../referencia/cli.md): os comandos `quantilica lake`, `docs` e `manifests`
- [Perguntas frequentes](../faq.md#lake-nao-encontrado) e [Glossário](../glossario.md)
