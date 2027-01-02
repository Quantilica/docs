---
title: Quantilica — Dados públicos brasileiros, prontos para análise
description: Ferramentas resilientes em Python para extrair, normalizar e analisar dados públicos brasileiros — IBGE, Tesouro, DATASUS, INMET, CAGED, RAIS, Comex e mais.
hide:
  - navigation
---

# Pare de raspar governo. Comece a analisar.

<div align="center">
  <img src="assets/logo-160.webp" srcset="assets/logo-320.webp 2x, assets/logo-480.webp 3x" alt="Logo Quantilica" width="160" height="160">
</div>

**Quantilica** é um ecossistema aberto de **34 coletores Python** para dados públicos brasileiros — IBGE, Tesouro Nacional, BCB, DATASUS, INMET, INPE, CAGED/RAIS, Comex, ANAC, ANATEL, ANP, ANEEL, ANS, ANTT, ONS, CAPES, INEP, CVM, TSE, Câmara dos Deputados, Receita Federal, PGFN, SICONFI e portais estaduais. Uma ferramenta especializada por fonte, todas seguindo os mesmos princípios: resiliência, **preservação histórica dos dados brutos (nada se apaga)**, proveniência criptográfica e Parquet tipado na saída. Veja a [lista completa de fontes](fontes/index.md).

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
    agregado = client.get_agregado(1737)  # IPCA: metadados + mais de 500 períodos mensais desde 1979-12
