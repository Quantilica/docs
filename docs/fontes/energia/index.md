---
title: Energia Elétrica — dados abertos do ONS e da ANEEL
description: Carga, geração, hidrologia e preços do ONS; tarifas, bandeiras, continuidade do fornecimento e empreendimentos de geração da ANEEL.
---

# Energia Elétrica (ONS e ANEEL)

## O desafio

O ONS publica seus dados abertos em um catálogo CKAN que aponta para um bucket S3 público. Os diretórios e os nomes dos arquivos mudaram com o tempo, alguns conjuntos têm uma faixa anual antiga e uma faixa mensal recente, e há dezenas de conjuntos em oito áreas. O `ons-fetcher` mantém o catálogo declarativo, detecta mudanças na fonte com `discover` e converte o acervo para o lake.

## Pacotes

| Ferramenta | O que faz |
|---|---|
| **[aneel-fetcher](aneel-fetcher.md)** | Coleta os dados abertos da ANEEL (continuidade do fornecimento, interrupções, tarifas das distribuidoras, bandeiras tarifárias e empreendimentos de geração) e converte para Parquet. |
| **[ons-fetcher](ons-fetcher.md)** | Coleta 23 conjuntos R1 dos 87 catalogados (carga, hidrologia, geração, preços, intercâmbio, cadastros) e converte para Parquet particionado por `ano` e `mes`. |

## Próximos passos

- Para baixar e converter: vá para **[ons-fetcher](ons-fetcher.md)**.
- Para tarifas, bandeiras, continuidade do fornecimento e empreendimentos de geração: vá para **[aneel-fetcher](aneel-fetcher.md)**.
- Antes de rodar um download grande, confira o [estado das fontes](../../status.md).
