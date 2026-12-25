---
title: Telecomunicações — acessos por município da Anatel
description: Acessos de banda larga fixa, telefonia móvel, telefonia fixa e TV por assinatura por município, prestadora e mês, mais a densidade de cada serviço, da Anatel.
---

# Telecomunicações (Anatel)

## O desafio

A Agência Nacional de Telecomunicações (Anatel) publica os acessos de telecomunicações em painéis de dados abertos, como um ZIP por serviço: banda larga fixa, telefonia móvel, telefonia fixa e TV por assinatura. Cada ZIP guarda vários CSVs (um por biênio, ano ou semestre, mais as densidades), e o da telefonia móvel passa de 3 GB. O site tem proteção contra robôs e só admite um download por vez, então a coleta é lenta e precisa retomar de onde parou. O `anatel-fetcher` trata cada ZIP como uma coleção, baixa um arquivo por vez, detecta o que mudou na fonte sem baixar de novo e converte cada CSV do ZIP para o lake, um por vez.

## Pacotes

| Ferramenta | O que faz |
|---|---|
| **[anatel-fetcher](anatel-fetcher.md)** | Coleta os quatro ZIPs de acessos por município (cerca de 4,6 GB) e converte onze tabelas para Parquet, com a densidade de cada serviço. |

## Próximos passos

- Para baixar e converter: vá para **[anatel-fetcher](anatel-fetcher.md)**.
- Para juntar os acessos a outras bases por município, use o código de 7 dígitos do IBGE, o mesmo das tabelas do [ibge-referencia-fetcher](../ibge/ibge-referencia-fetcher.md).
- Antes de rodar um download grande, confira o [estado das fontes](../../status.md).