```

Cada download preserva o arquivo bruto original com o carimbo `@timestamp` da publicação oficial (**nada se apaga** quando a fonte retifica um arquivo histórico), acompanhado de um manifesto SHA-256 (proveniência total), retry automático com backoff, e saída padronizada em Parquet — pronto para Polars, DuckDB, ou o que vier.

## A promessa

Não é só mais um pacote no PyPI. É **infraestrutura aberta**: quando o IBGE muda um endpoint, o ecossistema inteiro se atualiza junto. Quando o DATASUS publica um novo arquivo `.dbc`, o crawler já sabe. Quando o Tesouro reformata a planilha de taxas, o parser absorve a mudança em uma release.

A camada de confiança entre você e os dados públicos do Brasil — para que você volte a fazer o trabalho que importa.

---

## Uma ferramenta por dor

Os principais coletores (um por órgão ou fonte pública; a lista completa, com todos os 34, está em [Fontes de dados](fontes/index.md)) e as **6 fundações** do ecossistema:

| Ferramenta | A dor que ela elimina |
|---|---|
| **[anac-fetcher](fontes/aviacao/anac-fetcher.md)** | Dados abertos da aviação civil (tarifas, registros de aeronaves, aeródromos) |
| **[aneel-fetcher](fontes/energia/aneel-fetcher.md)** | Dados abertos da ANEEL (continuidade e interrupções, tarifas, bandeiras tarifárias, empreendimentos de geração) |
| **[anp-fetcher](fontes/petroleo/anp-fetcher.md)** | Dados de preços de combustíveis, produção, vendas e royalties |
| **[antt-fetcher](fontes/transportes/antt-fetcher.md)** | Conjuntos CKAN do transporte rodoviário e ferroviário (movimentação, RNTRC, pedágios) |
| **[bcb-microdados-fetcher](fontes/bcb/bcb-microdados-fetcher.md)** | Microdados do Banco Central (SCR, ESTBAN, COSIF e estatísticas Pix) em Parquet |
| **[bcb-sgs-fetcher](fontes/bcb/bcb-sgs-fetcher.md)** | SGS/BCB sem API de metadados, séries diárias truncadas, scraping stateful |
| **[camara-fetcher](fontes/politica/camara-fetcher.md)** | Proposições, votações, deputados, frentes parlamentares e cota parlamentar da Câmara dos Deputados |
| **[capes-fetcher](fontes/educacao/capes-fetcher.md)** | Conjuntos CKAN da pós-graduação brasileira (programas, discentes, docentes, catálogo de teses) |
| **[comex-fetcher](fontes/comex/comex-fetcher.md)** | Siscomex com SSL ruim, arquivos GB, downtime governamental |
| **[cvm-fetcher](fontes/mercado-capitais/cvm-fetcher.md)** | Cadastros, companhias, fundos e ofertas da CVM, por grupo, com download independente |
| **[datasus-fetcher](fontes/saude/datasus-fetcher.md)** | FTP legado do DATASUS, crawler multithread, mais de 320 GB de microdados |
| **[ibge-referencia-fetcher](fontes/ibge/ibge-referencia-fetcher.md)** | Tabelas de referência do IBGE para juntar bases: municípios (códigos de 6 e 7 dígitos), distritos, estados, países, CNAE e malhas municipais |
| **[ibge-sidra-fetcher](fontes/ibge/ibge-sidra-fetcher.md)** | API REST do IBGE instável, rate limiting, períodos em strings ambíguas |
| **[inep-fetcher](fontes/educacao/inep-fetcher.md)** | Download dos microdados educacionais do INEP por grupo (ENEM, SAEB, ENADE e outros) |
| **[infosiga-fetcher](fontes/transportes/infosiga-fetcher.md)** | Sinistros de trânsito e dados do Infosiga-SP (Detran-SP) em downloads versionados |
| **[inmet-fetcher](fontes/clima/inmet-fetcher.md)** | INMET BDMEP, séries climáticas históricas com encoding limpo |
| **[inpe-fetcher](fontes/clima/inpe-fetcher.md)** | Focos de queimadas do Programa Queimadas do INPE, em CSV de servidor com listagem de diretório, convertidos para Parquet |
| **[ipeadata-fetcher](fontes/ipea/ipeadata-fetcher.md)** | API OData v4 do Ipeadata (séries macroeconômicas, regionais e sociais) para Parquet |
| **[loterias-fetcher](fontes/loterias/loterias-fetcher.md)** | Resultados históricos das Loterias CAIXA |
| **[ons-fetcher](fontes/energia/ons-fetcher.md)** | Operação do Sistema Interligado Nacional (carga, geração, CMO, disponibilidade) via CKAN/S3 do ONS |
| **[pdet-fetcher](fontes/trabalho/pdet-fetcher.md)** | CAGED/RAIS de 50M+ linhas, processadas com Polars sem estourar memória |
| **[pgfn-fetcher](fontes/tesouro/pgfn-fetcher.md)** | Dívida Ativa da União e FGTS da PGFN com extração massiva por inscrição |
| **[rfb-cnpj-fetcher](fontes/empresas/rfb-cnpj-fetcher.md)** | Download paralelo dos ZIPs da base inteira de CNPJs (cerca de 29 GB descompactada) |
| **[rtn-fetcher](fontes/tesouro/rtn-fetcher.md)** | Planilhas hierárquicas do RTN viradas em DataFrame tipado |
| **[siconfi-fetcher](fontes/tesouro/siconfi-fetcher.md)** | Finanças de estados e municípios no SICONFI (DCA, RREO, RGF e matriz de saldos), pela API do Tesouro Nacional, sem download em lote |
| **[sigtap-fetcher](fontes/saude/sigtap-fetcher.md)** | Tabela unificada de procedimentos, medicamentos e OPM do SUS por competência |
| **[tesouro-direto-fetcher](fontes/tesouro/tesouro-direto-fetcher.md)** | CKAN do Tesouro, leitores por dataset, gráficos prontos |
| **[transparencia-sp-fetcher](fontes/governo/transparencia-sp-fetcher.md)** | Remuneração de servidores do Estado de São Paulo |
| **[tse-fetcher](fontes/politica/tse-fetcher.md)** | Candidaturas, bens, prestação de contas e votação por município e zona, por ano |
| **[quantilica-core](fundacoes/quantilica-core.md)** | A fundação: HTTP resiliente, storage atômico, manifestos SHA-256 |
| **[quantilica-cli](fundacoes/quantilica-cli.md)** | O ponto de entrada único: `quantilica <fonte>` com instalação sob demanda |
| **[quantilica-analytics](fundacoes/quantilica-analytics.md)** | Parquet tipado com proveniência injetada no header e o motor do lake Hive |
| **[quantilica-catalog](fundacoes/quantilica-catalog.md)** | Modelo canônico de observações para cruzamento multi-fonte |
| **[quantilica-sql](fundacoes/quantilica-sql.md)** | Carga idempotente em PostgreSQL com adaptadores por fonte (substituiu os pacotes arquivados [sidra-sql](fontes/ibge/sidra-sql.md) e [bcb-sgs-sql](fontes/bcb/bcb-sgs-sql.md)) e execução de pipelines analíticos |
| **[quantilica-pipelines](fundacoes/quantilica-pipelines.md)** | Catálogo de pipelines SQL declarativos, por domínio (macro, setorial, IBGE e marts), para o quantilica-sql |

---

## Por onde começar

### Em 5 minutos
- **[Quickstart](quickstart.md)** — instala, baixa um dataset real, plota um gráfico. Um caminho pronto por domínio: IBGE, Tesouro, Saúde, Clima e BCB.

### Consultar o lake e a documentação
- **[Ler o lake com DuckDB e Polars](guias/consumir-o-lake.md)** — consultas sobre o Parquet que os coletores gravam.
- **[Referência da CLI](referencia/cli.md)** e **[Variáveis de ambiente](referencia/variaveis-de-ambiente.md)** — cada comando, opção e variável.
- **[Perguntas frequentes](faq.md)**, **[Glossário](glossario.md)** e **[Política de dados e licenças](politica-de-dados.md)** — respostas curtas, termos do projeto e o que se pode fazer com os dados.

### Aprofundar
1. **[Arquitetura do Ecossistema](conceitos/arquitetura.md)** — como as partes se conectam.
2. **[Princípios de Design](conceitos/principios.md)** — por que o sistema tem essa forma.
3. **[Padrões Práticos](conceitos/padroes.md)** — receitas táticas que materializam os princípios.
4. **[Parquet + Polars](conceitos/parquet-polars.md)** — o formato e a biblioteca que sustentam tudo.

### Pela dor
| Você quer… | Vá para |
|---|---|
| Indicadores macro (PIB, IPCA, desemprego) | [IBGE](fontes/ibge/index.md) |
| Yield curve, dívida ativa e finanças de estados e municípios | [Tesouro](fontes/tesouro/index.md) |
| Salários e fluxos de emprego (CAGED/RAIS) | [Trabalho](fontes/trabalho/index.md) |
| Fluxos de comércio exterior | [Comércio Exterior](fontes/comex/index.md) |
| Microdados de saúde pública | [Saúde Pública](fontes/saude/index.md) |
| Planos de saúde: operadoras, beneficiários, contabilidade e demandas dos consumidores | [Saúde Pública](fontes/saude/index.md) |
| Séries climáticas históricas e focos de queimadas | [Clima](fontes/clima/index.md) |
| Cruzar múltiplos domínios | [Receitas](guias/receitas/index.md) |
| Aviação civil e aeródromos | [Aviação Civil](fontes/aviacao/index.md) |
| Preços de combustíveis e exploração | [Petróleo e Gás](fontes/petroleo/index.md) |
| Dados educacionais (ENEM, SAEB, ENADE) | [Educação](fontes/educacao/index.md) |
| Mercado de capitais (companhias, fundos e ofertas) | [Mercado de Capitais](fontes/mercado-capitais/index.md) |
| Eleições, candidaturas, bens, votação e atividade legislativa | [Política (TSE e Câmara)](fontes/politica/index.md) |
| Análise de CNPJs e quadros societários | [Empresas](fontes/empresas/index.md) |
| Carga, geração e tarifas de energia elétrica | [Energia Elétrica](fontes/energia/index.md) |
| Transporte rodoviário e ferroviário, sinistros de trânsito | [Transportes](fontes/transportes/index.md) |
| Acessos de banda larga, telefonia e TV por assinatura por município | [Telecomunicações](fontes/telecomunicacoes/index.md) |
| Remuneração de servidores públicos de SP | [Governo e Transparência](fontes/governo/index.md) |
| Séries macroeconômicas, regionais e sociais do Ipea | [Ipeadata](fontes/ipea/index.md) |
| Resultados históricos das loterias | [Loterias](fontes/loterias/index.md) |

---

## Sob o capô

Todo o ecossistema é **Python 3.12+** com `uv`, saída analítica padronizada em
**Parquet + Polars** e licença **MIT**. O detalhe de stack, distribuição e padrões técnicos
está em [Contribuir](contribuir.md); o porquê das escolhas, em
[Princípios de Design](conceitos/principios.md).

---

## Contribuir

Encontrou um fetcher quebrado porque o governo mudou um endpoint? Quer sugerir uma nova fonte? Tem uma receita de cruzamento de fontes para a seção de Receitas?

- **Bug em fetcher** → abra uma issue no repositório específico.
- **Nova fonte de dados** → use o template *Feature Request* no GitHub; para escrever o coletor, siga o guia [Criar um coletor novo](guias/novo-fetcher.md).
- **Receita de cruzamento** → PR no `docs/` com um novo arquivo em `guias/receitas/`.

Os padrões técnicos estão em [Contribuir](contribuir.md) e em [Padrões de Escrita](normas/escrita.md).
