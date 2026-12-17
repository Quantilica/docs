---
title: Documentação dos dados
description: Norma da documentação dos dados de cada fetcher — uma página por dataset, cabeçalho verificado no CI e dicionário de todas as variáveis.
---

# Documentação dos dados

Todo fetcher documenta, no próprio repositório, os dados que baixa e converte para o lake. Esta norma define onde essa documentação fica, o formato de cada página e como ela é verificada e publicada.

Ela complementa a de [Padrões de Escrita](escrita.md), que trata do README (a ferramenta), a de [Identificadores de dataset](identificadores.md), que define a gramática de nomes, e a de [CHANGELOG.md](changelog.md), que registra as mudanças. A documentação dos dados descreve o **estado atual** de cada dataset: o que ele contém, de onde vem, como chega ao lake e quais cuidados exige.

---

## 1. Escopo

**Obrigatória** em todo repositório `*-fetcher`, para todo dataset que o conversor do lake declara (os que ele grava) e para os datasets coletados apenas em bruto (`so-bruto`), que o conversor não declara. Datasets apenas `catalogado` (conhecidos, mas não coletados) têm página opcional e não são declarados pelo conversor.

Um fetcher novo já nasce com a pasta `docs/`. Um PR que muda o que o fetcher baixa ou como converte atualiza as páginas afetadas **no mesmo commit**.

## 2. Estrutura

```
docs/
  README.md                  # página da fonte
  datasets/
    <dataset_id>.md          # uma página por dataset
    <dataset_id>.schema.json # esquema de referência do lake (gerado)
```

- O **contrato de colunas** do dataset (`<dataset_id>.columns.toml`, [lake.md](lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet)) fica no pacote do fetcher, em `src/<pacote>/contratos/`, e não em `docs/`: é código de conversão, empacotado no wheel. Ele alimenta a tabela `Variáveis` e a verificação desta norma.
- `<dataset_id>` é o mesmo id que o conversor grava no lake (`<fonte>/<dataset_id>`) e segue a gramática de [Identificadores de dataset](identificadores.md).
- A página da fonte (`docs/README.md`) apresenta o órgão e o sistema, lista os datasets (uma linha cada), descreve como e quando a fonte publica, relaciona a fonte com outras (por exemplo COSIF, ESTBAN e SCR, no Banco Central) e registra as quebras que valem para todos os datasets.
- O texto é público. Detalhes de operação interna (máquinas, caminhos locais, agendamentos) não entram.

## 3. Cabeçalho da página de dataset

Cada página começa com um cabeçalho YAML de campos fixos. É o que a verificação lê e o que este site e os catálogos do ecossistema agregam. Campo que não se aplica fica explícito (`null`), com o motivo no texto.

| Campo | Obrigatório | Conteúdo |
|---|---|---|
| `id`, `fonte` | sim | id do dataset e da fonte, iguais aos do lake (ver [Identificadores de dataset](identificadores.md)) |
| `colecao` | não | nome da coleção (`dataset.colecao`) quando o dataset faz parte de um arquivo bruto com várias tabelas |
| `titulo`, `resumo` | sim | nome e uma frase |
| `orgao` | sim | quem publica |
| `pagina_oficial` | sim | URL de referência na fonte |
| `licenca` | sim | licença ou termo de uso, com URL |
| `periodicidade` | sim | frequência de publicação |
| `cobertura` | sim | `inicio` e `fim` (ou `em-curso`) |
| `unidade` | sim | o que é uma linha |
| `granularidade` | sim | espacial e temporal |
| `formato_bruto` | sim | como a fonte publica (formato, codificação, separador, layout) |
| `lake` | sim | `estado` (ver tabela abaixo), `particoes`, `chave`, `colunas` e `falta` (`lake.falta`, obrigatório quando `estado` é `parcial`, descrevendo o que falta converter) |
| `unidades_de_medida` | quando há valores | moeda, escala (R$, R$ mil), unidade física, por coluna |
| `dados_pessoais` | sim | `nenhum` ou a lista de colunas com a categoria (nome, CPF, endereço…), como inventário |
| `eras` | sim | quebras de layout, metodologia ou classificação, com data; lista vazia se não houver |
| `revisado_em`, `versao_fetcher` | sim | data e versão do fetcher em que a página foi conferida contra dados reais |

