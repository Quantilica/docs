---
title: Governo e transparência — servidores de SP e contratações públicas
description: Dados de transparência do setor público, como a remuneração de servidores de SP (desde 2012) e as contratações e contratos do PNCP (desde 2023).
---

# Governo e transparência

## O desafio

O Portal da Transparência de São Paulo publica a remuneração dos servidores em três formatos ao longo do tempo: um CSV corrente, um ZIP por mês na série histórica e, para jun/2012 a mar/2023, um RAR por mês com nomes de arquivo irregulares. O `transparencia-sp-fetcher` junta as três gerações em um único dataset no lake.

O Portal Nacional de Contratações Públicas (PNCP) reúne as contratações da Lei 14.133/2021 de órgãos federais, estaduais e municipais, mas a API de consulta só entrega os registros por dia de atualização, com limite de taxa não documentado. O `pncp-fetcher` coleta uma janela diária por vez, no ritmo que a API aceita, e guarda a versão mais recente de cada registro alterado.

## Pacotes

| Ferramenta | O que faz |
|---|---|
| **[transparencia-sp-fetcher](transparencia-sp-fetcher.md)** | Coleta o arquivo corrente, a série histórica mensal e a série antiga em RAR (130 meses) e converte para Parquet por `ano` e `mes`. |
| **[pncp-fetcher](pncp-fetcher.md)** | Coleta as contratações e os contratos do PNCP, uma janela diária de atualização por vez (de 2023 em diante), e converte para Parquet por `ano` e `mes`. |

## Próximos passos

- Para baixar e converter: vá para **[transparencia-sp-fetcher](transparencia-sp-fetcher.md)** ou **[pncp-fetcher](pncp-fetcher.md)**.
- Antes de rodar um download grande, confira o [estado das fontes](../../status.md).
