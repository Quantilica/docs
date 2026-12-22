---
title: ibge-referencia-fetcher — Referências territoriais e CNAE do IBGE
description: Coleta municípios, distritos, estados, países, subclasses da CNAE e malhas municipais da API do IBGE e converte para o lake Hive em Parquet.
---

# `ibge-referencia-fetcher`

O `ibge-referencia-fetcher` coleta, da API de dados abertos do Instituto Brasileiro de Geografia e Estatística (IBGE), as tabelas de referência que as outras bases usam para se juntar: municípios (com o código de 7 e o de 6 dígitos e as regiões geográficas imediata e intermediária), distritos, estados, países, as subclasses da CNAE e as malhas municipais por UF. O conversor grava tudo no lake Hive em Parquet, sem descartar nenhuma informação da fonte.

| | |
|---|---|
| **Fonte** | IBGE, API de dados abertos em `servicodados.ibge.gov.br`: localidades (v1), malhas (v3) e classificações da CONCLA (v2) |
| **Formato** | JSON (a malha, em GeoJSON) |
| **Organização** | 6 datasets (`municipios`, `distritos`, `estados`, `paises`, `cnae-subclasses`, `malhas`) e os grupos `localidades` (os quatro primeiros) e `padrao` (todos) |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

Não há população nem PIB municipal aqui: essas séries vêm do SIDRA (tabelas 6579 e 5938, pelo [ibge-sidra-fetcher](ibge-sidra-fetcher.md)), e quem precisa delas junta pelo código de 7 dígitos de `municipios`.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install ibge-referencia --extra analysis

# Ou como biblioteca no seu projeto
uv add 'ibge-referencia-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica ibge-referencia list
quantilica ibge-referencia sync municipios estados -o ./data/ibge-referencia
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica ibge-referencia list` | Lista o catálogo: os datasets e as 27 malhas |
| `quantilica ibge-referencia check` | Verifica a API |
| `quantilica ibge-referencia sync` | Baixa um grupo, vários ou todos (`municipios estados`, `localidades cnae malhas`). Padrão de saída: `/data/ibge-referencia` |
| `quantilica ibge-referencia convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive |

## Conjuntos

| Dataset | O que é | Linhas em 2026-12-09 | Origem (API do IBGE) |
|---|---|---:|---|
| `municipios` | Município com código de 7 e de 6 dígitos, microrregião, mesorregião, região imediata e intermediária, UF e Grande Região | 5.571 | `localidades/municipios?view=nivelado` |
| `distritos` | Distritos, cada um com o município e a hierarquia territorial dele | 10.751 | `localidades/distritos?view=nivelado` |
| `estados` | As 27 Unidades da Federação com Grande Região | 27 | `localidades/estados?view=nivelado` |
| `paises` | Países e territórios com código M49, ISO de 2 e 3 letras e a hierarquia M49 | 193 | `localidades/paises?view=nivelado` |
| `cnae-subclasses` | Subclasses da CNAE com a hierarquia até a seção | 1.332 | `cnae/subclasses` |
| `malhas` | Contorno de cada município (GeoJSON, qualidade mínima), uma malha por UF | 39 em três UFs conferidas (AC, AP, DF) | `malhas/estados/<UF>` |

As malhas de setor censitário, a base cartográfica (arquivos geoespaciais do IBGE, fora da API) e as demais classificações da CONCLA não são coletadas.

## Particionamento no lake

Só `malhas` é particionado, por `uf`; os demais datasets não têm partição. Convenções que valem para todos:

- **Parquet tipado por contrato.** Cada dataset segue um contrato de colunas (`contratos/<dataset_id>.columns.toml`), com nomes descritivos em `snake_case`, códigos preservados como texto e tipos nativos (inteiros, decimais, datas e coordenadas `float64`) nos datasets que os possuem.
- **Códigos são texto.** A API envia os códigos como número; o lake os grava como texto (por exemplo `codigo_municipio_ibge` `1100015`), para preservar o formato.
- **Colunas acrescentadas**, e só estas: `codigo_municipio_ibge_6` em `municipios` e, em `malhas`, a geometria em texto, o WKB e o envelope.

## Política de frescor

A API do IBGE não informa `ETag` nem `Last-Modified` e responde 405 a `HEAD`. O `check` usa `head_or_get` e manda baixar; o `sync` decide pelo conteúdo (sha256): uma resposta igual à última versão não cria arquivo novo, e uma diferente vira uma versão nova do bruto, ao lado da antiga. Antes de entrar no acervo, cada JSON é conferido (lista não vazia, chaves esperadas, `FeatureCollection` com geometria e prefixo da UF nas malhas), e uma resposta de outro formato é recusada.

Não há calendário de publicação: o IBGE muda a base territorial quando cria, extingue ou reclassifica localidades, e a CNAE muda com as revisões da CONCLA. Os dados refletem a base vigente no dia da coleta; o acervo bruto guarda cada versão distinta e o lake guarda a mais recente.

## Limitações conhecidas

- **Junte pelo código de 6 dígitos da tabela.** Não recalcule o dígito verificador a partir dos seis primeiros: nove códigos oficiais têm dígito fora do algoritmo do IBGE (veja a página de `municipios`).
- Microrregião e mesorregião são a divisão antiga; para análises recentes use a região imediata e a intermediária.
- A tabela é uma fotografia da base vigente: município criado, extinto ou renomeado muda a próxima coleta.
- O código de município da Receita Federal (CNPJ) tem 4 dígitos e não é o do IBGE; juntar exige uma tabela de equivalência.
- As malhas foram conferidas em três UFs (AC, AP e DF); as outras passam pela mesma conferência a cada coleta.

## Dados pessoais

Nenhum: as tabelas descrevem territórios e classificações.

## Licença dos dados

A API não declara licença; são dados abertos do IBGE e a fonte deve ser citada. O pacote é distribuído sob licença MIT.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/ibge-referencia-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/ibge-referencia-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