### Estados no lake (`lake.estado`)

| Estado | Significado | Exige |
|---|---|---|
| `convertido` | está no lake | schema (`.schema.json`), partições, dicionário de variáveis |
| `parcial` | está no lake, mas falta converter parte do bruto | o mesmo que `convertido`, mais `lake.falta` descrevendo o que falta |
| `so-bruto` | é coletado e não vai ao lake | pasta no bruto; sem schema |
| `catalogado` | conhecido, não coletado | nada no bruto; id já pela gramática; página opcional |

## 4. Seções da página de dataset

As seções vêm nesta ordem, com estes títulos:

1. **Resumo** — o que é o dataset e para que serve.
2. **Ficha técnica** — tabela gerada a partir do cabeçalho; não se edita à mão.
3. **Origem e coleta** — de onde o fetcher baixa, como os arquivos se chamam na fonte e no bruto, como as versões se sucedem e o que o fetcher descarta (documentação, provas, arquivos temporários).
4. **Conteúdo** — unidade de análise, cobertura real (o que a fonte anuncia e o que de fato veio) e as eras, com data.
5. **Variáveis** — dicionário de **todas** as variáveis, escrito à mão:

    | Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
    |---|---|---|---|---|---|

    Variável que só existe em algumas eras indica o período. Códigos longos podem apontar para uma tabela de códigos. O dicionário oficial da fonte entra como link, mas não substitui esta tabela.

    Em dataset com **contrato de colunas**, a tabela é **gerada** do contrato por `quantilica docs variaveis` ([Colunas: nomes, tipos, nulos e opções do Parquet](lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet)): `Coluna no lake` é o `nome`; `Na fonte` lista os `nome_na_fonte` separados por ` / `; `Tipo` é o tipo em português (`texto`, `inteiro`, `decimal`, `número`, `data`, `data e hora`, `lógico`); `Descrição` e `Unidade / códigos` vêm de `descricao` e `unidade`; `Período` vem do `<dataset_id>.schema.json`. Códigos e ressalvas entram em `descricao`/`unidade` do contrato, porque a regeneração sobrescreve a tabela; o texto livre antes e depois dela é preservado. Dataset sem contrato mantém o dicionário escrito à mão, e a coluna `Tipo` descreve o que o conversor grava.
6. **No lake** — dataset, partições, chave e as transformações do conversor: tipos, renomeações, textos que viram nulo, correções de layout e o que fica de fora.
7. **Cuidados de uso** — o que leva quem usa o dado a errar: escala (R$ mil), mês corrente parcial, dupla contagem, códigos que mudam de composição, diferenças com outras fontes. Cada item traz a evidência (data, versão do fetcher, comparação feita).
8. **Exemplos** — pelo menos uma consulta reproduzível sobre o lake (polars ou DuckDB) que responde a uma pergunta real e respeita o cuidado principal.
9. **Referências** — documentação oficial, notas técnicas e páginas da fonte.

## 5. Modelo

```markdown
---
dataset:
  id: <dataset_id>
  fonte: <fonte>
  titulo: <nome>
  resumo: <uma frase>
  orgao: <órgão>
  pagina_oficial: <URL>
  licenca: <licença ou termo de uso, com URL>
  periodicidade: <mensal, anual...>
  cobertura: {inicio: <AAAA-MM>, fim: em-curso}
  unidade: <o que é uma linha>
  granularidade: {espacial: <nível>, temporal: <nível>}
  formato_bruto: <formato, codificação, separador>
  lake: {estado: convertido, particoes: [ano, mes], chave: [<colunas>], colunas: <n>}
  # colecao: <colecao>      # opcional: o dataset é uma tabela de um arquivo com várias tabelas
  # com estado parcial, o mapa lake ganha falta: "<o que ainda não foi convertido>"
  unidades_de_medida: {<coluna>: "R$ mil"}
  dados_pessoais: nenhum
  eras:
    - {desde: <AAAA-MM>, mudanca: "<o que mudou>"}
  revisado_em: <AAAA-MM-DD>
  versao_fetcher: <versão>
---

# <nome>

## Resumo
## Ficha técnica
<!-- gerado:ficha -->
## Origem e coleta
## Conteúdo
## Variáveis
| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
## No lake
## Cuidados de uso
## Exemplos
## Referências
```

