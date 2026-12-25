---
title: anatel-fetcher — Acessos de telecomunicações por município (Anatel)
description: Coleta os painéis de dados abertos da Anatel (banda larga, telefonia móvel e fixa, TV por assinatura) e converte onze tabelas para o lake Hive em Parquet.
---

# `anatel-fetcher`

O `anatel-fetcher` coleta os painéis de dados abertos da Agência Nacional de Telecomunicações (Anatel) e os converte para o lake Hive em Parquet. Os painéis trazem os **acessos por município, prestadora e mês** de quatro serviços (banda larga fixa, telefonia móvel, telefonia fixa e TV por assinatura), mais a **densidade** de cada serviço.

| | |
|---|---|
| **Fonte** | `www.anatel.gov.br/dadosabertos/`, painéis de dados abertos de acessos (um ZIP por serviço) |
| **Formato** | ZIP com vários CSVs (UTF-8 com BOM, separador `;`, decimal com vírgula) |
| **Organização** | 4 coleções (um ZIP cada, de 95 MB a 3,3 GB, cerca de 4,6 GB no total) e 11 datasets no lake |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install anatel --extra analysis

# Ou como biblioteca no seu projeto
uv add 'anatel-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica anatel sync acessos-tv -o ./data/anatel
```

A coleção `acessos-tv` é o menor ZIP (95 MB) e serve para conferir a instalação. O ZIP da telefonia móvel (`acessos-movel`) tem 3,3 GB e leva horas numa linha lenta; se o download for interrompido, o `sync` seguinte retoma de onde parou.

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica anatel list` | Lista as quatro coleções e o que cada uma alimenta |
| `quantilica anatel check` | Verifica, só com `HEAD`, o que mudou na fonte (`ETag` e `Last-Modified`); nada é baixado |
| `quantilica anatel sync` | Baixa uma coleção ou todas (`acessos-banda-larga`, `acessos-movel`, `acessos-fixa`, `acessos-tv`). Padrão de saída: `/data/anatel` |
| `quantilica anatel convert -i <entrada> -o <lake>` | Converte o acervo bruto para o lake Hive; `--dataset` filtra um dataset ou uma coleção |
| `quantilica anatel pipeline` | Encadeia o download e a conversão |

## Conjuntos

| Dataset | O que é | Cobertura |
|---|---|---|
| `acessos-banda-larga` | Acessos de banda larga fixa por município | 2007-03 a 2026-10 |
| `acessos-banda-larga-densidade` | Densidade de banda larga fixa | 2007-03 a 2026-10 |
| `acessos-movel` | Acessos de telefonia móvel por município | 2019-01 a 2026-10 |
| `acessos-movel-historico-modalidade` | Acessos de telefonia móvel de 2005 a 2018, por modalidade de cobrança | 2005-02 a 2018-12 |
| `acessos-movel-historico-tecnologia` | Acessos de telefonia móvel de 2005 a 2018, por tecnologia | 2005-02 a 2018-12 |
| `acessos-movel-densidade` | Densidade de telefonia móvel | 2005-02 a 2026-10 |
| `acessos-fixa-autorizadas` | Acessos de telefonia fixa das autorizadas por município | 2007-06 a 2026-10 |
| `acessos-fixa-concessionarias` | Acessos de telefonia fixa das concessionárias por município | 2007-06 a 2026-10 |
| `acessos-fixa-densidade` | Densidade de telefonia fixa | 2007-06 a 2026-10 |
| `acessos-tv` | Acessos de TV por assinatura por município | 2012-01 a 2026-10 |
| `acessos-tv-densidade` | Densidade de TV por assinatura | 2012-01 a 2026-10 |

Cada ZIP é uma **coleção**: uma pasta no bruto e várias tabelas no lake. `convert --dataset acessos-fixa` converte todas as tabelas da coleção; `--dataset acessos-movel` converte só a tabela principal. Os arquivos baixados ficam em `<saida>/<coleção>/<coleção>@<AAAAMMDD>.zip`.

## Como a coleta funciona

- **Um download por vez.** O site tem proteção contra robôs e só admite uma conexão de download por vez. O `sync` usa uma conexão, com intervalo entre as requisições, e o `--workers` não passa disso. Rode um `sync` por vez e evite outras ferramentas no mesmo host ao mesmo tempo.
- **Frescor por `HEAD`.** A fonte responde `HEAD` com `ETag`, `Last-Modified` e `Content-Length` e aceita `Range`. ZIP que não mudou não é baixado de novo; `ETag` novo baixa o ZIP inteiro como versão nova, guardada ao lado da anterior.
- **Retomada.** Download interrompido continua por `Range`, com `If-Range` para não colar pedaços de versões diferentes.
- **Cadência.** A fonte atualiza cerca de uma vez por mês, com um mês de defasagem, e nem todos os ZIPs no mesmo dia.
- **Leitura membro a membro.** A conversão lê cada CSV do ZIP separadamente (o de um biênio, ano ou semestre). Ficam de fora os CSVs largos (`*_Colunas.csv`, um mês por coluna), os totais nacionais (`*_Total.csv`) e o PDF de metodologia.

## Particionamento no lake

A banda larga é particionada por `periodo` (os biênios de 2007 a 2020 e um período por ano desde 2021) e a telefonia móvel por `ano` e `semestre`; as demais tabelas não têm partição. As partições vêm do nome do CSV dentro do ZIP, não das linhas. Tudo é tipado por contrato de colunas, e a junção com outras bases é direta pelo código do município no IBGE (7 dígitos).

## Política de frescor

**HEAD ou manifesto**: o `check` e o `sync` comparam `ETag` e `Last-Modified` com o manifesto da última versão baixada.

## Limitações conhecidas

- Os CSVs de banda larga ganham três colunas em 2021 (velocidade, tipo de pessoa e tipo de produto); os períodos de 2007 a 2020 ficam sem elas.
- Até 2018 a telefonia móvel só existe por região do plano geral de outorgas e DDD, sem município (dois datasets `-historico-`); de 2019 em diante é por município.
- Como o particionamento vem do nome do arquivo, as tabelas cujo CSV traz todos os anos ficam sem partição. Um ZIP novo reconverte todos os seus membros.
- Fora desta versão: o arquivo de acessos e cobertura por município (`meu_municipio.zip`) e os painéis de estações, qualidade e reclamações, sem endereço de arquivo conhecido.

## Dados pessoais

Nenhum dataset traz pessoa física: as linhas são agregados por prestadora e município. A coluna de tipo de pessoa descreve o assinante em categorias, sem identificá-lo.

## Documentação dos dados

O que cada dataset contém, as variáveis, o esquema do lake e os cuidados de uso estão nas páginas de dados do coletor, importadas da última versão publicada.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/anatel-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/anatel-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
