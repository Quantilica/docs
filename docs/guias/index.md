---
title: Guias — como fazer
description: "Guias práticos para quem tem um objetivo: caminhos por perfil, receitas passo a passo, como ler o lake e como criar um coletor novo."
---

# Guias

Páginas para quem já sabe o que quer fazer e precisa do caminho.

| Guia | Quando usar |
|---|---|
| [Montar o lake numa máquina nova](lake-maquina-nova.md) | Do acervo bruto baixado pelos fetchers até o lake particionado em Hive auditado numa máquina limpa |
| [Ler o lake com DuckDB e Polars](consumir-o-lake.md) | O lake já está montado e você quer consultá-lo com DuckDB ou Polars |
| [Escrever no lake](escrever-no-lake.md) | Você está escrevendo um conversor: `DatasetSpec`, `LakeWriter` direto e arquivos agrupados |
| [Rotular com domínios](rotular-com-dominios.md) | Juntar os rótulos dos códigos de um dataset usando os domínios declarados no contrato |
| [Migrar para contrato tipado](migrar-para-contrato-tipado.md) | Adotar o contrato de colunas num dataset já convertido, do rascunho `propor-contrato` à reconstrução da fonte |
| [Ler formatos do governo](ler-formatos-do-governo.md) | CSV brasileiro resiliente, DBF/DBC do DATASUS e largura fixa, com as funções do analytics |
| [Geoespacial no lake](geoespacial-no-lake.md) | Gravar e consultar geometrias: `geom_wkb`, `bbox_*`, saneamento e filtro por envelope |
| [Documentar os dados](documentar-dados.md) | Manter as páginas de dataset do coletor: `docs variaveis`, `docs schema`, `docs check` |
| [Criar um coletor novo](novo-fetcher.md) | Você quer acrescentar uma fonte de dados ao ecossistema: do `fetcher-template` à primeira release |
| [Por perfil](perfis/index.md) | Você se reconhece como analista macro, cientista de saúde pública, engenheiro de dados ou pesquisador, e quer saber por onde começar |
| [Receitas](receitas/index.md) | Você quer um resultado concreto (uma curva de juros, uma série, um cruzamento) com o código completo |

Para instalar e rodar o primeiro download, comece pelo [Quickstart](../quickstart.md). Para entender o porquê das escolhas, vá em [Conceitos](../conceitos/index.md). Para consultar uma opção de comando ou uma variável de ambiente, use a [Referência da CLI](../referencia/cli.md) e as [Variáveis de ambiente](../referencia/variaveis-de-ambiente.md).
