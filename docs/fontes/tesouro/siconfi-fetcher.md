---
title: siconfi-fetcher — Finanças de estados e municípios (SICONFI)
description: Coleta DCA, RREO, RGF, extrato de entregas e a Matriz de Saldos Contábeis do SICONFI pela API do Tesouro Nacional e converte para o lake Hive em Parquet.
---

# `siconfi-fetcher`

O `siconfi-fetcher` coleta, pela API do Tesouro Nacional, os dados que estados, Distrito Federal e municípios entregam à Secretaria do Tesouro Nacional no SICONFI (Sistema de Informações Contábeis e Fiscais do Setor Público Brasileiro): as contas anuais, os relatórios fiscais bimestrais e quadrimestrais e a matriz de saldos contábeis mensal. O pacote guarda o que a API devolveu e converte para o lake Hive em Parquet.

| | |
|---|---|
| **Fonte** | Tesouro Nacional, API do SICONFI em `apidatalake.tesouro.gov.br` (não há download em lote) |
| **Formato** | JSON da API, gravado no bruto como JSONL, sem tirar campo |
| **Organização** | 7 datasets: 5 na coleta periódica (`sync`) e 2 na carga histórica da MSC (`backfill --msc`) |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install siconfi --extra analysis

# Ou como biblioteca no seu projeto
uv add 'siconfi-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica siconfi list
quantilica siconfi sync -o ./data/siconfi
```

A varredura completa do `sync` faz cerca de 12 mil consultas, a uma por segundo.

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica siconfi list` | Lista o que o pacote publica, com o baixável marcado |
| `quantilica siconfi check` | Mostra o que está desatualizado, sem requisição à fonte |
| `quantilica siconfi sync` | Coleta a primeira fase: `entes`, `extrato-entregas`, `dca`, `rreo` e `rgf` de estados, Distrito Federal e capitais (54 entes). Padrão de saída: `/data/siconfi` |
| `quantilica siconfi backfill --msc` | Carga histórica da Matriz de Saldos Contábeis (MSC), em fatias, com retomada |
| `quantilica siconfi convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive |

## Conjuntos

| Dataset | O que é | Desde | Como sai |
|---|---|---|---|
| `entes` | Os 5.598 entes da Federação, com população e CNPJ (retrato) | | `sync` |
| `extrato-entregas` | O que cada ente entregou, por instituição, entregável e período, com situação e data | 2013 | `sync` |
| `dca` | Declaração de Contas Anuais: balanços e execução anual | 2013 | `sync` |
| `rreo` | Relatório Resumido da Execução Orçamentária, por bimestre | 2015 | `sync` |
| `rgf` | Relatório de Gestão Fiscal, por quadrimestre e poder | 2015 | `sync` |
| `msc-movimento` | Matriz de Saldos Contábeis: movimento de cada mês | 2019 | `backfill --msc` |
| `msc-saldo-inicial` | Matriz de Saldos Contábeis: saldo inicial de janeiro | 2019 | `backfill --msc` |

A primeira fase cobre os 54 entes de maior peso: 26 estados, o Distrito Federal e as 27 capitais. Brasília, como ente municipal, não devolve linha: o DF é um ente só, de código 53. Ficam fora do pacote por enquanto o extrato, a DCA, o RREO e o RGF dos mais de 5 mil municípios, a matriz de encerramento (`MSCE`) e a visão de saldos derivada da MSC.

## Carga histórica da MSC

A MSC pede cerca de 872 consultas por ente (de 2019 até hoje), cerca de 4,9 milhões para os 5.598 entes: ao limite de uma consulta por segundo, cerca de 57 dias. Por isso ela tem comando próprio, que roda em fatias e retoma de onde parou:

```bash
# Os 54 entes primeiro, depois os municípios do mais populoso ao menos populoso
quantilica siconfi backfill --msc -o ./data/siconfi --max-minutos 120

# Até as 06:00 (horário local)
quantilica siconfi backfill --msc -o ./data/siconfi --ate 06:00

