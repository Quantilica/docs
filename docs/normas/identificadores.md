---
title: Identificadores de dataset
description: Norma da gramática de identificadores de dataset, relação entre bruto e lake, nomes de arquivo, fetchers de séries e verificação no quantilica-core.
---

# Identificadores de dataset

## 1. Para que serve

Esta norma define a gramática e o vínculo entre os identificadores de um conjunto de dados em todos os fetchers da Quantilica: o grupo do catálogo, a pasta no armazenamento bruto, o identificador no lake Hive, a página de documentação dos dados e o nome dos arquivos baixados. Ela complementa [Padronização de CLI para Fetchers](cli-fetchers.md), [Padronização de Lake Hive](lake.md), [Convenções de Armazenamento](../conceitos/storage.md) e [Documentação dos dados](documentacao-dados.md).

---

## 2. Os nomes de um conjunto de dados

No caso normal (relação 1:1), um conjunto de dados tem um único nome (`<dataset_id>`) em toda a pilha:

```text
group no catálogo        == <dataset_id>
pasta no bruto           == {output}/<dataset_id>/
pasta no lake            == $QUANTILICA_LAKE_DIR/<source_id>/<dataset_id>/
página de documentação   == docs/datasets/<dataset_id>.md
esquema de referência    == docs/datasets/<dataset_id>.schema.json
```

