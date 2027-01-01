---
title: Escrever no lake
description: Como gravar no lake com LakeWriter e DatasetSpec, incluindo arquivos agrupados write_member/write_group, chaves compostas e publicação atômica.
---

# Escrever no lake

Há três níveis de escrita no lake, do declarativo ao direto. A maioria dos conversores usa o primeiro; os outros dois existem para os casos em que ele não basta.

| Nível | API | Quando |
|---|---|---|
| Declarativo | `DatasetSpec` + `SpecLakeConverter` | Arquivo tabular comum (CSV/ZIP/DBF/largura-fixa/Parquet) — o caminho do [coletor novo](novo-fetcher.md#6-o-lake-lakepy) |
| Direto, por arquivo | `LakeWriter.write_duckdb` / `write_polars` | Você já tem o arquivo ou o frame e quer controle total da chamada |
| Direto, agrupado | `LakeWriter.write_member` / `write_group` | Vários brutos pequenos por partição devem virar **um** Parquet (ex.: um arquivo por estado/mês do DATASUS) |

## O caminho declarativo (`DatasetSpec`)

```python
from quantilica.analytics.lake import DatasetSpec, SpecLakeConverter

specs = {
    "vendas": DatasetSpec(
        dataset_id="vendas",
        partition_keys=("ano",),
        partitions_from=ano_do_nome,        # Path -> {"ano": 2025}
        reader="duckdb",                    # duckdb | polars | fixed_width | parquet | dbf
        separator=";",
        encoding="detect",                  # ou um codec nomeado
        contract=contrato("vendas"),        # DataContract, fábrica zero-arg ou None
        required=("produto", "valor"),
        members="*.csv",                    # glob dos membros do ZIP/7z (None = todos)
    ),
}
converter = SpecLakeConverter("exemplo", specs, version=__version__)
```

Pontos que a assinatura não mostra:

- `contract` aceita objeto **ou função sem argumentos**, chamada uma vez por execução de conversão — é o gancho natural para `load_packaged_contract` preguiçoso. `None` mantém a conversão sem tipagem (legado; a norma do lake exige contrato tipado em dataset novo).
- `fallback=True` (padrão) diagnostica arquivo: cabeçalho sem o separador declarado é relido com o separador real (`; , tab |`) e encoding `detect` falho é tentado como Latin-1 — sempre com aviso no log. Com `fallback=False`, a spec é aplicada exatamente como escrita.
- `parallel=False` é obrigatório para CSV com campo citado multilinha (exigência do scanner DuckDB) e mais lento em arquivo grande.
- `quote`/`escape` declarados desligam o sniffer: sem eles, o DuckDB pode escolher `'` como escape de um arquivo citado com `"` e engolir apóstrofos (`Santa Bárbara d'Oeste`) — a conversão tipada recusa esse caso ambíguo em vez de adivinhar.

## Direto, por arquivo

```python
writer = LakeWriter(dataset_dir, descriptor, force=False)
writer.write_duckdb(bruto_csv, partitions={"ano": 2024}, contract=contrato, separator=";", encoding="utf-8")
writer.write_polars(frame, bruto_origem, partitions={"ano": 2024}, contract=contrato)
```

- `write_duckdb` lê o CSV **como texto** (`all_varchar`) e aplica o contrato em SQL; com contrato tipado, a contagem de falhas roda **antes** do `COPY` e a recusa nada grava. Sem contrato (ou com contrato Python), o caminho é livre/`TRY_CAST` — ver a tabela em [Contratos de dados](../conceitos/contratos-de-dados.md#contrato-python--contrato-tipado).
- CSV muito largo (≥1.000 colunas) é desviado internamente para leitura Polars/PyArrow em lotes (regressão medida do DuckDB 2.x), com o limite de falhas conferido no fim do streaming e **antes** de publicar.
- `write_polars` com frame tipado usa o cast direto quando a família casa (ver [Contratos de dados](../conceitos/contratos-de-dados.md#cast-direto-de-frames-já-tipados)); `src=None` marca escrita gerada (`generated_from`) e nunca é pulada por atualidade.
- Os dois motores resolvem o mesmo conflito de partição: coluna igual à chave com valores iguais é descartada; divergente vira `<nome>_dado` com aviso no rodapé (`partition_renamed`).

## Arquivos agrupados (`write_member` / `write_group`)

Quando uma partição recebe dezenas de brutos pequenos, gravar um Parquet por bruto incha o diretório e atrapalha a leitura. A escrita agrupada mantém **um Parquet por partição** com proveniência por membro no rodapé (`quantilica.members`: origem, sha256, linhas, `cast_nulls`, versões por membro) e cada linha carrega `_origem` com a chave do membro.

```python
# Um membro por vez (reescreve o grupo a cada chamada):
writer.write_member(frame, bruto_state, group_key="2024-01",
                    partitions={"ano": 2024, "mes": "01"},
                    member_columns={"uf": "sp"}, contract=contrato)

# O grupo inteiro de uma vez (reescreve uma vez só, reusando membros intactos):
writer.write_group("2024-01", members, partitions={"ano": 2024, "mes": "01"})
```

- `write_member` aceita o contrato tipado diretamente: conforma o membro antes do merge e registra `cast_nulls` **por membro** no rodapé. `write_group` não recebe contrato — conforme cada membro antes com `lake_tipos.conform_polars` e passe os frames tipados.
- `member_columns` viram colunas literais em todas as linhas do membro e são a **ordem de ordenação** do merge; filtrar por elas pula row groups pelas estatísticas.
- Um grupo tem **um** schema: divergência de tipo/nome entre membros é `LakeError` nomeando membro e coluna (sem upcast silencioso). Duas diferenças são resolvidas sem perguntar: coluna toda `null` assume o tipo dos demais membros, e `TIMESTAMP_NS` com `TIMESTAMP` vira `TIMESTAMP`.
- Reescrever um membro substitui só as linhas dele; com `prune=True` (padrão do `write_group`), membro que saiu da lista some das linhas e do rodapé (e é devolvido em `removed`).

### Membros como arquivos separados

Se cada membro/aba deve virar Parquet **próprio** no mesmo destino, o nome precisa ser composto — dois membros com o mesmo `file_key` se sobrescreveriam:

```python
from quantilica.analytics.lake import composite_file_key

nome = composite_file_key(bruto_zip, membro)  # <file_key>__<membro>.parquet
```

## Garantias que vêm de brinde

- **Publicação atômica**: todo Parquet nasce como `.parquet.tmp` em `.tmp/` no mesmo filesystem e só vira `.parquet` final via `os.replace` (partes `-NNN` publicadas da maior para a menor, para sequência incompleta ser detectada como incompleta).
- **Idempotência**: antes de ler a fonte, o escritor confere rodapé de todas as partes (sha256 da origem + layout + versão/hash do contrato + mesma execução); arquivo corrente retorna `skipped` sem reler nada. `force=True` ignora a checagem.
- **Lock por dataset**: escrita concorrente no mesmo dataset é serializada por lock cooperativo; leitores nunca travam.
- **`_dataset.json`** é criado/atualizado atomicamente com partições, `contract_id`/`contract_version` do primeiro uso e o conversor — via `DatasetDescriptor` do `quantilica-core`.

## Veja também

- [Contratos de dados](../conceitos/contratos-de-dados.md) — o contrato que os três níveis aplicam.
- [Padronização de Lake Hive](../normas/lake.md) — norma completa (layout, rodapé, atomicidade §5, conformidade §8).
- [Montar o lake numa máquina nova](lake-maquina-nova.md) — `select`/`build`/`audit` operacionais.
- [Identificadores de dataset](../normas/identificadores.md) — coleção, parte e variante no bruto.