# Só alguns entes e anos
quantilica siconfi backfill --msc -o ./data/siconfi --ente 35 --ente 3550308 --ano-inicio 2024
```

- O estado fica em `<saída>/.backfill/`: um jornal por (ente, ano), com uma linha por consulta concluída, e o `msc.json` com os (ente, ano) já fechados. Uma interrupção no meio da gravação deixa no máximo a consulta em andamento por refazer, sem repetir linha.
- `SIGTERM` e `SIGINT` interrompem de forma limpa. A saída é 0 para carga completa, fatia terminada e `SIGTERM`; 130 para `SIGINT`; 1 se sobrou falha ou a fonte ficou fora do ar (cinco grupos seguidos falhando).
- Mês que o ente ainda não entregou vem vazio da API. Desde a 0.3.0, o vazio só é definitivo se foi consultado mais de 90 dias depois do fim do mês (cada registro do jornal guarda o instante da consulta); antes disso a consulta é refeita nas execuções seguintes, no máximo uma vez a cada 24 horas por unidade (`--intervalo-reconsulta-horas`). Um ano só é dado por encerrado depois que dezembro passou de 90 dias: até lá, mesmo depois da virada do ano, o grupo fica em aberto e só as consultas vazias recentes são refeitas. `--dias-de-reenvio` muda os 90; abaixo de 60 exige `--aceitar-prazo-curto`, porque o grupo fechado não reabre. Os 90 dias são um padrão do coletor, não um prazo normativo.
- Só baixa o movimento mensal e o saldo inicial de janeiro; o saldo inicial e o final dos demais meses saem da soma acumulada do movimento.

## Particionamento no lake

| Dataset | Partição |
|---|---|
| `entes` | sem partição (retrato sobrescrito; o lake guarda só o vigente) |
| `extrato-entregas`, `dca`, `msc-saldo-inicial` | `ano` |
| `rreo`, `rgf` | `ano` e `periodo` (bimestre no RREO, quadrimestre no RGF) |
| `msc-movimento` | `ano` e `mes` |

O conversor lê só a versão vigente de cada arquivo bruto e pula o que o lake já tem. Nenhuma chave da fonte é descartada nem renomeada; os campos numéricos (`valor`, `populacao`, `exercicio`) mantêm o tipo e os códigos e rótulos ficam como texto.

## Política de frescor

A API limita o uso a uma requisição por segundo e a 5.000 itens por página. O pacote respeita esse ritmo, tenta de novo em queda de conexão e 502 e pausa o host inteiro num 429. O bruto é o JSONL que a API devolveu; uma versão nova só é gravada quando o conteúdo muda, e a conferência sem mudança fica anotada no manifesto da versão vigente. O `entes` é recoletado quando passam 20 horas da última conferência.

## Limitações conhecidas

- **Consulta sem dado devolve 200 com a lista `items` vazia**, sem erro; o mesmo ocorre quando falta um parâmetro obrigatório ou ele está fora do que o endpoint aceita. Só uma resposta sem a lista `items` é erro.
- Rótulos de anexo, de coluna e de conta mudam entre anos (por exemplo `Anexo I-AB` e `DCA-Anexo I-AB`); a página de cada dataset lista os que apareceram nas amostras conferidas.
- Um ente pode retransmitir qualquer relatório ou MSC antigo; o pacote guarda cada versão do bruto.
- Em `entes`, a `uf` dos estados e do DF vem como `BR`; ligue pelo `cod_ibge`. Nos relatórios a sigla vem correta.
- O código `cod_ibge` com 1 dígito é a União, com 2 dígitos é estado ou Distrito Federal e com 7 dígitos é município.

## Dados pessoais

Nenhum: os dados são contas públicas de entes. O CNPJ em `entes` é de pessoa jurídica de direito público.

## Licença dos dados

A API do Tesouro não declara licença nem termos de uso. Os dados são públicos pela Lei 12.527/2011 (Lei de Acesso à Informação) e pelo Decreto 8.777/2016 (conferido em 2026-12-09). O pacote é distribuído sob licença MIT.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/siconfi-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/siconfi-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
