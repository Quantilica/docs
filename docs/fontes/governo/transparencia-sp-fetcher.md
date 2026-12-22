---
title: transparencia-sp-fetcher — Remuneração de servidores de SP
description: Coleta a remuneração dos servidores do Estado de São Paulo (arquivo corrente, série mensal e série antiga em RAR) e converte para o lake Hive em Parquet.
---

# `transparencia-sp-fetcher`

O `transparencia-sp-fetcher` coleta a remuneração dos servidores do Estado de São Paulo publicada no Portal da Transparência e converte os arquivos para o lake Hive em Parquet.

| | |
|---|---|
| **Fonte** | Portal da Transparência do Estado de São Paulo (`www.transparencia.sp.gov.br`), seção Remuneração |
| **Formato** | CSV corrente, ZIP mensal (série histórica), RAR mensal (série antiga) e dicionário em XLSX |
| **Organização** | 4 grupos: `corrente`, `historico`, `rar` e `dicionario` |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install transparencia-sp --extra analysis

# Ou como biblioteca no seu projeto
uv add 'transparencia-sp-fetcher[analysis]' --index https://index.quantilica.com/simple/

# Para ler a série antiga em RAR, instale o extra rar (libarchive-c) ou use 7-Zip com codec RAR
uv add 'transparencia-sp-fetcher[analysis,rar]' --index https://index.quantilica.com/simple/
```

**Requisitos:** Python 3.12+. Para ler a série antiga em RAR é necessário o extra `rar` (`libarchive-c` + `libarchive` do sistema) ou o 7-Zip oficial com codec RAR (`7z`/`7z.exe`/`7zz` no PATH, `%ProgramFiles%\7-Zip` ou `QUANTILICA_7Z`); sem nenhum dos dois, cada RAR é contado em erro com `RarUnavailableError`.

## Primeiro dado

```bash
quantilica transparencia-sp sync corrente -o ./data/transparencia-sp
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica transparencia-sp list` | Lista os arquivos dos grupos |
| `quantilica transparencia-sp check` | Compara o disco com o remoto, sem baixar |
| `quantilica transparencia-sp sync` | Baixa os grupos pedidos. Padrão de saída: `/data/transparencia-sp` |
| `quantilica transparencia-sp convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive (padrões: `-i /data/transparencia-sp`, `--lake $QUANTILICA_LAKE_DIR`) |

## Conjuntos

| Grupo | O que é | Aliases |
|---|---|---|
| `corrente` | Arquivo consolidado corrente (`Remuneracao.csv`) | `padrao`, `remuneracao`, `sp_remuneracao`, `servidores`, `folha` |
| `historico` | Série histórica mensal, um ZIP por mês | `serie`, `historico_mensal` |
| `rar` | Série antiga em RAR, 130 meses (jun/2012 a mar/2023) | `serie_antiga`, `historico_rar` |
| `dicionario` | Dicionário de dados de remuneração (XLSX) | |

Os arquivos da série histórica usam os `id` numéricos publicados na página (`downloadhistorico?id=...&f=zip`), não ano e mês. A descoberta sonda os cabeçalhos e deixa fora do catálogo meses ainda não publicados (404) ou indisponíveis (405), registrando `warning` no log. Na série em RAR o nome do mês é por extenso (`Março` até 2016, `Marco` de 2017 em diante).

## Particionamento no lake

O dataset `remuneracao` é particionado por `ano` e `mes`. O período vem do nome do arquivo; só o arquivo corrente (sem mês de referência no conteúdo) usa o mês do carimbo `@AAAAMMDD`. Sem nenhum dos dois, o arquivo não é convertido e o erro é contado (não há mais default `2024-01`).

Cada membro (ZIP, RAR ou CSV solto) é uma origem própria (`composite_file_key`, chave `arquivo__membro`), com leitura em streaming e decodificação estrita (`latin-1` no RAR; `utf-8-sig` e depois `cp1252` no resto). O dataset `remuneracao` é tipado pelo contrato de colunas (`contratos/remuneracao.columns.toml`), com nomes descritivos em `snake_case`, valores monetários em `decimal(18,2)` e datas em `date` (incluindo as colunas monetárias das eras antigas, como `TOTMES_FINAL`, `TOTBRUTO` e `TOTLIQ`).

## Política de frescor

**F2 (`HEAD_FALLBACK_GET`)**: HEAD com `ETag`/`Last-Modified`/`Content-Length`, com fallback para `GET` com `Range: bytes=0-0` quando o servidor devolve 403/405 ou não envia cabeçalhos.

## Limitações conhecidas

- A série em RAR exige o extra `rar` com `libarchive` no sistema ou o 7-Zip oficial com codec RAR (`7z`/`7z.exe`/`7zz` ou `QUANTILICA_7Z`).
- Meses ainda não publicados (HTTP 404/405 ou sem link na página) ficam fora do catálogo na descoberta e são registrados com `warning` no log.

## Reconversão necessária

Reconverta com `--force` o lake gerado por versão anterior: só o primeiro membro de cada arquivo chegava ao lake e, sem período identificável, o dado caía em `2024-01`.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/transparencia-sp-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/transparencia-sp-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
