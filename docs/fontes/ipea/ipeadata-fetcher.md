---
title: ipeadata-fetcher — Séries do Ipeadata
description: Coleta séries macroeconômicas, sociais e regionais do Ipeadata pela API OData, com carga histórica incremental, e converte para o lake Hive em Parquet.
---

# `ipeadata-fetcher`

O `ipeadata-fetcher` coleta as séries do Ipeadata (Instituto de Pesquisa Econômica Aplicada) pela API OData e converte os dados para o lake Hive em Parquet.

| | |
|---|---|
| **Fonte** | Ipeadata, API OData (`www.ipeadata.gov.br/api/odata4`) |
| **Formato** | JSON (uma série por arquivo, mais as tabelas de metadados) |
| **Organização** | grupos `all` e `dimensoes`, mais grupos dinâmicos por base (`macro_all`, `social_all`, `regional_all`, com aliases `macro`, `social` e `regional`) |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install ipeadata --extra analysis

# Ou como biblioteca no seu projeto
uv add 'ipeadata-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica ipeadata sync macro -o ./data/ipeadata
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica ipeadata list` | Lista os datasets dos grupos |
| `quantilica ipeadata check` | Compara o disco com o remoto, sem baixar |
| `quantilica ipeadata sync` | Baixa os grupos pedidos (aceita `--somente-ativas`). Padrão de saída: `/data/ipeadata` |
| `quantilica ipeadata backfill` | Carga histórica exaustiva das séries. Filtros `--regional`, `--base`, `--theme`, `--source`, `--all`, `--somente-ativas`; `--resume` (padrão) ou `--restart`; `--workers` (padrão 3); `--rebuild-state` |
| `quantilica ipeadata convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive (padrões: `/data/ipeadata` e `$QUANTILICA_LAKE_DIR`) |

## Conjuntos

O catálogo completo tem cerca de 4.000 séries. Os grupos de séries trazem todas as séries de cada base (ou todo o catálogo), e o `backfill` também aceita filtros por base, tema ou fonte:

| Grupo | Conteúdo | Escopo |
|---|---|---:|
| `all` | Todas as séries do catálogo via OData (aliases `todas`, `padrao`) | todo o catálogo |
| `macro` (`macro_all`) | Todas as séries da base macroeconômica via OData (alias `macroeconomico`) | todas da base |
| `social` (`social_all`) | Todas as séries da base social via OData (alias `sociais`) | todas da base |
| `regional` (`regional_all`) | Todas as séries da base regional via OData (alias `regioes`) | todas da base |
| `dimensoes` | Tabelas de metadados: metadados das séries, temas, territórios e países (alias `metadados`) | 4 arquivos |

Os grupos dinâmicos (`all`, `macro_all`, `social_all`, `regional_all`; `todas` e `padrao` são aliases de `all`) consultam o OData e incluem todas as séries da base (ou todo o catálogo, em `all`). O `backfill`, sem nenhum filtro, baixa todas as séries do catálogo.

## Particionamento no lake

| Dataset | Partição |
|---|---|
| `series`, `temas`, `territorios`, `paises` (dimensões) | sem partição |
| `valores` | `base`, `periodicidade`, `ano` |
| `valores_regional` | `nivel`, `periodicidade`, `ano` |

A `periodicidade` vem do `PERNOME` do metadado da série, o `nivel` vem do `NIVNOME` de cada linha e o `ano` é extraído de `VALDATA`; então uma série que mistura Municípios, AMC, Estados e Brasil gera uma partição por nível e ano. Sem metadado ou nível, o dado vai para `__HIVE_DEFAULT_PARTITION__`, com aviso (linhas sem data válida em `VALDATA` falham a conversão da série).

## Política de frescor

**F3 (`REMOTE_ONLY`)**: o OData não expõe validadores de arquivo. A atualização incremental é feita pelo campo `SERATUALIZACAO` de cada série: o estado (`SERCODIGO` para `SERATUALIZACAO` da última carga válida) fica em `series/_seratualizacao.json`; `--resume` só rebaixa as séries cuja data mudou (série sem data é sempre rebaixada) e `--restart` rebaixa tudo.

## Limitações conhecidas

- Séries vazias (`value: []`), respostas inválidas e falhas de rede contam como erro no resumo do `backfill`, que sai com código 1. Use `--somente-ativas` em `sync`, `check` ou `backfill` para ignorar séries inativas (`SERSTATUS` diferente de `A` e não vazio); no `sync` e no `check`, séries inativas já baixadas são puladas automaticamente (salvo com `--force`).
- O pool de download aplica `HostPolicy` ao host do OData (`max_concurrency=N`, intervalo mínimo de 0,25 s e prazo de 900 s).

## Reconversão necessária

Reconverta o lake para corrigir as partições antigas: antes, `periodicidade` era `mensal` fixo e `nivel` era `Municipios` fixo.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/ipeadata-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/ipeadata-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