## 6. Verificação

Um teste em cada fetcher chama `assert_fetcher_docs` do `quantilica-core`, que acusa problema quando:

- um dataset declarado não tem página, ou uma página não corresponde a um dataset declarado — páginas com `lake.estado` `so-bruto` ou `catalogado` existem sem que o conversor declare o dataset (ele declara só o que grava no lake) e não têm `.schema.json`;
- existe um arquivo `<dataset_id>.schema.json` sem página `<dataset_id>.md` correspondente;
- o cabeçalho não segue o esquema da seção 3 (incluindo `lake.falta` obrigatório quando `lake.estado` é `parcial`);
- falta uma seção da seção 4, ou ela está fora de ordem;
- o dataset está em estado `convertido` ou `parcial` e as partições do cabeçalho divergem das do conversor;
- o dataset está em estado `convertido` ou `parcial` e o dicionário de variáveis não cobre exatamente as colunas do esquema de referência (`<dataset_id>.schema.json`, gerado de uma conversão real);
- o dataset está em estado `convertido` ou `parcial` e a coluna `Tipo` do dicionário diverge do tipo da coluna no esquema de referência;
- o `dataset_id` ou o vínculo com o bruto viola [Identificadores de dataset](identificadores.md).
- o dataset tem contrato de colunas empacotado (`src/<pacote>/contratos/<dataset_id>.columns.toml`) e: as colunas do contrato diferem das do `<dataset_id>.schema.json` (ignoradas `_origem`, `geom_*`, `bbox_*` e as partições); o `Tipo` do dicionário é incompatível com o tipo Arrow da coluna (`string` é `texto`; `int*`, `inteiro`; `float`/`double`, `número` ou `decimal`; `decimal128`, `decimal`; `date32`, `data`; `timestamp`, `data e hora`; `bool`, `lógico`); ou alguma coluna do contrato não tem `descricao`.

As regras novas começam como **avisos** e passam a **erros** (bloqueando o CI) quando o modo estrito (`strict=True` em `assert_fetcher_docs`) estiver ativo. As verificações do contrato de colunas não passam por `strict`: já são erros, e valem fetcher a fetcher, a partir do momento em que o fetcher empacota contratos; sem contrato, nada muda. A verificação não julga a qualidade do texto; isso fica para a revisão.

## 7. Partes geradas

Quatro comandos do `quantilica-cli` (extra `docs`) cuidam das partes geradas e da verificação:

```bash
# reescreve a ficha técnica das páginas a partir do cabeçalho
quantilica docs update <raiz-do-repositório-do-fetcher>

# grava os <dataset_id>.schema.json lendo o lake de uma conversão real
quantilica docs schema <fonte> --lake <raiz-do-lake> --out <repositório>/docs/datasets

# regenera a tabela Variáveis das páginas a partir do contrato de colunas
# (com --check, só verifica; --dataset limita a um dataset)
quantilica docs variaveis <raiz-do-repositório-do-fetcher> [--dataset <id>] [--check]

# roda a mesma verificação do teste (assert_fetcher_docs) e lista os avisos
quantilica docs check <raiz-do-repositório-do-fetcher>
```

Todo o resto é escrito à mão. Nos datasets com contrato de colunas, a tabela `Variáveis` também sai do contrato (`quantilica docs variaveis`); o `<dataset_id>.schema.json` continua gerado do lake real por `quantilica docs schema`, e o contrato é conferido contra ele. Nos demais datasets o dicionário de variáveis segue escrito à mão.

## 8. Publicação

Este site importa a pasta `docs/` de cada fetcher no build, lendo o repositório na tag da última versão lançada, e publica as páginas sob a página da ferramenta (`fontes/<tema>/<fetcher>/dados/` para o README e `.../dados/datasets/<dataset_id>` para cada dataset). O build roda todo dia, então uma versão nova aparece aqui no máximo no dia seguinte. Todo fetcher do registro com página no site é tentado: o que tem `docs/README.md` na última versão aparece, e os outros ficam de fora até a próxima versão. O cabeçalho também alimenta os catálogos de datasets do ecossistema. O repositório do fetcher é a fonte da verdade: correções se fazem lá, não aqui.
