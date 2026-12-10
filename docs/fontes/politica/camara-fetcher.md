---
title: camara-fetcher — Dados abertos da Câmara dos Deputados
description: Coleta proposições, votações, deputados, frentes, órgãos e a cota parlamentar da Câmara dos Deputados e converte para o lake Hive em Parquet por ano.
---

# `camara-fetcher`

O `camara-fetcher` coleta os arquivos de dados abertos da Câmara dos Deputados (proposições, votações, deputados, frentes parlamentares, órgãos e a cota parlamentar) e os converte para o lake Hive em Parquet, particionado por ano.

| | |
|---|---|
| **Fonte** | Câmara dos Deputados: `dadosabertos.camara.leg.br/arquivos` (CSV) e `www.camara.leg.br/cotas` (cota parlamentar, ZIP por ano) |
| **Formato** | CSV UTF-8 com BOM, separador `;`, campos entre aspas; a cota vem em ZIP com um CSV de 32 colunas |
| **Organização** | 17 datasets, de um total de 32 padrões de arquivo CSV publicados pela Câmara |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install camara --extra analysis

# Ou como biblioteca no seu projeto
uv add 'camara-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica camara list
quantilica camara sync votacoes -o ./data/camara
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica camara list` | Lista o catálogo completo, com o que o pacote baixa e o que não baixa |
| `quantilica camara check` | Verifica o que mudou na fonte, sem baixar |
| `quantilica camara sync` | Baixa de 2019 em diante e os arquivos únicos. `sync historico` baixa os anos anteriores a 2019; `sync proposicoes votacoes` baixa só essas famílias. Padrão de saída: `/data/camara` |
| `quantilica camara convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive |

## Conjuntos

| Dataset | Conteúdo | Arquivo na fonte | Desde |
|---|---|---|---|
| `proposicoes` | Proposições legislativas: tipo, número, ementa, datas e último andamento | `proposicoes-<AAAA>.csv` | 1934 |
| `proposicoes-autores` | Autores de cada proposição | `proposicoesAutores-<AAAA>.csv` | 1934 |
| `proposicoes-temas` | Temas atribuídos a cada proposição | `proposicoesTemas-<AAAA>.csv` | 1945 |
| `votacoes` | Votações no Plenário e nas comissões, com resultado e contagem | `votacoes-<AAAA>.csv` | 1984 |
| `votacoes-votos` | Voto de cada deputado nas votações nominais | `votacoesVotos-<AAAA>.csv` | 2001 |
| `votacoes-orientacoes` | Orientação das bancadas em cada votação | `votacoesOrientacoes-<AAAA>.csv` | 2003 |
| `votacoes-objetos` | Proposições que foram objeto de cada votação | `votacoesObjetos-<AAAA>.csv` | 1984 |
| `votacoes-proposicoes` | Proposições afetadas por cada votação | `votacoesProposicoes-<AAAA>.csv` | 1984 |
| `cota-parlamentar` | Documentos de despesa da cota parlamentar (CEAP) | `Ano-<AAAA>.csv.zip` (outro endereço) | 2008 |
| `deputados` | Cadastro dos deputados | `deputados.csv` | 1826 |
| `deputados-ocupacoes` | Ocupações anteriores dos deputados | `deputadosOcupacoes.csv` | 1826 |
| `deputados-profissoes` | Profissões dos deputados | `deputadosProfissoes.csv` | 1826 |
| `frentes` | Frentes parlamentares | `frentes.csv` | 2003 |
| `frentes-deputados` | Membros das frentes parlamentares | `frentesDeputados.csv` | 2003 |
| `orgaos` | Órgãos da Câmara | `orgaos.csv` | 1999 |
| `orgaos-deputados` | Membros dos órgãos, por legislatura | `orgaosDeputados-L<N>.csv` | 51ª legislatura (1999) |
| `legislaturas` | Legislaturas | `legislaturas.csv` | 1826 |

Ficam fora desta versão, e aparecem no `list` sem baixar: eventos, licitações, grupos, funcionários, mesas das legislaturas e TECAD.

## Particionamento no lake

Todos os datasets são particionados por `ano` (`orgaos-deputados` também por `legislatura`). O conversor não descarta nem altera colunas. O arquivo de cada ano reúne as proposições e as votações daquele ano, mas as colunas de último andamento das proposições refletem o dia em que o arquivo foi gerado, mesmo nos anos antigos.

## Regeração diária e frescor

A Câmara regera todos os arquivos toda noite: o `Last-Modified` é do dia até em `proposicoes-1990.csv`, e o `ETag` tem o formato `mtime-tamanho`. O dado não muda por isso.

- Depois de cada download, o pacote compara o conteúdo normalizado do arquivo (sem BOM, sem diferença de quebra de linha, dentro do ZIP da cota) com o da versão anterior. Se o dado é o mesmo, descarta o arquivo novo e o lake não reconverte nada (`skipped`).
- O ano corrente e os arquivos únicos são baixados todo dia. Ano fechado com o mesmo tamanho na fonte só é conferido de novo a cada 30 dias, e o `check` não faz requisição para arquivo conferido há menos de 20 horas.
- Os dois endereços da Câmara mandam `Retry-After: 30` em toda resposta. O pacote faz uma requisição por segundo a cada host, com no máximo duas transferências simultâneas, e pausa o host inteiro depois de um 429.

## Limitações conhecidas

- A listagem do diretório de arquivos responde 403; os 32 padrões vêm da página do Swagger da API da Câmara.
- Nenhuma quebra de layout foi encontrada: o cabeçalho de cada família é o mesmo em todos os anos conferidos em 2026-12-09.
- A 58ª legislatura (2027-2031) já existe na fonte desde a eleição de 2026.

## Dados pessoais

Os arquivos trazem dados pessoais que a própria Câmara publica (CPF e nome civil de deputados, fornecedores pessoa física e passageiros na cota parlamentar). O pacote os espelha sem alterar; a página de cada dataset lista as colunas.

## Licença dos dados

A página de dados abertos da Câmara não declara licença nem termos de uso. Os dados são públicos pela Lei 12.527/2011 (Lei de Acesso à Informação) e pelo Decreto 8.777/2016 (conferido em 2026-12-09). O pacote é distribuído sob licença MIT.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/camara-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/camara-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
