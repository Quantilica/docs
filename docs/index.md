---
title: Quantilica — Dados públicos brasileiros, prontos para análise
description: Ferramentas resilientes em Python para extrair, normalizar e analisar dados públicos brasileiros — IBGE, Tesouro, DATASUS, INMET, CAGED, RAIS, Comex e mais.
hide:
  - navigation
---

# Pare de raspar governo. Comece a analisar.

<div align="center">
  <img src="assets/logo.png" alt="Logo Quantilica" width="160" height="160">
</div>

**Quantilica** é um ecossistema aberto de **25 coletores Python** para dados públicos brasileiros — IBGE, Tesouro Nacional, BCB, DATASUS, INMET, CAGED/RAIS, Comex, ANAC, ANP, ANTT, ONS, CAPES, INEP, CVM, B3, TSE, Receita Federal, PGFN e portais estaduais. Uma ferramenta especializada por fonte, todas seguindo os mesmos princípios: resiliência, **preservação histórica dos dados brutos (nada se apaga)**, proveniência criptográfica e Parquet tipado na saída. Veja a [lista completa de fontes](fontes/index.md).

[Comece em 5 minutos →](quickstart.md){ .md-button .md-button--primary }
[Ver as receitas](guias/receitas/index.md){ .md-button }
[GitHub](https://github.com/Quantilica){ .md-button }

---

## O atrito que você conhece

Quem já tentou trabalhar com dados oficiais brasileiros conhece o roteiro:

- A API REST do IBGE devolve `502` no meio de uma série histórica.
- O FTP do DATASUS tem 1998 escrito na cara e tomba a cada três dias úteis.
- O CSV de 50M linhas do CAGED estoura a memória do Pandas.
- O Siscomex serve arquivos GB com SSL quebrado e schemas que mudam sem aviso.
- O Tesouro publica taxas em planilhas com cabeçalhos hierárquicos e separadores `;`.
- Órgãos públicos retificam ou substituem arquivos históricos em silêncio — ou tiram links antigos do ar sem aviso.
- Cada análise começa com duas semanas de yak shaving e raspagem.

Você está fazendo trabalho que outra pessoa já fez ontem. E vai refazer amanhã.

## A virada

Quantilica resolve isso de uma vez, **para todo mundo**. Uma ferramenta por fonte, todas seguindo os mesmos cinco [Princípios de Design](conceitos/principios.md): Modularidade, Resiliência, Performance, Reprodutibilidade e Sem Mágica.

```python
# Baixar o IPCA cheio em 3 linhas
from ibge_sidra_fetcher.fetcher import SidraClient

with SidraClient() as client:
    agregado = client.get_agregado(1705)  # IPCA-15: metadados + 84 períodos + 27 localidades
```

Cada download preserva o arquivo bruto original com o carimbo `@timestamp` da publicação oficial (**nada se apaga** quando a fonte retifica um arquivo histórico), acompanhado de um manifesto SHA-256 (proveniência total), retry automático com backoff, e saída padronizada em Parquet — pronto para Polars, DuckDB, ou o que vier.

## A promessa

Não é só mais um pacote no PyPI. É **infraestrutura aberta**: quando o IBGE muda um endpoint, o ecossistema inteiro se atualiza junto. Quando o DATASUS publica um novo arquivo `.dbc`, o crawler já sabe. Quando o Tesouro reformata a planilha de taxas, o parser absorve a mudança em uma release.

A camada de confiança entre você e os dados públicos do Brasil — para que você volte a fazer o trabalho que importa.

---

## Uma ferramenta por dor

Os **25 coletores** (um por órgão/fonte pública) e as **6 fundações** do ecossistema:

| Ferramenta | A dor que ela elimina |
|---|---|
| **[anac-fetcher](fontes/aviacao/anac-fetcher.md)** | Dados abertos da aviação civil (tarifas, registros de aeronaves, aeródromos) |
| **[anp-fetcher](fontes/petroleo/anp-fetcher.md)** | Dados de preços de combustíveis, produção, vendas e royalties |
| **[antt-fetcher](fontes/transportes/antt-fetcher.md)** | Conjuntos CKAN do transporte rodoviário e ferroviário (movimentação, RNTRC, pedágios) |
| **[b3-fetcher](fontes/mercado-capitais/b3-fetcher.md)** | Cotações históricas da B3 desde 1986: arquivos de largura fixa lidos em Polars, com preços em `Decimal` exato |
| **[bcb-microdados-fetcher](fontes/bcb/bcb-microdados-fetcher.md)** | Microdados do Banco Central (SCR, ESTBAN, COSIF e estatísticas Pix) em Parquet |
| **[bcb-sgs-fetcher](fontes/bcb/bcb-sgs-fetcher.md)** | SGS/BCB sem API de metadados, séries diárias truncadas, scraping stateful |
| **[capes-fetcher](fontes/educacao/capes-fetcher.md)** | Conjuntos CKAN da pós-graduação brasileira (programas, discentes, docentes, catálogo de teses) |
| **[comex-fetcher](fontes/comex/comex-fetcher.md)** | Siscomex com SSL ruim, arquivos GB, downtime governamental |
| **[cvm-fetcher](fontes/mercado-capitais/cvm-fetcher.md)** | Cadastros, companhias, fundos e ofertas da CVM, por grupo, com download independente |
| **[datasus-fetcher](fontes/saude/datasus-fetcher.md)** | FTP legado do DATASUS, crawler multithread, mais de 400 GB de microdados |
| **[ibge-sidra-fetcher](fontes/ibge/ibge-sidra-fetcher.md)** | API REST do IBGE instável, rate limiting, períodos em strings ambíguas |
| **[inep-fetcher](fontes/educacao/inep-fetcher.md)** | Download dos microdados educacionais do INEP por grupo (ENEM, SAEB, ENADE e outros) |
| **[infosiga-fetcher](fontes/transportes/infosiga-fetcher.md)** | Sinistros de trânsito e dados do Infosiga-SP (Detran-SP) em downloads versionados |
| **[inmet-fetcher](fontes/clima/inmet-fetcher.md)** | INMET BDMEP, séries climáticas históricas com encoding limpo |
| **[ipeadata-fetcher](fontes/ipea/ipeadata-fetcher.md)** | API OData v4 do Ipeadata (séries macroeconômicas, regionais e sociais) para Parquet |
| **[loterias-fetcher](fontes/loterias/loterias-fetcher.md)** | Resultados históricos das Loterias CAIXA |
| **[ons-fetcher](fontes/energia/ons-fetcher.md)** | Operação do Sistema Interligado Nacional (carga, geração, CMO, disponibilidade) via CKAN/S3 do ONS |
| **[pdet-fetcher](fontes/trabalho/pdet-fetcher.md)** | CAGED/RAIS de 50M+ linhas, processadas com Polars sem estourar memória |
| **[pgfn-fetcher](fontes/tesouro/pgfn-fetcher.md)** | Dívida Ativa da União e FGTS da PGFN com extração massiva por inscrição |
| **[rfb-cnpj-fetcher](fontes/empresas/rfb-cnpj-fetcher.md)** | Download paralelo dos ZIPs da base inteira de CNPJs (cerca de 29 GB descompactada) |
| **[rtn-fetcher](fontes/tesouro/rtn-fetcher.md)** | Planilhas hierárquicas do RTN viradas em DataFrame tipado |
| **[sigtap-fetcher](fontes/saude/sigtap-fetcher.md)** | Tabela unificada de procedimentos, medicamentos e OPM do SUS por competência |
| **[tesouro-direto-fetcher](fontes/tesouro/tesouro-direto-fetcher.md)** | CKAN do Tesouro, leitores por dataset, gráficos prontos |
| **[transparencia-sp-fetcher](fontes/governo/transparencia-sp-fetcher.md)** | Remuneração de servidores do Estado de São Paulo |
| **[tse-fetcher](fontes/politica/tse-fetcher.md)** | Candidaturas, bens, prestação de contas e votação por município e zona, por ano |
| **[quantilica-core](fundacoes/quantilica-core.md)** | A fundação: HTTP resiliente, storage atômico, manifestos SHA-256 |
| **[quantilica-cli](fundacoes/quantilica-cli.md)** | O ponto de entrada único: `quantilica <fonte>` com instalação sob demanda |
| **[quantilica-analytics](fundacoes/quantilica-analytics.md)** | Parquet tipado com proveniência injetada no header |
| **[quantilica-catalog](fundacoes/quantilica-catalog.md)** | Modelo canônico de observações para cruzamento multi-fonte |
| **[quantilica-sql](fundacoes/quantilica-sql.md)** | Carga idempotente em PostgreSQL de 15 fontes (substituiu os pacotes arquivados [sidra-sql](fontes/ibge/sidra-sql.md) e [bcb-sgs-sql](fontes/bcb/bcb-sgs-sql.md)) e execução de pipelines analíticos |
| **[quantilica-pipelines](fundacoes/quantilica-pipelines.md)** | Catálogo de 34 pipelines SQL declarativos, por domínio, para o quantilica-sql |
| **[quantilica-sdk](fundacoes/quantilica-sdk.md)** | SDKs oficiais da API v2 em Python (`quantilica.api`) e R (`quantilica`) |

---

## Por onde começar

### Em 5 minutos
- **[Quickstart](quickstart.md)** — instala, baixa um dataset real, plota um gráfico. Quatro caminhos prontos: IBGE, Tesouro, Saúde e Clima.

### Aprofundar
1. **[Arquitetura do Ecossistema](conceitos/arquitetura.md)** — como as partes se conectam.
2. **[Princípios de Design](conceitos/principios.md)** — por que o sistema tem essa forma.
3. **[Padrões Práticos](conceitos/padroes.md)** — receitas táticas que materializam os princípios.
4. **[Parquet + Polars](conceitos/parquet-polars.md)** — o formato e a biblioteca que sustentam tudo.

### Pela dor
| Você quer… | Vá para |
|---|---|
| Indicadores macro (PIB, IPCA, desemprego) | [IBGE](fontes/ibge/index.md) |
| Yield curve e retornos do Tesouro Direto | [Tesouro](fontes/tesouro/index.md) |
| Salários e fluxos de emprego (CAGED/RAIS) | [Trabalho](fontes/trabalho/index.md) |
| Fluxos de comércio exterior | [Comércio Exterior](fontes/comex/comex-fetcher.md) |
| Microdados de saúde pública | [Saúde Pública](fontes/saude/datasus-fetcher.md) |
| Séries climáticas históricas | [Clima](fontes/clima/inmet-fetcher.md) |
| Cruzar múltiplos domínios | [Receitas](guias/receitas/index.md) |
| Aviação civil e aeródromos | [Aviação Civil](fontes/aviacao/index.md) |
| Preços de combustíveis e exploração | [Petróleo e Gás](fontes/petroleo/index.md) |
| Dados educacionais (ENEM, SAEB, ENADE) | [Educação](fontes/educacao/index.md) |
| Mercado de capitais (companhias, fundos, ofertas, cotações) | [Mercado de Capitais](fontes/mercado-capitais/index.md) |
| Eleições: candidaturas, bens e votação | [Política (TSE e Câmara)](fontes/politica/index.md) |
| Análise de CNPJs e quadros societários | [Empresas](fontes/empresas/index.md) |

---

## Sob o capô

Todo o ecossistema é **Python 3.12+** com `uv`, saída analítica padronizada em
**Parquet + Polars** e licença **MIT**. O detalhe de stack, distribuição e padrões técnicos
está em [Contribuir](contribuir.md); o porquê das escolhas, em
[Princípios de Design](conceitos/principios.md).

---

## Contribuir

Encontrou um fetcher quebrado porque o governo mudou um endpoint? Quer sugerir uma nova fonte? Tem uma receita interessante para o Cookbook?

- **Bug em fetcher** → abra uma issue no repositório específico.
- **Nova fonte de dados** → use o template *Feature Request* no GitHub.
- **Receita de cruzamento** → PR no `docs/` com um novo arquivo em `guias/receitas/`.

Os padrões técnicos estão em [Contribuir](contribuir.md) e em [Padrões de Escrita](normas/escrita.md).
