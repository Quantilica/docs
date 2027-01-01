---
title: Glossário
description: "Termos do ecossistema Quantilica: bruto, lake, dataset, partição Hive, manifesto, vigente, estado de dataset, fetcher, host, registro e fluxos A e B."
---

# Glossário

Os termos que aparecem na documentação e na CLI, com a definição que o código e as normas usam e a página que explica cada um. Para a política de uso dos dados, veja [Política de dados](politica-de-dados.md); para dúvidas práticas, as [perguntas frequentes](faq.md).

**Índice:**
[Alias](#alias) ·
[Apelido](#apelido) ·
[Bruto](#bruto) ·
[Carimbo](#carimbo) ·
[Coleção](#colecao) ·
[Contrato de dados](#contrato-de-dados) ·
[Conversor](#conversor) ·
[Dataset](#dataset) ·
[Descritor](#descritor) ·
[Estado de dataset](#estado-de-dataset) ·
[Extra](#extra) ·
[`file_key`](#file-key) ·
[Fetcher](#fetcher) ·
[`FetcherApp`](#fetcherapp) ·
[`FetcherInfo`](#fetcherinfo) ·
[Fluxo A e Fluxo B](#fluxos-de-publicacao) ·
[Fonte](#fonte) ·
[Hive](#hive) ·
[Host](#host) ·
[Índice](#indice) ·
[Lake](#lake) ·
[Ledger](#ledger) ·
[Manifesto](#manifesto) ·
[Nada se apaga](#nada-se-apaga) ·
[Parte](#parte) ·
[Partição](#particao) ·
[Piso de dependência](#piso) ·
[Plugin](#plugin) ·
[Proveniência](#proveniencia) ·
[Redistribuição](#redistribuicao) ·
[Registro público](#registro-publico) ·
[`select`, `build` e `audit`](#select-build-audit) ·
[Tier](#tier) ·
[Time travel](#time-travel) ·
[Variante](#variante) ·
[Vigente](#vigente)

## Camadas e arquivos {#camadas-e-arquivos}

### Bruto {#bruto}

A camada com os arquivos **como a fonte os publica** (ZIP, CSV, DBC, JSON...), cada um com o seu manifesto. Só cresce: uma republicação vira um arquivo novo ao lado do antigo. O nome segue `{base}@{carimbo}.{ext}`. Veja [Convenções de Armazenamento](conceitos/storage.md#nomenclatura-de-arquivos).

### Carimbo {#carimbo}

O `@AAAAMMDD` (ou `@AAAAMMDDTHHMMSS`) no nome de um arquivo bruto: a data em que a **fonte** publicou aquele arquivo, não a do download. É o que ordena as versões de um mesmo arquivo. Veja [Convenções de Armazenamento](conceitos/storage.md#nomenclatura-de-arquivos).

### Lake {#lake}

A camada de Parquet particionado em Hive, em `<raiz>/<fonte>/<dataset>/<chave>=<valor>/<file_key>.parquet`. Guarda só a versão vigente de cada arquivo bruto. A raiz vem de `QUANTILICA_LAKE_DIR`. Veja [Padronização de Lake Hive](normas/lake.md) e [Ler o lake com DuckDB e Polars](guias/consumir-o-lake.md).

### Hive (particionamento) {#hive}

A convenção de pastas `chave=valor` (`ano=2025/mes=01/`). O motor reconstrói as colunas de partição a partir do caminho: elas **não** ficam dentro do Parquet. Valor ausente vira a pasta `__HIVE_DEFAULT_PARTITION__`. Veja [Padronização de Lake Hive](normas/lake.md#regras-de-nomenclatura-e-sanitização).

### Partição {#particao}

Um nível `chave=valor` da árvore do lake. As chaves e os tipos (`varchar`, `int`, `date`...) de cada dataset estão no [descritor](#descritor), nos campos `partition_keys` e `partition_types`. Veja [Parquet + Polars](conceitos/parquet-polars.md) para o efeito no desempenho.

### Descritor (`_dataset.json`) {#descritor}

O arquivo na raiz de cada dataset do lake que diz a fonte, o `dataset_id`, o `alias`, as partições, os tipos e o conversor. Veja [Padronização de Lake Hive](normas/lake.md#4-descritor-_datasetjson).

### `file_key` {#file-key}

O nome do arquivo bruto sem a extensão e sem o carimbo (`vendas_2025-01@20250320.csv` tem `file_key` `vendas_2025-01`). É também o nome do Parquet no lake, com `-NNN` quando o arquivo é dividido em partes. Veja [Padronização de Lake Hive](normas/lake.md#regras-de-nomenclatura-e-sanitização).

### Manifesto (sidecar) {#manifesto}

O `<arquivo>.manifest.json` gravado ao lado de cada download, com a URL de origem, a data, o tamanho, o SHA-256 e o produtor. Prova o que foi baixado e quando. Veja [Proveniência & Manifestos](conceitos/proveniencia.md).

### Proveniência {#proveniencia}

O rastro de onde veio cada dado: o manifesto no bruto e as chaves `quantilica.*` no rodapé de cada Parquet (arquivo de origem, `origin_sha256`, data da conversão, conversor). Veja [Proveniência & Manifestos](conceitos/proveniencia.md#proveniência-embarcada-em-parquet-e-no-lake-hive).

### Nada se apaga {#nada-se-apaga}

O princípio da camada bruta: nenhuma versão é sobrescrita nem removida; quando a fonte republica, o arquivo novo convive com o antigo. Veja [Convenções de Armazenamento](conceitos/storage.md#preservação-histórica-e-imutabilidade-da-camada-bruta-nada-se-apaga).

### Vigente {#vigente}

A versão de maior carimbo de cada arquivo bruto, a única que alimenta o lake. A função `select_current(paths, *, exclude=None, root=None)` do `quantilica-core` a escolhe; na CLI é o `quantilica lake select`, que monta a **visão vigente**. Veja [Ler o lake](guias/consumir-o-lake.md#versao-vigente).

### Ledger {#ledger}

Uma exportação opcional, em JSON Lines ou CSV, com o caminho e o SHA-256 de cada arquivo bruto de um acervo. O `quantilica lake audit --ledger` confere a proveniência também contra ele. Montar o lake não depende dele. Veja [Montar o lake numa máquina nova](guias/lake-maquina-nova.md#o-ledger-é-opcional).

### `select`, `build` e `audit` {#select-build-audit}

Os três passos de `quantilica lake`: `select` monta a visão vigente do bruto, `build` converte para Parquet (uma tarefa por fonte e dataset, retomável) e `audit` confere rodapés, proveniência, cobertura e estrutura. Veja [Montar o lake numa máquina nova](guias/lake-maquina-nova.md).

### Conversor {#conversor}

O código do coletor (módulo `lake.py`) que lê o bruto e grava o lake. É registrado no grupo de entry points `quantilica.lake` e depende do extra `analysis`. Veja [Padronização de Lake Hive](normas/lake.md#7-integração-com-fetchers-e-cli).

### Contrato de dados (`DataContract`) {#contrato-de-dados}

A declaração das colunas e dos tipos esperados de um dataset. O conversor a usa para travar os tipos antes de gravar o Parquet e para falhar cedo quando a fonte muda o nome ou o tipo de uma coluna. O id e a versão do contrato ficam no rodapé (`quantilica.contract.id` e `quantilica.contract.version`). Veja [Contratos de dados](conceitos/contratos-de-dados.md) e, para o contrato Python (`cast()`/`validate()`), [quantilica-analytics](fundacoes/quantilica-analytics.md#data-contracts).

### Time travel {#time-travel}

Reproduzir uma análise com os dados e a versão da época, usando o manifesto (que prova o conteúdo) e as versões preservadas do bruto. No PostgreSQL do `quantilica-sql`, a função `dados_em(data, tabela)` faz a consulta no tempo do SIDRA. O lake não tem uma função equivalente. Veja a [receita](guias/receitas/time-travel.md).

## Identificadores e estados {#identificadores-e-estados}

### Fonte {#fonte}

O órgão e o sistema de onde vêm os dados, representados pelo id do coletor (`source_id`): `inmet`, `pdet`, `ibge-sidra`. É a primeira pasta do dataset no lake (`<fonte>/<dataset>`). Veja o [catálogo de fontes](fontes/index.md).

### Dataset e `dataset_id` {#dataset}

Um conjunto de dados com nome único em toda a pilha: o grupo do catálogo, a pasta do bruto, a pasta do lake e a página de documentação. O `dataset_id` é kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`), sem período e sem repetir o nome da fonte, com até 40 caracteres (64 nos ids `<coleção>-<tabela>`). Veja [Identificadores de dataset](normas/identificadores.md#3-gramática).

### Alias {#alias}

O campo `alias` do descritor: o `dataset_id` com `-` trocado por `_` (`rais-vinculos` vira `rais_vinculos`), usado como nome da view SQL (`<fonte>.<alias>`). Não se escolhe à mão. Veja [Identificadores de dataset](normas/identificadores.md#3-gramática).

### Coleção {#colecao}

Um arquivo bruto com várias tabelas (um ZIP, uma planilha de várias abas) que gera mais de um dataset: a pasta do bruto leva o nome da coleção e cada tabela vira `<colecao>-<tabela>`. Veja [Identificadores de dataset](normas/identificadores.md#43-coleção-um-arquivo-com-várias-tabelas).

### Parte {#parte}

Quando mais de uma pasta do bruto alimenta o mesmo dataset, cada pasta se chama `<dataset_id>-<parte>` e o catálogo do coletor declara as partes. Veja [Identificadores de dataset](normas/identificadores.md#44-parte-várias-pastas-para-um-dataset).

### Variante {#variante}

Um recorte ou granularidade que o conversor deriva com sufixo (`-anual`, `-historico`, `-atual`). Cada variante é um dataset comum, declarado, com página própria; uma combinação não prevista é erro de conversão. Veja [Identificadores de dataset](normas/identificadores.md#45-variante-sufixos-gerados-pelo-conversor).

### Estado de dataset {#estado-de-dataset}

O campo `lake.estado` da página de dados: `convertido` (está no lake), `parcial` (está no lake, mas falta converter parte do bruto, descrita em `lake.falta`), `so-bruto` (é coletado, mas não vai ao lake) e `catalogado` (conhecido, não coletado). Só os dois primeiros têm Parquet. Veja [Documentação dos dados](normas/documentacao-dados.md#estados-no-lake-lakeestado).

### Tier {#tier}

Nível de um conjunto no catálogo de alguns coletores. No `ons` e no `capes`, **R1** é o primeiro lote, o que `list` e `sync` baixam hoje, e **listado** consta do catálogo sem download ainda (`catalogo --tier r1|listed`). No `aneel`, os níveis são `padrao`, `pedido` e `catalogo`. Veja o [ons-fetcher](fontes/energia/ons-fetcher.md#conjuntos-r1-e-listados) e o [aneel-fetcher](fontes/energia/aneel-fetcher.md).

## Ferramentas e registro {#ferramentas-e-registro}

### Fetcher (coletor) {#fetcher}

O pacote `<id>-fetcher` que baixa uma fonte, guarda o manifesto e, com o extra `analysis`, converte para o lake. "Coletor" e "fetcher" são o mesmo termo. O repositório e a distribuição seguem o id do registro. Veja [Arquitetura do Ecossistema](conceitos/arquitetura.md); para criar um, o guia de [criação de um novo coletor](guias/novo-fetcher.md).

### Plugin {#plugin}

O aplicativo Typer que um fetcher registra no grupo de entry points `quantilica.fetchers`. O [host](#host) o descobre e o monta como `quantilica <fonte>`. Veja [Plugin (plugin.py)](normas/cli-fetchers/plugin.md).

### Host {#host}

O `quantilica-cli`: a CLI única que descobre os plugins instalados, instala fontes sob demanda (`quantilica install`) e traz os comandos comuns (`lake`, `docs`, `manifests`, `health`, `registry`). Não depende de nenhum fetcher. Veja [quantilica-cli](fundacoes/quantilica-cli.md).

### `FetcherApp` {#fetcherapp}

A classe do `quantilica-cli` sobre a qual cada plugin é montado. Dá a todos os coletores os mesmos subcomandos (`list`, `sync`, `check`, `convert`, `pipeline`) e opções. Veja [Padronização de CLI para Fetchers](normas/cli-fetchers.md).

### `FetcherInfo` {#fetcherinfo}

Os fatos de uma fonte, declarados no pacote do fetcher: id, nome, apelidos, órgão, licença, página oficial, cadência, domínio, redistribuição. Entram no registro público. Veja [quantilica-core](fundacoes/quantilica-core.md) e a [política de dados](politica-de-dados.md#licenca-e-redistribuicao).

### Apelido {#apelido}

Um nome alternativo de uma fonte que a CLI aceita no lugar do id canônico (`sidra` e `ibge` para `ibge-sidra`, `td` para `tesouro-direto`). Veja [quantilica-cli](fundacoes/quantilica-cli.md#executar-um-fetcher).

### Extra {#extra}

Um grupo opcional de dependências de um pacote. `analysis` (nos coletores) traz o conversor para o lake; `lake` (no `quantilica-cli` e no `quantilica-sql`) traz o motor do lake e o DuckDB; `docs` (no `quantilica-core`) traz a verificação da documentação dos dados. Instala-se com, por exemplo, `quantilica install pdet --extra analysis`.

### Registro público {#registro-publico}

O arquivo `https://index.quantilica.com/registry.json` com os fatos de todos os coletores: ids, apelidos, órgão, licença, redistribuição, repositório, versão, pasta de documentação. A CLI, a navegação deste site e o `quantilica install` o leem. O formato está no módulo `registry` do [quantilica-core](fundacoes/quantilica-core.md).

### Índice {#indice}

O índice de pacotes da Quantilica, `https://index.quantilica.com/simple/`, onde ficam os coletores, o `quantilica-analytics`, o `quantilica-sql` e o `quantilica-catalog`. Só o `quantilica-core` e o `quantilica-cli` estão no PyPI. Veja [Publicação e Release](normas/publicacao.md) e as [perguntas frequentes](faq.md#indice-proprio).

### Fluxo A e Fluxo B {#fluxos-de-publicacao}

Os dois caminhos de release: o **Fluxo A** publica no PyPI (Trusted Publishing) o `quantilica-core` e o `quantilica-cli`; o **Fluxo B** publica os demais pacotes como GitHub Release e os expõe no índice próprio. Veja [Publicação e Release](normas/publicacao.md).

### Piso de dependência {#piso}

A versão mínima que o `pyproject.toml` declara para uma dependência (`polars>=1.20`). É uma promessa: o pacote tem de funcionar com ela, e a CI pode rodar a suíte com as dependências diretas nas versões mínimas (entrada `piso` do workflow, bloqueante por padrão). Veja [Pisos das dependências](normas/pyproject.md#5-pisos-das-dependências).

### Redistribuição {#redistribuicao}

O campo `redistribuicao` do `FetcherInfo`: `aberta`, `restrita` ou vazio (ainda não avaliada). `restrita` avisa que os termos da fonte podem limitar a redistribuição dos dados. Veja a [política de dados](politica-de-dados.md#redistribuicao-restrita).
