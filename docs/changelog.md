---
title: Changelog do ecossistema Quantilica
description: Marcos importantes do ecossistema Quantilica — novos pacotes, mudanças de API, migrações de nomenclatura e marcos de documentação.
---

# Changelog

Marcos importantes do ecossistema como um todo. Cada pacote mantém seu próprio `CHANGELOG.md` no repositório do GitHub — este aqui é o resumo cross-pacote.

## 2026-12 — Pisos das dependências, Python 3.14 na CI e versões atuais do núcleo

- **Pisos por versão do Python:** `quantilica-core` 0.33.1 (2026-12-11), `quantilica-cli` 0.34.1 e `quantilica-analytics` 0.18.2 (2026-12-12) declaram o piso de `pyarrow` e `pyyaml` (e, no extra `geo`, de `pyproj` e `pyogrio`) por versão do Python. O piso antigo não tinha roda para o 3.13 ou o 3.14, e o instalador tentava compilar e falhava. No `quantilica-analytics`, `polars` sobe para `>=1.30.0` e `duckdb` para `>=2.0.0`, os pisos que a suíte realmente suporta. A suíte passa nos pisos em 3.12, 3.13 e 3.14.
- **CI:** o workflow de testes compartilhado roda a matriz completa (3.12, 3.13 e 3.14) na tag, no agendamento e no `workflow_dispatch`, e ganha o job de piso (`lowest-direct`, em cada versão do Python da matriz). Ver [Publicação e Release](normas/publicacao.md).
- **Versões em 2026-12-14:** `quantilica-core` 0.34.1, `quantilica-cli` 0.35.0 e `quantilica-analytics` 0.20.0. No core, a retomada de download passa a usar `If-Range` (nunca cola duas versões do arquivo), o tamanho que o catálogo declara (`expected_size`) detecta download truncado e `HostPolicy.max_redirects` vale no cliente síncrono; no analytics, `extract_wkb_and_bbox(..., make_valid=True)` e `sanitize_geometry` saneiam geometria inválida e `mun_6_to_7` devolve o código oficial dos 9 municípios que fogem do Módulo 10 (ver [quantilica-analytics](fundacoes/quantilica-analytics.md#geografia-geo)).

## 2026-12 — Arquivo: `sidra-sql`, `sidra-pipelines`, `bcb-sgs-sql` e `bcb-sgs-pipelines`

- **Arquivados:** os quatro repositórios passam a somente leitura. O [quantilica-sql](fundacoes/quantilica-sql.md) e o [quantilica-pipelines](fundacoes/quantilica-pipelines.md) os substituem. As versões já publicadas continuam instaláveis pelo índice, e as páginas seguem no site, num grupo **Arquivo** da navegação de Fontes de dados, como referência histórica.
- **Consulta no tempo:** o SCD Type II desses pacotes não existe no motor novo; use `ibge_sidra.dados_em(data, tabela)` (ver a entrada de 2026-11 sobre o SIDRA).

## 2026-12 — Norma de identificadores de dataset e renomeação do bruto

- **Norma:** [Identificadores de dataset](normas/identificadores.md). O `group` do catálogo, a pasta do bruto, a pasta do lake e a página de dados de um dataset têm o mesmo nome (`dataset_id`, em kebab-case, sem período e sem repetir o id da fonte), com as divergências (coleção, parte e variante) sempre declaradas. A página de dados de cada dataset tem um de quatro estados: `convertido`, `parcial`, `so-bruto` e `catalogado`.
- **`quantilica-core` 0.31.0 (2026-12-09):** `quantilica.core.identifiers` (a gramática e as verificações de ligação bruto-lake, em funções puras) e `quantilica.core.renames`, o protocolo de renomeação do bruto: o coletor que muda o esquema de nomes publica a regra no grupo de pontos de entrada `quantilica.renomeacoes`, na mesma versão que passa a gravar os nomes novos. Na 0.33.0, `ConventionalDataRepository` grava o bruto pela convenção de nomes.

## 2026-12 — Cinco coletores novos: ANEEL, Câmara, IBGE referência, INPE e SICONFI

- **Novos coletores (0.1.0, 2026-12-09):** [`aneel-fetcher`](fontes/energia/aneel-fetcher.md) (continuidade, tarifas, bandeiras e geração), [`camara-fetcher`](fontes/politica/camara-fetcher.md) (proposições, votações, deputados e cota parlamentar), [`ibge-referencia-fetcher`](fontes/ibge/ibge-referencia-fetcher.md) (municípios, distritos, estados, países, CNAE e malhas), [`inpe-fetcher`](fontes/clima/inpe-fetcher.md) (focos de queimadas) e [`siconfi-fetcher`](fontes/tesouro/siconfi-fetcher.md) (finanças de estados e municípios). O registro público passa a ter **30 coletores**.
- **Páginas de dados por dataset:** cada um dos cinco nasce com `docs/README.md` e uma página por dataset em `docs/datasets/`, e o site as publica na seção da fonte.

## 2026-10/11 — `quantilica lake` e `quantilica docs` na CLI

- **`quantilica lake select|build|audit` (`quantilica-cli` 0.14.0, 2026-10-30):** monta e audita o lake de Parquet a partir de um bruto local. `select` cria a visão com a versão vigente de cada arquivo, `build` converte por fonte e dataset em processos separados e retoma uma execução interrompida, e `audit` confere rodapés, proveniência, cobertura e leitores. Ver [quantilica-cli](fundacoes/quantilica-cli.md#lake-select-build-e-audit).
- **`quantilica docs check|schema|update` (`quantilica-cli` 0.16.0, 2026-11-08):** a verificação da [documentação dos dados](normas/documentacao-dados.md) dos coletores (norma de 2026-11-07), com o esquema de referência `<id>.schema.json` de cada dataset gerado do lake. O site passa a importar essa documentação do repositório de cada coletor, na tag da última versão.

## 2026-11 — `series_metadata` do BCB SGS criada pelo `quantilica-sql`

- **Corrigido (`quantilica-sql` 0.4.1):** o `load bcb-sgs --all` carrega também os metadados do bruto do `bcb-sgs-fetcher` e cria `series_metadata`, a tabela que as SQL de `macro/*` e `setorial/*` do [quantilica-pipelines](fundacoes/quantilica-pipelines.md) juntam a `series_data`. Antes, em banco novo, `quantilica sql run macro/...` falhava com `relation "series_metadata" does not exist`. Ver [BCB SGS no quantilica-sql](fundacoes/quantilica-sql.md#bcb-sgs-bcb_sgs).

## 2026-11 — Carga do SIDRA no `quantilica-sql` (modelo, revisões e consulta no tempo)

- **Documentado:** a seção [SIDRA do quantilica-sql](fundacoes/quantilica-sql.md#sidra-ibge_sidra) descreve o modelo estrela em formato longo, a leitura do papel de cada dimensão a partir da URL e dos metadados (nunca da posição), a vigência das revisões por versão de arquivo, `--historico`, `--force` e `--recriar`, e a função `dados_em`. A seção BCB SGS descreve `load bcb-sgs` (pasta e `--all`).
- **Corrigido:** as páginas que prometiam SCD Type II e a consulta `modificacao <= D` com `ativo = TRUE` como time travel (receita [Time Travel](guias/receitas/time-travel.md), [Bulk Load](conceitos/bulk-load.md), perfis de pesquisador e de engenheiro de dados) usam `dados_em`. A consulta antiga descartava o que foi revisado depois da data.
- **Arquivo histórico:** as páginas do `sidra-sql` (arquivado) ganharam aviso de topo apontando para a seção nova.

## 2026-11 — `sidra-fetcher` vira `ibge-sidra-fetcher`

- **Renome:** o fetcher do SIDRA passa a levar o prefixo do órgão, como `bcb-sgs` e `bcb-microdados`. A distribuição é `ibge-sidra-fetcher` e o módulo é `ibge_sidra_fetcher`, sem módulo de compatibilidade. Ver [ibge-sidra-fetcher](fontes/ibge/ibge-sidra-fetcher.md).
- **CLI:** `quantilica install ibge-sidra` e `quantilica ibge-sidra ...`. Os apelidos `sidra` e `ibge` continuam funcionando.
- **Não mudou:** o produto SIDRA, o QSID `sidra:`, o diretório `sidra/` do lake e o `sidra-sql`.

## 2026-10 — Fluxo B para os fetchers, CVM e TSE documentados

- **Distribuição:** só `quantilica-core` e `quantilica-cli` seguem no PyPI. Fetchers, `quantilica-analytics`, `quantilica-catalog` e os loaders SQL são distribuídos pelo índice próprio e instalados com `quantilica install <fonte>`. Ver [Publicação e Release](normas/publicacao.md).
- **Novos domínios documentados:** [Mercado de Capitais](fontes/mercado-capitais/index.md) (CVM) e [Política](fontes/politica/index.md) (TSE).
- **Motor SQL unificado:** o [`quantilica-sql`](fundacoes/quantilica-sql.md) (versão 0.1.1, 15 fontes) e o catálogo [`quantilica-pipelines`](fundacoes/quantilica-pipelines.md) (1.0.0, 34 pipelines) foram publicados e substituem `sidra-sql`, `bcb-sgs-sql` e os catálogos `sidra-pipelines` e `bcb-sgs-pipelines`, que seguem documentados.
- **Nova fonte:** o [`b3-fetcher`](fontes/mercado-capitais/b3-fetcher.md) (cotações históricas da B3, COTAHIST) chegou à versão 0.1.0 e ganhou página no domínio de Mercado de Capitais.
- **Comandos corrigidos:** as páginas de fonte passam a usar `quantilica <fonte>` com os nomes reais de grupo. Removidos argumentos por ano e flags que não existem (`--dataset`, `discover`, `pipeline` onde o comando não existe).
- **`check` separado de `sync`:** os fetchers baseados em `FetcherApp` e o `sidra-fetcher` expõem `check`, que compara o remoto com o local sem baixar. O `bcb-sgs-fetcher` ainda não tem esse comando.
- **Removido:** a seção de pipeline SQLite do `rtn-fetcher` saiu da documentação, porque o comando não existe na versão atual.

## 2026-09 — Publicação no PyPI e quatro fetchers novos documentados

Sete pacotes foram publicados no PyPI nesta fase. A versão vigente de cada um está no [PyPI](https://pypi.org/) ou no `CHANGELOG.md` do repositório. Desde 2026-10, só `quantilica-core` e `quantilica-cli` seguem no PyPI (ver a entrada de 2026-10).

- **Novos domínios documentados:** `anac-fetcher` (aviação civil),
  `anp-fetcher` (petróleo, gás e biocombustíveis), `inep-fetcher` (educação) e
  `rfb-cnpj-fetcher` (base de CNPJs) ganharam páginas em [Aviação](fontes/aviacao/index.md),
  [Petróleo](fontes/petroleo/index.md), [Educação](fontes/educacao/index.md) e
  [Empresas](fontes/empresas/index.md). Versões granulares nos `CHANGELOG.md` de cada repo.
- **Cliente HTTP padronizado em `httpx2`:** normas, princípios e fundações
  migrados do `httpx` direto para o cliente resiliente do `quantilica-core`.
- **CI canônico formalizado:** `test.yml` com `uv sync` único e retry no índice,
  todos os passos pós-sync com `uv run --no-sync`, `workflow_dispatch`, e
  `integration.yml` anti-deriva cross-repo em `quantilica-core` — ver
  [Publicação e Release](normas/publicacao.md).
- **Padrão `FetcherApp` adotado nos fetchers de download** (exceto `sidra-fetcher` e `bcb-sgs-fetcher`, que mantêm CLI própria; ver
  [Padronização de CLI](normas/cli-fetchers.md)) e dependências analíticas
  opcionais padronizadas para fetchers.

## 2026-08 — Cobertura de fontes: ANAC, ANP, INEP e RFB-CNPJ

Quatro novas fontes ganham coletores dedicados, seguindo os mesmos princípios
(resiliência, proveniência SHA-256, Parquet tipado):

- **`anac-fetcher`** — voos regulares, aeronaves, ocorrências e aeródromos.
- **`anp-fetcher`** — preços de combustíveis, produção, vendas e royalties.
- **`inep-fetcher`** — microdados educacionais (ENEM, Censo Escolar).
- **`rfb-cnpj-fetcher`** — base pública de CNPJs com download paralelo e conversão.

Instalação pelo fluxo canônico (`quantilica install <fonte>`) ou como
biblioteca via índice próprio. Detalhes e datasets em cada página de domínio.

## 2026-07 — Stack BCB SGS publicado no PyPI

**`bcb-sgs-fetcher` (0.5.0) e `bcb-sgs-sql` (0.2.1) agora estão no PyPI.** A cadeia
`bcb-sgs-sql` → `bcb-sgs-fetcher` → `quantilica-core` resolve direto do índice.

- **Instalação:** `pip install bcb-sgs-fetcher` / `pip install bcb-sgs-sql` (antes `git+https`).
- **Dependências por versão de registro:** `bcb-sgs-fetcher` passa a depender de
  `quantilica-core>=0.3.1` e `bcb-sgs-sql` de `bcb-sgs-fetcher>=0.5.0` — ambos antes
  fixados via `git+https`. `httpx` passou a ser declarado diretamente no fetcher.
- **Correções junto da preparação:** `series search` (CLI standalone) que quebrava com
  `AttributeError`; `run`/`transform` do `bcb-sgs-sql` que saíam com código 0 em falha;
  NULL-overwrite no upsert de metadados; registry do plugin sob `~/.config/quantilica/`;
  senha mascarada; remoção de código morto. Ver os `CHANGELOG.md` de cada repo.
- **Publicação automatizada:** workflows de CI com Trusted Publishing (OIDC), como nos
  demais pacotes.

## 2026-07 — Primeiros pacotes do núcleo publicados no PyPI

**`quantilica-core`, `sidra-fetcher` e `sidra-sql` agora estão no PyPI.** O maior
bloqueador de adoção do ecossistema Sidra — a dependência `git+https` de
`quantilica-core` — foi removido. `pip install sidra-sql` passa a resolver toda a
cadeia (`sidra-sql` → `sidra-fetcher` → `quantilica-core`) direto do índice, sem
clonar o monorepo.

- **Instalação simplificada:** os três pacotes trocaram `pip install git+https://…`
  por `pip install <pacote>` / `uv add <pacote>`.
- **Dependências por versão de registro:** `sidra-fetcher` passa a depender de
  `quantilica-core>=0.3.1` e `sidra-sql` de `sidra-fetcher>=0.7.2` — ambos antes
  fixados via `git+https`. (`typer`/`rich` continuam fornecidos pelo host
  `quantilica-cli`, não pelos fetchers — ver [Arquitetura de CLI](conceitos/arquitetura.md#arquitetura-de-cli-híbrida).)
- **Publicação automatizada:** cada repositório ganhou um workflow de CI com
  **Trusted Publishing (OIDC)** via GitHub Actions, sem tokens de API de longa
  duração — TestPyPI primeiro, PyPI em seguida, a cada tag `v*`.
- Versões publicadas: `quantilica-core` 0.3.1, `sidra-fetcher` 0.7.3,
  `sidra-sql` 1.3.0.

## 2026-06 — Configuração global unificada sob `~/.config/quantilica/`

Todos os pacotes SQL do ecossistema passam a guardar configuração global sob um
namespace compartilhado, em vez de diretórios isolados por ferramenta.

- **`bcb-sgs-sql`** e **`sidra-sql`** moveram o arquivo de config de
  `~/.config/<pacote>/config.ini` para
  `~/.config/quantilica/<pacote>/config.ini`.
- Na primeira execução após a atualização, a ferramenta detecta o arquivo antigo
  e o **migra automaticamente**, emitindo um `UserWarning`. O arquivo antigo
  não é removido — exclusão manual após confirmação.
- No Windows o caminho raiz é `%APPDATA%\quantilica\`, via `platformdirs`.
- Norma documentada em [Configuração Global das Ferramentas](normas/configuracao.md).

## 2026-05 — `sidra-pipelines` 3.0/3.1: consolidação e expansão de pipelines IBGE

**Mudança incompatível de IDs de pipeline (2.0 → 3.0).** Scripts e workflows
que referenciam IDs de pipeline pelo nome antigo precisam ser atualizados.

- **Fusão de pipelines similares com `UNION`:** séries antes separadas em
  múltiplos pipelines foram unificadas — `inpc`/`ipca`/`ipca15` (inflação),
  `pim-pf-brasil`/`pim-pf-regional`, `sinapi custo_medio`/`custo_projeto`,
  `ipp` por categoria/cnae/grupo, `ppm` rebanhos/produção/exploração,
  `populacao` censo/contagem/estimativas.
- **3.1:** novos pipelines SNIPC — índice de difusão e série de número-índice
  geral da inflação.
- Catálogo do README sincronizado com todos os pipelines ativos.

## 2026-05 — `bcb-sgs-pipelines` lançado: catálogo de pipelines macro BCB

Novo repositório de pipelines declarativos para séries do BCB SGS.

- **Seed inicial:** 6 pipelines macro — preços, juros, câmbio, atividade,
  crédito e monetário.
- **Expansão posterior:** pipelines de commodities e fluxo cambial adicionados,
  colunas em português legível por humanos.
- Segue o mesmo padrão declarativo do `sidra-pipelines` (`fetch.toml` +
  `transform.sql`), consumindo `bcb-sgs-sql` como motor de carga.

## 2026-05 — `sidra-sql` 1.3.0: export CSV com snapshot as-of e vintage storage

- **Vintage storage** na tabela `dados`: versionamento por modificação —
  cada carga preserva a revisão anterior em vez de sobrescrever, permitindo
  reconstruir o dado "como estava em" qualquer data.
- **Novo comando `export`**: exporta os dados para CSV com semântica
  *snapshot as-of* — o usuário escolhe a data de referência e recebe o
  dado válido naquele momento.
- `ensure_vintage_schema` virou no-op real após a migração (sem regressão em
  bases já atualizadas).

## 2026-05 — `bcb-sgs-sql` lançado (v0.1.1)

Novo pacote para carregar séries temporais do BCB SGS no PostgreSQL.

- Consome os dados baixados pelo `bcb-sgs-fetcher` (Via B: JSON-only) e os
  insere em schema PostgreSQL com tipo correto por série.
- **Cache com TTL configurável** (`cache_ttl_hours`): dados recentes não são
  re-baixados em execuções consecutivas do dia.
- **Barras de progresso** no fluxo de `run`: etapas de metadados, download e
  carga exibidas em tempo real.
- Carrega **metadados combinados** (nomes, unidades, periodicidade) dos arquivos
  mesclados do fetcher.
- Remove temas sem séries na subárvore ao carregar metadados (sem entradas
  órfãs).

## 2026-05 — `quantilica-core` 0.3.0: helpers de CLI, FTP monitorado e proveniência expandida

- **`expand_years_cli`** em `quantilica.core.cli`: expande intervalos `INICIO:FIM`
  com mensagens amigáveis via console Rich — adotado por todos os fetchers com
  argumento de anos.
- **`MonitoredFTP`**: cliente FTP com idle-timeout e interrupção de transferência
  — resolve travamentos silenciosos em servidores DATASUS.
- **`progress_callback`** em `download_with_manifest`: permite que plugins
  alimentem barras de progresso de bytes sem acoplamento ao Rich.
- **`manifest_version`** e grupos de proveniência rica nos manifestos: rastreamento
  de versão do schema de manifesto e campos de contexto detalhados.
- **`head_or_get` fallback**: resiliência para servidores que não suportam `HEAD`
  na verificação de `Last-Modified`.

## 2026-05 — bcb-sgs-fetcher: remoção do suporte a Parquet (breaking change)

Reforço da separação de camadas: o fetcher volta a ser um **adaptador de fonte puro**.

- **`bcb-sgs-fetcher` (v0.4.0)** removeu `save_parquet`, `points_to_dataframe` e
  `SGS_CONTRACT` (módulos `writer`/`schema` deletados) e o extra `[parquet]`. A saída passa
  a ser apenas JSON/dataclasses; deps base só `quantilica-core` + scraping.
- **`bcb-sgs-sql`** consome os snapshots **JSON** do `bcb-sgs-fetcher` e carrega em
  PostgreSQL — não usa Parquet nem depende de `polars` (depende do `bcb-sgs-fetcher`
  base, @v0.4.0).
- `rtn-fetcher` e `inmet-fetcher` **não** foram afetados — seguem exportando Parquet tipado.

## 2026-05 — Padronização das CLIs dos fetchers (breaking change)

Unificação do vocabulário de subcomandos das CLIs dos fetchers. **Mudança
incompatível**: scripts, tarefas agendadas e contêineres que chamam os comandos
antigos precisam ser atualizados.

- **`sync` é o verbo único de download.** Substitui `trade` (comex), `fetch`
  (bcb-sgs, pdet), `data` (datasus) e `download` (tesouro-direto). `rtn` e
  `inmet` já usavam `sync`. Por padrão o `sync` baixa **tudo**, com seleção
  opcional de datasets.
- **Comandos fundidos.** Pré-visualização agora é a flag `--dry-run` do `sync`
  (substitui o comando `info` do tesouro-direto); o `all` do comex foi
  absorvido pelo `sync` sem argumentos; `docs`/`aux` do datasus viraram flags
  `--docs`/`--aux` do `sync`; o `latest` do rtn virou `sync --latest`.
- **Grupos aninhados.** `bcb-sgs` reorganizado em `series` (operações por
  série) e `catalogo` (catálogo de metadados — `catalogo sync` é o antigo
  `pipeline`); `sidra` agrupa `list pesquisas` / `list agregados`.
- **Novo subcomando `pipeline`** (`sync` → `convert`/`export`) em `rtn`,
  `pdet` e `tesouro-direto`.
- **`pdet-fetcher`** passou a ter `cli.py` próprio (antes a CLI nativa vivia
  em `__main__.py`).
- Norma atualizada em [Padronização de CLI para Fetchers](normas/cli-fetchers.md)
  com o vocabulário canônico de subcomandos.

## 2026-05 — Novos pacotes de infraestrutura e integração analítica

- **`quantilica-catalog`** lançado: modelo de observação canônico (star schema) com adaptadores para BCB-SGS, RTN, INMET, Tesouro Direto e SIDRA. Resolve o cruzamento multi-fonte com um único `JOIN` em `indicator_id + geo_id + date`. O modelo geográfico foi posteriormente generalizado (breaking change interna) para suportar múltiplas granularidades geográficas.
- **`quantilica-analytics` 0.2.0** acrescentou `read_brazilian_csv`: leitura robusta de CSV com encoding CP-1252/Latin-1, separadores `;`, datas em DD/MM/AAAA e notação decimal brasileira — em uso pelos fetchers que consomem planilhas do governo.
- **`quantilica-analytics` integrado nos fetchers**: `bcb-sgs-fetcher`, `rtn-fetcher` e `inmet-fetcher` agora exportam Parquet tipado via `save_parquet` / `write_to_parquet` com `DataContract` e manifesto embutido no header.
- **`bcb-sgs-fetcher` padronizado** para as convenções do ecossistema: logging estruturado, `HttpClient` em `data.py`, `ScraperClient` mantido com httpx direto por precisar de sessão stateful.

## 2026-05 — Reescrita do portal de documentação

- Portal reestruturado com narrativa de três atos no `index.md`.
- Nova seção **Fundações** elevando `quantilica-core` e `quantilica-analytics` à navegação principal.
- Página **Proveniência & Manifestos** explicando o desenho de reprodutibilidade.
- Seção de receitas expandida para 6+ receitas cobrindo macro, finanças, saúde, clima, engenharia de dados e time travel.
- Páginas por persona: analista macro, cientista de saúde, engenheiro de dados, pesquisador acadêmico.
- Open Graph + Twitter Cards via `overrides/main.html` (sem dep extra).

## 2026-Q1 — `quantilica-analytics` lançado

- Camada analítica iniciada: reader multi-formato, writer Parquet com proveniência embarcada.

## 2025-Q4 — Harmonização de nomenclatura

Renomeação dos repositórios para o padrão `<fonte>-fetcher`:

| Nome anterior | Nome atual |
|---|---|
| `comexdown` | **`comex-fetcher`** |
| `rtnpy` | **`rtn-fetcher`** |
| `tddata` | **`tesouro-direto-fetcher`** |
| `inmet-bdmep-data` | **`inmet-fetcher`** |
| `pdet-data` | **`pdet-fetcher`** |

Detalhes do racional em [Roadmap](roadmap.md).

## 2025 — `quantilica-core` lançado

- Pacote de fundação domain-neutral: `http`, `ftp`, `storage`, `manifests`, `metadata`, `logging`, `exceptions`.
- Adoção progressiva pelos coletores de domínio.

---

## Releases por pacote

Para releases granulares (PATCH/MINOR/MAJOR), consulte o `CHANGELOG.md` ou as releases do GitHub em cada repositório:

- [bcb-sgs-fetcher](https://github.com/Quantilica/bcb-sgs-fetcher/releases)
- [bcb-sgs-sql](https://github.com/Quantilica/bcb-sgs-sql/releases)
- [bcb-sgs-pipelines](https://github.com/Quantilica/bcb-sgs-pipelines/releases)
- [comex-fetcher](https://github.com/Quantilica/comex-fetcher/releases)
- [datasus-fetcher](https://github.com/Quantilica/datasus-fetcher/releases)
- [inmet-fetcher](https://github.com/Quantilica/inmet-fetcher/releases)
- [pdet-fetcher](https://github.com/Quantilica/pdet-fetcher/releases)
- [rtn-fetcher](https://github.com/Quantilica/rtn-fetcher/releases)
- [ibge-sidra-fetcher](https://github.com/Quantilica/ibge-sidra-fetcher/releases)
- [sidra-sql](https://github.com/Quantilica/sidra-sql/releases)
- [sidra-pipelines](https://github.com/Quantilica/sidra-pipelines/releases)
- [tesouro-direto-fetcher](https://github.com/Quantilica/tesouro-direto-fetcher/releases)
- [quantilica-core](https://github.com/Quantilica/quantilica-core/releases)
- [quantilica-analytics](https://github.com/Quantilica/quantilica-analytics/releases)
- [quantilica-cli](https://github.com/Quantilica/quantilica-cli/releases)
- [quantilica-catalog](https://github.com/Quantilica/quantilica-catalog/releases)