- O primeiro nível do diretório bruto é sempre a pasta do dataset (ou da coleção/parte, conforme a [seção 4](#4-relações-entre-bruto-e-lake)), sem níveis intermediários de diretório e sem arquivos soltos na raiz.
- Mapas paralelos para traduzir `group` em outro nome de diretório (como `_GROUP_DIRS`) não são permitidos.
- Quando nomes existentes divergem entre catálogo, bruto e lake, **vence o identificador público** (o do lake e da documentação dos dados).

---

## 3. Gramática

Todo `dataset_id`, nome de coleção, nome de parte e `slug` segue a expressão regular:

```text
^[a-z0-9]+(-[a-z0-9]+)*$
```

Regras de formação:

- **Sem período no identificador:** anos, meses ou datas não entram no `dataset_id`, sem lista de exceções. Quebras de leiaute ou metodologia expressam-se pelo nome da metodologia (por exemplo, `novo-caged-mov`) ou por sufixo de versão (`-v1`, `-v2`).
- **Sem repetição do identificador do fetcher:** o `dataset_id` não repete o nome da fonte. Por exemplo, o alvo para o `tesouro-direto-fetcher` são os identificadores `investidores`, `operacoes`, `estoque`, `vendas`, `recompras`, `vencimentos`, `taxas` e `cupons`, sem o prefixo `tesouro-direto-` (alvo ainda não aplicado: a versão publicada usa nomes como `taxas-dos-titulos-ofertados-pelo-tesouro-direto`).
- **Limite de tamanho:** até **40 caracteres** para datasets simples e nomes de coleção; até **64 caracteres** para identificadores de coleção no formato `<colecao>-<tabela>`.
- **Nome de tabela vindo da fonte:** sublinhados (`_`) são trocados por hífens (`-`).
- **Nome derivado de slug da fonte (por exemplo, portais CKAN):** removem-se preposições e artigos, o nome da fonte e anos. Se o resultado ainda ultrapassar 40 caracteres, adota-se uma abreviação explícita aprovada na revisão do fetcher.

No lake e nos esquemas de dados:

- **Colunas e chaves de partição** continuam em `snake_case` (`^[a-z][a-z0-9_]*$`), conforme a [Padronização de Lake Hive](lake.md#regras-de-nomenclatura-e-sanitização).
- **Campo `alias` do `_dataset.json`:** é derivado automaticamente do `dataset_id`, trocando `-` por `_` (por exemplo, `rais-vinculos` gera `rais_vinculos`).

---

## 4. Relações entre bruto e lake

### 4.1 Relação 1:1 (caso normal)

Uma pasta do bruto alimenta exatamente um dataset no lake, com o mesmo nome.

Exemplo neutro:

```text
bruto: {output}/entregas/entregas_2025@20250401.csv
lake:  $QUANTILICA_LAKE_DIR/<fonte>/entregas/ano=2025/entregas_2025.parquet
doc:   docs/datasets/entregas.md
```

Exemplo real (`comex-fetcher`): a pasta `exp/` produz o dataset `exp` (`exp/exp_2024@20250115.csv` → `comex/exp/ano=2024/exp_2024.parquet`).

### 4.2 Pasta temática (proibida)

Uma pasta do bruto não pode agrupar arquivos de datasets diferentes. Cada dataset tem sua própria pasta e o conversor identifica o dataset pela pasta onde o arquivo reside, nunca por trechos do nome do arquivo. O tema continua existindo como **apelido de grupo** na CLI (`GROUP_ALIASES`) e como agrupamento na documentação da fonte.

Exemplo neutro:

```text
# Incorreto: pasta temática misturando dois datasets
{output}/transporte/rodovias_2025@20250401.csv
{output}/transporte/ferrovias_2025@20250401.csv

# Correto: uma pasta por dataset; "transporte" vira apelido de grupo na CLI
{output}/rodovias/rodovias_2025@20250401.csv
{output}/ferrovias/ferrovias_2025@20250401.csv
```

Exemplo-alvo (`tesouro-direto-fetcher`, alvo ainda não aplicado): os resgates publicados pela fonte formam três datasets, e cada um ocupa a sua pasta (`recompras/`, `vencimentos/`, `cupons/`); "resgates" existiria só como apelido de grupo na CLI. Hoje os datasets publicados têm os nomes longos da fonte (`recompras-do-tesouro-direto`, `vencimentos-do-tesouro-direto`, `pagamento-de-cupom-de-juros-do-tesouro-direto`).

### 4.3 Coleção (um arquivo com várias tabelas)

Quando um único arquivo bruto (por exemplo, um `.zip` com várias tabelas ou uma planilha com várias abas) gera mais de um dataset no lake, a pasta do bruto leva o nome da **coleção** (`<colecao>`). No lake, cada tabela chama-se `<colecao>-<tabela>`, ou usa o próprio nome `<colecao>` quando é a tabela principal.

Cada dataset gerado tem página em `docs/datasets/<dataset_id>.md` (com o campo opcional `dataset.colecao` no cabeçalho) e arquivo `<dataset_id>.schema.json`. A coleção possui uma página-índice.

Exemplo neutro:

```text
bruto: {output}/relatorio/relatorio_2025@20250401.zip
lake:  $QUANTILICA_LAKE_DIR/<fonte>/relatorio/            # tabela principal (opcional)
       $QUANTILICA_LAKE_DIR/<fonte>/relatorio-resumo/
       $QUANTILICA_LAKE_DIR/<fonte>/relatorio-detalhes/
doc:   docs/datasets/relatorio-resumo.md                  # dataset.colecao: relatorio
       docs/datasets/relatorio-detalhes.md                # dataset.colecao: relatorio
```

Exemplo-alvo (`infosiga-fetcher` e `rtn-fetcher`, ainda não aplicado): em `infosiga`, a coleção `sinistros` geraria `sinistros`, `sinistros-pessoas` e `sinistros-veiculos`; em `rtn`, a coleção `serie-historica` geraria datasets como `serie-historica-tabela-1-1`. Hoje os datasets publicados são `sinistros`, `pessoas` e `veiculos` (infosiga) e `tabela-1-1`, `tabela-1-2`... (rtn).

### 4.4 Parte (várias pastas para um dataset)

Quando mais de uma pasta do bruto alimenta o mesmo dataset no lake, cada pasta segue o formato `<dataset_id>-<parte>` e o catálogo declara explicitamente as partes do dataset. A ligação vale pela declaração no catálogo: o prefixo `<dataset_id>-` é condição necessária, não suficiente.

Exemplo neutro:

```text
bruto: {output}/pagamentos-corrente/pagamentos-corrente_2025-03@20250401.csv
       {output}/pagamentos-historico/pagamentos-historico_2024@20250115.zip
lake:  $QUANTILICA_LAKE_DIR/<fonte>/pagamentos/
```

Exemplo-alvo (`transparencia-sp-fetcher`, ainda não aplicado): as pastas `remuneracao-corrente`, `remuneracao-historico` e `remuneracao-rar` seriam declaradas no catálogo como partes do dataset `remuneracao`. Hoje as pastas do bruto são `corrente/`, `historico/` e `rar/`, e o lake já tem o dataset `remuneracao`.

### 4.5 Variante (sufixos gerados pelo conversor)

Quando o conversor deriva recortes ou granularidades distintos com sufixos como `-anual`, `-historico`, `-semestral`, `-atual` ou `-presal`, cada variante é um dataset comum: entra na lista fixa declarada, com página e `.schema.json` próprios.

- Combinação não prevista é **erro de conversão** — o conversor nunca cria um dataset novo em silêncio.
- Conjuntos abertos na fonte (como anexos por letra ou número) são declarados item a item; um item novo na origem falha a conversão até ser declarado.

Exemplo neutro:

```text
bruto: {output}/producao/producao_2025@20250401.csv
lake:  $QUANTILICA_LAKE_DIR/<fonte>/producao/
       $QUANTILICA_LAKE_DIR/<fonte>/producao-anual/
```

Exemplo-alvo (`anac-fetcher` e `anp-fetcher`, ainda não aplicado): em `anac`, o cadastro vigente de drones e de aeronaves viraria `drones-atual` e `rab-atual`, cada um declarado e com página e schema próprios; em `anp`, as variantes `-presal` e os anexos de lubrificantes (`movimentacao-derivados-lubrificante-anexo-a`, `-b`…) seriam declarados item a item. Hoje o conversor já grava essas variantes no lake (`drones-atual` e `rab-atual` no anac; `ppg-presal` e os anexos `movimentacao-derivados-lubrificante-anexo-a`… no anp), mas elas ainda não estão declaradas em `datasets()` nem têm página e schema próprios.

### 4.6 Declaração completa de `datasets()`

O método `datasets()` do conversor lista **tudo** o que o conversor grava no lake e **somente** o que ele grava. A verificação confere nos dois sentidos:

- todo dataset gravado pelo conversor precisa estar declarado em `datasets()`;
- todo dataset declarado em `datasets()` precisa ligar-se ao bruto por relação 1:1, coleção ou parte declarada (incluindo variantes declaradas derivadas dessa ligação).

Datasets em estado `so-bruto` (coletados, mas não convertidos) e `catalogado` (conhecidos, mas não coletados) não são declarados pelo conversor: ele declara só o que grava no lake. A página deles existe sem que o id conste em `datasets()` ([Documentação dos dados](documentacao-dados.md#estados-no-lake-lakeestado)).

---

## 5. Nome do arquivo bruto e id da entrada

O campo `base_id` não é mais usado. Todo arquivo bruto segue o formato:

```text
<pasta>_<token de partição>[_<slug>]@<carimbo>.<ext>
```

Quando o dataset não é particionado (arquivo único), omite-se o token de partição:

```text
<pasta>[_<slug>]@<carimbo>.<ext>
```

- **Prefixo igual à pasta:** o prefixo do arquivo coincide com o nome da pasta onde ele está armazenado (`<pasta>`).
- **`slug`:** componente opcional em kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`) usado para distinguir arquivos remotos diferentes dentro da mesma partição.
- **Token de partição:** segue a gramática definida em [Convenções de Armazenamento](../conceitos/storage.md#gramática-canônica-de-particionamento-format_partition_token) — mês com hífen (`AAAA-MM`), trimestre sem zero à esquerda (`AAAA-T3`) e geografia em minúsculas ao final (`AAAA-MM-uf`). No lake, valores ausentes de partição usam `__HIVE_DEFAULT_PARTITION__`. O `T` do trimestre é **convenção deste projeto**: a ISO 8601-2 codifica trimestre como `AAAA-33`..`AAAA-36` e a RFC 3339 não define trimestre (e proíbe precisão reduzida), então `AAAA-T1` nunca é serializado como data. `AAAA-Q1` só aparece na borda de formatos de intercâmbio que o exigem (SDMX), nunca no bruto, no lake nem no nome de arquivo.
- **Id da entrada (`entry_id`):** calculado pelo `quantilica-core` como o nome do arquivo bruto **sem o carimbo `@<carimbo>` e sem a extensão** (inclusive extensões compostas, como `.csv.gz`), em vez de escrito à mão no catálogo.

```text
arquivo bruto: novo-caged-mov_2025-01@20250315.7z
id da entrada: novo-caged-mov_2025-01

arquivo bruto: movimentacao_2025-01_anexo-a@20250401.csv.gz
id da entrada: movimentacao_2025-01_anexo-a
```

- **Documentação da fonte:** dicionários de dados e documentos oficiais baixados da fonte ficam em `_documentacao/<dataset_id>/`, separados das pastas de dados.

---

## 6. Fetcher de séries

Fetchers de catálogo de séries temporais ou agregados — como `ipeadata`, `bcb-sgs` e `ibge-sidra` — seguem uma regra própria para os arquivos brutos:

- o arquivo bruto carrega o código da série tal como publicado pela fonte, registrado também no campo `chave_fonte`;
- as pastas do bruto seguem kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`), e os identificadores do lake e da documentação seguem a gramática geral desta norma;
- a ligação entre pastas do bruto e datasets do lake é **declarada no catálogo**, não deduzida pelo nome do arquivo.

Por exemplo, em `ipeadata`, as pastas `macro`, `social`, `regional` e `dimensoes` e os datasets (como `valores-regional`) seguem kebab-case com vínculo declarado no catálogo; em `bcb-sgs` e `ibge-sidra`, os arquivos preservam os códigos oficiais de séries e tabelas da fonte.

---

## 7. Verificação

O módulo `quantilica.core.identifiers` centraliza as checagens e derivações desta norma:

| Função | Papel |
|---|---|
| `check_dataset_id` | Valida o formato (kebab-case), o limite de tamanho (40 ou 64 caracteres), a ausência de período e a ausência de repetição do identificador do fetcher |
| `check_lake_linkage` | Verifica se cada dataset declarado se liga ao bruto por relação 1:1, coleção ou parte declarada |
| `check_declared_outputs` | Confere nos dois sentidos que `datasets()` lista exatamente o que o conversor grava |
| `derive_alias` | Deriva o `alias` do `_dataset.json` a partir do `dataset_id`, trocando `-` por `_` |
| `entry_id` | Monta o id da entrada a partir da pasta, do token de partição e do `slug`; o resultado coincide com o nome do arquivo bruto sem `@<carimbo>` nem extensão |

Nos testes de cada fetcher, `assert_fetcher_docs` (em `quantilica.core.docs`) aceita o parâmetro `strict`. Enquanto os fetchers existentes são adequados à norma, as regras novas de identificador e de estado da documentação ([Documentação dos dados](documentacao-dados.md#estados-no-lake-lakeestado)) são emitidas como **avisos**; quando todos os fetchers estiverem conformes, o modo estrito passa a tratá-las como **erros**. O comando `quantilica docs check` roda a mesma verificação no repositório do fetcher e lista os avisos; um fetcher conforme sai sem nenhum.

---

## 8. Mudar um nome existente

Para alterar um identificador, diretório ou padrão de nome já publicado, publique o mapa antigo→novo conforme a [seção 1.6 de Padronização de CLI para Fetchers](cli-fetchers.md#16-mudar-o-esquema-de-nomes-do-bruto): a regra de renomeação do fetcher (grupo de entry points `quantilica.renomeacoes`) sai na mesma versão que passa a gravar os nomes novos, e o bruto já coletado é renomeado com esse mapa (`quantilica.renomeacoes`, aplicado por `quantilica.core.renames`), nunca à mão; nenhuma versão histórica é apagada. Depois do rename, o lake da fonte é reconstruído ([Padronização de Lake Hive, seção 10](lake.md#10-trocar-o-layout-do-conversor-ou-renomear-datasets)).
