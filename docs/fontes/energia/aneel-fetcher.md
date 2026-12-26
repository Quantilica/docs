---
title: aneel-fetcher — Dados abertos da ANEEL
description: Coleta continuidade, interrupções, tarifas, bandeiras tarifárias e geração do portal de dados abertos da ANEEL e converte para o lake Hive em Parquet.
---

# `aneel-fetcher`

O `aneel-fetcher` coleta os dados abertos da Agência Nacional de Energia Elétrica (ANEEL), a agência que regula o setor elétrico brasileiro, e converte os conjuntos principais para o lake Hive em Parquet tipado, com nomes de colunas descritivos em português. Os dados cobrem a qualidade do fornecimento (continuidade e interrupções), as tarifas das distribuidoras, as bandeiras tarifárias e o cadastro de empreendimentos de geração.

| | |
|---|---|
| **Fonte** | ANEEL, portal de dados abertos (CKAN) em `dadosabertos.aneel.gov.br`: 72 conjuntos e 634 recursos em 2026-12-09 |
| **Formato** | CSV, ZIP e Parquet (e, às vezes, XML e JSON); o pacote baixa uma representação por conteúdo |
| **Organização** | 9 grupos no conjunto padrão, mais os conjuntos sob pedido; 11 datasets declarados pelo conversor |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install aneel --extra analysis

# Ou como biblioteca no seu projeto
uv add 'aneel-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica aneel list --baixaveis --tier padrao
quantilica aneel sync bandeiras-acionamento -o ./data/aneel
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica aneel list` | Lista o catálogo completo do portal, com o que o pacote baixa marcado (`padrao`, `pedido` ou `catalogo`) e o motivo de cada recurso que não é baixado |
| `quantilica aneel check` | Verifica o que mudou na fonte |
| `quantilica aneel sync` | Baixa o conjunto padrão; aceita um grupo ou um conjunto sob pedido (`sync interrupcoes`, `sync pedido`, `sync tudo`). Padrão de saída: `/data/aneel` |
| `quantilica aneel convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive |

## Conjuntos

`sync` sem argumentos baixa o conjunto **padrão**. O que é **sob pedido** aparece no `list`, mas só é baixado quando pedido. O resto (PDF, XML, JSON, gêmeos em outro formato e atalhos externos) fica só catalogado.

| Dataset do lake | Origem no portal | Camada |
|---|---|---|
| `continuidade` | indicadores DEC e FEC, um ZIP por década | padrão |
| `continuidade-limite`, `continuidade-atributos` | limites e atributos dos conjuntos de unidades consumidoras | padrão |
| `componentes-tarifarias` | um CSV por ano, de 2012 em diante | padrão |
| `tarifas-distribuidoras` | tarifas homologadas das distribuidoras | padrão |
| `bandeiras-acionamento`, `bandeiras-adicional`, `bandeiras-conta-bandeira` | bandeiras tarifárias | padrão |
| `siga-empreendimentos` | empreendimentos de geração (retrato do dia) | padrão |
| `interrupcoes-v1`, `interrupcoes-v2` | interrupções, um ZIP por ano; o esquema muda em 2026 | sob pedido |
| os demais conjuntos | beneficiários da CDE, MMGD, SAMP, ocorrências emergenciais, entre outros | sob pedido (sem conversor) |

No bruto, cada dataset ocupa uma pasta de mesmo nome e o arquivo começa pelo nome da pasta (`componentes-tarifarias/componentes-tarifarias_2025@AAAAMMDD.zip`). Os conjuntos sob pedido sem conversor ocupam uma pasta com o nome do conjunto sem artigos, preposições, o nome da fonte e anos (`beneficiarios-da-cde` vira `beneficiarios-cde`).

## Escolha do formato

O mesmo dado costuma sair em CSV, ZIP e Parquet. O pacote baixa um só, na ordem **ZIP, CSV, Parquet**. O Parquet da ANEEL converte identificadores para inteiro (`NumCPFCNPJ` e `NumCNPJDistribuidora` perdem o zero à esquerda) e converte datas; por isso o lake parte do texto do CSV, que preserva o zero à esquerda, e aplica o tipo de cada coluna pelo contrato. O custo é o volume: os CSV anuais de `componentes-tarifarias` somam 5,4 GB, contra cerca de 80 MB do Parquet.

## Particionamento no lake

O Parquet é tipado e tem nomes descritivos em português (`SigAgente` vira `sigla_agente`, `NumCPFCNPJ` vira `cnpj`, `DatCompetencia` vira `competencia`). Datas viram `date`, instantes viram `timestamp` (sem fuso), contagens viram `int32`, valores em reais, tarifas e potências viram `decimal` exato (ou `float64` quando a fonte mistura casas) e `Sim`/`Não` vira lógico; CNPJ, códigos e textos continuam `string`, com os zeros à esquerda e os espaços que a ANEEL publica. Cada dataset tem um contrato de colunas empacotado com o pacote, que dá o nome no lake, o nome na fonte, o tipo e a descrição de cada coluna; uma coluna do CSV que o contrato não declara faz a conversão do arquivo falhar. As partições são:

| Dataset | Partição |
|---|---|
| `continuidade` | `decada` |
| `componentes-tarifarias`, `interrupcoes-v1`, `interrupcoes-v2` | `ano` |
| os demais | sem partição |

`interrupcoes-v1` cobre 2017 a 2025 (18 colunas) e `interrupcoes-v2`, 2026 em diante (26 colunas, com chave nova). Um arquivo da era errada falha na conversão, em vez de virar um Parquet com colunas faltando.

## Regeração e frescor

- Vários CSV são regerados todo dia sem mudança de dado: a coluna `DatGeracaoConjuntoDados` e o `ETag` mudam. Depois de cada download, o pacote compara o conteúdo sem essa coluna com o da versão anterior; se só o carimbo mudou, descarta a versão nova e o `convert` pula o arquivo.
- O portal recusa conexões TLS por alguns minutos depois de cerca de 140 requisições seguidas e responde `429` com uma página HTML. O pacote faz uma requisição a cada 2 s, usa no máximo 2 conexões simultâneas e pausa o host inteiro (com recuo exponencial) num `429`.
- Cerca de uma dúzia de recursos redirecionam para a própria URL (por exemplo `tarifasocial.csv`); o pacote corta o laço na primeira volta e os trata como mortos na fonte.

## Limitações conhecidas

- Os conjuntos sob pedido sem conversor (beneficiários da CDE, com cerca de 33 GB, MMGD, SAMP, ocorrências emergenciais, entre outros) só são baixados para o bruto.
- A primeira conversão dos 11 datasets (versão 0.2.0) foi conferida contra uma amostra baixada da fonte de cada um; o lake publicado ainda não os inclui. A fonte publica linhas repetidas em alguns datasets (o arquivo de 2013 de `componentes-tarifarias` tem cada linha duas vezes desde a republicação de 19/12/2026), e a conversão preserva o que ela entrega: deduplique antes de somar.
- As páginas de dados trazem os cuidados de cada dataset (por exemplo, as linhas repetidas que a fonte publica).

## Dados pessoais

O pacote espelha a fonte sem alterar. As colunas com dados pessoais estão listadas na página de cada dataset: por exemplo, `siga-empreendimentos` traz o nome do titular do empreendimento, que pode ser pessoa física.

## Licença dos dados

A licença declarada no portal da ANEEL é a Open Data Commons Open Database License (ODbL). O pacote é distribuído sob licença MIT.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/aneel-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/aneel-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
