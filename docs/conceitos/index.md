---
title: Conceitos transversais do ecossistema
description: Arquitetura, princípios de design, padrões práticos e fundamentos (Parquet, proveniência, bulk load) da Quantilica.
---

# Conceitos Transversais

Esta seção explica o **porquê** e o **como funciona** do ecossistema — a forma do sistema e
as ideias que a sustentam. Para as **regras que o contribuidor segue** (versão, escrita,
CLI, `pyproject`, `.gitignore`), veja a seção [Contribuir](../contribuir.md). Para consultar uma opção de comando ou uma variável de ambiente, veja a seção [Referência](../referencia/cli.md); para o significado de termos como bruto, lake e `dataset_id`, o [Glossário](../glossario.md).

Quatro páginas formam a coluna conceitual. Leia em ordem se você é novo; consulte por referência caso já conheça o sistema.

## [Arquitetura do Ecossistema](arquitetura.md)

Como as partes se conectam: as quatro camadas (extração, processamento, armazenamento, análise), o modelo ELT, padrões de deployment (local, batch, streaming, multi-fonte) e características de performance.

**Leia primeiro** se você quer entender a forma do sistema.

## [Princípios de Design](principios.md)

Os cinco princípios que orientam toda decisão de projeto: **Modularidade**, **Resiliência**, **Performance**, **Reprodutibilidade** e **Sem Mágica**. Cada princípio inclui *por quê importa*, *como aplicamos* e exemplos anti-padrão vs. padrão.

**Leia depois da Arquitetura** para entender por que o sistema é assim.

## Padrões Práticos: [execução](padroes.md) e [dados](padroes-dados.md)

Os padrões táticos que materializam os princípios em código. Execução: idempotência, concorrência explícita, auto-retry com backoff, validação na fonte e UX de CLI. Dados: Parquet em vez de CSV, lazy evaluation, gestão de memória e documentação inline.

**Consulte sob demanda** quando estiver implementando um pipeline.

## [Parquet + Polars](parquet-polars.md)

Tutorial dedicado ao formato e biblioteca centrais do ecossistema. Mostra workflows eficientes para datasets de 100MB a 100GB+, com exemplos cobrindo SIDRA, RAIS e Tesouro.

**Leia quando** for processar volumes grandes ou converter CSVs herdados.

## Aprofundamentos

Páginas conceituais focadas em um tema específico:

- **[Contratos de dados](contratos-de-dados.md)** — o `DataContract` tipado em TOML que trava nomes e tipos do lake: casamento de cabeçalho por era, parsers de data/número/coordenada nos dois motores, política de falha (`cast_nulls`) e o hash que decide reconversão.
- **[Evolução de layout (schema drift)](schema-drift.md)** — como um contrato só absorve anos de layout mudando na fonte: sinônimos por era, coluna que nasce/morre (`missing_columns`) e série anual.
- **[Desempenho do lake](desempenho-do-lake.md)** — opções canônicas de Parquet, custo medido da conformação tipada e do desvio de CSV ultralargo, com os scripts para repetir.
- **[Convenções de Armazenamento](storage.md)** — nomenclatura `@timestamp`, organização de pastas e preservação histórica imutável na camada bruta ("nada se apaga").
- **[Proveniência & Manifestos](proveniencia.md)** — manifestos `.manifest.json` (schema v2, SHA-256), coexistência de revisões e reprodução *time-travel*.
- **[Bulk Load & Versionamento de Revisões](bulk-load.md)** — ingestão via COPY e histórico de revisões nos warehouses SQL.
- **[Cálculo de Retornos de Renda Fixa](calculo-retornos-renda-fixa.md)** — a matemática de YTM, duration e retorno real.

---

## Matriz de decisão rápida

A tabela cobre os domínios principais; a lista completa dos coletores, com a página de cada um, está em [Fontes de dados](../fontes/index.md).

| Necessidade | Ferramenta do ecossistema |
|---|---|
| Dados macroeconômicos do IBGE (SIDRA) e tabelas de referência territorial | `ibge-sidra-fetcher`, `ibge-referencia-fetcher`, `quantilica-sql` |
| Indicadores do BCB (SGS) e microdados bancários | `bcb-sgs-fetcher`, `bcb-microdados-fetcher`, `quantilica-sql` |
| Séries macroeconômicas, regionais e sociais do Ipea | `ipeadata-fetcher` |
| Títulos do Tesouro, RTN, dívida ativa e finanças de estados e municípios | `tesouro-direto-fetcher`, `rtn-fetcher`, `pgfn-fetcher`, `siconfi-fetcher` |
| Emprego e mercado de trabalho (CAGED, RAIS) | `pdet-fetcher` |
| Fluxos de comércio (import/export) | `comex-fetcher` |
| Vigilância de saúde pública | `datasus-fetcher`, `sigtap-fetcher` |
| Saúde suplementar (operadoras, beneficiários, ressarcimento ao SUS, demandas dos consumidores) | `ans-fetcher` |
| Clima, meio ambiente e focos de queimadas | `inmet-fetcher`, `inpe-fetcher` |
| Aviação civil | `anac-fetcher` |
| Petróleo, gás e biocombustíveis | `anp-fetcher` |
| Energia elétrica (operação, tarifas, geração) | `ons-fetcher`, `aneel-fetcher` |
| Transporte rodoviário e ferroviário, sinistros de trânsito | `antt-fetcher`, `infosiga-fetcher` |
| Acessos de banda larga, telefonia e TV por assinatura por município | `anatel-fetcher` |
| Educação (ENEM, SAEB, pós-graduação) | `inep-fetcher`, `capes-fetcher` |
| Empresas e quadros societários (CNPJ) | `rfb-cnpj-fetcher` |
| Companhias abertas, fundos e ofertas | `cvm-fetcher` |
| Eleições e atividade legislativa | `tse-fetcher`, `camara-fetcher` |
| Remuneração de servidores do Estado de SP | `transparencia-sp-fetcher` |
| Resultados históricos das loterias | `loterias-fetcher` |
| Cruzar fontes num modelo comum | `quantilica-catalog` |
| Montar o lake de Parquet e auditá-lo | `quantilica lake select`, `build` e `audit` (CLI) |
| Processamento de arquivos grandes | Polars |
| Análise estatística | Pandas, NumPy, Statsmodels |
| Dashboarding | PostgreSQL + ferramenta de BI |
| Previsão de séries temporais | Prophet, ARIMA, ML |
